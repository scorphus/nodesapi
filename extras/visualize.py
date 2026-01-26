"""Graph visualization script using Graphviz."""

import argparse
import csv
import json
import sys
import urllib.request
from pathlib import Path

try:
    import graphviz
except ImportError:
    print("Error: visualization requires optional dependencies.", file=sys.stderr)
    print("Install with: uv sync --extra viz", file=sys.stderr)
    print("Also requires: brew install graphviz", file=sys.stderr)
    sys.exit(1)


def load_graph_from_csv(csv_path: str) -> tuple[dict[str, dict], dict[str, int], list[tuple[str, str, int]]]:
    """Load graph from CSV adjacency matrix."""
    nodes: dict[str, dict] = {}
    name_to_id: dict[str, int] = {}
    edges: list[tuple[str, str, int]] = []
    with open(csv_path) as f:
        reader = csv.reader(f)
        header = next(reader)
        target_names = header[2:]
        rows = list(reader)
    node_id = 1
    for row in rows:
        if not row or not row[0]:
            continue
        name = row[0].strip()
        node_type = row[1].strip() if len(row) > 1 else "unknown"
        if name not in name_to_id:
            name_to_id[name] = node_id
            nodes[name] = {"id": node_id, "type": node_type}
            node_id += 1
    for name in target_names:
        if name.strip() and name.strip() not in name_to_id:
            name_to_id[name.strip()] = node_id
            nodes[name.strip()] = {"id": node_id, "type": "company"}
            node_id += 1
    for row in rows:
        if not row or not row[0]:
            continue
        source_name = row[0].strip()
        for i, weight_str in enumerate(row[2:]):
            if i < len(target_names) and weight_str.strip():
                target_name = target_names[i].strip()
                weight = int(weight_str)
                edges.append((source_name, target_name, weight))
    return nodes, name_to_id, edges


def fetch_connected_nodes(base_url: str, node_id: int, direction: str) -> list[int]:
    """Fetch connected node IDs from the API."""
    url = f"{base_url}/api/v1/nodes/{node_id}/connected?direction={direction}"
    with urllib.request.urlopen(url) as response:
        data = json.loads(response.read().decode())
    return [node["id"] for node in data["connected_nodes"]]


def draw_graph(
    nodes: dict[str, dict],
    name_to_id: dict[str, int],
    edges: list[tuple[str, str, int]],
    output_path: str,
    source_node_id: int | None = None,
    connected_ids: list[int] | None = None,
    direction: str = "outgoing",
) -> None:
    """Draw the graph and save to file."""
    id_to_name = {v: k for k, v in name_to_id.items()}
    connected_names = set()
    source_name = None
    if source_node_id and connected_ids:
        source_name = id_to_name.get(source_node_id)
        connected_names = {id_to_name.get(cid) for cid in connected_ids if cid in id_to_name}
    dot = graphviz.Digraph(comment="Graph", format="png")
    dot.attr(rankdir="TB", splines="spline", nodesep="0.5", ranksep="0.8")
    dot.attr("node", shape="box", style="rounded,filled", fontname="Helvetica", fontsize="10")
    dot.attr("edge", fontname="Helvetica", fontsize="9")
    for name, info in nodes.items():
        node_type = info["type"]
        color = "#ffe66d" if node_type == "person" else "#95e1d3"
        if source_name and name == source_name:
            penwidth = "3"
            border_color = "#ff6b6b"
        elif name in connected_names:
            penwidth = "3"
            border_color = "#ff6b6b"
        else:
            penwidth = "1"
            border_color = "#333333"
        dot.node(name, name, fillcolor=color, penwidth=penwidth, color=border_color)
    for source, target, weight in edges:
        if source_name and connected_names:
            if (source == source_name or source in connected_names) and (target == source_name or target in connected_names):
                dot.edge(source, target, label=f"{weight}%", color="#ff6b6b", penwidth="2")
            else:
                dot.edge(source, target, label=f"{weight}%", color="#cccccc", penwidth="0.5")
        else:
            dot.edge(source, target, label=f"{weight}%", color="#888888")
    output_file = Path(output_path).with_suffix("")
    dot.render(str(output_file), cleanup=True)
    print(f"✓ Graph saved to {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate graph visualizations")
    parser.add_argument("csv_file", help="Path to the CSV file")
    parser.add_argument("-o", "--output", default="graph.png", help="Output PNG file")
    parser.add_argument("-n", "--node-id", type=int, help="Source node ID to highlight connections")
    parser.add_argument(
        "-d", "--direction", choices=["outgoing", "incoming"], default="outgoing",
        help="Direction for connected nodes"
    )
    parser.add_argument("--api-url", default="http://localhost:8000", help="API base URL")
    args = parser.parse_args()
    if not Path(args.csv_file).exists():
        print(f"Error: CSV file not found: {args.csv_file}", file=sys.stderr)
        sys.exit(1)
    nodes, name_to_id, edges = load_graph_from_csv(args.csv_file)
    connected_ids = None
    if args.node_id:
        try:
            connected_ids = fetch_connected_nodes(args.api_url, args.node_id, args.direction)
        except Exception as e:
            print(f"Warning: Could not fetch from API: {e}", file=sys.stderr)
            print("Generating graph without highlighting.", file=sys.stderr)
    draw_graph(nodes, name_to_id, edges, args.output, args.node_id, connected_ids, args.direction)


if __name__ == "__main__":
    main()
