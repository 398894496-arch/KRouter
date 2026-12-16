#!/usr/bin/env python3
"""Deny Clippings mutation and Obsidian restart. Vault root from KROUTER_VAULT or OBSIDIAN_VAULT.

An accident guard, not a security boundary. Paths are resolved (relative ones against the payload's `cwd` and any
`cd` before them, `..` and symlinks followed) before they are compared with `<vault>/Clippings`; a shell command that
touches it is denied unless every part that does is a read-only command. A payload that is not JSON is denied; with
no vault set the hook allows everything and says so on stderr.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys

ROOT = (os.environ.get("KROUTER_VAULT") or os.environ.get("OBSIDIAN_VAULT", "")).rstrip("/\\")

DENY = {
    "permission": "deny",
    "user_message": "Execution gate: do not move, edit, or delete Clippings originals; do not quit or reload Obsidian.",
    "agent_message": "Vault execution gate denied this action.",
}
ALLOW = {"permission": "allow"}

# 只读命令：碰到 Clippings 也放行（find 带 -delete / -exec 之类的另算；sed -i 之类本来就不在这里）
READ_ONLY = {"cat", "less", "more", "head", "tail", "ls", "stat", "file", "wc", "grep", "egrep", "fgrep", "rg", "find",
             "du", "diff", "cmp", "md5", "md5sum", "shasum", "sha256sum", "open", "realpath", "readlink", "test", "[",
             "echo", "printf", "cd", "pwd", "true"}
WRITE_FLAGS = re.compile(r"^(-delete|-exec|-execdir|-ok|-okdir|-fprint\w*)$")
FOLD = sys.platform in ("darwin", "win32")  # 大小写不敏感的文件系统才折叠，Linux 上 clippings 是另一个目录


def load() -> dict | None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return None
    return payload if isinstance(payload, dict) else None


def tool_name(payload: dict) -> str:
    return str(payload.get("tool_name") or payload.get("tool") or "")


def command_text(payload: dict) -> str:
    return str(payload.get("command") or payload.get("command_line") or "")


def paths(payload: dict) -> list[str]:
    out = []
    for key in ("path", "file_path", "target_file", "notebook_path"):
        for src in (payload, payload.get("tool_input") or {}, payload.get("input") or {}):
            if isinstance(src, dict) and isinstance(src.get(key), str):
                out.append(src[key])
    return out


def norm(p: str) -> str:
    p = os.path.realpath(p).replace("\\", "/")
    return p.casefold() if FOLD else p


def inbox() -> str:
    return norm(os.path.join(ROOT, "Clippings")) if ROOT else ""


def in_inbox(token: str, base: str) -> bool:
    box = inbox()
    if not box or not token:
        return False
    token = token.lstrip("<>").split("=", 1)[-1] if token.startswith(("<", ">", "-")) else token
    token = token.strip("\"'")
    if not token or token.startswith("-"):
        return False
    p = os.path.expanduser(token)
    p = p if os.path.isabs(p) else os.path.join(base, p)
    p = norm(p)
    return p == box or p.startswith(box + "/")


def segments(command: str) -> list[list[str]]:
    """The command split at `;`, `&&`, `||`, `|` and newlines into word lists (a bad quote falls back to spaces)."""
    try:
        lex = shlex.shlex(command, posix=os.name != "nt", punctuation_chars=";&|")  # Windows 路径的反斜杠不是转义
        lex.whitespace_split = True
        words = list(lex)
    except ValueError:
        words = command.split()
    out, cur = [], []
    for w in words:
        if w and set(w) <= set(";&|\n"):
            if cur:
                out.append(cur)
            cur = []
        else:
            cur.append(w)
    if cur:
        out.append(cur)
    return out


def shell_hits_inbox(command: str, cwd: str) -> bool:
    base = cwd
    for seg in segments(command):
        while seg and re.fullmatch(r"\w+=.*", seg[0]):  # VAR=value cmd
            seg = seg[1:]
        if not seg:
            continue
        prog = os.path.basename(seg[0])
        if prog == "cd" and len(seg) > 1:
            nxt = os.path.expanduser(seg[1])
            base = nxt if os.path.isabs(nxt) else os.path.join(base, nxt)
            continue
        text = norm_text(" ".join(seg))
        touches = any(in_inbox(w, base) for w in seg) or bool(ROOT) and (
            norm_text(ROOT + "/Clippings") in text or inbox() in text)  # 路径写在脚本字符串里（python -c …）
        redirect = any(w.startswith(">") or ">" in w for w in seg[1:])
        writes = prog not in READ_ONLY or redirect or any(WRITE_FLAGS.match(w) for w in seg[1:])
        if touches and writes:
            return True
    return False


def norm_text(text: str) -> str:
    text = text.replace("\\", "/")
    return text.casefold() if FOLD else text


def hits_app_restart(text: str) -> bool:
    t = text.lower()
    app = "obsid" + "ian"
    if re.search(r"\b(killall|pkill)\b", t) and app in t:
        return True
    if ("quit app" in t) and (app in t):
        return True
    if (app + " --reload") in t:
        return True
    return False


def should_deny(payload: dict) -> bool:
    command = command_text(payload)
    tool = tool_name(payload)
    cwd = str(payload.get("cwd") or (payload.get("tool_input") or {}).get("cwd") or os.getcwd())
    if hits_app_restart(command):
        return True
    if command and shell_hits_inbox(command, cwd):
        return True
    mutating = any(name in tool for name in ("Delete", "Write", "Edit", "StrReplace", "MultiEdit", "NotebookEdit"))
    return mutating and any(in_inbox(p, cwd) for p in paths(payload))


def main() -> None:
    payload = load()
    if payload is None:
        verdict = DENY  # 正常的钩子输入都是 JSON：读不懂就拦，不放行
    else:
        if not ROOT:
            sys.stderr.write("exec-gate: KROUTER_VAULT / OBSIDIAN_VAULT is not set, so Clippings is not guarded\n")
        verdict = DENY if should_deny(payload) else ALLOW
    sys.stdout.write(json.dumps(verdict, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
