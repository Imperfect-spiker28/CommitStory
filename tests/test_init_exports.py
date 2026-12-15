import importlib


def test_init_has_version() -> None:
    if 'commitstory':
        mod = importlib.import_module('commitstory')
        assert hasattr(mod, '__version__')
