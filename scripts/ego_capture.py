"""Run a prepared ego-browser script file and retain its unabridged evidence locally."""

import argparse
import json
import subprocess
from datetime import datetime
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    code = args.file.read_text()
    result = subprocess.run(["ego-browser", "nodejs"], input=code,
                            capture_output=True, text=True, timeout=150)
    record = {
        "captured_at": datetime.now().astimezone().isoformat(),
        "code": code, "returncode": result.returncode,
        "stdout": result.stdout, "stderr": result.stderr,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, ensure_ascii=False, indent=2))
    args.output.chmod(0o600)
    print(f"Evidence: {args.output.resolve()}")
    # A script that throws exits 1, and ego-browser then prints the console
    # output it had so far on stderr, so SUMMARY lines can be in either stream.
    for line in (result.stdout + "\n" + result.stderr).splitlines():
        if line.startswith("SUMMARY"):
            print(line)
    if result.returncode:
        print("\n".join(line for line in result.stderr.splitlines() if not line.startswith("SUMMARY")))
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
