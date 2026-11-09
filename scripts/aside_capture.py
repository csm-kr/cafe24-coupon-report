"""Run a prepared Aside REPL file and retain its unabridged evidence locally."""

import argparse
import json
import subprocess
from datetime import datetime
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--account")
    parser.add_argument("--profile")
    args = parser.parse_args()
    command = ["aside", "repl", "--json"]
    for flag, value in [("--account", args.account), ("--profile", args.profile)]:
        if value:
            command.extend([flag, value])
    command.extend(["--file", str(args.file.resolve())])
    result = subprocess.run(command, capture_output=True, text=True, timeout=150)
    record = {
        "captured_at": datetime.now().astimezone().isoformat(),
        "code": args.file.read_text(), "returncode": result.returncode,
        "stdout": result.stdout, "stderr": result.stderr,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, ensure_ascii=False, indent=2))
    args.output.chmod(0o600)
    print(f"Evidence: {args.output.resolve()}")
    payload = json.loads(result.stdout) if result.stdout.strip() else {}
    run = payload.get("run", {})
    for part in run.get("content", []):
        if part.get("type") == "text":
            for line in part.get("text", "").splitlines():
                if line.startswith("SUMMARY"):
                    print(line)
    if run.get("error"):
        print(run["error"])
    if result.stderr:
        print(result.stderr)
    raise SystemExit(result.returncode or (1 if run.get("error") else 0))


if __name__ == "__main__":
    main()
