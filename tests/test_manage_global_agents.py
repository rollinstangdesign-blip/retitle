from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "retitle" / "scripts" / "manage_global_agents.py"


class GlobalAgentsManagerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.codex_home = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def run_cli(self, command: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                "python3",
                str(SCRIPT),
                command,
                "--codex-home",
                str(self.codex_home),
            ],
            check=False,
            capture_output=True,
            text=True,
        )

    def test_enable_preserves_content_and_is_idempotent(self) -> None:
        target = self.codex_home / "AGENTS.md"
        target.write_text("# My rules\n\nKeep this.\n", encoding="utf-8")

        first = self.run_cli("enable")
        self.assertEqual(first.returncode, 0, first.stdout)
        enabled = target.read_text(encoding="utf-8")
        self.assertIn("# My rules\n\nKeep this.", enabled)
        self.assertEqual(enabled.count("retitle:global-policy:start"), 1)
        backups = list(self.codex_home.glob("AGENTS.md.retitle-backup-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding="utf-8"), "# My rules\n\nKeep this.\n")

        second = self.run_cli("enable")
        self.assertEqual(second.returncode, 0, second.stdout)
        self.assertEqual(target.read_text(encoding="utf-8"), enabled)
        self.assertEqual(len(list(self.codex_home.glob("AGENTS.md.retitle-backup-*"))), 1)

    def test_nonempty_override_is_active_target(self) -> None:
        agents = self.codex_home / "AGENTS.md"
        override = self.codex_home / "AGENTS.override.md"
        agents.write_text("base\n", encoding="utf-8")
        override.write_text("override\n", encoding="utf-8")

        result = self.run_cli("enable")

        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(agents.read_text(encoding="utf-8"), "base\n")
        self.assertIn("retitle:global-policy:start", override.read_text(encoding="utf-8"))

    def test_empty_override_falls_back_to_agents(self) -> None:
        override = self.codex_home / "AGENTS.override.md"
        override.write_text("\n", encoding="utf-8")

        result = self.run_cli("enable")

        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(override.read_text(encoding="utf-8"), "\n")
        self.assertIn(
            "retitle:global-policy:start",
            (self.codex_home / "AGENTS.md").read_text(encoding="utf-8"),
        )

    def test_disable_removes_only_managed_block(self) -> None:
        target = self.codex_home / "AGENTS.md"
        target.write_text("Personal rule.\n", encoding="utf-8")
        self.assertEqual(self.run_cli("enable").returncode, 0)

        result = self.run_cli("disable")

        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(target.read_text(encoding="utf-8"), "Personal rule.\n")

    def test_status_is_read_only(self) -> None:
        target = self.codex_home / "AGENTS.md"
        target.write_text("Personal rule.\n", encoding="utf-8")

        result = self.run_cli("status")

        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn('"status": "disabled"', result.stdout)
        self.assertEqual(target.read_text(encoding="utf-8"), "Personal rule.\n")
        self.assertEqual(list(self.codex_home.glob("*.retitle-backup-*")), [])

    def test_malformed_markers_fail_closed(self) -> None:
        target = self.codex_home / "AGENTS.md"
        malformed = "Personal rule.\n<!-- retitle:global-policy:start -->\n"
        target.write_text(malformed, encoding="utf-8")

        result = self.run_cli("enable")

        self.assertEqual(result.returncode, 1)
        self.assertIn('"status": "error"', result.stdout)
        self.assertEqual(target.read_text(encoding="utf-8"), malformed)
        self.assertEqual(list(self.codex_home.glob("*.retitle-backup-*")), [])


if __name__ == "__main__":
    unittest.main()
