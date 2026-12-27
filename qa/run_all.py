"""Automated reproducible execution and result logs for the quality phase.

Usage: python qa/run_all.py
Requires Django from requirements.txt. Tests use an isolated database.
"""
import csv
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = Path(__file__).resolve().parent / "evidence"
EVIDENCE.mkdir(exist_ok=True)


def command(label, argv):
    process = subprocess.run([sys.executable, *argv], cwd=ROOT, capture_output=True, text=True)
    output = process.stdout + "\n" + process.stderr
    (EVIDENCE / f"{label}.log").write_text(
        f"command: {sys.executable} {' '.join(argv)}\nexit_code: {process.returncode}\n\n" + output,
        encoding="utf-8",
    )
    print(f"{label}: {'PASS' if process.returncode == 0 else 'FAIL'}")
    if process.returncode:
        print(output[-1500:])
    return process.returncode, output


def main():
    commands = [
        ("django_tests", ["manage.py", "test", "--verbosity", "2"]),
        ("django_check", ["manage.py", "check"]),
        ("migrations_check", ["manage.py", "makemigrations", "--check", "--dry-run"]),
        ("persistence_probe", ["qa/persistence_probe.py"]),
    ]
    results = {label: command(label, cmd) for label, cmd in commands}
    log = results["django_tests"][1]
    # Django's verbose test runner prints each outcome on its own line.
    pattern = re.compile(r"^\s*(test_\w+) \(([^)]+)\) \.\.\. (ok|FAIL|ERROR|skipped.*)$", re.M)
    cases = []
    for name, qualified, outcome in pattern.findall(log):
        match = re.search(r"TC(\d{2})", name)
        cases.append({
            "id": f"TC-{match.group(1)}" if match else None,
            "test": name,
            "suite": qualified,
            "status": "PASS" if outcome == "ok" else outcome,
        })
    phases = [case for case in cases if case["id"]]
    data = {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python_version": sys.version.split()[0],
        "suite_count": len(cases),
        "quality_phase_case_count": len(phases),
        "quality_phase_passed": sum(case["status"] == "PASS" for case in phases),
        "full_suite_passed": sum(case["status"] == "PASS" for case in cases),
        "result_codes": {name: result[0] for name, result in results.items()},
        "cases": cases,
    }
    (EVIDENCE / "results.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    with (EVIDENCE / "test_cases.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["id", "test", "suite", "status"])
        writer.writeheader()
        writer.writerows(cases)
    print("TOTAL_DJANGO_TESTS:", len(cases), "QUALITY_TEST_CASES:", len(phases))
    if any(code != 0 for code, _ in results.values()) or len(phases) < 12:
        sys.exit(1)


if __name__ == "__main__":
    main()
