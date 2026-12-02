#!/bin/bash
set -e

# navigate to project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

if [ "$#" -ne 1 ] || [ -z "$1" ]; then
    echo "Usage: $0 <environment>" >&2
    exit 2
fi

export ARPI_ENVIRONMENT="$1"
uv run python3 -m build --wheel --outdir "$PROJECT_ROOT/dist"
