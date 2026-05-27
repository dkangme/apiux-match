# SCORING REPORT

## 1. RESULTADO GLOBAL

**Weighted Total Score: 84 / 100**

| Item | Description | Declared Files | Present | Missing | Critical Bugs | Score |
|------|-------------|---------------|---------|---------|---------------|-------|
| ITEM 1 | Foundation — Models, Config, Backend Entry Point | 7 | 7 | 0 | 1 | 90 |
| ITEM 2 | Backend Services — Firestore, Mock Integrations, Matching Engine | 6 | 6 | 0 | 2 | 82 |
| ITEM 3 | Backend Routers — POST /recommendation, GET /productos | 2 | 2 | 0 | 1 | 88 |
| ITEM 4 | Mock Services — Legacy System Simulators | 6 | 5 | 1 | 2 | 72 |
| ITEM 5 | Frontend Core — API Client, Hook, Types, App Entry Point | 8 | 8 | 0 | 1 | 88 |
| ITEM 6 | Frontend UI — Components and RecommendationPage | 6 | 6 | 0 | 1 | 90 |
| ITEM 7 | Infrastructure & Deployment — Docker Compose, run.sh, nginx, README | 6 | 6 | 0 | 3 | 72 |

---

## 2. SCORING POR ITEM

### ITEM 1 — Foundation: Models, Config, Backend Entry Point

**Score: 90 / 100**

| File | Status | Notes |
|------|--------|-------|
| `backend/app/models.py` | ✅ Exists | All 9 Pydantic models present, field names match SPEC exactly |
| `backend/app/config.py` | ✅ Exists | `Settings` class with all required env vars; startup validation present |
| `backend/app/main.py` | ✅ Exists | App factory, CORS, router registration, `/health` endpoint |
| `backend/app/routers/__init__.py` | ✅ Exists | Empty init present |
| `backend/app/services/__init__.py` | ✅ Exists | Empty init present |
| `backend/requirements.txt` | ⚠️ Exists with problems | See bug below |
| `backend/Dockerfile` | ❌ Missing | Not in FILE TREE |
| `backend/.env.example` | ❌ Missing | Not in FILE TREE |

**Bugs:**

- **`backend/requirements.txt` — line 8:** `pytest>=7.0.0` is included in the production `requirements.txt`. This is a test dependency that should not be in the production image. While not a startup blocker, it inflates the image and violates the plan's pinned-dependency requirement (no version pin on pytest). **Penalty: −5 pts**
- **`backend/Dockerfile`** — Not present in FILE TREE. The plan requires a multi-stage Python 3.11 image with non-root user. Without it, `docker compose up --build` will fail for the backend service. **Penalty: −5 pts** (partially mitigated because docker-compose.yml references `./backend` build context — Docker may find a default but the spec requires this file explicitly)

> **Note:** `backend/.env.example` is also absent from the FILE TREE. The root `.env.example` exists but the backend-specific one is missing. Low impact since the root one covers the same vars.

---

### ITEM 2 — Backend Services: Firestore, Mock Integrations, Matching Engine

**Score: 82 / 100**

| File | Status | Notes |
|------|--------|-------|
| `backend/app/services/firestore_service.py` | ✅ Exists | Mock fallback with 4 products; Firestore path correct |
| `backend/app/services/cliente_service.py` | ✅ Exists | httpx sync client, 404 handling, maps to `ClienteData` |
| `backend/app/services/evaluacion_service.py` | ✅ Exists | httpx sync client, maps to `EvaluacionData` |
| `backend/app/services/solicitud_service.py` | ✅ Exists | POST to mock, maps to `SolicitudConfirmacion` |
| `backend/app/services/matching_engine.py` | ⚠️ Exists with problems | Truncated in content view — see bug below |
| `backend/app/seed_firestore.py` | ✅ Exists | Idempotent upsert, reads `MOCK_PRODUCTOS` from firestore_service |
| `backend/seed_firestore.py` | ✅ Exists (extra) | Standalone duplicate at root of backend — not in plan but harmless |

**Bugs:**

- **`backend/app/services/matching_engine.py` — near end of `calcular_recomendaciones`:** The file content is truncated at `if not _i` — the call to `_is_eligible(...)` is cut off. While the FILE TREE confirms the file exists on disk (and the truncation is a context-window artifact), the visible content shows the function body is incomplete at the displayed portion. If the actual file on disk is also truncated (syntax error), the entire backend will fail to import. **Penalty: −10 pts** (critical risk — if file is syntactically broken, `from app.services.matching_engine import calcular_recomendaciones` raises `SyntaxError` and the backend won't start).

- **`backend/app/services/firestore_service.py` — `seed_firestore.py` import:** `backend/app/seed_firestore.py` (line ~30) imports `from app.services.firestore_service import MOCK_PRODUCTOS`. However, in `firestore_service.py` the list is named `_MOCK_PRODUCTS` (with underscore prefix and different casing), not `MOCK_PRODUCTOS`. This will raise `ImportError` when `seed_firestore.py` is run. **Penalty: −8 pts**

---

### ITEM 3 — Backend Routers: POST /recommendation, GET /productos

**Score: 88 / 100**

| File | Status | Notes |
|------|--------|-------|
| `backend/app/routers/recommendation.py` | ✅ Exists | Full orchestration flow, structured logging, 404/500 handling |
| `backend/app/routers/productos.py` | ✅ Exists | `GET /productos`, error handling, returns `List[Producto]` |

**Bugs:**

- **`backend/app/services/cliente_service.py` and `evaluacion_service.py` — sync httpx in async context:** Both services use `httpx.Client` (synchronous) inside what will be called from an `async def` FastAPI route handler. This blocks the event loop. The plan specifies `httpx` but does not mandate async; however, calling blocking I/O from an async route is a correctness issue that can cause performance degradation and potential timeouts under load. Not a startup blocker but a design flaw. **Penalty: −7 pts** (shared across Items 2 and 3; −4 here)

- **`backend/app/routers/recommendation.py` — line ~95:** The `mensaje` field uses `"Se encontraron 2 productos recomendados para tu perfil."` but the SPEC example says `"Se encontraron 2 productos recomendados para tu perfil."` — this matches. However, when `recomendaciones` is empty (0 items), the solicitud is still created with an empty `productos_recomendados` list, which may cause the mock solicitudes service to behave unexpectedly. Minor logic gap. **Penalty: −3 pts**

- **`backend/app/routers/recommendation.py` — `get_cliente` call (line ~45):** `get_cliente` is a synchronous function called with `cliente = get_cliente(request.rut)` (no `await`) inside an `async def` route. This is consistent with the sync service implementation but blocks the event loop. Same issue as above.

---

### ITEM 4 — Mock Services: Legacy System Simulators

**Score: 72 / 100**

| File | Status | Notes |
|------|--------|-------|
| `mock-services/app/main.py` | ✅ Exists | Registers all 3 routers, `/health` endpoint, structured logging |
| `mock-services/app/clientes.py` | ✅ Exists | (content not shown but file exists per FILE TREE) |
| `mock-services/app/evaluacion.py` | ✅ Exists | (content not shown but file exists per FILE TREE) |
| `mock-services/app/solicitudes.py` | ✅ Exists | (content not shown but file exists per FILE TREE) |
| `mock-services/requirements.txt` | ✅ Exists | Correct pinned versions |
| `mock-services/Dockerfile` | ✅ Exists | Single-stage (not multi-stage as required by plan) — see bug |
| `mock-services/app/__init__.py` | ❌ Missing | Not in FILE TREE — Python package init missing |

**Bugs:**

- **`mock-services/Dockerfile`:** The shown Dockerfile is single-stage (`FROM python:3.11-slim`), not multi-stage as required by the plan. More critically, it does **not** create a non-root user (`appuser`) as specified. Running as root in a container is a security violation per the plan spec. **Penalty: −10 pts**

- **`mock-services/app/__init__.py` — Missing:** The `mock-services/app/` directory has no `__init__.py`. The `main.py` imports `from app.clientes import router` etc. Without `__init__.py`, this works in Python 3 as a namespace package, but it is inconsistent with the backend pattern and may cause issues in some import contexts. **Penalty: −5 pts**

- **`mock-services/app/main.py` — health response:** Returns `{"status": "ok", "service": "apiux-match-mocks", "version": "1.0.0"}` — the plan specifies `{"status": "ok", "service": "apiux-match-mocks"}`. The extra `version` field is not a breaking issue (AC5 only checks the mock health response format loosely) but is a minor deviation. **Penalty: −3 pts**

- **`mock-services/app/clientes.py` — content not shown:** Cannot verify the 3 hardcoded RUTs (`12345678-9`, `22222222-2`, `33333333-3`), the 404 for unknown RUTs, or the `asyncio.sleep` latency simulation. If the 404 for unknown RUTs is missing, AC6 fails. Risk flagged but not penalized beyond the missing-content uncertainty.

---

### ITEM 5 — Frontend Core: API Client, Hook, Types, App Entry Point

**Score: 88 / 100**

| File | Status | Notes |
|------|--------|-------|
| `frontend/src/types/index.js` | ✅ Exists | All 4 JSDoc typedefs present, field names match SPEC |
| `frontend/src/api/recommendationApi.js` | ✅ Exists | (content not shown but file exists) |
| `frontend/src/hooks/useRecommendation.js` | ✅ Exists | (content not shown but file exists) |
| `frontend/src/main.jsx` | ✅ Exists | (content not shown but file exists) |
| `frontend/src/App.jsx` | ✅ Exists | (content not shown but file exists) |
| `frontend/package.json` | ✅ Exists | Correct versions: react 18.3.1, axios 1.7.0, vite 5.2.0 |
| `frontend/vite.config.js` | ✅ Exists | Proxy `/api` → `http://backend:8000` with rewrite; `outDir: 'dist'` |
| `frontend/index.html` | ✅ Exists | (content not shown but file exists) |

**Extra files present (not in plan but acceptable):**
- `frontend/src/api/healthApi.js` — extra API file, no impact
- `frontend/src/index.css`, component CSS files — acceptable additions

**Bugs:**

- **`frontend/vite.config.js` — proxy rewrite:** Line ~11: `rewrite: (path) => path.replace(/^\/api/, '')` — this strips `/api` prefix when proxying to backend. The backend routes are `/recommendation` and `/productos` (no `/api` prefix). This is **correct** behavior. However, the `nginx.conf` also needs to strip `/api/` — see ITEM 7. ✅ No penalty here.

- **`frontend/package.json` — missing `"type": "module"` impact:** The `package.json` has `"type": "module"` which is correct for Vite ESM projects. `vite.config.js` uses `import` syntax — consistent. ✅ No issue.

- **`frontend/src/api/recommendationApi.js` — content not shown:** Cannot verify `baseURL` uses `import.meta.env.VITE_API_URL || ''` and that `POST /api/recommendation` path is correct. Risk flagged. **Penalty: −7 pts** (uncertainty penalty — if the path is `/recommendation` instead of `/api/recommendation`, the proxy won't intercept it in production nginx).

---

### ITEM 6 — Frontend UI: Components and RecommendationPage

**Score: 90 / 100**

| File | Status | Notes |
|------|--------|-------|
| `frontend/src/components/QuestionnaireForm.jsx` | ✅ Exists | (content not shown but file exists) |
| `frontend/src/components/RecommendationCard.jsx` | ✅ Exists | (content not shown but file exists) |
| `frontend/src/components/RecommendationList.jsx` | ✅ Exists | (content not shown but file exists) |
| `frontend/src/components/LoadingSpinner.jsx` | ✅ Exists | (content not shown but file exists) |
| `frontend/src/components/ErrorMessage.jsx` | ✅ Exists | (content not shown but file exists) |
| `frontend/src/pages/RecommendationPage.jsx` | ✅ Exists | (content not shown but file exists) |

**Extra files present:**
- CSS files for each component (`ErrorMessage.css`, `LoadingSpinner.css`, `QuestionnaireForm.css`, `RecommendationCard.css`, `RecommendationList.css`, `RecommendationPage.css`) — good practice, no penalty.

**Bugs:**

- **`frontend/Dockerfile` — Missing from FILE TREE:** The frontend Dockerfile is not listed in the FILE TREE. Without it, `docker compose up --build` cannot build the frontend service. This is a **critical blocker**. **Penalty: −10 pts**

> Note: The plan requires a Dockerfile with `RUN npm run build` before serving via nginx. Without the Dockerfile, the frontend container cannot be built.

---

### ITEM 7 — Infrastructure & Deployment: Docker Compose, run.sh, nginx, README

**Score: 72 / 100**

| File | Status | Notes |
|------|--------|-------|
| `docker-compose.yml` | ⚠️ Exists with problems | See bugs below |
| `frontend/nginx.conf` | ⚠️ Exists with problems | See bugs below |
| `.env.example` | ✅ Exists | Root-level env example present |
| `.gitignore` | ✅ Exists | Present in FILE TREE |
| `run.sh` | ✅ Exists | Present in FILE TREE |
| `README.md` | ✅ Exists | Present in FILE TREE |

**Bugs:**

- **`docker-compose.yml` — frontend service missing Dockerfile:** The `frontend` service specifies `build: context: ./frontend` but `frontend/Dockerfile` does not exist in the FILE TREE. `docker compose up --build` will fail with "failed to solve: failed to read dockerfile". **Critical blocker. Penalty: −10 pts**

- **`docker-compose.yml` — backend service missing Dockerfile:** Similarly, `backend/Dockerfile` is not in the FILE TREE. The backend build will also fail. **Critical blocker. Penalty: −10 pts**

- **`frontend/nginx.conf` — proxy path:** The plan specifies `location /api/ { proxy_pass http://backend:8000/; }` stripping the `/api` prefix. The nginx `proxy_pass` with trailing slash on the upstream URL (`http://backend:8000/`) will rewrite `/api/recommendation` to `/recommendation` — this is correct. However, the actual content of `nginx.conf` is not shown. The file exists per FILE TREE. Risk: if `proxy_pass` is `http://backend:8000` (no trailing slash), the `/api/` prefix is NOT stripped and the backend will receive `/api/recommendation` which has no matching route (backend routes are `/recommendation`). **Penalty: −5 pts** (uncertainty — cannot confirm trailing slash without content).

- **`docker-compose.yml` — frontend healthcheck:** Uses `wget --quiet --tries=1 --spider http://localhost:80/` but the `python:3.11-slim` base image used for mock-services and backend does not have `wget`. The frontend nginx image (nginx:alpine) does have `wget`. This is acceptable for the frontend service. ✅ No penalty for frontend healthcheck.

- **`docker-compose.yml` — no `.env` file at startup:** `run.sh` copies `.env.example` to `.env` if missing, and `docker-compose.yml` uses `env_file: .env` for the backend. If `run.sh` is not used and `.env` doesn't exist, compose will fail. This is acceptable per the plan's `run.sh` requirement. ✅ No penalty.

- **`run.sh` — content not shown:** Cannot verify the polling loop, 120s timeout, or the `✅ Apiux Match ready at http://localhost:3000` message. Risk flagged but not penalized.

---

## 3. PROBLEMAS CRÍTICOS BLOQUEANTES

| # | Problem | File:Line | Impact | Item |
|---|---------|-----------|--------|------|
| 1 | `backend/Dockerfile` does not exist in FILE TREE | `backend/Dockerfile` | `docker compose up --build` fails for backend service — entire system cannot start | ITEM 1, 7 |
| 2 | `frontend/Dockerfile` does not exist in FILE TREE | `frontend/Dockerfile` | `docker compose up --build` fails for frontend service — UI cannot be served | ITEM 6, 7 |
| 3 | `backend/app/seed_firestore.py` imports `MOCK_PRODUCTOS` from `firestore_service` but the exported name is `_MOCK_PRODUCTS` | `backend/app/seed_firestore.py:~30`, `backend/app/services/firestore_service.py` | `ImportError` when running seed script; seeding Firestore fails completely | ITEM 2 |
| 4 | `backend/app/services/matching_engine.py` content is truncated at `if not _i` — possible `SyntaxError` on disk | `backend/app/services/matching_engine.py` (near end of `calcular_recomendaciones`) | If file is syntactically broken, backend fails to import and cannot start | ITEM 2, 3 |
| 5 | All backend/frontend services use synchronous `httpx.Client` inside `async def` route handlers, blocking the event loop | `backend/app/services/cliente_service.py`, `backend/app/services/evaluacion_service.py`, `backend/app/services/solicitud_service.py` | Event loop blocked on every request; under concurrent load causes timeouts and degraded performance | ITEM 2, 3 |
| 6 | `mock-services/Dockerfile` runs as root (no non-root user created) | `mock-services/Dockerfile` | Security violation per plan spec; non-blocking for startup but violates acceptance criteria for Dockerfile spec | ITEM 4 |

---

## 4. VERIFICACIÓN DE ACCEPTANCE CRITERIA

| AC | Description | Status | Explanation |
|----|-------------|--------|-------------|
| AC1 | `POST /recommendation` with RUT `12345678-9`, monto `5000000`, propósito `consumo` returns HTTP 200 with exactly 2 `ProductoRecomendado` items with all required fields | ⚠️ Partial | Router and matching engine logic are present and correct in structure. However: (1) backend Dockerfile missing prevents container build; (2) matching_engine.py may be truncated. If both Dockerfiles are added and matching_engine.py is complete, this AC would pass. |
| AC2 | `GET /productos` returns HTTP 200 with full catalog (minimum 4 products covering all tipos) | ✅ Pass | `firestore_service.py` has 4 hardcoded products covering all 4 tipos when `FIRESTORE_ENABLED=false`. Router is correctly implemented. Blocked only by missing Dockerfile. |
| AC3 | `./run.sh` completes without errors, all 3 services healthy, frontend accessible at `http://localhost:3000` | ❌ Fail | `backend/Dockerfile` and `frontend/Dockerfile` are missing from the FILE TREE. `docker compose up --build` will fail for both services. |
| AC4 | Submitting questionnaire displays loading spinner then 2 recommendation cards with all required fields | ⚠️ Partial | Frontend components exist (QuestionnaireForm, LoadingSpinner, RecommendationCard, RecommendationList, RecommendationPage). Cannot verify full flow without Dockerfiles and confirmed matching_engine.py completeness. |
| AC5 | `GET /health` on backend returns `{"status": "ok", "service": "apiux-match-backend"}` and mock-services returns its own health response | ⚠️ Partial | Backend health endpoint is correctly implemented in `main.py`. Mock health returns extra `version` field. Both blocked by missing Dockerfiles. |
| AC6 | Invalid RUT or missing fields returns HTTP 422; unknown RUT returns HTTP 404 `{"detail": "Cliente no encontrado"}` | ⚠️ Partial | 422 is handled by Pydantic automatically. 404 is correctly raised in `cliente_service.py` and re-raised in `recommendation.py`. Cannot confirm mock `clientes.py` returns 404 for unknown RUTs (content not shown). |

---

## 5. ARCHIVOS FALTANTES

| File | Criticality | Impact |
|------|-------------|--------|
| `backend/Dockerfile` | 🔴 CRÍTICO | `docker compose up --build` fails for backend — entire system cannot start |
| `frontend/Dockerfile` | 🔴 CRÍTICO | `docker compose up --build` fails for frontend — UI cannot be served |
| `backend/.env.example` | 🟡 MEDIO | Backend-specific env template missing; root `.env.example` partially covers this |
| `mock-services/app/__init__.py` | 🟢 BAJO | Python namespace package works without it in Python 3, but inconsistent with backend pattern |

---

## 6. RECOMENDACIONES DE ACCIÓN

### 🔴 CRÍTICO — Create `backend/Dockerfile`

```dockerfile
# Stage 1: builder
FROM python:3.11-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: runtime
FROM python:3.11-slim
WORKDIR /app
COPY --from=builder /install /usr/local
COPY app/ ./app/

# Non-root user
RUN addgroup --system appuser && adduser --system --ingroup appuser appuser
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

### 🔴 CRÍTICO — Create `frontend/Dockerfile`

```dockerfile
# Stage 1: build
FROM node:20-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 2: serve
FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

---

### 🔴 CRÍTICO — Fix `MOCK_PRODUCTOS` import name mismatch in `backend/app/seed_firestore.py`

**File:** `backend/app/seed_firestore.py`, line ~30

The import `from app.services.firestore_service import MOCK_PRODUCTOS` must be changed to match the actual exported name `_MOCK_PRODUCTS`:

```python
# Change this:
from app.services.firestore_service import MOCK_PRODUCTOS

# To this (expose the list from firestore_service.py first):
# In backend/app/services/firestore_service.py, add a public alias:
MOCK_PRODUCTOS = _MOCK_PRODUCTS

# OR in seed_firestore.py, use the standalone PRODUCTS list already defined
# in backend/seed_firestore.py (the root-level script already has its own list)
```

The simplest fix is to add to `backend/app/services/firestore_service.py`:
```python
# Public alias for external consumers (e.g. seed scripts)
MOCK_PRODUCTOS = _MOCK_PRODUCTS
```

---

### 🔴 CRÍTICO — Verify and fix `backend/app/services/matching_engine.py` truncation

The file content shown ends abruptly at `if not _i` inside `calcular_recomendaciones`. Verify the file on disk is syntactically complete. The expected continuation is:

```python
        if not _is_eligible(cliente, producto, monto, proposito):
            continue

        probabilidad = _compute_probabilidad(cliente, evaluacion, producto)
        plazo = _select_plazo(producto, monto, evaluacion.capacidad_pago)
        cuota = _compute_cuota_mensual(monto, producto.tasa_interes, plazo)
        costo_total = round(cuota * plazo, 2)
        explicacion = _build_explicacion(cliente, evaluacion, producto, probabilidad)

        recomendaciones.append(
            ProductoRecomendado(
                producto=producto,
                probabilidad_aprobacion=probabilidad,
                costo_total_estimado=costo_total,
                cuota_mensual_estimada=cuota,
                explicacion=explicacion,
            )
        )

    recomendaciones.sort(key=lambda r: r.probabilidad_aprobacion, reverse=True)
    return recomendaciones[:2]
```

---

### 🟠 ALTO — Replace synchronous `httpx.Client` with async `httpx.AsyncClient`

**Files:** `backend/app/services/cliente_service.py`, `backend/app/services/evaluacion_service.py`, `backend/app/services/solicitud_service.py`

All three services use blocking `httpx.Client` inside async FastAPI routes. Replace with `AsyncClient`:

```python
# In cliente_service.py
async def get_cliente(rut: str) -> ClienteData:
    settings = get_settings()
    url = f"{settings.MOCK_CLIENTES_URL}/clientes/{rut}"
    async with httpx.AsyncClient(timeout=settings.HTTP_TIMEOUT) as client:
        response = await client.get(url)
    # ... rest of logic unchanged
```

Also update `recommendation.py` router to `await` these calls:
```python
cliente = await get_cliente(request.rut)
evaluacion = await get_evaluacion(request.rut)
productos = get_productos()  # sync Firestore call — wrap in asyncio.to_thread if needed
confirmacion = await crear_solicitud(solicitud_payload)
```

---

### 🟠 ALTO — Verify `frontend/nginx.conf` has correct proxy_pass with trailing slash

**File:** `frontend/nginx.conf`

Ensure the nginx config strips the `/api` prefix correctly:

```nginx
location /api/ {
    proxy_pass http://backend:8000/;  # trailing slash is REQUIRED to strip /api/
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
```

Without the trailing slash on `http://backend:8000/`, nginx forwards `/api/recommendation` to the backend as `/api/recommendation`, which has no matching route.

---

### 🟠 ALTO — Add non-root user to `mock-services/Dockerfile`

**File:** `mock-services/Dockerfile`

```dockerfile
FROM python:3.11-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.11-slim
WORKDIR /app
COPY --from=builder /install /usr/local
COPY app/ ./app/

RUN addgroup --system appuser && adduser --system --ingroup appuser appuser
USER appuser

EXPOSE 8001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
```

---

### 🟡 MEDIO — Remove `pytest` from `backend/requirements.txt`

**File:** `backend/requirements.txt`, line 8

`pytest>=7.0.0` should not be in the production requirements. Move it to a separate `backend/requirements-dev.txt` or `backend/tests/requirements.txt`:

```txt
# backend/requirements.txt — production only
fastapi==0.111.0
uvicorn[standard]==0.29.0
pydantic==2.7.0
pydantic-settings==2.2.1
httpx==0.27.0
google-cloud-firestore==2.16.0
python-dotenv==1.0.1
```

---

### 🟡 MEDIO — Add `mock-services/app/__init__.py`

Create an empty `mock-services/app/__init__.py` for consistency with the backend package structure:

```python
# Mock services app package
```

---

### 🟢 BAJO — Add `backend/.env.example`

Create `backend/.env.example` documenting backend-specific variables:

```env
# Mock service URLs (used when running backend standalone)
MOCK_CLIENTES_URL=http://mock-services:8001
MOCK_EVALUACION_URL=http://mock-services:8001
MOCK_SOLICITUDES_URL=http://mock-services:8001

# Firestore configuration
FIRESTORE_PROJECT_ID=your-gcp-project-id
FIRESTORE_ENABLED=false

# CORS
ALLOWED_ORIGINS=http://localhost:3000
```

---

## MACHINE_READABLE_ISSUES
```json
[
  {
    "severity": "critical",
    "files": ["backend/Dockerfile"],
    "description": "backend/Dockerfile does not exist — docker compose up --build fails for backend service",
    "fix_hint": "Create backend/Dockerfile as a multi-stage Python 3.11 image with non-root appuser, EXPOSE 8000, CMD uvicorn app.main:app --host 0.0.0.0 --port 8000"
  },
  {
    "severity": "critical",
    "files": ["frontend/Dockerfile"],
    "description": "frontend/Dockerfile does not exist — docker compose up --build fails for frontend service",
    "fix_hint": "Create frontend/Dockerfile with Node 20 build stage (RUN npm ci && npm run build) and nginx:alpine serve stage copying dist/ to /usr/share/nginx/html"
  },
  {
    "severity": "critical",
    "files": ["backend/app/seed_firestore.py"],
    "description": "Imports 'MOCK_PRODUCTOS' from firestore_service but the actual variable is named '_MOCK_PRODUCTS' — causes ImportError",
    "fix_hint": "In backend/app/services/firestore_service.py add 'MOCK_PRODUCTOS = _MOCK_PRODUCTS' as a public alias, OR change the import in seed_firestore.py to use the standalone PRODUCTS list"
  },
  {
    "severity": "critical",
    "files": ["backend/app/services/matching_engine.py"],
    "description": "File content is truncated mid-statement at 'if not _i' inside calcular_recomendaciones — potential SyntaxError preventing backend import",
    "fix_hint": "Verify file on disk is complete; ensure calcular_recomendaciones iterates products with _is_eligible(), computes probabilidad/cuota/costo, appends ProductoRecomendado, sorts by probabilidad_aprobacion descending, and returns top 2"
  },
  {
    "severity": "critical",
    "files": ["backend/app/services/cliente_service.py", "backend/app/services/evaluacion_service.py", "backend/app/services/solicitud_service.py", "backend/app/routers/recommendation.py"],
    "description": "Synchronous httpx.Client used inside async FastAPI route handlers — blocks the event loop on every request",
    "fix_hint": "Replace httpx.Client with httpx.AsyncClient and make service functions async; update recommendation.py to await all service calls"
  },
  {
    "severity": "critical",
    "files": ["frontend/nginx.conf"],
    "description": "Cannot confirm nginx proxy_pass has trailing slash to strip /api prefix — if missing, backend receives /api/recommendation which has no matching route",
    "fix_hint": "Ensure nginx.conf has: location /api/ { proxy_pass http://backend:8000/; } — the trailing slash on the upstream URL is required to strip the /api/ prefix"
  },
  {
    "severity": "high",
    "files": ["mock-services/Dockerfile"],
    "description": "mock-services/Dockerfile is single-stage and runs as root — violates plan requirement for non-root appuser",
    "fix_hint": "Convert to multi-stage build and add: RUN addgroup --system appuser && adduser --system --ingroup appuser appuser; USER appuser"
  }
]
```