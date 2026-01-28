"""Tests for graph traversal."""

import pytest

from nodesapi.exceptions import NodeNotFoundError
from nodesapi.graph import Edge, Node
from nodesapi.traversal import Direction, get_connected_nodes


class TestDirection:
    """Tests for Direction enum."""

    def test_values(self):
        assert Direction.outgoing == "outgoing"
        assert Direction.incoming == "incoming"


class TestGetConnectedNodes:
    """Tests for get_connected_nodes function."""

    @pytest.fixture
    def diamond_graph(self, session):
        """Create a diamond: A -> B -> D, A -> C -> D."""
        a = Node(name="A", node_type="test")
        b = Node(name="B", node_type="test")
        c = Node(name="C", node_type="test")
        d = Node(name="D", node_type="test")
        session.add_all([a, b, c, d])
        session.commit()
        for n in [a, b, c, d]:
            session.refresh(n)
        session.add(Edge(source_node_id=a.id, target_node_id=b.id, weight=1.0))
        session.add(Edge(source_node_id=a.id, target_node_id=c.id, weight=1.0))
        session.add(Edge(source_node_id=b.id, target_node_id=d.id, weight=1.0))
        session.add(Edge(source_node_id=c.id, target_node_id=d.id, weight=1.0))
        session.commit()
        return {"a": a, "b": b, "c": c, "d": d}

    def test_diamond_no_duplicates(self, session, diamond_graph):
        """Test multiple paths to same node returns no duplicates."""
        nodes = get_connected_nodes(session, diamond_graph["a"].id)
        names = [n.name for n in nodes]
        assert len(names) == 3
        assert set(names) == {"B", "C", "D"}

    def test_incoming_direction(self, session, diamond_graph):
        """Test incoming traversal finds all predecessors."""
        nodes = get_connected_nodes(session, diamond_graph["d"].id, Direction.incoming)
        names = {n.name for n in nodes}
        assert names == {"A", "B", "C"}


class TestSentinelRowPattern:
    """Tests for sentinel row pattern that distinguishes 404 from empty results."""

    def test_nonexistent_node_raises_error(self, session):
        """Node doesn't exist → raises NodeNotFoundError."""
        with pytest.raises(NodeNotFoundError):
            get_connected_nodes(session, 99999)

    def test_isolated_node_returns_empty_list(self, session):
        """Node exists but has no connections → returns empty list."""
        node = Node(name="Isolated", node_type="test")
        session.add(node)
        session.commit()
        session.refresh(node)
        assert node.id is not None
        result = get_connected_nodes(session, node.id)
        assert result == []

    def test_isolated_node_incoming_returns_empty_list(self, session):
        """Node exists but has no incoming connections → returns empty list."""
        node = Node(name="Isolated", node_type="test")
        session.add(node)
        session.commit()
        session.refresh(node)
        assert node.id is not None
        result = get_connected_nodes(session, node.id, Direction.incoming)
        assert result == []
