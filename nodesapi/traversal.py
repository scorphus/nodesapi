from enum import Enum

from sqlalchemy import text
from sqlmodel import Session

from nodesapi.exceptions import NodeNotFoundError
from nodesapi.graph import Node


class Direction(str, Enum):
    outgoing = "outgoing"
    incoming = "incoming"


def get_connected_nodes(session: Session, node_id: int, direction: Direction = Direction.outgoing) -> list[Node]:
    """
    Get all nodes reachable from the given node using a single recursive query.

    Uses a recursive CTE (Common Table Expression) to traverse the graph
    and find all connected nodes. Cycles are handled automatically by UNION
    which deduplicates results and prevents re-exploration.

    Args:
        session: Database session
        node_id: Starting node ID
        direction: Traverse outgoing edges (default) or incoming edges

    Returns:
        List of all reachable Node objects (excluding the starting node)

    Raises:
        NodeNotFoundError: If the starting node doesn't exist
    """
    # For outgoing: source → target (who does this node reach?)
    # For incoming: target → source (who reaches this node?)
    if direction == Direction.outgoing:
        from_col, to_col = "source_node_id", "target_node_id"
    else:
        from_col, to_col = "target_node_id", "source_node_id"

    # Single query: recursive CTE with UNION for automatic cycle handling
    # UNION deduplicates, so nodes already reached won't be re-explored
    # Returns: NULL row if node doesn't exist, empty if no connections, N rows otherwise
    query = text(f"""
        WITH RECURSIVE
        start_node AS (
            SELECT id FROM nodes WHERE id = :start_node
        ),
        reachable AS (
            -- Base case: direct connections from the starting node
            SELECT e.{to_col} AS node_id
            FROM edges e
            WHERE e.{from_col} = :start_node
              AND EXISTS (SELECT 1 FROM start_node)

            UNION

            -- Recursive case: follow edges from already-reached nodes
            -- UNION automatically prevents cycles by deduplicating
            SELECT e.{to_col}
            FROM edges e
            INNER JOIN reachable r ON e.{from_col} = r.node_id
        )
        SELECT n.id, n.name, n.node_type
        FROM nodes n
        WHERE n.id IN (SELECT node_id FROM reachable)
          AND n.id != :start_node
          AND EXISTS (SELECT 1 FROM start_node)
        UNION ALL
        SELECT NULL, NULL, NULL
        WHERE NOT EXISTS (SELECT 1 FROM start_node)
    """)

    result = session.exec(query, params={"start_node": node_id})
    first = next(result, None)

    if first is None:
        return []  # Node exists, no connections
    if first.id is None:
        raise NodeNotFoundError(node_id)  # Node doesn't exist

    # Node exists with connections - build single list
    nodes = [Node(id=first.id, name=first.name, node_type=first.node_type)]
    nodes.extend(Node(id=r.id, name=r.name, node_type=r.node_type) for r in result)
    return nodes
