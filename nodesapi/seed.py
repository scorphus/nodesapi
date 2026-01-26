"""
Seed script to populate the database from a CSV adjacency matrix.

CSV format:
- Column A, rows 2+: source node names
- Column B, rows 2+: node type (arbitrary string)
- Row 1, columns C+: target node names
- Cell values (columns C+): edge weight (empty = no edge)

Example:
    ,type,Company A,Company B,Company C
    Person X,person,60,40,
    Person Y,person,,35,
    Company A,company,,,100

This creates edges: Person X → Company A (60%), Person X → Company B (40%), etc.
"""

import argparse
import csv
from pathlib import Path

from sqlalchemy import text
from sqlmodel import Session

from nodesapi.database import engine
from nodesapi.graph import Node

BATCH_SIZE = 10000


def _create_edges(
    session: Session,
    rows: list[list[str]],
    targets: list[str],
    node_map: dict[str, Node],
) -> int:
    """Create edges from the adjacency matrix rows using bulk insert."""
    edge_data: list[dict] = []
    for row_idx, row in enumerate(rows[1:], start=1):
        if len(row) < 2 or not row[0].strip():
            continue
        source_name = row[0].strip()
        source_node = node_map.get(source_name)
        if not source_node or source_node.id is None:
            continue
        for col_idx, cell in enumerate(row[2:], start=0):
            if col_idx >= len(targets):
                break
            if not (cell := cell.strip()):
                continue
            try:
                weight = float(cell)
            except ValueError:
                print(f"Warning: Invalid weight '{cell}' at row {row_idx + 1}, skipping")
                continue
            target_name = targets[col_idx]
            target_node = node_map.get(target_name)
            if not target_node or target_node.id is None:
                continue
            edge_data.append(
                {
                    "source_node_id": source_node.id,
                    "target_node_id": target_node.id,
                    "weight": weight,
                }
            )
    if not edge_data:
        return 0
    for i in range(0, len(edge_data), BATCH_SIZE):
        batch = edge_data[i : i + BATCH_SIZE]
        session.exec(
            text(
                "INSERT INTO edges (source_node_id, target_node_id, weight) VALUES "
                + ", ".join(f"({e['source_node_id']}, {e['target_node_id']}, {e['weight']})" for e in batch)
            )
        )
    return len(edge_data)


def load_from_csv(session: Session, csv_path: Path) -> tuple[int, int]:
    """
    Load nodes and edges from a CSV adjacency matrix.

    Returns:
        Tuple of (nodes_created, edges_created)
    """
    with open(csv_path) as f:
        reader = csv.reader(f)
        rows = list(reader)

    if len(rows) < 2:
        raise ValueError("CSV must have at least a header row and one data row")

    # First row's columns C+ are target nodes
    targets = [name.strip() for name in rows[0][2:] if name.strip()]

    # Collect all nodes with their types (column A: name, column B: type)
    node_map: dict[str, Node] = {}
    for row in rows[1:]:
        if len(row) < 2 or not row[0].strip():
            continue
        name = row[0].strip()
        node_type = row[1].strip() if len(row) > 1 else "unknown"
        if name not in node_map:
            node_map[name] = Node(name=name, node_type=node_type)

    # Create nodes for targets in header (if not already created)
    for name in targets:
        if name not in node_map:
            node_map[name] = Node(name=name, node_type="unknown")

    # Add all nodes to session
    for node in node_map.values():
        session.add(node)
    session.commit()

    # Refresh to get IDs
    for node in node_map.values():
        session.refresh(node)

    edges_created = _create_edges(session, rows, targets, node_map)
    session.commit()
    return len(node_map), edges_created


def clear_data(session: Session) -> None:
    """Clear all existing data and reset auto-increment."""
    session.exec(text("SET FOREIGN_KEY_CHECKS = 0"))
    session.exec(text("TRUNCATE TABLE edges"))
    session.exec(text("TRUNCATE TABLE nodes"))
    session.exec(text("SET FOREIGN_KEY_CHECKS = 1"))
    session.commit()
    print("✓ Existing data cleared")


def main() -> None:
    """Main entry point for seeding."""
    parser = argparse.ArgumentParser(
        description="Seed the database from a CSV adjacency matrix.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
CSV format:
  Column A: node name
  Column B: node type
  Row 1, C+: target nodes
  Cells C+: edge weight (empty = no edge)

Examples:
  python -m nodesapi.seed path/to/file.csv
  python -m nodesapi.seed path/to/file.csv --force
  python -m nodesapi.seed --clear
        """,
    )
    parser.add_argument(
        "csv_file",
        nargs="?",
        type=Path,
        help="CSV file with adjacency matrix",
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="clear existing data before seeding",
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="clear all data and exit",
    )

    args = parser.parse_args()

    if args.clear:
        with Session(engine) as session:
            clear_data(session)
        return

    if args.csv_file is None:
        parser.error("csv_file is required unless using --clear")

    if not args.csv_file.exists():
        parser.error(f"file not found: {args.csv_file}")

    with Session(engine) as session:
        if args.force:
            clear_data(session)

        nodes, edges = load_from_csv(session, args.csv_file)

        print(f"✓ Seed data loaded from {args.csv_file}")
        print(f"  - Created {nodes} nodes")
        print(f"  - Created {edges} edges")


if __name__ == "__main__":
    main()
