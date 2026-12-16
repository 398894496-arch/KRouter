"""extras/hooks/exec-gate.py: the bypasses reported in issue #126 are denied; reading Clippings and work elsewhere are not."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parents[1] / "extras/hooks/exec-gate.py"


@pytest.fixture()
def vault(tmp_path):
    v = tmp_path / "vault"
    (v / "Clippings").mkdir(parents=True)
    (v / "sub").mkdir()
    (v / "notes").mkdir()
    (v / "Clippings/a.md").write_text("original\n", encoding="utf-8")
    return v


def gate(payload, vault: Path | None, stdin: str | None = None) -> tuple[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in ("KROUTER_VAULT", "OBSIDIAN_VAULT")}
    if vault is not None:
        env["OBSIDIAN_VAULT"] = str(vault)
    r = subprocess.run([sys.executable, str(HOOK)], input=stdin if stdin is not None else json.dumps(payload),
                       capture_output=True, text=True, env=env, cwd=str(vault.parent if vault else HOOK.parent), check=True)
    return json.loads(r.stdout)["permission"], r.stderr


def shell(command: str, cwd: Path | None = None) -> dict:
    return {"command": command, **({"cwd": str(cwd)} if cwd else {})}


@pytest.mark.parametrize("command", [
    "rm {v}/Clippings/a.md",                         # the case it always caught
    "mv Clippings/a.md /tmp/x.md",                   # relative, run from the vault (cwd below)
    "cp /tmp/x.md {v}/Clippings/a.md",               # cp overwrites
    "rm {v}/sub/../Clippings/a.md",                  # .. back into Clippings
    "cd {v} && rm Clippings/a.md",                   # cd first
    "cd {v}/Clippings; sed -i '' s/a/b/ a.md",       # in-place edit
    "find {v}/Clippings -name '*.md' -delete",       # find -delete
    "echo x > {v}/Clippings/a.md",                   # redirect
    "python3 -c \"open('{v}/Clippings/a.md','w')\"",  # an interpreter with the path in its script
])
def test_the_reported_bypasses_are_denied(vault, command):
    assert gate(shell(command.format(v=vault), cwd=vault), vault)[0] == "deny"


def test_a_symlink_into_clippings_is_followed(vault, tmp_path):
    link = tmp_path / "elsewhere"
    try:
        link.symlink_to(vault / "Clippings", target_is_directory=True)
    except OSError:
        pytest.skip("this system does not let the test make a symlink")
    assert gate(shell(f"rm {link}/a.md"), vault)[0] == "deny"


@pytest.mark.parametrize("command", [
    "cat {v}/Clippings/a.md",
    "grep -ri word {v}/Clippings | head -3",
    "ls Clippings",
    "find {v}/Clippings -name '*.md'",
    "rm {v}/notes/old.md",
    "mv Clippings/a.md /tmp/x.md",  # cwd is not the vault: a different Clippings
])
def test_reading_clippings_and_writing_elsewhere_pass(vault, tmp_path, command):
    cwd = tmp_path if command.startswith("mv") else vault
    assert gate(shell(command.format(v=vault), cwd=cwd), vault)[0] == "allow"


def test_editor_tools_on_a_clippings_path_are_denied_and_elsewhere_allowed(vault):
    write = {"tool_name": "Write", "tool_input": {"file_path": "Clippings/a.md"}, "cwd": str(vault)}
    assert gate(write, vault)[0] == "deny"
    write["tool_input"]["file_path"] = "notes/b.md"
    assert gate(write, vault)[0] == "allow"
    assert gate({"tool_name": "Read", "tool_input": {"file_path": f"{vault}/Clippings/a.md"}}, vault)[0] == "allow"


def test_a_payload_that_is_not_json_is_denied(vault):
    assert gate(None, vault, stdin="not json")[0] == "deny"


def test_without_a_vault_it_allows_and_says_so(vault):
    verdict, err = gate(shell(f"rm -rf {vault}/Clippings"), None)
    assert verdict == "allow" and "not set" in err


def test_quitting_obsidian_is_still_denied(vault):
    assert gate(shell("pkill -x Obsidian"), vault)[0] == "deny"
