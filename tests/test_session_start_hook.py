"""The plugin's SessionStart hook prints one deterministic project key (#27)."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from acm.storage import project_identity

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "plugins" / "acm" / "hooks"
SCRIPT = HOOKS / "session-start.sh"
SH = shutil.which("sh")
GIT = shutil.which("git")
needs_shell = pytest.mark.skipif(not (SH and GIT), reason="needs sh and git on PATH")
_KEY = re.compile(r"^ACM memory is available\. ACM project key: (?P<key>.*)$", re.MULTILINE)


def _run_hook(project_dir: Path | str, env_extra: dict[str, str] | None = None) -> tuple[int, str]:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project_dir), **(env_extra or {})}
    assert SH
    proc = subprocess.run([SH, str(SCRIPT)], capture_output=True, text=True, env=env, timeout=30)
    return proc.returncode, proc.stdout


def _key(stdout: str) -> str:
    match = _KEY.search(stdout)
    assert match, stdout
    return match["key"].strip()


def _repo(path: Path, remote: str | None) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run([GIT, "init", "-q", str(path)], check=True)
    if remote:
        subprocess.run([GIT, "-C", str(path), "remote", "add", "origin", remote], check=True)
    return path


def test_hook_config_runs_the_bundled_script():
    hooks = json.loads((HOOKS / "hooks.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    commands = [h["command"] for entry in hooks for h in entry["hooks"]]
    assert commands == ['sh "${CLAUDE_PLUGIN_ROOT}/hooks/session-start.sh"']
    assert SCRIPT.is_file()


@needs_shell
def test_remote_is_the_key_and_matches_the_remote_identity(tmp_path):
    remote = "https://github.com/Example/project.git"
    code, out = _run_hook(_repo(tmp_path / "r", remote))
    assert code == 0
    assert _key(out) == remote
    assert project_identity(_key(out)) == project_identity("git@github.com:example/project.git")


@needs_shell
def test_credentials_in_the_remote_are_never_printed(tmp_path):
    code, out = _run_hook(_repo(tmp_path / "r", "https://someone:fake-token-123@github.com/Example/project.git"))
    assert code == 0
    assert "fake-token-123" not in out and "someone" not in out
    assert _key(out) == "https://github.com/Example/project.git"


@needs_shell
def test_repository_without_remote_uses_the_folder_path(tmp_path):
    repo = _repo(tmp_path / "local-only", None)
    code, out = _run_hook(repo)
    assert code == 0
    assert _key(out) == str(repo)


@needs_shell
@pytest.mark.parametrize("kind", ["plain folder", "missing folder"])
def test_hook_never_fails_outside_a_repository(tmp_path, kind):
    target = tmp_path / "plain" if kind == "plain folder" else tmp_path / "does-not-exist"
    if kind == "plain folder":
        target.mkdir()
    code, out = _run_hook(target)
    assert code == 0
    assert _key(out) == str(target)
