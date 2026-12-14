# CommitStory Architecture

## Source Modules

- `src/commitstory/__init__.py`
- `src/commitstory/changelog.py`
- `src/commitstory/cli.py`
- `src/commitstory/git_parser.py`

## Design Principles
- Zero external runtime dependencies (Python standard library only where applicable).
- Deterministic exit codes (`0` pass, non-zero fail) for CI/CD integration.
- Machine-readable JSON output alongside human-readable terminal summaries.
