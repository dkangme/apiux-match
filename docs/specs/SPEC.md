# SPEC.md

## 1. TECHNOLOGY STACK

| Layer | Technology | Version |
|---|---|---|
| Backend Language | Python | 3.11 |
| Backend Framework | FastAPI | 0.111.0 |
| Backend Server | Uvicorn | 0.29.0 |
| Data Validation | Pydantic | 2.7.0 |
| HTTP Client | httpx | 0.27.0 |
| Frontend Framework | React | 18.3.1 |
| Frontend Build Tool | Vite | 5.2.0 |
| Frontend Language | JavaScript (JSX) | ES2022 |
| HTTP Client (Frontend) | axios | 1.7.0 |
| Database | Cloud Firestore | google-cloud-firestore 2.16.0 |
| Containerization | Docker | 24+ |
| Orchestration (local) | Docker Compose | 2.27+ |
| Cloud Platform | Google Cloud Run | — |
| Node.js (build) | Node.js | 20 LTS |

---

## 2. DATA CONTRACTS

### Python Pydantic Models (`backend/app/models.py`)

```python
from pydantic import BaseModel, Field
from typing import Optional, List

class RecommendationRequest(BaseModel):
    rut: str                        # e.g. "12345678-9"
    monto: float                    # requested amount in CLP
    proposito: str                  # e.g. "consumo", "vivienda", "auto", "educacion"

class ClienteData(BaseModel):
    rut: str
    nombre: str
    score: int                      # credit score 300–850
    dicom: bool                     # True if listed in DICOM
    ingreso_mensual: float          # monthly income in CLP
    edad: int

class EvaluacionData(BaseModel):
    rut: str
    nivel_riesgo: str               # "bajo", "medio", "alto"
    deuda_total: float              # total existing debt in CLP
    capacidad_pago: float           # estimated monthly payment capacity in CLP

class Producto(BaseModel):
    id: str
    nombre: str
    tipo: str                       # "credito_consumo", "credito_hipotecario", "credito_auto", "credito_educacion"
    tasa_interes: float             # annual interest rate as decimal e.g. 0.12
    monto_minimo: float
    monto_maximo: float
    plazo_minimo_meses: int
    plazo_maximo_meses: int
    requiere_sin_dicom: bool
    score_minimo: int
    descripcion: str

class ProductoRecomendado(BaseModel):
    producto: Producto
    probabilidad_aprobacion: float  # 0.0–1.0
    costo_total_estimado: float     # total cost in CLP
    cuota_mensual_estimada: float   # monthly installment in CLP
    explicacion: str                # human-readable explanation

class RecommendationResponse(BaseModel):
    rut: str
    nombre_cliente: str
    solicitud_id: str
    recomendaciones: List[ProductoRecomendado]  # exactly top 2
    mensaje: str

class SolicitudPayload(BaseModel):
    rut: str
    monto: float
    proposito: str
    productos_recomendados: List[str]   # list of producto ids
    score: int
    nivel_riesgo: str

class SolicitudConfirmacion(BaseModel):
    solicitud_id: str
    estado: str                     # "creada", "pendiente"
    timestamp: str                  # ISO 8601

class HealthResponse(BaseModel):
    status: str
    service: str
```

### TypeScript / JavaScript Frontend Interfaces (`frontend/src/types/index.js`)

```javascript
/**
 * @typedef {Object} RecommendationRequest
 * @property {string} rut
 * @property {number} monto
 * @property {string} proposito
 */

/**
 * @typedef {Object} Producto
 * @property {string} id
 * @property {string} nombre
 * @property {string} tipo
 * @property {number} tasa_interes
 * @property {number} monto_minimo
 * @property {number} monto_maximo
 * @property {number} plazo_minimo_meses
 * @property {number} plazo_maximo_meses
 * @property {boolean} requiere_sin_dicom
 * @property {number} score_minimo
 * @property {string} descripcion
 */

/**
 * @typedef {Object} ProductoRecomendado
 * @property {Producto} producto
 * @property {number} probabilidad_aprobacion
 * @property {number} costo_total_estimado
 * @property {number} cuota_mensual_estimada
 * @property {string} explicacion
 */

/**
 * @typedef {Object} RecommendationResponse
 * @property {string} rut
 * @property {string} nombre_cliente
 * @property {string} solicitud_id
 * @property {ProductoRecomendado[]} recomendaciones
 * @property {string} mensaje
 */
```

---

## 3. API ENDPOINTS

### Backend Service (port 8000)

#### `GET /health`
- **Request body:** none
- **Response 200:**
```json
{ "status": "ok", "service": "apiux-match-backend" }
```

#### `POST /recommendation`
- **Request body:** `RecommendationRequest`
```json
{
  "rut": "12345678-9",
  "monto": 5000000,
  "proposito": "consumo"
}
```
- **Response 200:** `RecommendationResponse`
```json
{
  "rut": "12345678-9",
  "nombre_cliente": "Juan Pérez",
  "solicitud_id": "SOL-20240101-abc123",
  "recomendaciones": [
    {
      "producto": { "id": "prod_001", "nombre": "Crédito Consumo Flex", ... },
      "probabilidad_aprobacion": 0.87,
      "costo_total_estimado": 6200000,
      "cuota_mensual_estimada": 172222,
      "explicacion": "Tu score de 720 supera el mínimo requerido y no tienes DICOM."
    }
  ],
  "mensaje": "Se encontraron 2 productos recomendados para tu perfil."
}
```
- **Response 404:** `{ "detail": "Cliente no encontrado" }`
- **Response 422:** Pydantic validation error
- **Response 500:** `{ "detail": "Error interno del servidor" }`

#### `GET /productos`
- **Request body:** none
- **Response 200:** `List[Producto]`
```json
[{ "id": "prod_001", "nombre": "Crédito Consumo Flex", ... }]
```

### Mock Services (internal, not exposed publicly)

#### Mock Clientes — `GET /clientes/{rut}`
- **Response 200:** `ClienteData`

#### Mock Evaluación — `GET /evaluacion/{rut}`
- **Response 200:** `EvaluacionData`

#### Mock Solicitudes — `POST /solicitudes`
- **Request body:** `SolicitudPayload`
- **Response 201:** `SolicitudConfirmacion`

---

## 4. FILE STRUCTURE

```
apiux-match/
├── README.md                          # Project overview, setup, and usage instructions
├── .gitignore                         # Git ignore rules for Python, Node, Docker artifacts
├── .env.example                       # Template for all required environment variables
├── docker-compose.yml                 # Orchestrates backend, frontend, mock services locally
├── run.sh                             # One-command local startup script (docker compose up --build)
│
├── backend/
│   ├── Dockerfile                     # Multi-stage Python 3.11 image, EXPOSE 8000
│   ├── requirements.txt               # All Python dependencies with pinned versions
│   ├── .env.example                   # Backend-specific env vars template
│   └── app/
│       ├── main.py                    # FastAPI app factory, router registration, CORS config
│       ├── models.py                  # All Pydantic models (RecommendationRequest, Response, etc.)
│       ├── routers/
│       │   ├── __init__.py            # Empty init
│       │   ├── recommendation.py      # POST /recommendation endpoint handler
│       │   └── productos.py           # GET /productos endpoint handler
│       ├── services/
│       │   ├── __init__.py            # Empty init
│       │   ├── cliente_service.py     # Calls mock /clientes/{rut}, returns ClienteData
│       │   ├── evaluacion_service.py  # Calls mock /evaluacion/{rut}, returns EvaluacionData
│       │   ├── solicitud_service.py   # Calls mock POST /solicitudes, returns SolicitudConfirmacion
│       │   ├── firestore_service.py   # Reads product catalog from Cloud Firestore
│       │   └── matching_engine.py     # Scoring algorithm, returns top 2 ProductoRecomendado
│       ├── config.py                  # Settings class using pydantic-settings, reads env vars
│       └── seed_firestore.py          # One-time script to seed product catalog into Firestore
│
├── mock-services/
│   ├── Dockerfile                     # Python 3.11 image for all mocks, EXPOSE 8001
│   ├── requirements.txt               # fastapi, uvicorn dependencies
│   └── app/
│       ├── main.py                    # FastAPI app with all mock routes registered
│       ├── clientes.py                # GET /clientes/{rut} — returns hardcoded ClienteData
│       ├── evaluacion.py              # GET /evaluacion/{rut} — returns hardcoded EvaluacionData
│       └── solicitudes.py             # POST /solicitudes — returns generated SolicitudConfirmacion
│
└── frontend/
    ├── Dockerfile                     # Node 20 build + nginx serve, EXPOSE 80
    ├── nginx.conf                     # Nginx config: serve /dist, proxy /api → backend:8000
    ├── package.json                   # React 18, Vite 5, axios dependencies
    ├── vite.config.js                 # Vite config: proxy /api to backend in dev mode
    ├── index.html                     # HTML entry point, mounts <div id="root">
    └── src/
        ├── main.jsx                   # React 18 ReactDOM.createRoot entry point
        ├── App.jsx                    # Root component: renders RecommendationPage
        ├── types/
        │   └── index.js               # JSDoc typedef definitions for all data shapes
        ├── api/
        │   └── recommendationApi.js   # axios calls: postRecommendation(request)
        ├── hooks/
        │   └── useRecommendation.js   # Custom hook: useRecommendation()
        ├── components/
        │   ├── QuestionnaireForm.jsx   # Form: rut, monto, proposito inputs
        │   ├── RecommendationCard.jsx  # Displays one ProductoRecomendado
        │   ├── RecommendationList.jsx  # Maps recomendaciones → RecommendationCard list
        │   ├── LoadingSpinner.jsx      # Animated loading indicator
        │   └── ErrorMessage.jsx       # Displays error string in styled box
        └── pages/
            └── RecommendationPage.jsx  # Composes QuestionnaireForm + RecommendationList
```

### PORT TABLE

| Service | Listening Port | Path |
|---|---|---|
| backend | 8000 | backend/ |
| mock-services | 8001 | mock-services/ |
| frontend | 80 | frontend/ |

### SHARED MODULES

No shared Python module directory. Each service has its own `requirements.txt` and `app/` package. The backend's `app/models.py` is the single source of truth for data shapes.

---

## 5. ENVIRONMENT VARIABLES

| Variable | Type | Description | Example Value |
|---|---|---|---|
| `GOOGLE_APPLICATION_CREDENTIALS` | string | Path to GCP service account JSON key file | `/secrets/gcp-key.json` |
| `FIRESTORE_PROJECT_ID` | string | GCP project ID for Firestore | `apiux-match-prod` |
| `FIRESTORE_COLLECTION_PRODUCTOS` | string | Firestore collection name for product catalog | `productos` |
| `MOCK_CLIENTES_URL` | string | Base URL of mock clientes service | `http://mock-services:8001` |
| `MOCK_EVALUACION_URL` | string | Base URL of mock evaluacion service | `http://mock-services:8001` |
| `MOCK_SOLICITUDES_URL` | string | Base URL of mock solicitudes service | `http://mock-services:8001` |
| `BACKEND_CORS_ORIGINS` | string | Comma-separated allowed CORS origins | `http://localhost:5173,http://frontend:80` |
| `BACKEND_PORT` | int | Port uvicorn listens on | `8000` |
| `ENVIRONMENT` | string | Runtime environment name | `development` |
| `VITE_API_BASE_URL` | string | Backend API base URL used by frontend | `http://localhost:8000` |
| `LOG_LEVEL` | string | Python logging level | `INFO` |

---

## 6. IMPORT CONTRACTS

### Backend

```python
# backend/app/config.py
from app.config import settings
# settings.firestore_project_id: str
# settings.firestore_collection_productos: str
# settings.mock_clientes_url: str
# settings.mock_evaluacion_url: str
# settings.mock_solicitudes_url: str
# settings.backend_cors_origins: list[str]
# settings.log_level: str

# backend/app/models.py
from app.models import (
    RecommendationRequest,
    RecommendationResponse,
    ClienteData,
    EvaluacionData,
    Producto,
    ProductoRecomendado,
    SolicitudPayload,
    SolicitudConfirmacion,
    HealthResponse,
)

# backend/app/services/cliente_service.py
from app.services.cliente_service import get_cliente
# get_cliente(rut: str) -> ClienteData

# backend/app/services/evaluacion_service.py
from app.services.evaluacion_service import get_evaluacion
# get_evaluacion(rut: str) -> EvaluacionData

# backend/app/services/solicitud_service.py
from app.services.solicitud_service import crear_solicitud
# crear_solicitud(payload: SolicitudPayload) -> SolicitudConfirmacion

# backend/app/services/firestore_service.py
from app.services.firestore_service import get_productos_catalogo
# get_productos_catalogo() -> list[Producto]

# backend/app/services/matching_engine.py
from app.services.matching_engine import calcular_recomendaciones
# calcular_recomendaciones(
#     cliente: ClienteData,
#     evaluacion: EvaluacionData,
#     productos: list[Producto],
#     monto: float,
#     proposito: str
# ) -> list[ProductoRecomendado]   # always returns exactly top 2

# backend/app/routers/recommendation.py
from app.routers.recommendation import router as recommendation_router

# backend/app/routers/productos.py
from app.routers.productos import router as productos_router
```

### Frontend

```javascript
// frontend/src/api/recommendationApi.js
import { postRecommendation } from './api/recommendationApi'
// postRecommendation(request: RecommendationRequest): Promise<RecommendationResponse>

// frontend/src/hooks/useRecommendation.js
import { useRecommendation } from './hooks/useRecommendation'
// Returns: { result, loading, error, submitRecommendation, reset }
// result: RecommendationResponse | null
// loading: boolean
// error: string | null
// submitRecommendation: (request: RecommendationRequest) => Promise<void>
// reset: () => void

// frontend/src/components/QuestionnaireForm.jsx
import QuestionnaireForm from './components/QuestionnaireForm'
// Props: { onSubmit: (data: RecommendationRequest) => void, loading: boolean }

// frontend/src/components/RecommendationList.jsx
import RecommendationList from './components/RecommendationList'
// Props: { recomendaciones: ProductoRecomendado[], nombre_cliente: string, solicitud_id: string, mensaje: string }

// frontend/src/components/RecommendationCard.jsx
import RecommendationCard from './components/RecommendationCard'
// Props: { recomendacion: ProductoRecomendado, rank: number }

// frontend/src/components/LoadingSpinner.jsx
import LoadingSpinner from './components/LoadingSpinner'
// Props: none

// frontend/src/components/ErrorMessage.jsx
import ErrorMessage from './components/ErrorMessage'
// Props: { error: string }
```

---

## 7. FRONTEND STATE & COMPONENT CONTRACTS

### Custom Hook

```
useRecommendation() → {
  result,            // RecommendationResponse | null
  loading,           // boolean
  error,             // string | null
  submitRecommendation,  // (request: RecommendationRequest) => Promise<void>
  reset              // () => void
}
```

### Component Props

```
QuestionnaireForm
  props: {
    onSubmit: (data: RecommendationRequest) => void,
    loading: boolean
  }
  internal state: { rut: string, monto: string, proposito: string }
  proposito options: ["consumo", "vivienda", "auto", "educacion"]

RecommendationList
  props: {
    recomendaciones: ProductoRecomendado[],
    nombre_cliente: string,
    solicitud_id: string,
    mensaje: string
  }

RecommendationCard
  props: {
    recomendacion: ProductoRecomendado,
    rank: number
  }
  displays: producto.nombre, producto.tasa_interes, probabilidad_aprobacion,
            cuota_mensual_estimada, costo_total_estimado, explicacion

LoadingSpinner
  props: {}

ErrorMessage
  props: {
    error: string
  }

RecommendationPage
  props: {}
  consumes: useRecommendation()
  renders: QuestionnaireForm → (on result) RecommendationList
           LoadingSpinner when loading === true
           ErrorMessage when error !== null
```

### State Flow

```
RecommendationPage
  └── useRecommendation()
        ├── submitRecommendation(request) calls postRecommendation(request)
        ├── sets loading = true during fetch
        ├── on success: sets result = RecommendationResponse, loading = false
        └── on failure: sets error = error.message, loading = false
```

---

## 8. FILE EXTENSION CONVENTION

- **All frontend files use `.jsx` extension** for React components and `.js` for non-component files (hooks, api, types, config).
- The project is **JavaScript** — TypeScript is NOT used in the frontend.
- **No `.tsx` or `.ts` files exist anywhere in the frontend.**
- Entry point: `/src/main.jsx` as referenced in `index.html` via `<script type="module" src="/src/main.jsx">`
- Vite config file: `vite.config.js` (JavaScript)
- All hook files: `.js` (e.g., `useRecommendation.js`)
- All API files: `.js` (e.g., `recommendationApi.js`)
- All type definition files: `.js` with JSDoc (e.g., `types/index.js`)

```
Entry point: /src/main.jsx  (JavaScript project — components use .jsx, utilities use .js)
```