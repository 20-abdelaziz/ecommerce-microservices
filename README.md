# E-commerce Microservices

Four small FastAPI services that work together over REST, with a live order dashboard. Each service that stores data has its own SQLite database.

## Demo

<p align="center">
  <a href="docs/demo.mp4"><img src="docs/demo.webp" width="800" alt="Demo video"></a>
  <br><sub>Add products, fill a cart, place an order, pay for it and ship it. The services were run directly with Uvicorn for this recording. <a href="docs/demo.mp4">Watch the full-quality video</a></sub>
</p>

## Services

| Service | Port | What it does |
| --- | --- | --- |
| Catalog | 8001 | Create, read, update and delete products |
| Cart | 8002 | One cart per user |
| Order | 8003 | Turns a cart into an order, using prices from the catalog |
| Payment | 8004 | Marks an order as paid (simulated, no real payment) |
| Dashboard | 8080 | Shows orders and refreshes every 3 seconds |

## Run it

```bash
docker compose up --build
```

Then open http://localhost:8080 for the dashboard, or `/docs` on any service, such as http://localhost:8001/docs, to try its API.

Kubernetes manifests are in `k8s/base`, and `kind-config.yaml` sets up a local kind cluster.

This is a learning project: the APIs have no sign-in.
