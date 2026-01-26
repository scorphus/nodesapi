import logging

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session

from nodesapi.config import settings
from nodesapi.database import get_session
from nodesapi.exceptions import NodeNotFoundError
from nodesapi.graph import ConnectedNodesResponse
from nodesapi.traversal import Direction, get_connected_nodes

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Graph Navigator Service",
    description="A production-ready service for managing and traversing directed graphs",
    version="0.1.0",
)


@app.exception_handler(SQLAlchemyError)
def handle_database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    logger.error("Database error while handling %s %s", request.method, request.url.path, exc_info=exc)
    return JSONResponse(status_code=503, content={"detail": "Service unavailable"})


@app.get("/health")
def health_check(session: Session = Depends(get_session)) -> JSONResponse:
    """Health check endpoint with database connectivity test."""
    try:
        session.execute(text("SELECT 1"))
        return JSONResponse(content={"status": "healthy"})
    except SQLAlchemyError:
        logger.exception("Health check failed: database unreachable")
        return JSONResponse(status_code=503, content={"status": "unhealthy"})


@app.get(
    f"{settings.api_prefix}/nodes/{{node_id}}/connected",
    response_model=ConnectedNodesResponse,
)
def get_connected(
    node_id: int,
    direction: Direction = Direction.outgoing,
    session: Session = Depends(get_session),
) -> dict:
    """
    Get all nodes connected to the given node.

    Performs a recursive traversal of the directed graph starting from the
    specified node.

    Args:
        node_id: Starting node ID
        direction: "outgoing" (default) = nodes this node reaches;
                   "incoming" = nodes that reach this node
    """
    try:
        nodes = get_connected_nodes(session, node_id, direction)
    except NodeNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return {
        "source_node_id": node_id,
        "connected_nodes": nodes,
        "total_count": len(nodes),
    }
