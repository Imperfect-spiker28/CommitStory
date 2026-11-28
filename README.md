# CommitStory

Zero-dependency Git history analyzer, Conventional Commits changelog generator, and standalone HTML timeline builder.

## Features

- **`stats`** — Commit velocity, contributor breakdown, Conventional Commit classification, and file/line churn metrics (`--json` supported for CI).
- **`changelog`** — Group commits by `feat`, `fix`, `perf`, `refactor`, `docs`, `test`, and breaking changes into clean Markdown release notes.
- **`story`** — Export a self-contained, zero-CDN HTML visual timeline of repository milestones, authors, and code churn.

## Installation

```bash
pip install -e .
```

## Usage

```bash
# Summarize commit activity and churn
commitstory stats --repo .

# Generate Markdown release notes since a tag
commitstory changelog --repo . --since v0.1.0 --version v0.2.0 --output CHANGELOG.md

# Export a standalone HTML commit timeline
commitstory story --repo . --output commit-story.html
```

## CI Integration

A ready-to-use GitHub Actions workflow is included in [`docs/ci.yml`](docs/ci.yml).
