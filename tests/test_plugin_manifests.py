"""Release guard for the plugin packaging (#22): launch refs are pinned and versions agree."""
import json
import re
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "acm"
LAUNCH_MANIFESTS = [PLUGIN / ".mcp.json", PLUGIN / "mcp.json"]
PLUGIN_MANIFESTS = [PLUGIN / ".claude-plugin" / "plugin.json", PLUGIN / "plugin.json"]
_GIT_SOURCE = re.compile(r"^git\+https://github\.com/Layer2Networks/advanced-cortex-memory\.git@(?P<ref>.+)$")


def _package_version() -> str:
    return str(tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"])


def _plugin_version(pep440: str) -> str:
    """0.1.0a2 -> 0.1.0-alpha.2 (semver pre-release form used by the plugin manifests)."""
    match = re.fullmatch(r"(\d+\.\d+\.\d+)(?:(a|b|rc)(\d+))?", pep440)
    assert match, f"unexpected package version {pep440!r}"
    base, kind, num = match.groups()
    if not kind:
        return base
    label = {"a": "alpha", "b": "beta", "rc": "rc"}[kind]
    return f"{base}-{label}.{num}"


@pytest.mark.parametrize("manifest", LAUNCH_MANIFESTS, ids=lambda p: p.name)
def test_launch_ref_is_pinned_to_release_tag(manifest):
    servers = json.loads(manifest.read_text(encoding="utf-8"))["mcpServers"]
    sources = [a for a in servers["acm"]["args"] if a.startswith("git+")]
    assert len(sources) == 1, sources
    match = _GIT_SOURCE.fullmatch(sources[0])
    assert match, sources[0]
    assert match["ref"] == f"v{_package_version()}", "launch ref must be the release tag for pyproject's version"


@pytest.mark.parametrize("manifest", PLUGIN_MANIFESTS, ids=lambda p: str(p.relative_to(PLUGIN)))
def test_plugin_version_matches_package(manifest):
    assert json.loads(manifest.read_text(encoding="utf-8"))["version"] == _plugin_version(_package_version())
