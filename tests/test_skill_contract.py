from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "retitle" / "SKILL.md"
HELPER = (
    ROOT
    / "skills"
    / "retitle"
    / "scripts"
    / "rename_claude_session.py"
)
POLICY = (
    ROOT
    / "skills"
    / "retitle"
    / "scripts"
    / "title_policy.py"
)
GLOBAL_MANAGER = (
    ROOT
    / "skills"
    / "retitle"
    / "scripts"
    / "manage_global_agents.py"
)


class SkillContractTests(unittest.TestCase):
    def test_skill_has_no_scaffold_placeholders(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        self.assertNotIn("TODO", text)
        self.assertIn("name: retitle", text)
        self.assertIn("codex_app.set_thread_title", text)
        self.assertIn('sh "${CLAUDE_SKILL_DIR}/scripts/run_claude_rename.sh"', text)
        self.assertIn("Never edit SQLite, JSONL", text)
        self.assertIn("MMDD anchor｜outcome", text)
        self.assertIn("32 half-width display cells", text)
        self.assertIn("Manage global Codex opt-in", text)

    def test_helper_uses_sdk_not_private_storage(self) -> None:
        text = HELPER.read_text(encoding="utf-8")
        self.assertIn("from claude_agent_sdk import list_sessions, rename_session", text)
        self.assertNotIn("import sqlite3", text)
        self.assertNotIn("session_index.jsonl", text)
        self.assertNotIn("open(transcript", text)

    def test_title_policy_is_deterministic_and_storage_free(self) -> None:
        text = POLICY.read_text(encoding="utf-8")
        self.assertIn("unicodedata.east_asian_width", text)
        self.assertIn("dt.date(2000", text)
        self.assertNotIn("claude_agent_sdk", text)
        self.assertNotIn("sqlite", text.lower())

    def test_hook_reference_preserves_official_interface_boundary(self) -> None:
        hook_reference = (
            ROOT
            / "skills"
            / "retitle"
            / "references"
            / "hook-integration.md"
        ).read_text(encoding="utf-8")
        self.assertIn("Current Codex hooks execute only `command` handlers", hook_reference)
        self.assertIn("remain opt-in", hook_reference)
        self.assertNotIn("edit the transcript", hook_reference.lower())

    def test_global_manager_owns_a_marked_block(self) -> None:
        text = GLOBAL_MANAGER.read_text(encoding="utf-8")
        self.assertIn("retitle:global-policy:start", text)
        self.assertIn("AGENTS.override.md", text)
        self.assertIn("AGENTS.md", text)
        self.assertIn("os.replace", text)
        self.assertNotIn("sqlite", text.lower())

    def test_public_docs_distinguish_claude_surfaces(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("| Claude Code CLI |", readme)
        self.assertIn("| Claude Desktop |", readme)
        self.assertIn("不支持；只建议标题", readme)
        self.assertNotIn("skills/refresh-session-title", readme)


if __name__ == "__main__":
    unittest.main()
