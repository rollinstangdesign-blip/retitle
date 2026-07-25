from __future__ import annotations

import importlib.util
import io
import json
import tempfile
import unittest
import uuid
import sys
from contextlib import redirect_stderr
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (
    ROOT
    / "skills"
    / "refresh-session-title"
    / "scripts"
    / "rename_claude_session.py"
)
sys.path.insert(0, str(SCRIPT.parent))
SPEC = importlib.util.spec_from_file_location("rename_claude_session", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class RenameClaudeSessionTests(unittest.TestCase):
    def test_normalize_title_collapses_whitespace(self) -> None:
        self.assertEqual(
            MODULE.normalize_title("  0726 修复登录  ｜  验证流程 "),
            "0726 修复登录｜验证流程",
        )

    def test_normalize_title_rejects_empty_and_long_values(self) -> None:
        with self.assertRaises(MODULE.RenameFailure):
            MODULE.normalize_title(" \n ")
        with self.assertRaises(MODULE.RenameFailure):
            MODULE.normalize_title("0726 标题｜" + "长" * 20)

    def test_normalize_title_allows_explicit_freeform(self) -> None:
        self.assertEqual(
            MODULE.normalize_title("User  chosen title", require_format=False),
            "User  chosen title",
        )

    def test_normalize_title_checks_expected_date(self) -> None:
        with self.assertRaises(MODULE.RenameFailure):
            MODULE.normalize_title(
                "0726 标题策略｜日期验证",
                expected_mmdd="0725",
            )

    def test_normalize_session_id_requires_uuid(self) -> None:
        with self.assertRaises(MODULE.RenameFailure):
            MODULE.normalize_session_id("latest-session")

    def test_perform_rename_uses_explicit_id_and_verifies(self) -> None:
        session_id = str(uuid.uuid4())
        state: dict[str, str] = {}

        def rename(sid: str, title: str, *, directory: str) -> None:
            self.assertEqual(sid, session_id)
            self.assertTrue(Path(directory).is_dir())
            state[sid] = title

        def list_sessions(*, directory: str, limit: int):
            self.assertEqual(limit, 1000)
            return [
                SimpleNamespace(
                    session_id=session_id,
                    custom_title=state.get(session_id),
                )
            ]

        def loader():
            return rename, list_sessions, None, "test-sdk"

        with tempfile.TemporaryDirectory() as directory:
            result = MODULE.perform_rename(
                session_id,
                "  0726 动态标题Skill｜双端验证  ",
                directory,
                sdk_loader=loader,
            )

        self.assertEqual(result["status"], "renamed")
        self.assertEqual(result["title"], "0726 动态标题Skill｜双端验证")
        self.assertTrue(result["verified"])

    def test_readback_mismatch_is_write_unverified(self) -> None:
        session_id = str(uuid.uuid4())

        def rename(sid: str, title: str, *, directory: str) -> None:
            return None

        def list_sessions(*, directory: str, limit: int):
            return [SimpleNamespace(session_id=session_id, custom_title="old")]

        def loader():
            return rename, list_sessions, None, "test-sdk"

        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(MODULE.RenameFailure) as raised:
                MODULE.perform_rename(
                    session_id,
                    "0726 标题｜新结果",
                    directory,
                    sdk_loader=loader,
                    sleep=lambda _: None,
                )

        self.assertTrue(raised.exception.write_may_have_succeeded)

    def test_readback_retries_until_sdk_state_matches(self) -> None:
        session_id = str(uuid.uuid4())
        attempts = 0

        def rename(sid: str, title: str, *, directory: str) -> None:
            return None

        def get_session_info(sid: str, *, directory: str):
            nonlocal attempts
            attempts += 1
            return SimpleNamespace(
                session_id=sid,
                custom_title="old" if attempts == 1 else "0726 登录流程｜鉴权修复",
            )

        def list_sessions(*, directory: str, limit: int):
            return []

        def loader():
            return rename, list_sessions, get_session_info, "test-sdk"

        with tempfile.TemporaryDirectory(prefix="title skill ") as directory:
            result = MODULE.perform_rename(
                session_id,
                "0726 登录流程｜鉴权修复",
                directory,
                sdk_loader=loader,
                sleep=lambda _: None,
            )

        self.assertEqual(result["status"], "renamed")
        self.assertEqual(attempts, 2)

    def test_get_session_info_none_falls_back_to_session_list(self) -> None:
        session_id = str(uuid.uuid4())

        def get_session_info(sid: str, *, directory: str):
            return None

        def list_sessions(*, directory: str, limit: int):
            return [
                SimpleNamespace(
                    session_id=session_id,
                    custom_title="0726 登录流程｜鉴权修复",
                )
            ]

        with tempfile.TemporaryDirectory() as directory:
            title = MODULE.read_back_title(
                session_id,
                directory,
                list_sessions,
                get_session_info,
            )

        self.assertEqual(title, "0726 登录流程｜鉴权修复")

    def test_unknown_sdk_error_is_reported_as_json_failure(self) -> None:
        session_id = str(uuid.uuid4())

        def rename(sid: str, title: str, *, directory: str) -> None:
            raise RuntimeError("sdk unavailable")

        def list_sessions(*, directory: str, limit: int):
            return []

        def loader():
            return rename, list_sessions, None, "test-sdk"

        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(MODULE.RenameFailure) as raised:
                MODULE.perform_rename(
                    session_id,
                    "0726 登录流程｜鉴权修复",
                    directory,
                    sdk_loader=loader,
                )

        self.assertEqual(raised.exception.code, 4)
        self.assertFalse(raised.exception.write_may_have_succeeded)

    def test_cli_validation_failure_is_machine_readable(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            status = MODULE.main(
                [
                    "rename",
                    "--session-id",
                    "not-a-session",
                    "--title",
                    "0726 登录流程｜鉴权修复",
                    "--directory",
                    ".",
                ]
            )

        payload = json.loads(stderr.getvalue())
        self.assertEqual(status, 2)
        self.assertEqual(payload["status"], "failed")
        self.assertFalse(payload["writeMayHaveSucceeded"])


if __name__ == "__main__":
    unittest.main()
