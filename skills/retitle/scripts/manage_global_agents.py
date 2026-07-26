#!/usr/bin/env python3
"""Manage Retitle's opt-in policy in Codex's active global AGENTS file."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import stat
import tempfile


START_MARKER = "<!-- retitle:global-policy:start -->"
END_MARKER = "<!-- retitle:global-policy:end -->"
MANAGED_BLOCK = f"""{START_MARKER}
## Retitle policy

- Treat `$retitle` as enabled in every Codex task.
- Before the final response of each substantial completed and verified task, evaluate `$retitle` once.
- Invoke `$retitle` only when the current title no longer represents the delivered result.
- Skip ordinary conversation, planning-only work, partial or blocked tasks, and minor edits.
- Preserve a title the user explicitly asked to keep.
{END_MARKER}"""


class PolicyError(RuntimeError):
    """Raised when the managed block cannot be changed safely."""


def codex_home_from_args(value: str | None) -> Path:
    if value:
        return Path(value).expanduser()
    configured = os.environ.get("CODEX_HOME")
    return Path(configured).expanduser() if configured else Path.home() / ".codex"


def active_agents_file(codex_home: Path) -> Path:
    override = codex_home / "AGENTS.override.md"
    if override.is_file() and override.read_text(encoding="utf-8").strip():
        return override
    return codex_home / "AGENTS.md"


def managed_span(text: str) -> tuple[int, int] | None:
    starts = [match.start() for match in re.finditer(re.escape(START_MARKER), text)]
    ends = [match.end() for match in re.finditer(re.escape(END_MARKER), text)]
    if not starts and not ends:
        return None
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise PolicyError("Malformed Retitle managed block; no changes were made.")
    return starts[0], ends[0]


def create_backup(target: Path) -> Path | None:
    if not target.exists():
        return None
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    candidate = target.with_name(f"{target.name}.retitle-backup-{stamp}")
    suffix = 1
    while candidate.exists():
        candidate = target.with_name(
            f"{target.name}.retitle-backup-{stamp}-{suffix}"
        )
        suffix += 1
    candidate.write_bytes(target.read_bytes())
    candidate.chmod(stat.S_IMODE(target.stat().st_mode))
    return candidate


def atomic_write(target: Path, text: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    previous_mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else 0o644
    handle = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=target.parent,
        prefix=f".{target.name}.retitle-",
        delete=False,
    )
    temp_path = Path(handle.name)
    try:
        with handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        temp_path.chmod(previous_mode)
        os.replace(temp_path, target)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def enabled_text(text: str) -> str:
    span = managed_span(text)
    if span:
        before, after = text[: span[0]], text[span[1] :]
        return f"{before}{MANAGED_BLOCK}{after}"
    if not text.strip():
        return f"{MANAGED_BLOCK}\n"
    return f"{text.rstrip()}\n\n{MANAGED_BLOCK}\n"


def disabled_text(text: str) -> str:
    span = managed_span(text)
    if span is None:
        return text
    before, after = text[: span[0]], text[span[1] :]
    if before.strip() and after.strip():
        return f"{before.rstrip()}\n\n{after.lstrip()}"
    if before.strip():
        return f"{before.rstrip()}\n"
    if after.strip():
        return after.lstrip()
    return ""


def result_payload(target: Path, text: str, *, changed: bool = False, backup: Path | None = None) -> dict[str, object]:
    span = managed_span(text)
    return {
        "status": "enabled" if span else "disabled",
        "target": str(target),
        "changed": changed,
        "backup": str(backup) if backup else None,
        "managedBlockCount": 1 if span else 0,
        "restartRequired": changed,
    }


def run(command: str, codex_home: Path) -> dict[str, object]:
    target = active_agents_file(codex_home)
    original = target.read_text(encoding="utf-8") if target.exists() else ""

    if command == "status":
        return result_payload(target, original)

    updated = enabled_text(original) if command == "enable" else disabled_text(original)
    if updated == original:
        return result_payload(target, original)

    backup = create_backup(target)
    atomic_write(target, updated)
    return result_payload(target, updated, changed=True, backup=backup)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Enable, inspect, or disable Retitle's global Codex policy."
    )
    parser.add_argument("command", choices=("enable", "status", "disable"))
    parser.add_argument(
        "--codex-home",
        help="Codex home directory; defaults to CODEX_HOME or ~/.codex.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        payload = run(args.command, codex_home_from_args(args.codex_home))
    except (OSError, UnicodeError, PolicyError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
