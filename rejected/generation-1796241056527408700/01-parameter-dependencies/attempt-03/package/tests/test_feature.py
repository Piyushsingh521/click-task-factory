import inspect

import pytest

import click
from click.testing import CliRunner


def _build(token_requires=('user',), user_attrs=None, token_attrs=None, log=None):
    token_kwargs = dict(token_attrs or {})
    token_kwargs.setdefault('requires', list(token_requires))
    user_kwargs = dict(user_attrs or {})

    @click.command()
    @click.option('--user', **user_kwargs)
    @click.option('--token', **token_kwargs)
    def cli(user, token):
        if log is not None:
            log.append((user, token))
        click.echo('user=' + str(user) + ' token=' + str(token))

    return cli


def _param(cmd, name):
    return [p for p in cmd.params if p.name == name][0]


def test_legacy_option_without_requires_runs():
    @click.command()
    @click.option('--token')
    def cli(token):
        click.echo(token)

    result = CliRunner().invoke(cli, ['--token', 't'])
    assert result.exit_code == 0
    assert result.output.strip() == 't'


def test_requires_empty_sequence_is_noop():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    cli = _build(token_requires=())
    result = CliRunner().invoke(cli, ['--token', 't'])
    assert result.exit_code == 0
    assert 'user=None token=t' in result.output


def test_requires_non_string_item_rejected():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    with pytest.raises(TypeError):
        click.Option(['--token'], requires=[1])


def test_requires_non_sequence_rejected():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    with pytest.raises(TypeError):
        click.Option(['--token'], requires=5)


def test_requires_unknown_name_rejected():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    with pytest.raises(ValueError):
        click.Command(
            'cli',
            params=[click.Option(['--token'], requires=['missing'])],
            callback=lambda **kwargs: None,
        )


def test_requires_violation_raises_missing_parameter():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    cli = _build()
    token_param = _param(cli, 'token')
    with pytest.raises(click.exceptions.MissingParameter) as exc_info:
        cli.main(['--token', 't'], standalone_mode=False)
    assert exc_info.value.param is token_param
    assert exc_info.value.param_type == 'option'


def test_requires_violation_exit_code_2():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    result = CliRunner().invoke(_build(), ['--token', 't'])
    assert result.exit_code == 2


def test_requires_satisfied_runs():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    result = CliRunner().invoke(_build(), ['--user', 'bob', '--token', 't'])
    assert result.exit_code == 0
    assert 'user=bob token=t' in result.output


def test_requires_dependent_absent_no_error():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    cli = _build()
    assert CliRunner().invoke(cli, []).exit_code == 0
    assert CliRunner().invoke(cli, ['--user', 'bob']).exit_code == 0


def test_requires_all_listed_needed():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option('--user')
    @click.option('--region')
    @click.option('--token', requires=['user', 'region'])
    def cli(user, region, token):
        click.echo('ok')

    partial = CliRunner().invoke(cli, ['--token', 't', '--user', 'bob'])
    assert partial.exit_code == 2
    full = CliRunner().invoke(cli, ['--token', 't', '--user', 'bob', '--region', 'eu'])
    assert full.exit_code == 0
    assert 'ok' in full.output


def test_requires_default_value_not_supplied():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    cli = _build(user_attrs={'default': 'bob'})
    with pytest.raises(click.exceptions.MissingParameter) as exc_info:
        cli.main(['--token', 't'], standalone_mode=False)
    assert exc_info.value.param_type == 'option'


def test_requires_default_map_not_supplied():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    cli = _build()
    with pytest.raises(click.exceptions.MissingParameter):
        cli.main(['--token', 't'], default_map={'user': 'bob'}, standalone_mode=False)


def test_requires_envvar_satisfies():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    cli = _build(user_attrs={'envvar': 'APP_USER'})
    result = CliRunner().invoke(cli, ['--token', 't'], env={'APP_USER': 'bob'})
    assert result.exit_code == 0
    assert 'user=bob token=t' in result.output


def test_requires_envvar_list_first_nonempty():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    cli = _build(user_attrs={'envvar': ['APP_USER_A', 'APP_USER_B']})
    result = CliRunner().invoke(cli, ['--token', 't'], env={'APP_USER_B': 'bob'})
    assert result.exit_code == 0
    assert 'user=bob' in result.output
    unset = CliRunner().invoke(cli, ['--token', 't'])
    assert unset.exit_code == 2


def test_requires_envvar_dependent_counts():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    cli = _build(token_attrs={'envvar': 'APP_TOKEN'})
    result = CliRunner().invoke(cli, [], env={'APP_TOKEN': 't'})
    assert result.exit_code == 2


def test_requires_callback_not_called():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    log = []
    cli = _build(log=log)
    with pytest.raises(click.exceptions.MissingParameter):
        cli.main(['--token', 't'], standalone_mode=False)
    assert log == []


def test_requires_help_unchanged():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    with_requires = CliRunner().invoke(_build(), ['--help']).output
    without_requires = CliRunner().invoke(_build(token_requires=()), ['--help']).output
    assert with_requires == without_requires
    assert 'requires' not in with_requires.lower()


def test_requires_argument_decorator_rejects():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    with pytest.raises(TypeError):
        click.argument('name', requires=['user'])(lambda name: None)
