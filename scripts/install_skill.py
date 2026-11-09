"""Install the managed skill files without copying demos or local evidence."""

import argparse
import os
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NAME = "cafe24-coupon-report-aside"
FILES = (
    "SKILL.md", "agents/openai.yaml", "assets/report_template.html",
    "references/aside-cafe24.md", "references/data-contract.md",
    "scripts/aside_capture.py", "scripts/build_report.py", "scripts/test_report.py",
)


def install(skills_dir, update=False):
    target = Path(skills_dir).expanduser().resolve() / NAME
    if target == ROOT.resolve():
        return target, "already-installed"
    changed = [p for p in FILES if not (target / p).is_file()
               or (ROOT / p).read_bytes() != (target / p).read_bytes()]
    if not changed:
        return target, "up-to-date"
    if target.exists() and not update:
        raise ValueError(f"{target} already exists with different files; use --update to update managed files")
    for relative in changed:
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_name(destination.name + ".installing")
        shutil.copyfile(ROOT / relative, temporary)
        temporary.replace(destination)
    return target, "installed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))) / "skills"
    parser.add_argument("--skills-dir", type=Path, default=default)
    parser.add_argument("--update", action="store_true", help="Update managed files and preserve other files")
    args = parser.parse_args()
    try:
        target, status = install(args.skills_dir, args.update)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Installation failed: {exc}\n")
    print(f"{status}: {target}")


if __name__ == "__main__":
    main()
