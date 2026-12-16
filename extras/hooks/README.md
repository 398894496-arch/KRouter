# Optional Cursor hook

Default `install.sh` does not enable this.

**An accident guard, not a security boundary.** Paths in a command are resolved before they are compared (relative ones
against the hook's `cwd` and any `cd` before them; `..` and symlinks followed), and a command that touches Clippings is
denied unless every part that does is read-only (`cat`, `grep`, `ls`, `find` without `-delete` or `-exec`, …). It still
cannot see a path built at run time (a variable, a glob, a script that computes it). It stops a slip, not an agent set
on doing it. A payload that is not JSON is denied; with no vault set it allows everything and says so on stderr.

1. Copy `exec-gate.py` somewhere writable.
2. Put an absolute `python3 /that/path/exec-gate.py` command into `~/.cursor/hooks.json` (see `hooks.json.example`).
3. The hook process must see `OBSIDIAN_VAULT`.

Denied: mutating `$OBSIDIAN_VAULT/Clippings`, quitting or reloading Obsidian. This is not a general sandbox.
