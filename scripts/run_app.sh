#!/bin/zsh
# Start from any directory. Stop an existing instance with Control-C first.
set -e
cd -- "$(dirname -- "$0")/.."
source scripts/activate.sh
exec python -m streamlit run app.py --server.headless true --server.address 127.0.0.1 --browser.gatherUsageStats false "$@"
