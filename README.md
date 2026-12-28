# job-match

Scores how well a job description matches a candidate's skill profile, and
reports exactly which skills are missing. Built while job-hunting as a
junior developer: instead of eyeballing postings, I wanted a repeatable way
to see fit and gaps.

Dependency-free Python 3.12 (standard library only).

## How it works

- **Skill extraction** — a curated taxonomy maps canonical skills to their
  aliases (`Postgres` → `sql`, `k8s` → `kubernetes`, `JS` → `javascript`).
  Matching uses boundary-aware regexes, so `JavaScript` never counts as
  `Java`, and `C++` is matched literally.
- **Weighted scoring** — a skill mentioned near markers like "required" /
  "must" (or Hebrew "חובה" / "דרישות") weighs double; one mentioned only as
  an "advantage" / "nice to have" weighs half. The score is the weighted
  share of the posting's skills that the candidate has.
- **Report** — matched skills, missing skills (heaviest first), per-skill
  weights and mention counts, as text or JSON.

## Run it

```bash
cd job-match
python3 -m job_match.cli --profile examples/profile.json --job examples/job.txt
python3 -m job_match.cli --profile examples/profile.json --job examples/job.txt --json
```

`profile.json` is `{"name": "...", "skills": ["Python", "SQL", ...]}`;
`job.txt` is any plain-text posting.

As a library:

```python
from job_match import match
report = match(job_text, ["Python", "C++", "SQL"])
print(report.score, report.missing)
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

11 tests cover alias extraction, the Java/JavaScript boundary, mention
counting, required-skill weighting, missing-skill reporting and edge cases
(empty posting, candidate aliases).

## Design choices & limits

- A taxonomy + regex approach was chosen over an ML model: it is
  deterministic, explainable, and needs no training data. The trade-off is
  coverage — a skill not in the taxonomy is invisible. Adding one is a
  one-line change in `job_match/matcher.py`.
- Marker detection uses an 80-character window around each mention, which
  is simple and works for typical posting layouts ("Required: Python, SQL")
  but is not real sentence parsing.
