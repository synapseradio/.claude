import importlib
import os
import pathlib

import pytest
from verify_fixtures import load_cli


@pytest.fixture
def make4() -> str:
    """The GNU make 4 the host has; the test skips where it has none."""
    load_cli()
    stamps = importlib.import_module("stamps")
    found = stamps.find_make(os.environ)
    if isinstance(found, stamps.Off):
        pytest.skip(f"needs GNU make 4; run make tools ({found.reason})")
    return found


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch, tmp_path_factory) -> pathlib.Path:
    """Run every program a test starts under an empty home; return that home.

    HOME, the XDG folders and git's global config sit inside a temporary
    folder and git reads no system config, so a result never depends on the
    account that runs the suite. uv keeps its caches and interpreters in the
    folders the machine already uses, so the programs it starts need no
    network.
    """
    uv_folders = {
        name: os.environ[name]
        for name in ("UV_CACHE_DIR", "UV_PYTHON_INSTALL_DIR")
        if name in os.environ
    }
    home = tmp_path_factory.mktemp("isolated-home")
    gitconfig = home / "gitconfig"
    gitconfig.write_text("", encoding="utf-8")
    for name, value in {
        "HOME": home,
        "XDG_CONFIG_HOME": home / "xdg-config",
        "XDG_DATA_HOME": home / "xdg-data",
        "XDG_STATE_HOME": home / "xdg-state",
        "XDG_CACHE_HOME": home / "xdg-cache",
        "GIT_CONFIG_GLOBAL": gitconfig,
        "GIT_CONFIG_NOSYSTEM": "1",
        **uv_folders,
    }.items():
        monkeypatch.setenv(name, str(value))
    return home
