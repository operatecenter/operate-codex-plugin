"""Offline replay runner: re-grades recorded Level 2 and Level 3 runs under data/ with zero API calls."""

from __future__ import annotations

import json
from pathlib import Path
import sys

from eval_grading import grade

DATA_DIR = Path(__file__).with_name("data")

RUNS = [
    ("Level 2 — Standalone loop", DATA_DIR / "l2-trace.json"),
    ("Level 3 — Codex (WITHOUT initialize.instructions)", DATA_DIR / "l3-trace-before.json"),
    ("Level 3 — Codex (WITH initialize.instructions)", DATA_DIR / "l3-trace-after.json"),
]


def replay_file(label: str, path: Path) -> tuple[int, int]:
    entries = json.loads(path.read_text(encoding="utf-8"))
    passed = 0
    print(f"\n=== {label} ({path.name}) ===")
    for entry in entries:
        verdict = grade(
            entry.get("tool_calls", []),
            entry.get("vars", {}),
            entry.get("answer", ""),
            entry.get("completed", True),
        )
        passed += int(verdict["pass"])
        status = "PASS" if verdict["pass"] else "FAIL"
        print(f"  {status}  {entry['description']:38} -> {verdict['reason']}")
    print(f"  Score: {passed}/{len(entries)}")
    return passed, len(entries)


def main() -> int:
    summary = {}
    for label, path in RUNS:
        p, t = replay_file(label, path)
        summary[path.name] = (p, t)

    # Assert expected cookbook delta: L2 passes all, L3-before shows harness drift, L3-after passes all
    l2_ok = summary["l2-trace.json"][0] == summary["l2-trace.json"][1]
    l3_before_drift = summary["l3-trace-before.json"][0] < summary["l3-trace-before.json"][1]
    l3_after_ok = summary["l3-trace-after.json"][0] == summary["l3-trace-after.json"][1]

    print("\nReplay summary:", summary)
    return 0 if (l2_ok and l3_before_drift and l3_after_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
