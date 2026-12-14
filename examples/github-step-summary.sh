#!/usr/bin/env bash
echo '### CommitStory Verification' >> "$GITHUB_STEP_SUMMARY"
pytest -q >> "$GITHUB_STEP_SUMMARY"
