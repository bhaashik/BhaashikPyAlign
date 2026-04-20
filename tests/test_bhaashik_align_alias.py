from importlib import import_module
import warnings

import pytest
from importlib.util import find_spec

from bhaashik.align import __path__, __version__


def test_bhaashik_align_namespace_alias_package_and_submodule_resolution() -> None:
    assert __version__
    assert __path__
    assert find_spec("bhaashik.align.align") is not None
    assert find_spec("bhaashik.align.dto") is not None


def test_bhaashik_pyalign_flat_alias_imports() -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        flat_alias = import_module("bhaashik_pyalign")

    assert flat_alias.__version__ == __version__
    assert find_spec("bhaashik_pyalign.align") is not None
    assert any("deprecated" in str(item.message).lower() for item in caught)


def test_legacy_bhaashik_py_align_imports() -> None:
    pytest.importorskip("sortedcontainers")

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        legacy_alias = import_module("bhaashik_py_align")

    assert legacy_alias.__version__ == __version__
    assert find_spec("bhaashik_py_align.align") is not None
    assert any("deprecated" in str(item.message).lower() for item in caught)


def test_legacy_bhaashik_align_imports() -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        older_alias = import_module("bhaashik_align")

    assert older_alias.__version__ == __version__
    assert find_spec("bhaashik_align.align") is not None
    assert any("deprecated" in str(item.message).lower() for item in caught)


def test_bhaashik_align_top_level_cli_module_is_importable() -> None:
    cli_module = import_module("bhaashik.align.cli")

    assert cli_module.main is not None


def test_bhaashik_align_package_main_module_is_importable() -> None:
    main_module = import_module("bhaashik.align.__main__")

    assert main_module.main is not None
