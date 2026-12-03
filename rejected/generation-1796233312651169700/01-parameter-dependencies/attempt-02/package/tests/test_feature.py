import inspect

import pytest
import click
from click.testing import CliRunner


def _make_cli(requires=('b',), b_kwargs=None, calls=None):
    b_kwargs = b_kwargs or {}

    @click.command(name='cli')
    @click.option('--a', requires=list(requires))
    @click.option('--b', **b_kwargs)
    def cli(a, b):
        if calls is not None:
            calls.append((a, b))
        click.echo('a=%s b=%s' % (a, b))

    return cli


def test_legacy_plain_option_roundtrip():
    @click.command(name='cli')
    @click.option('--a')
    def cli(a):
        click.echo('a=%s' % a)

    result = CliRunner().invoke(cli, ['--a', 'x'])
    assert result.exit_code == 0
    assert 'a=x' in result.output


def test_option_decorator_accepts_requires_keyword():
    assert 'requires' in inspect.signature(click.option).parameters
    calls = []
    cli = _make_cli(requires=('b',), calls=calls)
    result = CliRunner().invoke(cli, ['--a', 'x', '--b', 'y'])
    assert result.exit_code == 0
    assert calls == [('x', 'y')]


def test_requires_none_matches_baseline():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters

    @click.command(name='cli')
    @click.option('--a', requires=None)
    @click.option('--b')
    def cli(a, b):
        click.echo('ran')

    result = CliRunner().invoke(cli, ['--a', 'x'])
    assert result.exit_code == 0
    assert 'ran' in result.output


def test_requires_default_is_empty_tuple():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    opt = click.Option(['--a'])
    assert hasattr(opt, 'requires')
    assert tuple(opt.requires) == ()


def test_requires_stored_as_tuple():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    opt = click.Option(['--a'], requires=['b', 'c'])
    assert hasattr(opt, 'requires')
    assert isinstance(opt.requires, tuple)
    assert opt.requires == ('b', 'c')


def test_requires_companion_supplied_runs_callback():
    assert 'requires' in inspect.signature(click.option).parameters
    calls = []
    cli = _make_cli(requires=('b',), calls=calls)
    result = CliRunner().invoke(cli, ['--a', 'x', '--b', 'y'])
    assert result.exit_code == 0
    assert calls == [('x', 'y')]


def test_requires_missing_companion_usage_error():
    assert 'requires' in inspect.signature(click.option).parameters
    calls = []
    cli = _make_cli(requires=('b',), calls=calls)
    result = CliRunner().invoke(cli, ['--a', 'x'])
    assert result.exit_code == 2
    assert '--b' in result.output
    assert calls == []


def test_requires_default_companion_not_sufficient():
    assert 'requires' in inspect.signature(click.option).parameters
    calls = []
    cli = _make_cli(requires=('b',), b_kwargs={'default': 'd'}, calls=calls)
    result = CliRunner().invoke(cli, ['--a', 'x'])
    assert result.exit_code == 2
    assert calls == []


def test_requires_envvar_companion_not_sufficient():
    assert 'requires' in inspect.signature(click.option).parameters
    calls = []
    cli = _make_cli(requires=('b',), b_kwargs={'envvar': 'BVAL'}, calls=calls)
    result = CliRunner().invoke(cli, ['--a', 'x'], env={'BVAL': 'e'})
    assert result.exit_code == 2
    assert calls == []


def test_requires_default_map_not_sufficient():
    assert 'requires' in inspect.signature(click.option).parameters
    calls = []

    @click.command(name='cli', context_settings={'default_map': {'b': 'z'}})
    @click.option('--a', requires=['b'])
    @click.option('--b')
    def cli(a, b):
        calls.append((a, b))

    result = CliRunner().invoke(cli, ['--a', 'x'])
    assert result.exit_code == 2
    assert calls == []


def test_requires_absent_option_not_evaluated():
    assert 'requires' in inspect.signature(click.option).parameters
    calls = []
    cli = _make_cli(requires=('b',), calls=calls)
    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0
    assert calls == [(None, None)]


def test_requires_missing_message_lists_all_companions():
    assert 'requires' in inspect.signature(click.option).parameters
    calls = []

    @click.command(name='cli')
    @click.option('--a', requires=['b', 'c'])
    @click.option('--b')
    @click.option('--c')
    def cli(a, b, c):
        calls.append((a, b, c))

    result = CliRunner().invoke(cli, ['--a', 'x'])
    assert result.exit_code == 2
    assert '--b' in result.output
    assert '--c' in result.output
    assert calls == []


def test_unknown_companion_runtime_error():
    assert 'requires' in inspect.signature(click.option).parameters
    cli = _make_cli(requires=('nope',))
    result = CliRunner().invoke(cli, ['--a', 'x', '--b', 'y'])
    assert isinstance(result.exception, RuntimeError)
    assert result.exit_code != 2


def test_requires_invalid_types_raise_typeerror():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    with pytest.raises(TypeError):
        click.Option(['--a'], requires='b')
    with pytest.raises(TypeError):
        click.Option(['--a'], requires=[''])
    with pytest.raises(TypeError):
        click.Option(['--a'], requires=[1])


def test_requires_construction_ignores_owner():
    assert 'requires' in inspect.signature(click.Option.__init__).parameters
    opt = click.Option(['--a'], requires=['ghost'])
    assert tuple(opt.requires) == ('ghost',)


def test_requires_not_transitive():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command(name='cli')
    @click.option('--a', requires=['b'])
    @click.option('--b', requires=['c'])
    @click.option('--c')
    def cli(a, b, c):
        click.echo('ran')

    result = CliRunner().invoke(cli, ['--a', 'x'])
    assert result.exit_code == 2
    assert '--b' in result.output
    assert '--c' not in result.output

    result = CliRunner().invoke(cli, ['--c', 'z'])
    assert result.exit_code == 0
    assert 'ran' in result.output


def test_help_does_not_mention_requires():
    assert 'requires' in inspect.signature(click.option).parameters
    cli = _make_cli(requires=('b',))
    result = CliRunner().invoke(cli, ['--help'])
    assert result.exit_code == 0
    assert 'requires' not in result.output.lower()


def test_shared_param_default_unchanged():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command(name='cli')
    @click.option('--fast', 'mode', flag_value='fast', default=True)
    @click.option('--slow', 'mode', flag_value='slow', requires=['extra'])
    @click.option('--extra')
    def cli(mode, extra):
        click.echo('mode=%s' % mode)

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0
    assert 'mode=fast' in result.output


def test_choice_argument_metavar_unchanged():
    assert 'requires' in inspect.signature(click.option).parameters

    @click.command(name='cli')
    @click.argument('kind', type=click.Choice(['a', 'b']), required=False)
    @click.option('--x', requires=['y'])
    @click.option('--y')
    def with_req(kind, x, y):
        pass

    @click.command(name='cli')
    @click.argument('kind', type=click.Choice(['a', 'b']), required=False)
    @click.option('--x')
    @click.option('--y')
    def without_req(kind, x, y):
        pass

    out_with = CliRunner().invoke(with_req, ['--help']).output
    out_without = CliRunner().invoke(without_req, ['--help']).output
    assert out_with == out_without
