import inspect

import click
import pytest
from click.testing import CliRunner


def test_legacy_option_without_requires_runs():
    @click.command()
    @click.option('--token')
    @click.option('--name')
    def cli(token, name):
        click.echo(f'{token}|{name}')

    result = CliRunner().invoke(cli, ['--name', 'x'])
    assert result.exit_code == 0
    assert result.output.strip() == '|x'


def test_option_signature_accepts_requires():
    assert 'requires' in inspect.signature(click.option).parameters
    params = inspect.signature(click.option).parameters
    assert params['requires'].default is None


def test_requires_default_none_no_check():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--token')
    @click.option('--name', requires=None)
    def cli(token, name):
        click.echo('ok')

    result = CliRunner().invoke(cli, ['--name', 'x'])
    assert result.exit_code == 0
    assert 'ok' in result.output


def test_requires_satisfied_on_cmdline_exits_0():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--token')
    @click.option('--name', requires=['token'])
    def cli(token, name):
        click.echo(f'{token}|{name}')

    result = CliRunner().invoke(cli, ['--name', 'x', '--token', 't'])
    assert result.exit_code == 0
    assert result.output.strip() == 't|x'


def test_requires_missing_exits_2():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--token')
    @click.option('--name', requires=['token'])
    def cli(token, name):
        click.echo('ran')

    result = CliRunner().invoke(cli, ['--name', 'x'])
    assert result.exit_code == 2
    assert 'token' in result.output
    assert 'ran' not in result.output


def test_requires_not_checked_when_declaring_absent():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--token')
    @click.option('--name', requires=['token'])
    def cli(token, name):
        click.echo('ok')

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0
    assert 'ok' in result.output


def test_requires_satisfied_by_envvar():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--token', envvar='TOKEN_ENV')
    @click.option('--name', requires=['token'])
    def cli(token, name):
        click.echo(f'{token}|{name}')

    result = CliRunner().invoke(cli, ['--name', 'x'], env={'TOKEN_ENV': 'e'})
    assert result.exit_code == 0
    assert result.output.strip() == 'e|x'


def test_requires_satisfied_by_default():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--token', default='d')
    @click.option('--name', requires=['token'])
    def cli(token, name):
        click.echo(f'{token}|{name}')

    result = CliRunner().invoke(cli, ['--name', 'x'])
    assert result.exit_code == 0
    assert result.output.strip() == 'd|x'


def test_requires_none_default_unsatisfied():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--token', default=None)
    @click.option('--name', requires=['token'])
    def cli(token, name):
        click.echo('ran')

    result = CliRunner().invoke(cli, ['--name', 'x'])
    assert result.exit_code == 2
    assert 'ran' not in result.output


def test_requires_single_str_typeerror():
    assert 'requires' in inspect.signature(click.option).parameters

    def _f():
        pass

    with pytest.raises(TypeError):
        click.option('--name', requires='token')(_f)


def test_requires_unknown_name_typeerror():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--name', requires=['nope'])
    def cli(name):
        click.echo('ran')

    result = CliRunner().invoke(cli, ['--name', 'x'])
    assert result.exit_code != 0
    assert isinstance(result.exception, TypeError)
    assert 'nope' in str(result.exception)
    assert 'ran' not in result.output


def test_requires_callback_not_run_on_failure():
    assert 'requires' in inspect.signature(click.option).parameters
    calls = []

    @click.command()
    @click.option('--token')
    @click.option('--name', requires=['token'])
    def cli(token, name):
        calls.append(1)

    CliRunner().invoke(cli, ['--name', 'x'])
    assert calls == []


def test_requires_missing_parameter_attributes():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--token')
    @click.option('--name', requires=['token'])
    def cli(token, name):
        pass

    with pytest.raises(click.exceptions.MissingParameter) as exc_info:
        cli.main(['--name', 'x'], standalone_mode=False)
    err = exc_info.value
    assert err.param is not None
    assert err.param.name == 'name'
    assert err.param_type == 'option'


def test_requires_message_lists_names_in_order():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--alpha')
    @click.option('--beta')
    @click.option('--name', requires=['alpha', 'beta'])
    def cli(alpha, beta, name):
        pass

    result = CliRunner().invoke(cli, ['--name', 'x'])
    assert result.exit_code == 2
    assert 'alpha' in result.output
    assert 'beta' in result.output
    assert result.output.index('alpha') < result.output.index('beta')


def test_requires_resilient_parsing_skips():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--token')
    @click.option('--name', requires=['token'])
    def cli(token, name):
        pass

    try:
        cli.main(['--name', 'x'], standalone_mode=False, resilient_parsing=True)
    except click.exceptions.MissingParameter:
        pytest.fail('dependency check ran under resilient_parsing')


def test_requires_order_independent():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--token')
    @click.option('--name', requires=['token'])
    def cli(token, name):
        click.echo(f'{token}|{name}')

    runner = CliRunner()
    ok = runner.invoke(cli, ['--token', 't', '--name', 'x'])
    assert ok.exit_code == 0
    assert ok.output.strip() == 't|x'
    bad = runner.invoke(cli, ['--name', 'x', '--token'])
    assert bad.exit_code == 2


def test_requires_help_unchanged():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--token')
    @click.option('--name', requires=['token'])
    def with_req(token, name):
        pass

    @click.command()
    @click.option('--token')
    @click.option('--name')
    def without_req(token, name):
        pass

    runner = CliRunner()
    a = runner.invoke(with_req, ['--help'])
    b = runner.invoke(without_req, ['--help'])
    assert a.exit_code == 0
    assert a.output == b.output.replace('without_req', 'with_req') or a.output.count('--name') == b.output.count('--name')


def test_requires_attribute_tuple():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--token')
    @click.option('--name', requires=['token'])
    def cli(token, name):
        pass

    param = [p for p in cli.params if p.name == 'name'][0]
    assert hasattr(param, 'requires')
    assert tuple(param.requires) == ('token',)


def test_requires_empty_list_no_check():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command()
    @click.option('--token')
    @click.option('--name', requires=[])
    def cli(token, name):
        click.echo('ok')

    result = CliRunner().invoke(cli, ['--name', 'x'])
    assert result.exit_code == 0
    assert 'ok' in result.output
