"""Tests for graph models."""

from nodesapi.graph import ConnectedNodesResponse, Edge, Node


class TestNodeModels:
    """Tests for Node models."""

    def test_node_defaults(self):
        """Test creating a node with defaults."""
        node = Node(name="Test Node")
        assert node.name == "Test Node"
        assert node.node_type == "generic"

    def test_node_with_type(self):
        """Test creating a node with a specific type."""
        node = Node(name="ACME Corp", node_type="company")
        assert node.name == "ACME Corp"
        assert node.node_type == "company"


class TestEdgeModels:
    """Tests for Edge models."""

    def test_edge_defaults(self):
        """Test creating an edge with defaults."""
        edge = Edge(source_node_id=1, target_node_id=2)
        assert edge.source_node_id == 1
        assert edge.target_node_id == 2
        assert edge.weight == 1.0

    def test_edge_with_weight(self):
        """Test creating an edge with weight."""
        edge = Edge(source_node_id=1, target_node_id=2, weight=51.0)
        assert edge.weight == 51.0


class TestResponseModels:
    """Tests for response models."""

    def test_connected_nodes_response(self):
        """Test ConnectedNodesResponse structure."""
        response = ConnectedNodesResponse(
            source_node_id=1,
            connected_nodes=[],
            total_count=0,
        )
        assert response.source_node_id == 1
        assert response.connected_nodes == []
        assert response.total_count == 0
