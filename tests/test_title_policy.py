from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (
    ROOT
    / "skills"
    / "refresh-session-title"
    / "scripts"
    / "title_policy.py"
)
SPEC = importlib.util.spec_from_file_location("title_policy_under_test", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TitlePolicyTests(unittest.TestCase):
    def test_display_width_counts_cjk_and_ascii(self) -> None:
        self.assertEqual(MODULE.display_width("0726 登录API"), 12)

    def test_valid_compact_title(self) -> None:
        title = "0726 登录流程｜鉴权边界修复"
        self.assertEqual(MODULE.validate_title(title), title)
        self.assertLessEqual(
            MODULE.display_width(title), MODULE.MAX_DISPLAY_WIDTH
        )

    def test_generated_title_canonicalizes_separator_spacing(self) -> None:
        self.assertEqual(
            MODULE.validate_title("0726 登录 API  ｜  鉴权修复"),
            "0726 登录 API｜鉴权修复",
        )

    def test_valid_focus_title_and_leap_day(self) -> None:
        title = "0229 发布脚本·回滚｜演练验证"
        self.assertEqual(MODULE.validate_title(title), title)

    def test_expected_date_must_match(self) -> None:
        title = "0726 登录流程｜鉴权边界修复"
        self.assertEqual(
            MODULE.validate_title(title, expected_mmdd="0726"), title
        )
        with self.assertRaises(MODULE.TitlePolicyError):
            MODULE.validate_title(title, expected_mmdd="0725")

    def test_invalid_date_prefixes(self) -> None:
        for title in (
            "登录流程｜鉴权边界修复",
            "0000 登录流程｜鉴权边界修复",
            "0230 登录流程｜鉴权边界修复",
            "０７２６ 登录流程｜鉴权边界修复",
        ):
            with self.subTest(title=title):
                with self.assertRaises(MODULE.TitlePolicyError):
                    MODULE.validate_title(title)

    def test_invalid_semantic_separators(self) -> None:
        for title in (
            "0726 登录流程鉴权边界修复",
            "0726 登录流程｜鉴权｜修复",
            "0726 ·登录流程｜鉴权修复",
            "0726 登录·流程·回调｜修复",
            "0726 登录流程｜鉴权·修复",
        ):
            with self.subTest(title=title):
                with self.assertRaises(MODULE.TitlePolicyError):
                    MODULE.validate_title(title)

    def test_rejects_overwide_generated_title(self) -> None:
        with self.assertRaises(MODULE.TitlePolicyError):
            MODULE.validate_title("0726 超长标题锚点｜" + "结果" * 6)

    def test_explicit_freeform_keeps_basic_safety_only(self) -> None:
        title = "✨  User‍chosen  title"
        self.assertEqual(
            MODULE.validate_title(title, require_format=False),
            title,
        )

    def test_rejects_generic_generated_title(self) -> None:
        for title in ("0726 任务｜完成", "0726 task｜done"):
            with self.subTest(title=title):
                with self.assertRaises(MODULE.TitlePolicyError):
                    MODULE.validate_title(title)


if __name__ == "__main__":
    unittest.main()
