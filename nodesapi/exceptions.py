class NodeNotFoundError(Exception):
    """Raised when a node is not found."""

    def __init__(self, node_id: int):
        self.node_id = node_id
        super().__init__(f"Node with id {node_id} not found")
