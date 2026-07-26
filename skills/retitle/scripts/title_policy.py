#!/usr/bin/env python3
"""Validate compact, dated session titles without external dependencies."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
from typing import Any


MAX_DISPLAY_WIDTH = 32
MAX_UNICODE_CHARS = 80
DATE_PREFIX = re.compile(r"^(?P<mm>[0-9]{2})(?P<dd>[0-9]{2}) (?P<body>.+)$")
MMDD = re.compile(r"^[0-9]{4}$")
GENERIC_ANCHORS = {"任务", "项目", "工作", "问题", "内容", "对话", "task", "work"}
GENERIC_OUTCOMES = {
    "完成",
    "处理",
    "优化",
    "更新",
    "讨论",
    "done",
    "update",
}


class TitlePolicyError(ValueError):
    pass


def display_width(text: str) -> int:
    width = 0
    for char in text:
        if unicodedata.combining(char):
            continue
        width += 2 if unicodedata.east_asian_width(char) in {"F", "W"} else 1
    return width


def normalize_whitespace(raw_title: str) -> str:
    return " ".join(raw_title.split())


def contains_forbidden_control(text: str) -> bool:
    for char in text:
        category = unicodedata.category(char)
        if category in {"Cc", "Cs"}:
            return True
        if category == "Cf" and char != "\u200d":
            return True
    return False


def validate_mmdd(mm: str, dd: str) -> None:
    try:
        dt.date(2000, int(mm), int(dd))
    except ValueError as exc:
        raise TitlePolicyError("date prefix must be a valid MMDD value") from exc


def validate_semantic_body(body: str) -> None:
    if body.count("｜") != 1:
        raise TitlePolicyError("generated title must contain exactly one ｜ separator")
    if body.count("·") > 1:
        raise TitlePolicyError("generated title may contain at most one · separator")

    anchor, outcome = body.split("｜")
    if not anchor or not outcome:
        raise TitlePolicyError("title anchor and outcome must both be present")
    if "·" in outcome:
        raise TitlePolicyError("· may appear only inside the title anchor")
    if "·" in anchor:
        object_name, focus = anchor.split("·")
        if not object_name or not focus:
            raise TitlePolicyError("· must separate a non-empty object and focus")
    if anchor.casefold() in GENERIC_ANCHORS:
        raise TitlePolicyError("title anchor is too generic")
    if outcome.casefold() in GENERIC_OUTCOMES:
        raise TitlePolicyError("title outcome is too generic")


def validate_title(
    raw_title: str,
    *,
    require_format: bool = True,
    expected_mmdd: str | None = None,
) -> str:
    title = normalize_whitespace(raw_title) if require_format else raw_title
    if not title:
        raise TitlePolicyError("title must not be empty")
    if len(title) > MAX_UNICODE_CHARS:
        raise TitlePolicyError(
            f"title exceeds {MAX_UNICODE_CHARS} Unicode characters"
        )
    if contains_forbidden_control(title):
        raise TitlePolicyError("title contains non-printable characters")

    if not require_format:
        return title

    title = re.sub(r"\s*｜\s*", "｜", title)
    title = re.sub(r"\s*·\s*", "·", title)

    match = DATE_PREFIX.fullmatch(title)
    if match is None:
        raise TitlePolicyError("generated title must start with MMDD followed by one space")

    validate_mmdd(match.group("mm"), match.group("dd"))
    actual_mmdd = match.group("mm") + match.group("dd")
    if expected_mmdd is not None:
        if MMDD.fullmatch(expected_mmdd) is None:
            raise TitlePolicyError("expected date must use ASCII MMDD")
        validate_mmdd(expected_mmdd[:2], expected_mmdd[2:])
        if actual_mmdd != expected_mmdd:
            raise TitlePolicyError(
                f"date prefix {actual_mmdd} does not match expected {expected_mmdd}"
            )
    validate_semantic_body(match.group("body"))

    width = display_width(title)
    if width > MAX_DISPLAY_WIDTH:
        raise TitlePolicyError(
            f"title display width {width} exceeds {MAX_DISPLAY_WIDTH}"
        )
    return title


def emit(payload: dict[str, Any], *, stream: Any = sys.stdout) -> None:
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True), file=stream)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate a native session title.")
    parser.add_argument("--title", required=True)
    parser.add_argument(
        "--expected-mmdd",
        help="Require the generated title to use this explicit local MMDD date.",
    )
    parser.add_argument(
        "--allow-freeform",
        action="store_true",
        help="Preserve an exact user-provided title while retaining basic safety checks.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        title = validate_title(
            args.title,
            require_format=not args.allow_freeform,
            expected_mmdd=None if args.allow_freeform else args.expected_mmdd,
        )
    except TitlePolicyError as exc:
        emit({"error": str(exc), "status": "invalid"}, stream=sys.stderr)
        return 2

    emit(
        {
            "displayWidth": display_width(title),
            "status": "valid",
            "title": title,
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
