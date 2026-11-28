"""Markdown changelog and standalone HTML story generators."""

from __future__ import annotations

import html
from datetime import datetime, timezone
from typing import Dict, List

from .git_parser import CommitRecord, RepoStats

_SECTION_TITLES: Dict[str, str] = {
    "feat": "Features",
    "fix": "Bug Fixes",
    "perf": "Performance",
    "refactor": "Refactoring",
    "docs": "Documentation",
    "test": "Tests",
    "build": "Build & CI",
    "ci": "Build & CI",
    "chore": "Chores",
    "other": "Other Changes",
}

_SECTION_ORDER = [
    "Features",
    "Bug Fixes",
    "Performance",
    "Refactoring",
    "Documentation",
    "Tests",
    "Build & CI",
    "Chores",
    "Other Changes",
]


def render_changelog(commits: List[CommitRecord], version: str = "Unreleased") -> str:
    """Render grouped Markdown release notes."""
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines: List[str] = [f"## {version} ({date_str})", ""]

    if not commits:
        lines.append("No commits found in the selected range.")
        return "\n".join(lines) + "\n"

    breaking = [c for c in commits if c.breaking]
    if breaking:
        lines.append("### Breaking Changes")
        lines.append("")
        for c in breaking:
            scope_prefix = f"**{c.scope}:** " if c.scope else ""
            lines.append(f"- {scope_prefix}{c.description} (`{c.short_sha}`)")
        lines.append("")

    grouped: Dict[str, List[CommitRecord]] = {}
    for c in commits:
        title = _SECTION_TITLES.get(c.commit_type, "Other Changes")
        grouped.setdefault(title, []).append(c)

    for section in _SECTION_ORDER:
        items = grouped.get(section)
        if not items:
            continue
        lines.append(f"### {section}")
        lines.append("")
        for c in items:
            scope_prefix = f"**{c.scope}:** " if c.scope else ""
            lines.append(f"- {scope_prefix}{c.description} (`{c.short_sha}` — {c.author_name})")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_html_story(stats: RepoStats, title: str = "Repository Commit Story") -> str:
    """Render a self-contained HTML timeline with contributor & churn metrics."""
    esc_title = html.escape(title)
    author_rows = "".join(
        f"<tr><td>{html.escape(name)}</td><td class='num'>{count}</td></tr>"
        for name, count in stats.authors.items()
    ) or "<tr><td colspan='2'>No commits</td></tr>"

    type_rows = "".join(
        f"<span class='pill'>{html.escape(k)}: {v}</span>"
        for k, v in stats.types.items()
    )

    timeline_items = []
    for c in stats.commits[:100]:
        badge = f"<span class='tag'>{html.escape(c.commit_type)}</span>"
        breaking_badge = "<span class='tag danger'>BREAKING</span>" if c.breaking else ""
        scope_text = f"<strong>{html.escape(c.scope)}:</strong> " if c.scope else ""
        timeline_items.append(
            f"""
            <article class="card">
              <div class="meta">
                <code>{html.escape(c.short_sha)}</code>
                {badge}{breaking_badge}
                <span>{html.escape(c.iso_date[:10])}</span>
                <span>{html.escape(c.author_name)}</span>
                <span class="churn">+{c.insertions} / -{c.deletions}</span>
              </div>
              <p>{scope_text}{html.escape(c.description)}</p>
            </article>
            """.strip()
        )
    timeline_html = "\n".join(timeline_items) or "<p>No commits in range.</p>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc_title}</title>
  <style>
    :root {{
      --bg: #0b0f14;
      --surface: #121821;
      --elevated: #1a2230;
      --text: #e6edf3;
      --muted: #8b949e;
      --accent: #38bdf8;
      --danger: #f87171;
      --border: #263142;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      padding: 2rem 1rem;
    }}
    main {{ max-width: 960px; margin: 0 auto; }}
    h1 {{ margin: 0 0 0.25rem; font-size: 1.75rem; }}
    .sub {{ color: var(--muted); margin: 0 0 1.5rem; font-size: 0.9rem; }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 0.75rem;
      margin-bottom: 1.5rem;
    }}
    .stat {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.9rem 1rem;
    }}
    .stat .label {{ color: var(--muted); font-size: 0.75rem; text-transform: uppercase; }}
    .stat .val {{ font-size: 1.4rem; font-weight: 700; margin-top: 0.2rem; }}
    .panel {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 1rem;
      margin-bottom: 1.5rem;
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
    td, th {{ padding: 0.4rem 0.5rem; border-bottom: 1px solid var(--border); text-align: left; }}
    .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
    .pill {{
      display: inline-block;
      background: var(--elevated);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 0.2rem 0.65rem;
      font-size: 0.8rem;
      margin: 0.2rem 0.25rem 0.2rem 0;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-left: 3px solid var(--accent);
      border-radius: 6px;
      padding: 0.8rem 1rem;
      margin-bottom: 0.75rem;
    }}
    .meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.6rem;
      align-items: center;
      font-size: 0.8rem;
      color: var(--muted);
      margin-bottom: 0.35rem;
    }}
    .tag {{
      background: var(--elevated);
      color: var(--accent);
      padding: 0.1rem 0.45rem;
      border-radius: 4px;
      font-weight: 600;
    }}
    .tag.danger {{ color: var(--danger); }}
    .churn {{ margin-left: auto; font-family: monospace; }}
    p {{ margin: 0; }}
  </style>
</head>
<body>
  <main>
    <h1>{esc_title}</h1>
    <p class="sub">Source: {html.escape(stats.repo_path)}</p>
    <section class="grid">
      <div class="stat"><div class="label">Commits</div><div class="val">{stats.total_commits}</div></div>
      <div class="stat"><div class="label">Insertions</div><div class="val">+{stats.total_insertions}</div></div>
      <div class="stat"><div class="label">Deletions</div><div class="val">-{stats.total_deletions}</div></div>
      <div class="stat"><div class="label">Breaking</div><div class="val">{stats.breaking_count}</div></div>
    </section>
    <section class="panel">
      <h3>Commit Types</h3>
      <div>{type_rows}</div>
    </section>
    <section class="panel">
      <h3>Contributors</h3>
      <table><thead><tr><th>Author</th><th class="num">Commits</th></tr></thead><tbody>{author_rows}</tbody></table>
    </section>
    <section>
      <h3>Recent Timeline</h3>
      {timeline_html}
    </section>
  </main>
</body>
</html>
"""
