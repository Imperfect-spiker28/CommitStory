#!/usr/bin/env bash
set -euo pipefail
echo 'Running CommitStory checks'
pytest -q
