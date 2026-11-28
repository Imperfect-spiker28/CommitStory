"""Tests for CommitStory."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from commitstory.changelog import render_changelog, render_html_story
from commitstory.cli import main
from commitstory.git_parser import compute_stats, load_commits, parse_conventional_subject


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True)


def _init_sample_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "sample_repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.name", "Test Engineer")
    _git(repo, "config", "user.email", "test@example.com")

    (repo / "app.py").write_text("print('v1')\n", encoding="utf-8")
    _git(repo, "add", "app.py")
    _git(repo, "commit", "-m", "feat(core): add initial cli entrypoint")

    (repo / "app.py").write_text("print('v2')\nprint('ok')\n", encoding="utf-8")
    _git(repo, "add", "app.py")
    _git(repo, "commit", "-m", "fix(cli)!: enforce strict exit codes")

    (repo / "README.md").write_text("# Sample\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "Update documentation notes")
    return repo


def test_parse_conventional_subject() -> None:
    ctype, scope, desc, breaking = parse_conventional_subject("feat(api)!: change response envelope")
    assert ctype == "feat"
    assert scope == "api"
    assert desc == "change response envelope"
    assert breaking is True

    ctype2, scope2, desc2, breaking2 = parse_conventional_subject("Plain commit message", "BREAKING CHANGE: drop v1")
    assert ctype2 == "other"
    assert scope2 is None
    assert desc2 == "Plain commit message"
    assert breaking2 is True


def test_load_commits_and_stats(tmp_path: Path) -> None:
    repo = _init_sample_repo(tmp_path)
    commits = load_commits(repo)
    assert len(commits) == 3
    stats = compute_stats(repo, commits)
    assert stats.total_commits == 3
    assert stats.breaking_count == 1
    assert stats.total_insertions >= 3
    assert stats.authors == {"Test Engineer": 3}
    assert stats.types["feat"] == 1
    assert stats.types["fix"] == 1
    assert stats.types["other"] == 1


def test_render_changelog_and_html_story(tmp_path: Path) -> None:
    repo = _init_sample_repo(tmp_path)
    commits = load_commits(repo)
    md = render_changelog(commits, version="v0.1.0")
    assert "## v0.1.0" in md
    assert "### Breaking Changes" in md
    assert "### Features" in md
    assert "### Bug Fixes" in md

    stats = compute_stats(repo, commits)
    html_doc = render_html_story(stats, title="Sample Story")
    assert "<!DOCTYPE html>" in html_doc
    assert "Sample Story" in html_doc
    assert "enforce strict exit codes" in html_doc


def test_cli_stats_json_and_story_file(tmp_path: Path, capsys) -> None:
    repo = _init_sample_repo(tmp_path)
    rc = main(["stats", "--repo", str(repo), "--json"])
    assert rc == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["total_commits"] == 3
    assert payload["breaking_count"] == 1

    out_html = tmp_path / "story.html"
    rc_story = main(["story", "--repo", str(repo), "--output", str(out_html)])
    assert rc_story == 0
    assert out_html.exists()
    assert "Test Engineer" in out_html.read_text(encoding="utf-8")
