#!/bin/bash
# Daily Brief shell wrapper for cron or manual execution.
#
# Usage:
#   ./daily_brief.sh
#
# Intended to be scheduled via cron, e.g.:
#   0 7 * * * /home/user/viralflow/workflow/daily_brief.sh >> /home/user/viralflow/data/logs/daily_brief.log 2>&1

set -euo pipefail

# Resolve script directory so imports work regardless of cwd
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# Ensure the project root (parent of workflow/) is on PYTHONPATH if needed
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
export PYTHONPATH="${PYTHONPATH:-}${PYTHONPATH:+:}${PROJECT_ROOT}"

# Run the orchestrator
exec python3 -m workflow.daily_brief "$@"
