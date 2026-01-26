#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CSV_FILE="$SCRIPT_DIR/sample_28_nodes.csv"
OUTPUT_DIR="$SCRIPT_DIR"

echo "Seeding database with $CSV_FILE..."
uv run python -m nodesapi.seed "$CSV_FILE" --force

echo "Generating base graph..."
uv run python "$SCRIPT_DIR/visualize.py" "$CSV_FILE" -o "$OUTPUT_DIR/graph_28_base.png"

echo "Generating outgoing graphs..."
uv run python "$SCRIPT_DIR/visualize.py" "$CSV_FILE" -o "$OUTPUT_DIR/graph_28_n1.png" -n 1
uv run python "$SCRIPT_DIR/visualize.py" "$CSV_FILE" -o "$OUTPUT_DIR/graph_28_n4.png" -n 4
uv run python "$SCRIPT_DIR/visualize.py" "$CSV_FILE" -o "$OUTPUT_DIR/graph_28_n7.png" -n 7

echo "Generating incoming graphs..."
uv run python "$SCRIPT_DIR/visualize.py" "$CSV_FILE" -o "$OUTPUT_DIR/graph_28_n23_incoming.png" -n 23 -d incoming
uv run python "$SCRIPT_DIR/visualize.py" "$CSV_FILE" -o "$OUTPUT_DIR/graph_28_n27_incoming.png" -n 27 -d incoming
uv run python "$SCRIPT_DIR/visualize.py" "$CSV_FILE" -o "$OUTPUT_DIR/graph_28_n28_incoming.png" -n 28 -d incoming

echo "Done!"
