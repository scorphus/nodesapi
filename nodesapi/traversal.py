from enum import Enum

from sqlalchemy import text
from sqlmodel import Session

from nodesapi.exceptions import NodeNotFoundError
from nodesapi.graph import NodeRead


class Direction(str, Enum):
    outgoing = "outgoing"
    incoming = "incoming"


class WeightAgg(str, Enum):
    none = "none"
    sum = "sum"
    product = "product"
    min = "min"
    max = "max"


MAX_DEPTH = 100  # Cycle protection for weighted queries

# Weight accumulation per aggregation type
_WEIGHT_ACC = {
    WeightAgg.sum: "r.acc_weight + e.weight",
    WeightAgg.product: "r.acc_weight * e.weight",
    WeightAgg.min: "CASE WHEN r.acc_weight < e.weight THEN r.acc_weight ELSE e.weight END",
    WeightAgg.max: "CASE WHEN r.acc_weight > e.weight THEN r.acc_weight ELSE e.weight END",
}

# Final aggregation: pick "best" path to each node
_WEIGHT_FINAL = {
    WeightAgg.sum: "MIN",  # shortest path
    WeightAgg.product: "MAX",  # highest ownership
    WeightAgg.min: "MAX",  # best bottleneck
    WeightAgg.max: "MIN",  # safest ceiling
}


def get_connected_nodes(
    session: Session,
    node_id: int,
    direction: Direction = Direction.outgoing,
    weight_agg: WeightAgg = WeightAgg.none,
) -> list[NodeRead]:
    """
    Get all nodes reachable from the given node using a single recursive query.

    Args:
        session: Database session
        node_id: Starting node ID
        direction: Traverse outgoing edges (default) or incoming edges
        weight_agg: Weight aggregation (none, sum, product, min, max)

    Returns:
        List of reachable Node objects (with weight if weight_agg != none)

    Raises:
        NodeNotFoundError: If the starting node doesn't exist
    """
    if direction == Direction.outgoing:
        from_col, to_col = "source_node_id", "target_node_id"
    else:
        from_col, to_col = "target_node_id", "source_node_id"

    if weight_agg == WeightAgg.none:
        return _query_unweighted(session, node_id, from_col, to_col)
    return _query_weighted(session, node_id, from_col, to_col, weight_agg)


def _query_unweighted(session: Session, node_id: int, from_col: str, to_col: str) -> list[NodeRead]:
    """Fast unweighted traversal using UNION for automatic cycle handling."""
    query = text(f"""
        WITH RECURSIVE
        start_node AS (
            SELECT id FROM nodes WHERE id = :start_node
        ),
        reachable AS (
            SELECT e.{to_col} AS node_id
            FROM edges e
            WHERE e.{from_col} = :start_node
              AND EXISTS (SELECT 1 FROM start_node)

            UNION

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
    result = session.exec(query, params={"start_node": node_id})
    rows = list(result)
    if not rows or rows[0].start_exists == 0:
        raise NodeNotFoundError(node_id)
    return [NodeRead(id=row.id, name=row.name, node_type=row.node_type) for row in rows if row.id is not None]


def _query_weighted(
    session: Session, node_id: int, from_col: str, to_col: str, weight_agg: WeightAgg
) -> list[NodeRead]:
    """Weighted traversal with depth limit for cycle protection."""
    acc_expr = _WEIGHT_ACC[weight_agg]
    final_agg = _WEIGHT_FINAL[weight_agg]

    query = text(f"""
        WITH RECURSIVE
        start_node AS (
            SELECT id FROM nodes WHERE id = :start_node
        ),
        reachable AS (
            SELECT e.{to_col} AS node_id, e.weight AS acc_weight, 1 AS depth
            FROM edges e
            WHERE e.{from_col} = :start_node
              AND EXISTS (SELECT 1 FROM start_node)

            UNION ALL

            SELECT e.{to_col}, {acc_expr}, r.depth + 1
            FROM edges e
            INNER JOIN reachable r ON e.{from_col} = r.node_id
            WHERE r.depth < :max_depth
        )
        SELECT n.id, n.name, n.node_type, {final_agg}(r.acc_weight) AS weight,
               (SELECT COUNT(*) FROM start_node) AS start_exists
        FROM reachable r
        JOIN nodes n ON r.node_id = n.id
        WHERE n.id != :start_node
        GROUP BY n.id, n.name, n.node_type
        UNION ALL
        SELECT NULL, NULL, NULL, NULL, (SELECT COUNT(*) FROM start_node)
        WHERE NOT EXISTS (SELECT 1 FROM reachable)
    """)
    result = session.exec(query, params={"start_node": node_id, "max_depth": MAX_DEPTH})
    rows = list(result)
    if not rows or rows[0].start_exists == 0:
        raise NodeNotFoundError(node_id)
    return [
        NodeRead(id=row.id, name=row.name, node_type=row.node_type, weight=row.weight)
        for row in rows
        if row.id is not None
    ]
