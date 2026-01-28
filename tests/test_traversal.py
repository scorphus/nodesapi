"""Tests for graph traversal."""

import pytest

from nodesapi.graph import Edge, Node
from nodesapi.traversal import Direction, WeightAgg, get_connected_nodes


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

    @pytest.fixture
    def weighted_chain(self, session):
        """Create A --(10)--> B --(5)--> C."""
        a = Node(name="A", node_type="test")
        b = Node(name="B", node_type="test")
        c = Node(name="C", node_type="test")
        session.add_all([a, b, c])
        session.commit()
        for n in [a, b, c]:
            session.refresh(n)
        session.add(Edge(source_node_id=a.id, target_node_id=b.id, weight=10.0))
        session.add(Edge(source_node_id=b.id, target_node_id=c.id, weight=5.0))
        session.commit()
        return {"a": a, "b": b, "c": c}

    def test_weight_agg_sum(self, session, weighted_chain):
        """Test sum aggregation returns path weight sum."""
        nodes = get_connected_nodes(session, weighted_chain["a"].id, weight_agg=WeightAgg.sum)
        weights = {n.name: n.weight for n in nodes}
        assert weights["B"] == 10.0  # direct: 10
        assert weights["C"] == 15.0  # path: 10 + 5

    def test_weight_agg_product(self, session, weighted_chain):
        """Test product aggregation returns path weight product."""
        nodes = get_connected_nodes(session, weighted_chain["a"].id, weight_agg=WeightAgg.product)
        weights = {n.name: n.weight for n in nodes}
        assert weights["B"] == 10.0  # direct: 10
        assert weights["C"] == 50.0  # path: 10 * 5
