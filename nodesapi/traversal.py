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
        SELECT n.id, n.name, n.node_type, (SELECT COUNT(*) FROM start_node) AS start_exists
        FROM nodes n
        WHERE n.id IN (SELECT node_id FROM reachable)
          AND n.id != :start_node
        UNION ALL
        SELECT NULL, NULL, NULL, (SELECT COUNT(*) FROM start_node)
        WHERE NOT EXISTS (SELECT 1 FROM reachable)
    """)

    result = session.execute(  # type: ignore[deprecated]
        query,
        {"start_node": node_id},
    )
    rows = list(result)

    # Check if starting node exists (start_exists will be 0 if not found)
    if not rows or rows[0].start_exists == 0:
        raise NodeNotFoundError(node_id)

    # Filter out the sentinel row (has NULL id) and build Node objects
    return [Node(id=row.id, name=row.name, node_type=row.node_type) for row in rows if row.id is not None]
