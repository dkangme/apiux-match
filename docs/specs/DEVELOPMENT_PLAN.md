# DEVELOPMENT PLAN: Apiux Match

## 1. ARCHITECTURE OVERVIEW

### Components
- **Backend (FastAPI, port 8000):** Recommendation engine, product catalog via Firestore, orchestrates calls to mock services
- **Mock Services (FastAPI, port 8001):** Simulates legacy systems — clientes, evaluación, solicitudes
- **Frontend (React 18 + Vite, port 80):** Questionnaire form, loading state, recommendation results
- **Cloud Firestore:** Product catalog storage (seeded via `seed_firestore.py`)

### Folder Structure (per SPEC §4)
```
apiux-match/
├── README.md
├── .gitignore
├── .env.example
├── docker-compose.yml
├── run.sh
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── .env.example
│   └── app/
│       ├── main.py
│       ├── models.py
│       ├── config.py
│       ├── seed_firestore.py
│       ├── routers/
│       │   ├── __init__.py
│       │   ├── recommendation.py
│       │   └── productos.py
│       └── services/
│           ├── __init__.py
│           ├── cliente_service.py
│           ├── evaluacion_service.py
│           ├── solicitud_service.py
│           ├── firestore_service.py
│           └── matching_engine.py
├── mock-services/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py
│       ├── clientes.py
│       ├── evaluacion.py
│       └── solicitudes.py
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── package.json
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── main.jsx
        ├── App.jsx
        ├── types/index.js
        ├── api/recommendationApi.js
        ├── hooks/useRecommendation.js
        ├── components/
        │   ├── QuestionnaireForm.jsx
        │   ├── RecommendationCard.jsx
        │   ├── RecommendationList.jsx
        │   ├── LoadingSpinner.jsx
        │   └── ErrorMessage.jsx
        └── pages/
            └── RecommendationPage.jsx
```

### Data Flow (per sequence diagram)
1. User submits RUT + monto + propósito via frontend
2. Frontend → `POST /recommendation` → Backend
3. Backend → `GET /clientes/{rut}` → Mock Clientes
4. Backend → `GET /evaluacion/{rut}` → Mock Evaluación
5. Backend → Firestore (product catalog query)
6. Backend runs matching algorithm → top 2 products
7. Backend → `POST /solicitudes` → Mock Solicitudes
8. Backend → Frontend: `RecommendationResponse` with top 2 `ProductoRecomendado`

---

## 2. ACCEPTANCE CRITERIA

1. `POST /recommendation` with RUT `12345678-9`, monto `5000000`, propósito `consumo` returns HTTP 200 with exactly 2 `ProductoRecomendado` items, each containing `probabilidad_aprobacion`, `costo_total_estimado`, `cuota_mensual_estimada`, and `explicacion`
2. `GET /productos` returns HTTP 200 with the full product catalog list seeded in Firestore (minimum 4 products covering all tipos)
3. `./run.sh` completes without errors, all 3 services (backend, mock-services, frontend) report healthy, and the frontend is accessible at `http://localhost:3000` showing the questionnaire form
4. Submitting the questionnaire form with valid RUT, monto, and propósito displays the loading spinner followed by 2 recommendation cards with probability, monthly installment, total cost, and explanation
5. `GET /health` on backend (port 8000) returns `{"status": "ok", "service": "apiux-match-backend"}` and mock-services (port 8001) returns its own health response
6. Invalid RUT or missing fields in `POST /recommendation` returns HTTP 422 with validation error details; unknown RUT returns HTTP 404 `{"detail": "Cliente no encontrado"}`

---

## TEAM SCOPE (MANDATORY — PARSED BY THE PIPELINE)

---

## 3. EXECUTABLE ITEMS

---

### ITEM 1: Foundation — Pydantic Models, Config, and Backend Entry Point

**Goal:** Create ALL shared backend contracts: every Pydantic model (`RecommendationRequest`, `ClienteData`, `EvaluacionData`, `Producto`, `ProductoRecomendado`, `RecommendationResponse`, `SolicitudPayload`, `SolicitudConfirmacion`, `HealthResponse`), the settings/config class reading all env vars with startup validation, the FastAPI app factory with CORS and router registration, and the backend `requirements.txt` with all pinned dependencies. These files are imported by every other backend item.

**Files to create:**
- `backend/app/models.py` (create) — all Pydantic models per SPEC §2: `RecommendationRequest`, `ClienteData`, `EvaluacionData`, `Producto`, `ProductoRecomendado`, `RecommendationResponse`, `SolicitudPayload`, `SolicitudConfirmacion`, `HealthResponse`
- `backend/app/config.py` (create) — `Settings` class using `pydantic-settings`; reads `MOCK_CLIENTES_URL`, `MOCK_EVALUACION_URL`, `MOCK_SOLICITUDES_URL`, `FIRESTORE_PROJECT_ID`, `FIRESTORE_ENABLED`; crashes on startup if required vars are missing
- `backend/app/main.py` (create) — FastAPI app factory; registers `/health` returning `HealthResponse`; registers routers from `routers/recommendation.py` and `routers/productos.py`; configures CORS to allow frontend origin; structured JSON logging via `logging`
- `backend/app/routers/__init__.py` (create) — empty init
- `backend/app/services/__init__.py` (create) — empty init
- `backend/requirements.txt` (create) — pinned: `fastapi==0.111.0`, `uvicorn==0.29.0`, `pydantic==2.7.0`, `pydantic-settings==2.2.1`, `httpx==0.27.0`, `google-cloud-firestore==2.16.0`, `python-dotenv==1.0.1`
- `backend/Dockerfile` (create) — multi-stage Python 3.11 image; build context `./backend`; non-root user `appuser`; `EXPOSE 8000`; `CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]`
- `backend/.env.example` (create) — documents `MOCK_CLIENTES_URL`, `MOCK_EVALUACION_URL`, `MOCK_SOLICITUDES_URL`, `FIRESTORE_PROJECT_ID`, `FIRESTORE_ENABLED`, `ALLOWED_ORIGINS`

**Dependencies:** None

**Validation:** `cd backend && pip install -r requirements.txt && python -c "from app.models import RecommendationRequest, RecommendationResponse; from app.config import Settings; print('models and config OK')"` — prints without error

**Role:** role-tl (technical_lead)

---

### ITEM 2: Backend Services — Firestore Catalog + Mock Integrations + Matching Engine

**Goal:** Implement all backend service layer files: `firestore_service.py` (reads product catalog from Firestore with `FIRESTORE_ENABLED` env-var-controlled mock fallback returning 4 realistic products), `cliente_service.py` (calls `GET /clientes/{rut}` on mock, returns `ClienteData`, raises HTTP 404 if not found), `evaluacion_service.py` (calls `GET /evaluacion/{rut}` on mock, returns `EvaluacionData`), `solicitud_service.py` (calls `POST /solicitudes` on mock, returns `SolicitudConfirmacion`), and `matching_engine.py` (scoring algorithm: filters products by `requiere_sin_dicom`, `score_minimo`, `monto_minimo`/`monto_maximo`, `tipo` matching `proposito`; computes `probabilidad_aprobacion`, `cuota_mensual_estimada`, `costo_total_estimado`; generates `explicacion`; returns top 2 `ProductoRecomendado`). Also includes `seed_firestore.py` to seed the product catalog.

**Files to create:**
- `backend/app/services/firestore_service.py` (create) — `get_productos() -> List[Producto]`; if `FIRESTORE_ENABLED=false` returns 4 hardcoded products covering `credito_consumo`, `credito_hipotecario`, `credito_auto`, `credito_educacion`; if enabled, reads from Firestore `productos` collection using `google-cloud-firestore` SDK
- `backend/app/services/cliente_service.py` (create) — `get_cliente(rut: str) -> ClienteData`; calls `GET {MOCK_CLIENTES_URL}/clientes/{rut}` via `httpx`; raises `HTTPException(404)` if response is 404; maps JSON to `ClienteData`
- `backend/app/services/evaluacion_service.py` (create) — `get_evaluacion(rut: str) -> EvaluacionData`; calls `GET {MOCK_EVALUACION_URL}/evaluacion/{rut}` via `httpx`; maps JSON to `EvaluacionData`
- `backend/app/services/solicitud_service.py` (create) — `crear_solicitud(payload: SolicitudPayload) -> SolicitudConfirmacion`; calls `POST {MOCK_SOLICITUDES_URL}/solicitudes` via `httpx`; maps JSON to `SolicitudConfirmacion`
- `backend/app/services/matching_engine.py` (create) — `calcular_recomendaciones(cliente: ClienteData, evaluacion: EvaluacionData, productos: List[Producto], monto: float, proposito: str) -> List[ProductoRecomendado]`; filters by eligibility; scores by `probabilidad_aprobacion = base_score * (cliente.score / producto.score_minimo)`; computes `cuota_mensual_estimada` using standard amortization formula; generates Spanish `explicacion` string; returns top 2 sorted by probability
- `backend/seed_firestore.py` (create) — standalone script; seeds 4 products into Firestore `productos` collection; reads `FIRESTORE_PROJECT_ID` from env; idempotent (upserts by product id)

**Dependencies:** Item 1

**Validation:** `cd backend && python -c "from app.services.matching_engine import calcular_recomendaciones; from app.services.firestore_service import get_productos; print('services OK')"` — prints without error

**Role:** role-be (backend_developer)

---

### ITEM 3: Backend Routers — POST /recommendation and GET /productos

**Goal:** Implement the two API routers: `recommendation.py` (handles `POST /recommendation` — orchestrates calls to `cliente_service`, `evaluacion_service`, `firestore_service`, `matching_engine`, `solicitud_service`; returns `RecommendationResponse`; handles 404 and 500 with structured error responses; logs each step as JSON) and `productos.py` (handles `GET /productos` — calls `firestore_service.get_productos()`, returns `List[Producto]`).

**Files to create:**
- `backend/app/routers/recommendation.py` (create) — `APIRouter` with `POST /recommendation`; accepts `RecommendationRequest`; calls `get_cliente` → raises 404 if not found; calls `get_evaluacion`; calls `get_productos`; calls `calcular_recomendaciones`; builds `SolicitudPayload` from top 2 results; calls `crear_solicitud`; returns `RecommendationResponse` with `solicitud_id`, `nombre_cliente`, `recomendaciones` (exactly 2), `mensaje`; catches all exceptions and returns 500 without exposing stack traces; structured JSON logging at each step
- `backend/app/routers/productos.py` (create) — `APIRouter` with `GET /productos`; calls `get_productos()`; returns `List[Producto]`; handles errors with 500 response

**Dependencies:** Item 1, Item 2

**Validation:** `cd backend && FIRESTORE_ENABLED=false MOCK_CLIENTES_URL=http://localhost:8001 MOCK_EVALUACION_URL=http://localhost:8001 MOCK_SOLICITUDES_URL=http://localhost:8001 python -c "from app.routers.recommendation import router; from app.routers.productos import router as pr; print('routers OK')"` — prints without error

**Role:** role-be (backend_developer)

---

### ITEM 4: Mock Services — Legacy System Simulators (GET /clientes, GET /evaluacion, POST /solicitudes)

**Goal:** Implement the complete mock-services FastAPI application simulating all three legacy systems. `clientes.py` returns hardcoded `ClienteData` for 3 known RUTs (premium: `12345678-9` score=720 no DICOM; DICOM profile: `22222222-2` score=480 dicom=True; new client: `33333333-3` score=350 dicom=False) and a generic response for unknown RUTs. `evaluacion.py` returns `EvaluacionData` with `nivel_riesgo`, `deuda_total`, `capacidad_pago` keyed by RUT. `solicitudes.py` accepts `SolicitudPayload` and returns `SolicitudConfirmacion` with generated `solicitud_id` and ISO timestamp. All endpoints include simulated latency (100–300ms). Includes its own `Dockerfile` and `requirements.txt`.

**Files to create:**
- `mock-services/app/main.py` (create) — FastAPI app; registers routers from `clientes`, `evaluacion`, `solicitudes`; `GET /health` returns `{"status": "ok", "service": "apiux-match-mocks"}`; structured logging
- `mock-services/app/clientes.py` (create) — `APIRouter`; `GET /clientes/{rut}`; returns `ClienteData` for known RUTs; simulates 100–300ms latency via `asyncio.sleep`; returns 404 for completely unknown RUTs with `{"detail": "Cliente no encontrado"}`
- `mock-services/app/evaluacion.py` (create) — `APIRouter`; `GET /evaluacion/{rut}`; returns `EvaluacionData` with `nivel_riesgo` (`"bajo"` for premium, `"alto"` for DICOM, `"medio"` for others); simulates 200–500ms latency
- `mock-services/app/solicitudes.py` (create) — `APIRouter`; `POST /solicitudes`; accepts `SolicitudPayload`; generates `solicitud_id = f"SOL-{date}-{uuid4().hex[:6]}"`; returns `SolicitudConfirmacion` with `estado="creada"` and ISO timestamp; HTTP 201
- `mock-services/requirements.txt` (create) — `fastapi==0.111.0`, `uvicorn==0.29.0`, `pydantic==2.7.0`
- `mock-services/Dockerfile` (create) — Python 3.11 multi-stage; build context `./mock-services`; non-root user; `EXPOSE 8001`; `CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]`

**Dependencies:** Item 1

**Validation:** `cd mock-services && pip install -r requirements.txt && python -c "from app.main import app; print('mock app OK')"` — prints without error

**Role:** role-be (backend_developer)

---

### ITEM 5: Frontend Core — API Client, Hook, Types, and App Entry Point

**Goal:** Implement the frontend foundation: JSDoc type definitions (`types/index.js`), the axios API client (`recommendationApi.js` with `postRecommendation(request)` calling `POST /api/recommendation`), the `useRecommendation()` custom hook managing `loading`, `error`, `data` state, and the React entry points (`main.jsx`, `App.jsx`). Also includes `package.json`, `vite.config.js` (with `/api` proxy to backend), and `index.html`.

**Files to create:**
- `frontend/src/types/index.js` (create) — JSDoc typedefs per SPEC §2: `RecommendationRequest`, `Producto`, `ProductoRecomendado`, `RecommendationResponse`
- `frontend/src/api/recommendationApi.js` (create) — axios instance with `baseURL` from `import.meta.env.VITE_API_URL || ''`; `postRecommendation(request: RecommendationRequest) -> Promise<RecommendationResponse>`; calls `POST /api/recommendation`; throws structured error on non-2xx
- `frontend/src/hooks/useRecommendation.js` (create) — `useRecommendation()` hook; state: `{ loading: bool, error: string|null, data: RecommendationResponse|null }`; exposes `submitRecommendation(request)` function; sets loading true on call, populates data or error on response
- `frontend/src/main.jsx` (create) — `ReactDOM.createRoot(document.getElementById('root')).render(<App />)`
- `frontend/src/App.jsx` (create) — renders `<RecommendationPage />`; imports from `./pages/RecommendationPage`
- `frontend/package.json` (create) — `react@18.3.1`, `react-dom@18.3.1`, `axios@1.7.0`; devDeps: `vite@5.2.0`, `@vitejs/plugin-react`; scripts: `dev`, `build`, `preview`
- `frontend/vite.config.js` (create) — `@vitejs/plugin-react`; server proxy: `/api` → `http://backend:8000` (docker service name); `build.outDir: 'dist'`
- `frontend/index.html` (create) — HTML5 boilerplate; `<div id="root">`; loads `/src/main.jsx`

**Dependencies:** Item 1

**Validation:** `cd frontend && npm install && npm run build` — exits 0, `dist/` directory created

**Role:** role-fe (frontend_developer)

---

### ITEM 6: Frontend UI — Components and RecommendationPage

**Goal:** Implement all React UI components and the page that composes them. `QuestionnaireForm.jsx` renders RUT input (with Chilean RUT format validation), monto slider ($100,000–$3,000,000 step $50,000), propósito select (consumo/vivienda/auto/educacion), and submit button enabled only when all fields are valid. `RecommendationCard.jsx` displays one `ProductoRecomendado` with nombre, probabilidad as percentage, cuota_mensual_estimada, costo_total_estimado (formatted as CLP), and explicacion. `RecommendationList.jsx` maps `recomendaciones` array to `RecommendationCard` components. `LoadingSpinner.jsx` shows animated spinner with "Calculando tus mejores opciones..." text. `ErrorMessage.jsx` displays error string in styled box. `RecommendationPage.jsx` composes all components using `useRecommendation` hook.

**Files to create:**
- `frontend/src/components/QuestionnaireForm.jsx` (create) — controlled form; RUT field with Chilean dígito verificador validation (inline error in red); monto range input $100,000–$3,000,000 step $50,000 with formatted display; propósito select with options `consumo`, `vivienda`, `auto`, `educacion`; submit button disabled until all fields valid; calls `onSubmit(RecommendationRequest)` prop
- `frontend/src/components/RecommendationCard.jsx` (create) — accepts `productoRecomendado: ProductoRecomendado` prop; displays `producto.nombre`, `producto.descripcion`, `probabilidad_aprobacion` as `(value * 100).toFixed(0)%`, `cuota_mensual_estimada` and `costo_total_estimado` formatted as Chilean CLP (`Intl.NumberFormat('es-CL', {style:'currency', currency:'CLP'})`), `explicacion`; styled card layout
- `frontend/src/components/RecommendationList.jsx` (create) — accepts `recomendaciones: ProductoRecomendado[]` and `nombreCliente: string` prop; renders heading with client name; maps to `<RecommendationCard>` components
- `frontend/src/components/LoadingSpinner.jsx` (create) — CSS animated spinner; displays "Calculando tus mejores opciones..." text below spinner
- `frontend/src/components/ErrorMessage.jsx` (create) — accepts `message: string` prop; renders styled error box with red border and message text
- `frontend/src/pages/RecommendationPage.jsx` (create) — uses `useRecommendation()` hook; renders `<QuestionnaireForm onSubmit={submitRecommendation} />` when no data; renders `<LoadingSpinner />` when loading; renders `<ErrorMessage message={error} />` when error; renders `<RecommendationList recomendaciones={data.recomendaciones} nombreCliente={data.nombre_cliente} />` when data present

**Dependencies:** Item 1, Item 5

**Validation:** `cd frontend && npm run build` — exits 0 with no TypeScript/JSX errors; `dist/index.html` exists and references bundled assets

**Role:** role-fe (frontend_developer)

---

### ITEM 7: Infrastructure & Deployment — Docker Compose, run.sh, nginx, README

**Goal:** Complete Docker orchestration so the entire system starts with `./run.sh` — zero manual steps. `docker-compose.yml` defines all 3 services (backend, mock-services, frontend) with healthchecks and correct startup order. `nginx.conf` proxies `/api/` to backend. `run.sh` validates Docker is running, builds all images, waits for healthy status, and prints access URL.

**Files to create:**
- `docker-compose.yml` (create) — service `mock-services`: build `./mock-services`, port `8001:8001`, healthcheck `GET http://localhost:8001/health`; service `backend`: build `./backend`, port `8000:8000`, env vars from `.env`, depends_on `mock-services` (service_healthy), healthcheck `GET http://localhost:8000/health`; service `frontend`: build `./frontend`, port `3000:80`, depends_on `backend` (service_healthy), healthcheck `GET http://localhost:80`; all services use `restart: unless-stopped`
- `frontend/nginx.conf` (create) — serves `/dist` as root; `location /api/ { proxy_pass http://backend:8000/; }` stripping `/api` prefix; gzip enabled; `try_files $uri $uri/ /index.html` for SPA routing
- `.env.example` (create) — documents all variables: `MOCK_CLIENTES_URL=http://mock-services:8001`, `MOCK_EVALUACION_URL=http://mock-services:8001`, `MOCK_SOLICITUDES_URL=http://mock-services:8001`, `FIRESTORE_PROJECT_ID=your-gcp-project-id`, `FIRESTORE_ENABLED=false`, `ALLOWED_ORIGINS=http://localhost:3000`; each line has inline comment explaining purpose
- `.gitignore` (create) — excludes `__pycache__/`, `*.pyc`, `*.pyo`, `.env`, `node_modules/`, `dist/`, `.venv/`, `*.egg-info/`, `.DS_Store`, `*.log`
- `run.sh` (create) — `#!/bin/bash set -e`; checks `docker info` is available; copies `.env.example` to `.env` if `.env` missing; runs `docker compose up --build -d`; polls `docker compose ps` until all services healthy (max 120s timeout); prints `✅ Apiux Match ready at http://localhost:3000`
- `README.md` (create) — sections: Prerequisites (Docker 24+, Docker Compose 2.27+), Clone, Run (`./run.sh`), Services table (backend :8000, mocks :8001, frontend :3000), API Endpoints (`POST /recommendation`, `GET /productos`, `GET /health`), Environment Variables, Seeding Firestore (`docker exec backend python app/seed_firestore.py`), Architecture overview

**Dependencies:** Items 1, 2, 3, 4, 5, 6

**Validation:** `chmod +x run.sh && ./run.sh` — all containers reach healthy state, `curl http://localhost:8000/health` returns `{"status":"ok","service":"apiux-match-backend"}`, `curl http://localhost:3000` returns HTML with `<div id="root">`, `curl -X POST http://localhost:8000/recommendation -H 'Content-Type: application/json' -d '{"rut":"12345678-9","monto":5000000,"proposito":"consumo"}'` returns 200 with 2 recomendaciones

**Role:** role-devops (devops_support)