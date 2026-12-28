"""Command-line interface.

Usage:
    python -m job_match.cli --profile profile.json --job job.txt [--json]

profile.json: {"name": "...", "skills": ["Python", "SQL", ...]}
job.txt:      plain-text job description
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .matcher import match


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score a job description against a skill profile.")
    parser.add_argument("--profile", required=True, help="JSON file with a 'skills' list")
    parser.add_argument("--job", required=True, help="Text file with the job description")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of text")
    args = parser.parse_args(argv)

    profile = json.loads(Path(args.profile).read_text(encoding="utf-8"))
    skills = profile.get("skills")
    if not isinstance(skills, list) or not all(isinstance(s, str) for s in skills):
        parser.error("profile JSON must contain a 'skills' list of strings")
    job_text = Path(args.job).read_text(encoding="utf-8")

    report = match(job_text, skills)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(f"Match score: {report.score:.1f}%")
        print(f"Matched ({len(report.matched)}): {', '.join(report.matched) or '-'}")
        print(f"Missing ({len(report.missing)}): {', '.join(report.missing) or '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
