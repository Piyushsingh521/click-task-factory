import inspect

import click
import pytest
from click.testing import CliRunner


def _assert_requires_supported():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters, 'Option does not accept requires'


def _noop():
    pass


def _build(record=None):
    @click.command()
    @click.option('--user', requires=['password'])
    @click.option('--password')
    def cmd(user, password):
        if record is not None:
            record.append((user, password))
        click.echo('ok')

    return cmd


def test_requires_default_is_empty_tuple():
    _assert_requires_supported()
    assert click.Option(['--a']).requires == ()


def test_requires_accepts_sequence_and_stores_tuple():
    _assert_requires_supported()
    opt = click.Option(['--a'], requires=['b', 'c'])
    assert opt.requires == ('b', 'c')


def test_requires_rejects_bare_string():
    _assert_requires_supported()
    with pytest.raises(TypeError):
        click.Option(['--a'], requires='b')


def test_requires_rejects_non_str_element():
    _assert_requires_supported()
    with pytest.raises(TypeError):
        click.Option(['--a'], requires=[1])


def test_requires_rejects_empty_name():
    _assert_requires_supported()
    with pytest.raises(ValueError):
        click.Option(['--a'], requires=[''])


def test_requires_rejected_on_argument():
    _assert_requires_supported()
    with pytest.raises(TypeError):
        click.Argument(['x'], requires=['y'])


def test_requires_attribute_read_only():
    _assert_requires_supported()
    opt = click.Option(['--a'], requires=['b'])
    with pytest.raises(AttributeError):
        opt.requires = ('c',)


def test_satisfied_dependency_runs():
    _assert_requires_supported()
    record = []
    cmd = _build(record)
    result = CliRunner().invoke(cmd, ['--user', 'a', '--password', 'b'])
    assert result.exit_code == 0
    assert record == [('a', 'b')]


def test_missing_dependency_usage_error():
    _assert_requires_supported()
    cmd = _build()
    result = CliRunner().invoke(cmd, ['--user', 'a'])
    assert result.exit_code == 2
    assert '--password' in result.output


def test_default_value_does_not_count_as_supplied():
    _assert_requires_supported()

    @click.command()
    @click.option('--user', default='bob', requires=['password'])
    @click.option('--password')
    def cmd(user, password):
        click.echo('ok')

    result = CliRunner().invoke(cmd, [])
    assert result.exit_code == 0


def test_default_target_does_not_satisfy():
    _assert_requires_supported()

    @click.command()
    @click.option('--user', requires=['password'])
    @click.option('--password', default='x')
    def cmd(user, password):
        click.echo('ok')

    result = CliRunner().invoke(cmd, ['--user', 'a'])
    assert result.exit_code == 2
    assert '--password' in result.output


def test_envvar_counts_as_supplied():
    _assert_requires_supported()
    cmd = _build()
    result = CliRunner().invoke(cmd, ['--password', 'b'], env={'APP_USER': 'a'})
    assert result.exit_code == 0

    @click.command()
    @click.option('--user', envvar='APP_USER', requires=['password'])
    @click.option('--password')
    def cmd2(user, password):
        click.echo('ok')

    result = CliRunner().invoke(cmd2, [], env={'APP_USER': 'a'})
    assert result.exit_code == 2
    assert '--password' in result.output


def test_envvar_target_satisfies():
    _assert_requires_supported()

    @click.command()
    @click.option('--user', requires=['password'])
    @click.option('--password', envvar='APP_PASS')
    def cmd(user, password):
        click.echo('ok')

    result = CliRunner().invoke(cmd, ['--user', 'a'], env={'APP_PASS': 'p'})
    assert result.exit_code == 0


def test_unknown_dependency_runtime_error():
    _assert_requires_supported()

    @click.command()
    @click.option('--user', requires=['nope'])
    def cmd(user):
        click.echo('ok')

    result = CliRunner().invoke(cmd, ['--user', 'a'])
    assert isinstance(result.exception, RuntimeError)
    assert 'nope' in str(result.exception)
    assert result.exit_code != 2


def test_violation_runs_no_callback():
    _assert_requires_supported()
    record = []
    cmd = _build(record)
    result = CliRunner().invoke(cmd, ['--user', 'a'])
    assert result.exit_code == 2
    assert record == []


def test_first_violation_params_order():
    _assert_requires_supported()

    @click.command()
    @click.option('--a', requires=['x'])
    @click.option('--b', requires=['y'])
    @click.option('--x')
    @click.option('--y')
    def cmd(a, b, x, y):
        click.echo('ok')

    result = CliRunner().invoke(cmd, ['--a', '1', '--b', '2'])
    assert result.exit_code == 2
    assert '--x' in result.output


def test_non_transitive_chain():
    _assert_requires_supported()

    @click.command()
    @click.option('--x', requires=['y'])
    @click.option('--y', requires=['z'])
    @click.option('--z')
    def cmd(x, y, z):
        click.echo('ok')

    result = CliRunner().invoke(cmd, ['--x', '1', '--y', '2'])
    assert result.exit_code == 2
    assert '--z' in result.output

    result = CliRunner().invoke(cmd, ['--x', '1'])
    assert result.exit_code == 2
    assert '--y' in result.output


def test_help_unchanged():
    _assert_requires_supported()
    cmd = _build()
    result = CliRunner().invoke(cmd, ['--help'])
    assert result.exit_code == 0
    assert '--password' in result.output
    assert 'requires' not in result.output


def test_legacy_option_without_requires_still_runs():
    @click.command()
    @click.option('--user')
    def cmd(user):
        click.echo(user)

    result = CliRunner().invoke(cmd, ['--user', 'a'])
    assert result.exit_code == 0
    assert result.output.strip() == 'a'


def test_legacy_envvar_first_nonempty():
    @click.command()
    @click.option('--v', envvar=['LEGACY_A', 'LEGACY_B'])
    def cmd(v):
        click.echo(v)

    result = CliRunner().invoke(cmd, [], env={'LEGACY_A': '', 'LEGACY_B': 'x'})
    assert result.output.strip() == 'x'
