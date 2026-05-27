# Apiux Match

Motor de recomendación crediticia de Apiux Bank. Un cuestionario breve (RUT, monto, propósito) y el sistema devuelve **máximo dos** productos financieros con probabilidad de aprobación, costo total, cuota mensual y explicación clara.

- **Backend:** Python 3.11 + FastAPI (port 8000)
- **Mock Services:** Simulan los tres sistemas legacy — clientes, evaluación crediticia, solicitudes (port 8001)
- **Frontend:** React 18 + Vite servido con Nginx (port 3000)
- **Base de datos:** Cloud Firestore (modo Nativo) – opcional, se usa un catálogo mock local por defecto
- **Despliegue local:** Docker Compose

---

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) 24+
- [Docker Compose](https://docs.docker.com/compose/install/) 2.27+
- (Optional) [jq](https://stedolan.github.io/jq/) – used by `run.sh` for health checks

---

## Quick Start

```bash
git clone <repo-url> apiux-match
cd apiux-match
./run.sh
```

The script will:
1. Check that Docker is running
2. Copy `.env.example` → `.env` (if `.env` missing)
3. Build all images and start the three services
4. Wait until every service reports healthy
5. Print the access URLs

Access the application at **[http://localhost:3000](http://localhost:3000)**.

---

## Services

| Service       | Port (host) | Internal URL         | Healthcheck Endpoint            |
|---------------|-------------|----------------------|---------------------------------|
| `frontend`    | 3000 → 80   | http://localhost:3000| `GET http://localhost:80`       |
| `backend`     | 8000        | `http://backend:8000`| `GET /health`                   |
| `mock-services`| 8001        | `http://mock-services:8001`| `GET /health`              |

---

## API Endpoints

### Backend (`http://localhost:8000`)

| Method | Path              | Description                                     |
|--------|-------------------|-------------------------------------------------|
| `POST` | `/recommendation` | Obtener recomendaciones crediticias              |
| `GET`  | `/productos`      | Listar todo el catálogo de productos             |
| `GET`  | `/health`         | Healthcheck del servicio                         |

**Example request:**

```bash
curl -X POST http://localhost:8000/recommendation \
  -H 'Content-Type: application/json' \
  -d '{"rut":"12345678-9","monto":5000000,"proposito":"consumo"}'
```

**Successful response (200)** returns 2 items in `recomendaciones`.

---

## Environment Variables

All variables are defined in `.env.example` (copied to `.env` automatically).

| Variable                | Description                                 | Default                           |
|-------------------------|---------------------------------------------|-----------------------------------|
| `MOCK_CLIENTES_URL`     | URL del mock de clientes                    | `http://mock-services:8001`       |
| `MOCK_EVALUACION_URL`   | URL del mock de evaluación                  | `http://mock-services:8001`       |
| `MOCK_SOLICITUDES_URL`  | URL del mock de solicitudes                 | `http://mock-services:8001`       |
| `FIRESTORE_PROJECT_ID`  | ID del proyecto GCP para Firestore          | `apiux-match-dev`                 |
| `FIRESTORE_ENABLED`     | `true` para usar Firestore, `false` para mock| `false`                          |
| `ALLOWED_ORIGINS`       | Comma-separated CORS origins                | `http://localhost:3000`           |

---

## Seeding Firestore

If `FIRESTORE_ENABLED=true` and you have valid GCP credentials, seed the product catalog:

```bash
docker compose exec backend python app/seed_firestore.py
```

> ⚠️ Requires a Firestore database in Native mode and a service account with `datastore.owner` role.

---

## Architecture Overview

1. **User** fills in RUT, monto, and propósito in the React frontend.  
2. **Frontend** sends `POST /recommendation` to the backend.  
3. **Backend** calls mock Clientes (`GET /clientes/{rut}`) and mock Evaluación (`GET /evaluacion/{rut}`).  
4. **Backend** loads the product catalog (Firestore or local mock).  
5. **Backend** runs the matching engine to select the top 2 products.  
6. **Backend** creates a solicitud via mock Solicitudes (`POST /solicitudes`).  
7. **Backend** returns the `RecommendationResponse` to the frontend.  
8. **Frontend** displays the two recommendation cards with probability, monthly instalment, total cost, and explanation.

---

## Local Development

```bash
# Start only the backend and mocks
docker compose up backend mock-services --build

# Run backend tests (inside container)
docker compose exec backend pytest tests/
```

---

## Compliance

- **Ley 19.628 (Chile)** – Protection of personal data; no real customer data is used in the MVP.  
- **CMF transparency** – Every recommendation includes a clear, human-readable explanation of the decision.

---

## License

Proprietary – Apiux Bank. All rights reserved.
