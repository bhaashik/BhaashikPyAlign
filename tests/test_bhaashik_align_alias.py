from importlib import import_module

from importlib.util import find_spec

from bhaashik.align import __path__, __version__


def test_bhaashik_align_namespace_alias_package_and_submodule_resolution() -> None:
    assert __version__
    assert __path__
    assert find_spec("bhaashik.align.api") is not None
    assert find_spec("bhaashik.align.core") is not None


def test_removed_legacy_import_shims_are_not_resolvable() -> None:
    assert find_spec("bhaashik_py_align") is None
    assert find_spec("bhaashik_align") is None
    assert find_spec("bhaashik_pyalign") is None


def test_bhaashik_align_top_level_cli_module_is_importable() -> None:
    cli_module = import_module("bhaashik.align.cli")

    assert cli_module.main is not None


def test_bhaashik_align_package_main_module_is_importable() -> None:
    main_module = import_module("bhaashik.align.__main__")

    assert main_module.main is not None
