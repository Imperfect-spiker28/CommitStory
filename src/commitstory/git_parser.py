"""Git log extraction and Conventional Commit parsing."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

_CONVENTIONAL_RE = re.compile(
    r"^(?P<type>[a-zA-Z]+)(?:\((?P<scope>[^)]+)\))?(?P<bang>!)?:\s*(?P<desc>.+)$"
)
_RECORD_SEP = "\x1e"
_FIELD_SEP = "\x1f"


@dataclass
class CommitRecord:
    sha: str
    short_sha: str
    author_name: str
    author_email: str
    iso_date: str
    subject: str
    body: str
    commit_type: str = "other"
    scope: Optional[str] = None
    description: str = ""
    breaking: bool = False
    files_changed: int = 0
    insertions: int = 0
    deletions: int = 0


@dataclass
class RepoStats:
    repo_path: str
    total_commits: int
    total_insertions: int
    total_deletions: int
    total_files_touched: int
    authors: Dict[str, int] = field(default_factory=dict)
    types: Dict[str, int] = field(default_factory=dict)
    breaking_count: int = 0
    commits: List[CommitRecord] = field(default_factory=list)


def parse_conventional_subject(subject: str, body: str = "") -> tuple[str, Optional[str], str, bool]:
    """Return (commit_type, scope, description, breaking)."""
    match = _CONVENTIONAL_RE.match(subject.strip())
    has_breaking_footer = "BREAKING CHANGE:" in body or "BREAKING-CHANGE:" in body
    if not match:
        return ("other", None, subject.strip(), has_breaking_footer)
    ctype = match.group("type").lower()
    scope = match.group("scope")
    desc = match.group("desc").strip()
    breaking = bool(match.group("bang")) or has_breaking_footer
    return (ctype, scope, desc, breaking)


def load_commits(
    repo_path: str | Path = ".",
    since: Optional[str] = None,
    until: Optional[str] = None,
    max_count: Optional[int] = None,
) -> List[CommitRecord]:
    """Load commits and numstat churn from a Git repository."""
    path = Path(repo_path).resolve()
    if not (path / ".git").exists():
        # Also support subdirectories/worktrees via git rev-parse
        probe = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            check=False,
        )
        if probe.returncode != 0 or probe.stdout.strip() != "true":
            raise ValueError(f"Not a Git repository: {path}")

    fmt = f"{_RECORD_SEP}%H{_FIELD_SEP}%h{_FIELD_SEP}%an{_FIELD_SEP}%ae{_FIELD_SEP}%aI{_FIELD_SEP}%s{_FIELD_SEP}%b{_FIELD_SEP}"
    cmd = ["git", "-C", str(path), "log", f"--pretty=format:{fmt}", "--numstat"]
    if max_count is not None and max_count > 0:
        cmd.extend(["-n", str(max_count)])
    if since and until:
        cmd.append(f"{since}..{until}")
    elif since:
        cmd.append(f"{since}..HEAD")
    elif until:
        cmd.append(until)

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if proc.returncode != 0:
        # Empty repo with no HEAD yet
        if "does not have any commits yet" in proc.stderr or "bad default revision 'HEAD'" in proc.stderr:
            return []
        raise RuntimeError(proc.stderr.strip() or "git log failed")

    commits: List[CommitRecord] = []
    raw_records = [r for r in proc.stdout.split(_RECORD_SEP) if r.strip()]
    for raw in raw_records:
        parts = raw.split(_FIELD_SEP)
        if len(parts) < 7:
            continue
        sha, short_sha, author_name, author_email, iso_date, subject, body = parts[:7]
        numstat_block = parts[7] if len(parts) > 7 else ""
        files_changed = 0
        insertions = 0
        deletions = 0
        for line in numstat_block.splitlines():
            line = line.strip()
            if not line:
                continue
            cols = line.split("\t")
            if len(cols) >= 3:
                files_changed += 1
                if cols[0].isdigit():
                    insertions += int(cols[0])
                if cols[1].isdigit():
                    deletions += int(cols[1])

        ctype, scope, desc, breaking = parse_conventional_subject(subject, body)
        commits.append(
            CommitRecord(
                sha=sha.strip(),
                short_sha=short_sha.strip(),
                author_name=author_name.strip(),
                author_email=author_email.strip(),
                iso_date=iso_date.strip(),
                subject=subject.strip(),
                body=body.strip(),
                commit_type=ctype,
                scope=scope,
                description=desc,
                breaking=breaking,
                files_changed=files_changed,
                insertions=insertions,
                deletions=deletions,
            )
        )
    return commits


def compute_stats(repo_path: str | Path, commits: List[CommitRecord]) -> RepoStats:
    """Aggregate author, type, and line-churn statistics."""
    authors: Dict[str, int] = {}
    types: Dict[str, int] = {}
    total_ins = 0
    total_del = 0
    total_files = 0
    breaking_count = 0

    for c in commits:
        authors[c.author_name] = authors.get(c.author_name, 0) + 1
        types[c.commit_type] = types.get(c.commit_type, 0) + 1
        total_ins += c.insertions
        total_del += c.deletions
        total_files += c.files_changed
        if c.breaking:
            breaking_count += 1

    sorted_authors = dict(sorted(authors.items(), key=lambda kv: (-kv[1], kv[0])))
    sorted_types = dict(sorted(types.items(), key=lambda kv: (-kv[1], kv[0])))
    return RepoStats(
        repo_path=str(Path(repo_path).resolve()),
        total_commits=len(commits),
        total_insertions=total_ins,
        total_deletions=total_del,
        total_files_touched=total_files,
        authors=sorted_authors,
        types=sorted_types,
        breaking_count=breaking_count,
        commits=commits,
    )
