from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class Node(SQLModel, table=True):
    """Database model for nodes in the graph."""

    __tablename__ = "nodes"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=255, description="Node identifier/name")
    node_type: str = Field(max_length=50, default="generic", description="Type of node (e.g., company, person)")
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class NodeRead(SQLModel):
    """Schema for reading a node."""

    id: int
    name: str
    node_type: str
    weight: float | None = None


class Edge(SQLModel, table=True):
    """Database model for edges (connections) between nodes."""

    __tablename__ = "edges"

    id: int | None = Field(default=None, primary_key=True)
    source_node_id: int = Field(foreign_key="nodes.id", description="Origin node")
    target_node_id: int = Field(foreign_key="nodes.id", description="Destination node")
    weight: float = Field(default=1.0, description="Edge weight (e.g., ownership percentage)")
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ConnectedNodesResponse(SQLModel):
    """Response schema for connected nodes query."""

    source_node_id: int
    connected_nodes: list[NodeRead]
    total_count: int
