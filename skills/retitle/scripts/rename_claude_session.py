#!/usr/bin/env python3
"""Rename one Claude Code CLI session through the official Claude Agent SDK."""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.metadata
import json
import os
import sys
import time
import uuid
from typing import Any, Callable

from title_policy import TitlePolicyError, validate_title


class RenameFailure(Exception):
    def __init__(
        self,
        message: str,
        code: int,
        write_may_have_succeeded: bool = False,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.write_may_have_succeeded = write_may_have_succeeded

    def __str__(self) -> str:
        return self.message


def emit(payload: dict[str, Any], *, stream: Any = sys.stdout) -> None:
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True), file=stream)


def normalize_title(
    raw_title: str,
    *,
    require_format: bool = True,
    expected_mmdd: str | None = None,
) -> str:
    try:
        return validate_title(
            raw_title,
            require_format=require_format,
            expected_mmdd=expected_mmdd,
        )
    except TitlePolicyError as exc:
        raise RenameFailure(str(exc), 2) from exc


def normalize_session_id(raw_session_id: str) -> str:
    try:
        return str(uuid.UUID(raw_session_id))
    except (ValueError, AttributeError) as exc:
        raise RenameFailure("session id must be a UUID", 2) from exc


def normalize_directory(raw_directory: str) -> str:
    directory = os.path.abspath(os.path.expanduser(raw_directory))
    if not os.path.isdir(directory):
        raise RenameFailure("project directory does not exist", 2)
    return directory


def load_sdk() -> tuple[
    Callable[..., Any], Callable[..., Any], Callable[..., Any] | None, str
]:
    try:
        from claude_agent_sdk import list_sessions, rename_session
    except ImportError as exc:
        raise RenameFailure(
            "claude-agent-sdk is not installed; use scripts/requirements-claude.txt",
            3,
        ) from exc

    try:
        from claude_agent_sdk import get_session_info
    except ImportError:
        get_session_info = None

    try:
        version = importlib.metadata.version("claude-agent-sdk")
    except importlib.metadata.PackageNotFoundError:
        version = "unknown"

    return rename_session, list_sessions, get_session_info, version


def extract_custom_title(session: Any) -> str | None:
    if session is None:
        return None
    if isinstance(session, dict):
        value = session.get("custom_title")
    else:
        value = getattr(session, "custom_title", None)
    return value if isinstance(value, str) else None


def extract_session_id(session: Any) -> str | None:
    if isinstance(session, dict):
        value = session.get("session_id")
    else:
        value = getattr(session, "session_id", None)
    return value if isinstance(value, str) else None


def read_back_title(
    session_id: str,
    directory: str,
    list_sessions: Callable[..., Any],
    get_session_info: Callable[..., Any] | None,
) -> str | None:
    if get_session_info is not None:
        info = get_session_info(session_id, directory=directory)
        direct_title = extract_custom_title(info)
        if direct_title is not None:
            return direct_title

    sessions = list_sessions(directory=directory, limit=1000)
    for session in sessions:
        if extract_session_id(session) == session_id:
            return extract_custom_title(session)
    return None


def perform_rename(
    raw_session_id: str,
    raw_title: str,
    raw_directory: str,
    *,
    require_title_format: bool = True,
    expected_mmdd: str | None = None,
    sdk_loader: Callable[
        [], tuple[Callable[..., Any], Callable[..., Any], Callable[..., Any] | None, str]
    ] = load_sdk,
    readback_attempts: int = 3,
    readback_delay_seconds: float = 0.2,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    session_id = normalize_session_id(raw_session_id)
    title = normalize_title(
        raw_title,
        require_format=require_title_format,
        expected_mmdd=expected_mmdd,
    )
    directory = normalize_directory(raw_directory)
    rename_session, list_sessions, get_session_info, sdk_version = sdk_loader()

    try:
        rename_session(session_id, title, directory=directory)
    except FileNotFoundError as exc:
        raise RenameFailure("Claude session was not found", 4) from exc
    except Exception as exc:
        raise RenameFailure(f"official SDK rename failed: {exc}", 4) from exc

    if readback_attempts < 1:
        raise RenameFailure("read-back attempts must be at least 1", 2)

    read_back: str | None = None
    read_back_error: Exception | None = None
    for attempt in range(readback_attempts):
        if attempt:
            sleep(readback_delay_seconds)
        try:
            read_back = read_back_title(
                session_id, directory, list_sessions, get_session_info
            )
            read_back_error = None
        except Exception as exc:
            read_back_error = exc
            continue
        if read_back == title:
            break

    if read_back_error is not None:
        raise RenameFailure(
            f"rename write succeeded but SDK read-back failed: {read_back_error}",
            5,
            write_may_have_succeeded=True,
        ) from read_back_error

    if read_back != title:
        raise RenameFailure(
            f"rename write succeeded but SDK read-back did not match after {readback_attempts} attempts",
            5,
            write_may_have_succeeded=True,
        )

    return {
        "platform": "claude-code",
        "sdkVersion": sdk_version,
        "sessionId": session_id,
        "status": "renamed",
        "title": title,
        "verified": True,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Rename the calling Claude Code CLI session through the official SDK."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("check", help="Check whether the official SDK is available.")

    rename_parser = subparsers.add_parser("rename", help="Rename and verify one session.")
    rename_parser.add_argument("--session-id", required=True)
    rename_parser.add_argument("--title", required=True)
    rename_parser.add_argument("--directory", default=os.getcwd())
    rename_parser.add_argument(
        "--expected-mmdd",
        help="Expected local completion date; defaults to the host's local MMDD.",
    )
    rename_parser.add_argument(
        "--allow-freeform-title",
        action="store_true",
        help="Preserve an exact user-provided title without enforcing MMDD structure.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "check":
            _, _, _, version = load_sdk()
            emit(
                {
                    "platform": "claude-code",
                    "sdkVersion": version,
                    "status": "ready",
                }
            )
            return 0

        expected_mmdd = args.expected_mmdd
        if not args.allow_freeform_title and expected_mmdd is None:
            expected_mmdd = dt.date.today().strftime("%m%d")

        result = perform_rename(
            args.session_id,
            args.title,
            args.directory,
            require_title_format=not args.allow_freeform_title,
            expected_mmdd=expected_mmdd,
        )
        emit(result)
        return 0
    except RenameFailure as exc:
        emit(
            {
                "error": str(exc),
                "status": "write_unverified"
                if exc.write_may_have_succeeded
                else "failed",
                "writeMayHaveSucceeded": exc.write_may_have_succeeded,
            },
            stream=sys.stderr,
        )
        return exc.code


if __name__ == "__main__":
    raise SystemExit(main())
