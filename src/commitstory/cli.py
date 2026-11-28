"""Command-line interface for CommitStory."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from .changelog import render_changelog, render_html_story
from .git_parser import compute_stats, load_commits


def _add_range_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--repo", default=".", help="Path to the Git repository (default: .)")
    parser.add_argument("--since", default=None, help="Starting Git ref/tag/commit (exclusive)")
    parser.add_argument("--until", default=None, help="Ending Git ref/tag/commit (inclusive)")
    parser.add_argument("--max-count", type=int, default=None, help="Limit number of commits inspected")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="commitstory",
        description="Analyze Git history, generate Conventional Commit changelogs, and export HTML timelines.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_stats = sub.add_parser("stats", help="Summarize commit activity, authors, and code churn")
    _add_range_args(p_stats)
    p_stats.add_argument("--json", action="store_true", help="Emit machine-readable JSON")

    p_chg = sub.add_parser("changelog", help="Generate Markdown release notes")
    _add_range_args(p_chg)
    p_chg.add_argument("--version", default="Unreleased", help="Release heading (default: Unreleased)")
    p_chg.add_argument("--output", default=None, help="Write output to file instead of stdout")

    p_story = sub.add_parser("story", help="Export a standalone HTML commit timeline")
    _add_range_args(p_story)
    p_story.add_argument("--title", default="Repository Commit Story", help="HTML document title")
    p_story.add_argument("--output", required=True, help="Output HTML file path")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        commits = load_commits(
            repo_path=args.repo,
            since=args.since,
            until=args.until,
            max_count=args.max_count,
        )
    except (ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.command == "stats":
        stats = compute_stats(args.repo, commits)
        if args.json:
            payload = {
                "repo_path": stats.repo_path,
                "total_commits": stats.total_commits,
                "total_insertions": stats.total_insertions,
                "total_deletions": stats.total_deletions,
                "total_files_touched": stats.total_files_touched,
                "breaking_count": stats.breaking_count,
                "authors": stats.authors,
                "types": stats.types,
            }
            print(json.dumps(payload, indent=2))
        else:
            print(f"Repository: {stats.repo_path}")
            print(f"Commits:    {stats.total_commits} (Breaking: {stats.breaking_count})")
            print(f"Churn:      +{stats.total_insertions} / -{stats.total_deletions} across {stats.total_files_touched} file edits")
            print("Authors:")
            for name, count in stats.authors.items():
                print(f"  - {name}: {count}")
        return 0

    if args.command == "changelog":
        md = render_changelog(commits, version=args.version)
        if args.output:
            Path(args.output).write_text(md, encoding="utf-8")
        else:
            print(md, end="")
        return 0

    if args.command == "story":
        stats = compute_stats(args.repo, commits)
        doc = render_html_story(stats, title=args.title)
        Path(args.output).write_text(doc, encoding="utf-8")
        print(f"Wrote {args.output} ({stats.total_commits} commits)")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
