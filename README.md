# nodesapi

A FastAPI service for traversing directed graphs. Given a node, returns all reachable nodes via a single recursive database query.

## Quick Start

```bash
# Install dependencies and start MySQL
uv sync --all-extras  # make dev
docker compose up -d  # make up

# Run migrations and seed
uv run alembic upgrade head  # make migrate
uv run python -m nodesapi.seed extras/sample_28_nodes.csv --force

# Start the server (dev mode)
uv run uvicorn nodesapi.main:app --reload

# Query connected nodes
curl localhost:8000/api/v1/nodes/1/connected | jq
```

## API

| Method | Endpoint                                          | Description                            |
| ------ | ------------------------------------------------- | -------------------------------------- |
| GET    | `/health`                                         | Health check                           |
| GET    | `/api/v1/nodes/{id}/connected`                    | Get all reachable nodes                |
| GET    | `/api/v1/nodes/{id}/connected?direction=incoming` | Get all nodes that can reach this node |
| GET    | `/api/v1/nodes/{id}/connected?weight_agg=sum`     | Include aggregated edge weights        |

#### Weight Aggregation

The `weight_agg` parameter controls how edge weights are accumulated along paths:

| Value     | Accumulation | Final     | Use case                        |
| --------- | ------------ | --------- | ------------------------------- |
| `none`    | -            | -         | No weights (default, fastest)   |
| `sum`     | a + b        | MIN       | Distance, cost, time            |
| `product` | a × b        | MAX       | Ownership %, probability        |
| `min`     | min(a, b)    | MAX       | Bandwidth, bridge clearance     |
| `max`     | max(a, b)    | MIN       | Security clearance, max load    |

### Example Response

```json
{
  "source_node_id": 1,
  "connected_nodes": [
    { "id": 2, "name": "Holding X", "node_type": "company" },
    { "id": 3, "name": "Company Y", "node_type": "company" }
  ],
  "total_count": 2
}
```

## Seeding Data

The seed script loads graph data from a CSV adjacency matrix:

```bash
uv run python -m nodesapi.seed path/to/file.csv         # Load data
uv run python -m nodesapi.seed path/to/file.csv --force # Clear and reload
uv run python -m nodesapi.seed --clear                  # Clear all data
```

### CSV Format

```csv
,type,Node A,Node B,Node C
Node X,node,60,40,
Node Y,node,,35,
Node A,node,,,100
```

- **Column A**: Node name
- **Column B**: Node type (arbitrary string)
- **Row 1, C+**: Target nodes
- **Cells**: Edge weight (empty = no edge)

## Verifying Connectivity

Seed test data and verify the query results:

```bash
# Seed test data (28 nodes)
uv run python -m nodesapi.seed extras/sample_28_nodes.csv --force

# Verify John Smith (1) reaches 11 nodes (outgoing)
curl -s localhost:8000/api/v1/nodes/1/connected | jq '.total_count, .connected_nodes[].name'

# Verify Media Group (23) is reachable by 4 entities (incoming)
curl -s "localhost:8000/api/v1/nodes/23/connected?direction=incoming" | jq '.total_count, .connected_nodes[].name'
```

## Architecture

```
nodesapi/
├── main.py         # FastAPI app + endpoint
├── config.py       # Settings (pydantic-settings)
├── database.py     # Database engine/session
├── graph.py        # SQLModel models + schemas
├── traversal.py    # Recursive CTE query
├── seed.py         # CSV data loader
└── exceptions.py   # Custom exceptions
alembic/
└── versions/       # Database migrations
```

### Design Decisions

1. **Single endpoint**: The challenge requires `GET /nodes/{id}/connected`. No CRUD endpoints—data is loaded via seed script.

2. **Single database query**: Graph traversal, node existence check, and result fetching all in one recursive CTE query.

3. **Cycle handling**: Uses `UNION` in recursive CTE which automatically deduplicates and prevents re-exploration.

4. **CSV seeding**: Adjacency matrix format makes it easy to define and modify test data.

5. **Alembic migrations**: Schema changes are versioned and applied on container startup.

6. **Proper error handling**: 404 for missing nodes, 503 for database errors, with server-side logging.

### Trade-offs

| Decision          | Trade-off                                       |
| ----------------- | ----------------------------------------------- |
| No CRUD endpoints | Data managed via seed script only               |
| SQLite for tests  | Requires SQLite 3.8.3+ (WITH RECURSIVE support) |

## Development

```bash
make dev       # Install dependencies
make check     # Run lint + typecheck + tests
make fmt       # Format code
make migrate   # Run migrations
make up        # Start Docker stack
make down      # Stop Docker stack
```

## Tech Stack

- **Framework**: FastAPI
- **ORM**: SQLModel
- **Database**: MySQL 8.0+
- **Migrations**: Alembic
- **Package Manager**: uv
- **Linting**: ruff
- **Type Checking**: ty
- **Testing**: pytest

## Sample Data Files

Sample CSVs are in `extras/` for testing different graph structures:

| Graph          | Nodes | Edges  | Depth | Time  |
| -------------- | ----- | ------ | ----- | ----- |
| Complete K₁₀   | 10    | 90     | 1     | 30ms  |
| Complete K₁₀₀₀ | 1000  | 999000 | 1     | 548ms |
| Cycle          | 20    | 20     | 19    | 22ms  |
| Chain          | 1000  | 999    | 999   | 124ms |
| Tree Depth 9   | 1023  | 1022   | 9     | 143ms |
| Tree Depth 12  | 8191  | 8190   | 12    | 805ms |
| Grid 50×50     | 2500  | 4900   | 98    | 254ms |
| Grid 100×100   | 10000 | 19800  | 198   | 960ms |
