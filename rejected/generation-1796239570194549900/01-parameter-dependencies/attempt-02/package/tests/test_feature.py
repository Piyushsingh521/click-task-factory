import inspect

import click
import pytest
from click.testing import CliRunner


def _make(calls, requires=('user',)):
    @click.command()
    @click.option('--token', default=None, requires=requires)
    @click.option('--user', default=None)
    def cmd(token, user):
        calls.append((token, user))

    return cmd


def test_option_decorator_accepts_requires_keyword():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"
    calls = []
    cmd = _make(calls)
    assert cmd.params[0].requires == ('user',)


def test_requires_str_normalized_to_tuple():
    assert 'requires' in inspect.signature(click.Parameter.__init__).parameters, "Parameter lacks 'requires' keyword"
    opt = click.Option(['--token'], requires='user')
    assert opt.requires == ('user',)


def test_requires_sequence_kept_in_order():
    assert 'requires' in inspect.signature(click.Parameter.__init__).parameters, "Parameter lacks 'requires' keyword"
    opt = click.Option(['--token'], requires=['zeta', 'alpha'])
    assert tuple(opt.requires) == ('zeta', 'alpha')


def test_requires_default_is_empty_tuple():
    assert 'requires' in inspect.signature(click.Parameter.__init__).parameters, "Parameter lacks 'requires' keyword"
    opt = click.Option(['--token'])
    assert tuple(opt.requires) == ()


def test_requires_non_string_type_error():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"

    def target(token):
        pass

    with pytest.raises(TypeError):
        click.option('--token', requires=3)(target)


def test_requires_self_reference_value_error():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"
    with pytest.raises(ValueError):
        @click.command()
        @click.option('--token', requires='token')
        def cmd(token):
            pass


def test_dependency_satisfied_by_command_line():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"
    calls = []
    cmd = _make(calls)
    result = CliRunner().invoke(cmd, ['--token', 'x', '--user', 'bob'])
    assert result.exit_code == 0, result.output
    assert calls == [('x', 'bob')]


def test_dependency_unsatisfied_usage_error():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"
    calls = []
    cmd = _make(calls)
    result = CliRunner().invoke(cmd, ['--token', 'x'])
    assert result.exit_code == 2, result.output
    assert '--token' in result.output
    assert 'user' in result.output
    assert calls == []


def test_unsatisfied_lists_all_in_declaration_order():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"
    calls = []

    @click.command()
    @click.option('--token', default=None, requires=['alpha', 'beta'])
    @click.option('--alpha', default=None)
    @click.option('--beta', default=None)
    def cmd(token, alpha, beta):
        calls.append(1)

    result = CliRunner().invoke(cmd, ['--token', 'x'])
    assert result.exit_code == 2, result.output
    assert 'alpha' in result.output
    assert 'beta' in result.output
    assert result.output.index('alpha') < result.output.index('beta')
    assert calls == []


def test_default_value_does_not_satisfy():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"
    calls = []

    @click.command()
    @click.option('--token', default=None, requires='verbose')
    @click.option('--verbose', is_flag=True, default=False)
    def cmd(token, verbose):
        calls.append(1)

    result = CliRunner().invoke(cmd, ['--token', 'x'])
    assert result.exit_code == 2, result.output
    assert 'verbose' in result.output
    assert calls == []


def test_envvar_satisfies_dependency():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"
    calls = []

    @click.command()
    @click.option('--token', default=None, requires='user')
    @click.option('--user', default=None, envvar='USER_NAME')
    def cmd(token, user):
        calls.append((token, user))

    result = CliRunner().invoke(cmd, ['--token', 'x'], env={'USER_NAME': 'bob'})
    assert result.exit_code == 0, result.output
    assert calls == [('x', 'bob')]


def test_dependent_not_supplied_no_check():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"
    calls = []
    cmd = _make(calls)
    result = CliRunner().invoke(cmd, [])
    assert result.exit_code == 0, result.output
    assert calls == [(None, None)]


def test_unknown_requires_name_runtime_error():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"
    calls = []

    @click.command()
    @click.option('--token', default=None, requires='nope')
    def cmd(token):
        calls.append(token)

    result = CliRunner().invoke(cmd, ['--token', 'x'])
    assert isinstance(result.exception, RuntimeError), repr(result.exception)
    assert 'nope' in str(result.exception)
    assert 'token' in str(result.exception)
    assert calls == []


def test_dependency_not_transitive():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"
    calls = []

    @click.command()
    @click.option('--a', default=None, requires='b')
    @click.option('--b', default=None)
    @click.option('--c', default=None)
    def cmd(a, b, c):
        calls.append((a, b, c))

    result = CliRunner().invoke(cmd, ['--a', 'x', '--b', 'y'])
    assert result.exit_code == 0, result.output
    assert calls == [('x', 'y', None)]


def test_help_unchanged_by_requires():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"
    calls = []
    with_req = _make(calls)

    @click.command()
    @click.option('--token', default=None)
    @click.option('--user', default=None)
    def plain(token, user):
        calls.append((token, user))

    runner = CliRunner()
    assert runner.invoke(with_req, ['--help']).output == runner.invoke(plain, ['--help']).output


def test_context_invoke_skips_dependency_check():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"
    calls = []
    cmd = _make(calls)
    with click.Context(cmd) as ctx:
        ctx.invoke(cmd.callback, token='x', user=None)
    assert calls == [('x', None)]


def test_callback_not_run_on_dependency_failure():
    assert 'requires' in inspect.signature(click.option).parameters, "option() lacks 'requires' keyword"
    side_effects = []

    @click.command()
    @click.option('--token', default=None, requires='user')
    @click.option('--user', default=None)
    def cmd(token, user):
        side_effects.append('ran')

    result = CliRunner().invoke(cmd, ['--token', 'x'])
    assert result.exit_code == 2, result.output
    assert side_effects == []


def test_legacy_plain_option_roundtrip():
    @click.command()
    @click.option('--name', default='anon')
    def cmd(name):
        click.echo(name)

    result = CliRunner().invoke(cmd, ['--name', 'ann'])
    assert result.exit_code == 0
    assert result.output.strip() == 'ann'


def test_legacy_envvar_first_nonempty():
    @click.command()
    @click.option('--val', envvar=['A_VAR', 'B_VAR'])
    def cmd(val):
        click.echo(val)

    result = CliRunner().invoke(cmd, [], env={'A_VAR': '', 'B_VAR': 'x'})
    assert result.exit_code == 0
    assert result.output.strip() == 'x'
