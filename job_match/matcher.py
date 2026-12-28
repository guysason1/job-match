"""Score how well a job description matches a candidate skill profile.

Skill extraction is taxonomy-based: a curated map of canonical skill names
to their common aliases is matched against the text with word boundaries,
so "JavaScript" does not count as "Java" and "C++" is found literally.
Scoring is weighted: skills the posting marks as required (near words like
"required" / "must") count double compared with plain mentions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# canonical name -> aliases (lowercase). The canonical name itself is
# always matched too.
SKILL_TAXONOMY: dict[str, list[str]] = {
    "python": ["python3"],
    "c++": ["cpp"],
    "c": [],
    "java": [],
    "javascript": ["js", "ecmascript"],
    "typescript": ["ts"],
    "sql": ["mysql", "postgresql", "postgres", "sqlite"],
    "react": ["react.js", "reactjs"],
    "node.js": ["node", "nodejs"],
    "git": ["github", "gitlab"],
    "linux": ["unix"],
    "docker": ["containers"],
    "kubernetes": ["k8s"],
    "aws": ["amazon web services"],
    "rest api": ["restful", "rest apis"],
    "machine learning": ["ml", "scikit-learn", "sklearn"],
    "data analysis": ["pandas", "numpy"],
    "web scraping": ["scraping", "beautifulsoup", "selenium"],
    "android": ["android development", "kotlin"],
    "oop": ["object-oriented", "object oriented"],
    "algorithms": ["data structures"],
    "software testing": ["qa", "unit testing", "pytest"],
    "information security": ["cybersecurity", "infosec"],
    "ai": ["artificial intelligence", "llm", "llms", "generative ai"],
    "html": ["html5"],
    "css": ["css3"],
}

REQUIRED_MARKERS = ("required", "must", "mandatory", "essential", "חובה", "דרישות")
PREFERRED_MARKERS = ("preferred", "advantage", "nice to have", "bonus", "יתרון")


def _pattern(alias: str) -> re.Pattern[str]:
    # Word-boundary-ish match that still works for aliases ending in
    # symbols like "c++" or containing dots like "node.js".
    return re.compile(r"(?<![\w+#.])" + re.escape(alias) + r"(?![\w+#])")


_PATTERNS: dict[str, list[re.Pattern[str]]] = {
    canonical: [_pattern(a) for a in [canonical, *aliases]]
    for canonical, aliases in SKILL_TAXONOMY.items()
}


def extract_skills(text: str) -> dict[str, int]:
    """Return {canonical_skill: mention_count} found in *text*."""
    lowered = text.lower()
    found: dict[str, int] = {}
    for canonical, patterns in _PATTERNS.items():
        count = sum(len(p.findall(lowered)) for p in patterns)
        if count:
            found[canonical] = count
    return found


def _skill_weight(text: str, canonical: str) -> float:
    """Weight a skill by the strongest marker near any of its mentions."""
    lowered = text.lower()
    saw_plain = False
    saw_preferred = False
    for pattern in _PATTERNS[canonical]:
        for m in pattern.finditer(lowered):
            window = lowered[max(0, m.start() - 80): m.end() + 80]
            if any(marker in window for marker in REQUIRED_MARKERS):
                return 2.0
            if any(marker in window for marker in PREFERRED_MARKERS):
                saw_preferred = True
            else:
                saw_plain = True
    if saw_preferred and not saw_plain:
        return 0.5
    return 1.0


@dataclass
class MatchReport:
    score: float  # 0..100, weighted share of job skills the candidate has
    matched: list[str]
    missing: list[str]
    job_skills: dict[str, int] = field(default_factory=dict)
    weights: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "score": round(self.score, 1),
            "matched": self.matched,
            "missing": self.missing,
            "job_skills": self.job_skills,
            "weights": self.weights,
        }


def normalize_candidate_skills(skills: list[str]) -> set[str]:
    """Map free-form candidate skill names onto canonical taxonomy names."""
    alias_to_canonical = {
        alias: canonical
        for canonical, aliases in SKILL_TAXONOMY.items()
        for alias in [canonical, *aliases]
    }
    normalized = set()
    for skill in skills:
        key = skill.strip().lower()
        normalized.add(alias_to_canonical.get(key, key))
    return normalized


def match(job_text: str, candidate_skills: list[str]) -> MatchReport:
    """Compare a job description against a candidate's skill list."""
    job_skills = extract_skills(job_text)
    candidate = normalize_candidate_skills(candidate_skills)
    weights = {skill: _skill_weight(job_text, skill) for skill in job_skills}

    matched = sorted(s for s in job_skills if s in candidate)
    missing = sorted(
        (s for s in job_skills if s not in candidate),
        key=lambda s: -weights[s],
    )
    total = sum(weights.values())
    earned = sum(weights[s] for s in matched)
    score = 100.0 * earned / total if total else 0.0
    return MatchReport(
        score=score,
        matched=matched,
        missing=missing,
        job_skills=job_skills,
        weights=weights,
    )
