import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parent / "ego_capture.py"

# Stands in for the real CLI so the test runs without ego lite (CI is Ubuntu).
# Like ego-browser, a failing script exits 1 and its earlier console output
# arrives on stderr together with the error.
FAKE_EGO = """#!/bin/sh
[ "$1" = nodejs ] || exit 64
input=$(cat)
case "$input" in
  *FAIL*) printf 'SUMMARY partial\\nError: boom\\n' >&2; exit 1 ;;
esac
printf 'got:%s\\nSUMMARY {"ok":true}\\n' "$input"
"""


class CaptureTests(unittest.TestCase):
    def run_capture(self, code):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        folder = Path(temporary.name)
        fake = folder / "ego-browser"
        fake.write_text(FAKE_EGO)
        fake.chmod(0o755)
        script = folder / "step.js"
        script.write_text(code)
        output = folder / "evidence" / "step.json"
        env = {**os.environ, "PATH": f"{folder}{os.pathsep}{os.environ['PATH']}"}
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--file", str(script), "--output", str(output)],
            capture_output=True, text=True, env=env, timeout=30,
        )
        return result, output

    def test_sends_script_on_stdin_and_keeps_private_evidence(self):
        result, output = self.run_capture('console.log("hi")')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('SUMMARY {"ok":true}', result.stdout)
        record = json.loads(output.read_text())
        self.assertEqual(record["code"], 'console.log("hi")')
        self.assertIn('got:console.log("hi")', record["stdout"])
        self.assertEqual(record["returncode"], 0)
        self.assertEqual(stat.S_IMODE(output.stat().st_mode), 0o600)

    def test_failure_keeps_summary_from_stderr_and_exit_code(self):
        result, output = self.run_capture("FAIL")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.count("SUMMARY partial"), 1)
        self.assertIn("Error: boom", result.stdout)
        self.assertEqual(json.loads(output.read_text())["returncode"], 1)


if __name__ == "__main__":
    unittest.main()
