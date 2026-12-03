# Phase 0 verification

From PowerShell at the workspace root, use Docker Desktop in Linux container mode. The build can reach package registries. The test container runs with no network.

## Harbor

The exact CLI schema is in [harbor-task-schema.json](../evidence/harbor-task-schema.json). The initialized task uses schema version `1.4`. Use the separate verifier template, fill in `instruction.md`, and write an LF-only verifier that produces a known reward.

```powershell
$env:Path = "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin;$env:Path"
docker version
harbor --version
harbor tasks schema
harbor run --help
harbor lint --help
$scratch = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ('innodata-phase0-' + [guid]::NewGuid()))
$task = Join-Path $scratch.FullName 'phase0-smoke'
$out = Join-Path $scratch.FullName 'out'
harbor tasks init phase0-smoke -p $scratch.FullName --org innodata --author 'Innodata Hackathon' --description 'Phase 0 smoke test' --no-pytest
if ($LASTEXITCODE) { throw 'Harbor init failed.' }
[IO.File]::WriteAllText((Join-Path $task 'instruction.md'), "Leave the environment unchanged.`n")
$verifier = @'
#!/bin/sh
set -eu
mkdir -p /logs/verifier
printf '%s\n' 0.0 > /logs/verifier/reward.txt
'@
[IO.File]::WriteAllText((Join-Path $task 'tests/test.sh'), $verifier.Replace("`r`n", "`n") + "`n")
harbor lint $task
if ($LASTEXITCODE) { throw 'Harbor lint failed.' }
harbor run -p $task -a nop -k 1 -o $out --no-delete -y
if ($LASTEXITCODE) { throw 'Harbor runtime proof failed.' }
$reward = @(Get-ChildItem -LiteralPath $out -Recurse -File -Filter reward.txt | Where-Object { $_.Directory.Name -eq 'verifier' })
if ($reward.Count -ne 1 -or (Get-Content -LiteralPath $reward[0].FullName -Raw).Trim() -ne '0.0') { throw 'Expected one verifier reward of 0.0.' }
$reward[0].FullName
```

Record the observed host verifier path and reward value, then remove the scratch directory. For Linux containers the installed runtime defines `/logs/verifier/reward.txt` and `/logs/verifier/reward.json`. The scaffold comment uses the plural `rewards.json`, while the runtime uses singular `reward.json`.

## Click

GitHub identifies [Click 8.5.1](https://github.com/pallets/click/releases/tag/8.5.1) at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Build from a Git archive so the context contains the tracked files at the pinned SHA.

```powershell
$tag = '8.5.1'
$expected = 'cf19179e8e2fd54c601378cec9e0d21bb12b6fb1'
git clone https://github.com/pallets/click.git vendor/click
if ($LASTEXITCODE) { throw 'Click clone failed.' }
git -C vendor/click checkout --detach "refs/tags/$tag"
if ($LASTEXITCODE) { throw 'Click checkout failed.' }
$sha = git -C vendor/click rev-parse HEAD
if ($LASTEXITCODE -or $sha -ne $expected) { throw 'Unexpected Click revision.' }
$status = git -C vendor/click status --porcelain --untracked-files=all
if ($LASTEXITCODE -or $status) { throw 'Click checkout must be clean.' }
git -C vendor/click show 'HEAD:LICENSE.txt'
$context = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ('innodata-click-' + [guid]::NewGuid()))
$archive = Join-Path $context.FullName 'source.tar'
$source = (New-Item -ItemType Directory -Path (Join-Path $context.FullName 'source')).FullName
git -C vendor/click archive --format=tar --output=$archive $sha
if ($LASTEXITCODE) { throw 'Could not archive the pinned revision.' }
tar.exe -xf $archive -C $source
if ($LASTEXITCODE) { throw 'Could not extract the pinned revision.' }
$image = "innodata-click-baseline:${sha}"
docker build -f (Resolve-Path Dockerfile.baseline).Path --build-arg "BASE_COMMIT=$sha" -t $image $source
if ($LASTEXITCODE) { throw 'Click baseline image build failed.' }
New-Item -ItemType Directory -Force evidence/runs | Out-Null
docker run --rm --network none $image 2>&1 | Tee-Object evidence/runs/click-pytest.txt
if ($LASTEXITCODE) { throw 'Click baseline pytest failed.' }
```

The image clears upstream pytest `addopts` to include tests that may be filtered by default. Record the pytest summary and the Docker server version in `evidence/baseline.json`.
