import json
import logging
import math
import os
import re
import time
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError


DEFAULT_MODEL = "groq/openai/gpt-oss-120b"
OUTPUT_BUDGETS = {"spec": 1400, "tests": 4096, "patch": 4096, "mutants": 4096}
MAX_RETRY_WAIT = 65


class LLMError(RuntimeError):
    pass


class ProviderConfigurationError(LLMError):
    pass


class ProviderRateLimitError(LLMError):
    pass


def retry_after_seconds(exc):
    response = getattr(exc, "response", None)
    for headers in (getattr(response, "headers", None), getattr(exc, "headers", None)):
        if headers is None:
            continue
        try:
            seconds = float(headers.get("retry-after", headers.get("Retry-After", "")))
        except (TypeError, ValueError):
            continue
        if math.isfinite(seconds) and seconds >= 0:
            return seconds
    # LiteLLM may drop Groq's headers when wrapping the HTTP exception.
    match = re.search(r"try again in\s+(\d+(?:\.\d+)?)\s*s(?:\b|\.)", str(exc), re.IGNORECASE)
    if match:
        seconds = float(match[1])
        if math.isfinite(seconds):
            return seconds
    return None


class LLMClient:
    def __init__(self, usage_log: Path, *, seed: int = 42, temperature: float = 0.0,
                 max_attempts: int = 4):
        if max_attempts < 1:
            raise ValueError("max_attempts must be positive")
        load_dotenv()
        default_model = "gemini/gemini-3.8-flash" if os.environ.get("GEMINI_API_KEY") else DEFAULT_MODEL
        self.model = os.environ.get("FACTORY_MODEL", default_model)
        provider = self.model.split("/", 1)[0].lower()
        key_env = {
            "gemini": "GEMINI_API_KEY",
            "groq": "GROQ_API_KEY",
            "openrouter": "OPENROUTER_API_KEY",
            "mistral": "MISTRAL_API_KEY",
            "anthropic": "ANTHROPIC_API_KEY",
            "github": "GITHUB_API_KEY",
        }.get(provider, "OPENAI_API_KEY")
        self._api_key = "ollama" if provider == "ollama" else os.environ.get(key_env)
        if not self._api_key:
            raise LLMError(f"Set {key_env} before running live generation.")
        if not self.model or (provider != "ollama" and self._api_key in self.model):
            raise LLMError("FACTORY_MODEL must be a model identifier.")
        self.usage_log = usage_log
        self.seed = seed
        self.temperature = temperature
        self.max_attempts = max_attempts
        self._api_base = os.environ.get("FACTORY_API_BASE") or os.environ.get("OPENAI_API_BASE")
        self._last_call_ts = 0.0

    def ask(self, stage: str, system: str, payload: dict, response_type: type[BaseModel]):
        # Avoid LiteLLM's optional remote price-map lookup and debug output.
        os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
        import litellm

        litellm.suppress_debug_info = True
        litellm.drop_params = True
        logging.getLogger("LiteLLM").setLevel(logging.CRITICAL)
        schema = response_type.model_json_schema()
        messages = [
            {"role": "system", "content": system + "\nReturn one JSON object matching: " + json.dumps(schema, ensure_ascii=False)},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ]
        output_budget = OUTPUT_BUDGETS.get(stage, 1600)
        if self._api_base and "coarena.ai" in self._api_base:
            output_budget = max(output_budget, 12288)
        model_options = (
            {"reasoning_effort": "low"}
            if self.model in {DEFAULT_MODEL, "groq/openai/gpt-oss-20b"}
            or (self._api_base and "coarena.ai" in self._api_base and "deepseek" in self.model)
            else {}
        )
        response_format = None if (self._api_base and "coarena.ai" in self._api_base) else {"type": "json_object"}
        if stage == "spec" and model_options and response_format is not None:
            response_format = {"type": "json_schema", "json_schema": {
                "name": response_type.__name__, "schema": schema, "strict": False,
            }}
            messages[0]["content"] = system + "\nReturn one JSON object matching the provided response schema."
        correction = None
        last_errors = []
        for attempt in range(1, self.max_attempts + 1):
            request = messages
            if correction:
                request = [*messages, {"role": "user", "content": correction}]
            try:
                response = litellm.completion(
                    model=self.model, api_key=self._api_key, messages=request,
                    seed=self.seed,
                    temperature=self.temperature, num_retries=0,
                    timeout=300 if self.model.startswith("ollama/") else 120,
                    max_completion_tokens=output_budget,
                    **({"response_format": response_format} if response_format is not None else {}),
                    **({"api_base": self._api_base} if self._api_base else {}),
                    **model_options,
                )
            except Exception as exc:
                status_code = getattr(exc, "status_code", None)
                configuration_hints = {
                    401: "Check GROQ_API_KEY in the shell or project .env.",
                    403: "Check that the Groq key and project have access to this model.",
                    404: "Check FACTORY_MODEL against the models available to your Groq project.",
                }
                if status_code in configuration_hints:
                    self._log(stage, attempt, "provider_configuration_error")
                    raise ProviderConfigurationError(
                        f"{stage}: Groq returned HTTP {status_code} for {self.model}. "
                        + configuration_hints[status_code]
                    ) from None
                limited = status_code in (429, 503) or isinstance(exc, (litellm.RateLimitError, litellm.ServiceUnavailableError))
                if not limited:
                    self._log(stage, attempt, "provider_error", http_status=status_code)
                    raise LLMError(f"{stage}: provider call failed ({type(exc).__name__}).") from None

                retry_after = retry_after_seconds(exc)
                # Classify a provider message locally. Never persist or print it.
                diagnostic = str(exc).lower()
                oversized = "request too large" in diagnostic or "must reduce" in diagnostic
                status = "request_too_large" if oversized else "rate_limited"
                self._log(stage, attempt, status, http_status=429, retry_after_seconds=retry_after,
                          prompt_chars=sum(len(message["content"]) for message in request),
                          max_completion_tokens=output_budget)
                if oversized:
                    raise ProviderRateLimitError(
                        f"{stage}: Groq rejected this request as too large for the project's token limit."
                    ) from None
                if retry_after is not None and retry_after > MAX_RETRY_WAIT:
                    raise ProviderRateLimitError(
                        f"{stage}: Groq returned HTTP 429. Retry after {math.ceil(retry_after)} seconds."
                    ) from None
                if attempt == self.max_attempts:
                    wait = f" Retry after {math.ceil(retry_after)} seconds." if retry_after is not None else ""
                    raise ProviderRateLimitError(
                        f"{stage}: Groq still returned HTTP 429 after {attempt} attempts.{wait} "
                        "Check the project's token and request quotas."
                    ) from None
                time.sleep(retry_after if retry_after is not None else min(5 * 2 ** (attempt - 1), 30))
                continue
            self._log(stage, attempt, "received", response)
            try:
                content = response.choices[0].message.content
                if not isinstance(content, str) or self._api_key in content:
                    raise ValueError("Missing output or possible credential in output")
                cleaned = content.strip()
                if cleaned.startswith("```"):
                    lines = cleaned.splitlines()
                    if lines and lines[0].startswith("```"):
                        lines = lines[1:]
                    if lines and lines[-1].strip() == "```":
                        lines = lines[:-1]
                    cleaned = "\n".join(lines).strip()
                if not cleaned.startswith("{"):
                    start = cleaned.find("{")
                    end = cleaned.rfind("}")
                    if start != -1 and end > start:
                        cleaned = cleaned[start:end + 1]
                return response_type.model_validate_json(cleaned)
            except ValidationError as exc:
                known_fields = response_type.model_fields
                last_errors = [
                    f"{error['loc'][0] if error['loc'] and error['loc'][0] in known_fields else 'response'}"
                    f" ({error['type']})"
                    for error in exc.errors(include_input=False, include_context=False, include_url=False)[:4]
                ]
            except (ValueError, IndexError):
                last_errors = ["missing or unusable response"]
            correction = (
                "The previous response did not match the schema. Correct: "
                + ", ".join(last_errors)
                + ". Return the complete JSON object and copy enumerated values exactly."
            )
        raise LLMError(f"{stage}: response did not validate. Issues: {', '.join(last_errors)}.")

    def _log(self, stage, attempt, status, response=None, **details):
        usage = getattr(response, "usage", None)
        actual_model = getattr(response, "model", None)
        if not isinstance(actual_model, str) or self._api_key in actual_model:
            actual_model = None
        record = {
            "stage": stage, "model": self.model, "response_model": actual_model,
            "attempt": attempt, "status": status, "seed": self.seed,
            "temperature": self.temperature,
            **details,
            "token_usage": {key: getattr(usage, key, None) for key in
                            ("prompt_tokens", "completion_tokens", "total_tokens")},
        }
        self.usage_log.parent.mkdir(parents=True, exist_ok=True)
        with self.usage_log.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(record) + "\n")
