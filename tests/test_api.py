"""Tests for API endpoints."""

import pytest
from fastapi import status
from sqlalchemy.exc import OperationalError

from nodesapi.graph import Edge, Node


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_check(self, client):
        """Test health endpoint returns healthy status."""
        response = client.get("/health")
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"status": "healthy"}


class TestConnectedEndpoint:
    """Tests for graph traversal endpoint."""

    @pytest.fixture
    def simple_chain(self, session):
        """Create a simple chain: A -> B -> C."""
        a = Node(name="A", node_type="company")
        b = Node(name="B", node_type="company")
        c = Node(name="C", node_type="company")
        session.add_all([a, b, c])
        session.commit()
        session.refresh(a)
        session.refresh(b)
        session.refresh(c)

        session.add(Edge(source_node_id=a.id, target_node_id=b.id, weight=100.0))
        session.add(Edge(source_node_id=b.id, target_node_id=c.id, weight=100.0))
        session.commit()

        return {"a": a, "b": b, "c": c}

    @pytest.fixture
    def graph_with_cycle(self, session):
        """Create a graph with a cycle: A -> B -> C -> A."""
        a = Node(name="A", node_type="company")
        b = Node(name="B", node_type="company")
        c = Node(name="C", node_type="company")
        session.add_all([a, b, c])
        session.commit()
        session.refresh(a)
        session.refresh(b)
        session.refresh(c)

        session.add(Edge(source_node_id=a.id, target_node_id=b.id, weight=100.0))
        session.add(Edge(source_node_id=b.id, target_node_id=c.id, weight=100.0))
        session.add(Edge(source_node_id=c.id, target_node_id=a.id, weight=100.0))
        session.commit()

        return {"a": a, "b": b, "c": c}

    @pytest.fixture
    def isolated_node(self, session):
        """Create an isolated node with no edges."""
        node = Node(name="Isolated", node_type="person")
        session.add(node)
        session.commit()
        session.refresh(node)
        return node

    def test_connected_simple_chain(self, client, simple_chain):
        """Test finding connected nodes in a simple chain."""
        a = simple_chain["a"]

        response = client.get(f"/api/v1/nodes/{a.id}/connected")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["source_node_id"] == a.id
        assert data["total_count"] == 2
        connected_names = {n["name"] for n in data["connected_nodes"]}
        assert connected_names == {"B", "C"}

    def test_connected_handles_cycle(self, client, graph_with_cycle):
        """Test traversal handles cycles without infinite loop."""
        a = graph_with_cycle["a"]

        response = client.get(f"/api/v1/nodes/{a.id}/connected")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total_count"] == 2
        connected_names = {n["name"] for n in data["connected_nodes"]}
        assert connected_names == {"B", "C"}

    def test_connected_no_outgoing(self, client, isolated_node):
        """Test node with no outgoing edges returns empty list."""
        response = client.get(f"/api/v1/nodes/{isolated_node.id}/connected")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["source_node_id"] == isolated_node.id
        assert data["connected_nodes"] == []
        assert data["total_count"] == 0

    def test_connected_not_found(self, client):
        """Test connected endpoint with non-existent node returns 404."""
        response = client.get("/api/v1/nodes/99999/connected")
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_connected_database_error(self, client, mocker):
        """Test database error returns 503 Service Unavailable."""
        mocker.patch(
            "nodesapi.main.get_connected_nodes",
            side_effect=OperationalError("connection failed", None, Exception()),
        )
        response = client.get("/api/v1/nodes/1/connected")
        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        assert response.json() == {"detail": "Service unavailable"}
