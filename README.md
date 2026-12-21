# Lab Notes

A notes app for recording what you ran, what broke and what fixed it. In the mid-term it was a single FastAPI
container that rendered its own HTML, deployed on EC2 behind an Application Load Balancer and an Auto Scaling
Group. For the final it is split into three tiers (nginx frontend, FastAPI backend, Postgres database), run with
Docker Compose, built and deployed by GitHub Actions, and deployed to Kubernetes from Docker Hub.

## Architecture

```
browser --> frontend (nginx :80) --/api/*--> backend (FastAPI :8000) --> database (Postgres 16 :5432)
```

nginx serves the static page and proxies `/api/` to the service named `backend`. That name resolves on the
Compose network and through Kubernetes Service DNS, so one image works in both, with no CORS.

| Path | What |
|---|---|
| `frontend/` | `index.html`, `app.js`, nginx config, Dockerfile |
| `backend/` | FastAPI API (`/api/health`, `/api/notes` list/add/delete), pytest tests, Dockerfile |
| `database/` | Postgres 16 Dockerfile and `init.sql` (schema + 3 seed notes) |
| `docker-compose.yml` | All three services on `labnotes-net`, named volume `pgdata` |
| `k8s/` | Namespace, Secret, PVC, Deployments and Services (frontend on NodePort 30080) |
| `selenium/` | 5 browser tests |
| `.github/workflows/ci.yml` | Build, test, push to Docker Hub, deploy to kind, Selenium against the cluster |
| `setup-docker.sh` | Mid-term: installs Docker on the Ubuntu EC2 instances |

## Run locally

```bash
cp .env.example .env
docker compose up -d --build
open http://localhost:8080
```

## Tests

```bash
python3.11 -m venv .venv && .venv/bin/pip install -r backend/requirements-dev.txt -r selenium/requirements.txt
docker run -d --name ln-testdb -e POSTGRES_USER=notes -e POSTGRES_PASSWORD=notes -e POSTGRES_DB=notes -p 5433:5432 mdanishjawad/labnotes-database:v1
cd backend && DATABASE_URL=postgresql://notes:notes@localhost:5433/notes ../.venv/bin/pytest -v tests && cd ..
APP_URL=http://localhost:8080 .venv/bin/pytest -v selenium/
```

## Kubernetes (minikube on Docker)

```bash
minikube start -p labnotes --driver=docker
for f in k8s/*.yaml; do sed "s/__DOCKERHUB_USER__/mdanishjawad/; s/__TAG__/v1/" $f; echo ---; done | kubectl apply -f -
kubectl get pods,svc -n labnotes
kubectl -n labnotes port-forward --address 0.0.0.0 svc/frontend 30080:80   # then http://<your-LAN-IP>:30080
```

## CI/CD

Runs on every push and pull request to `main`. Pull requests run build and tests only. Pushes also publish
`mdanishjawad/labnotes-{frontend,backend,database}:<commit-sha>` and `:latest`, deploy them to a throwaway kind
cluster on the runner and run the Selenium suite against it. Needs repo secrets `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`.

## Known limitations

- One Postgres pod on a ReadWriteOnce volume: no replication or backups. A StatefulSet with backups, or a managed
  database such as Amazon RDS, is the next step. (The mid-term had the same limit: each EC2 instance ran its own Postgres.)
- The Kubernetes Secret holds lab credentials in git; a real setup would create it outside the repository.
- The CI deploy targets a temporary kind cluster, because a GitHub runner cannot reach a laptop cluster.
