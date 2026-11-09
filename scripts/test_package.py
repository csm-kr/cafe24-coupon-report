import tempfile
import unittest
from pathlib import Path

from build_report import normalize, render, totals
from create_demo import sample_data
from install_skill import FILES, ROOT, install


class PackageTests(unittest.TestCase):
    def test_installer_is_repeatable_and_excludes_demo_data(self):
        with tempfile.TemporaryDirectory() as folder:
            target, state = install(folder)
            self.assertEqual(state, "installed")
            self.assertEqual(install(folder)[1], "up-to-date")
            self.assertEqual(sorted(str(p.relative_to(target)) for p in target.rglob("*") if p.is_file()), sorted(FILES))
            self.assertFalse((target / "examples").exists())
            self.assertFalse((target / "docs").exists())

    def test_update_preserves_unmanaged_files(self):
        with tempfile.TemporaryDirectory() as folder:
            target, _ = install(folder)
            (target / "notes.txt").write_text("local custom notes")
            (target / "SKILL.md").write_text("older version")
            with self.assertRaises(ValueError):
                install(folder)
            install(folder, update=True)
            self.assertEqual((target / "SKILL.md").read_text(), (ROOT / "SKILL.md").read_text())
            self.assertEqual((target / "notes.txt").read_text(), "local custom notes")

    def test_demo_shared_orders_and_labels(self):
        data = sample_data()
        result = normalize(data)
        summary = totals(result["records"], result["orders"])
        self.assertEqual(summary["issued"], 5322)
        self.assertEqual(summary["used"], 263)
        self.assertEqual(summary["orders"], 218)
        self.assertTrue(result["meta"]["demo"])
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "report.html"
            render(data, target)
            self.assertIn('"demo": true', target.read_text())


if __name__ == "__main__":
    unittest.main()
