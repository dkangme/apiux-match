from pydantic import BaseModel, Field, field_validator
from typing import Optional, List


class RecommendationRequest(BaseModel):
    rut: str = Field(..., description="Chilean RUT e.g. '12345678-9'")
    monto: float = Field(..., description="Requested amount in CLP")
    proposito: str = Field(..., description="Purpose: consumo, vivienda, auto, educacion")


class ClienteData(BaseModel):
    rut: str
    nombre: str
    score: int = Field(..., description="Credit score 300-850")
    dicom: bool = Field(..., description="True if listed in DICOM")
    ingreso_mensual: float = Field(..., description="Monthly income in CLP")
    edad: int

    @field_validator("score")
    @classmethod
    def validate_score(cls, v: int) -> int:
        if v < 300 or v > 850:
            raise ValueError("score must be between 300 and 850")
        return v


class EvaluacionData(BaseModel):
    rut: str
    nivel_riesgo: str = Field(..., description="Risk level: bajo, medio, alto")
    deuda_total: float = Field(..., description="Total existing debt in CLP")
    capacidad_pago: float = Field(..., description="Estimated monthly payment capacity in CLP")

    @field_validator("nivel_riesgo")
    @classmethod
    def validate_nivel_riesgo(cls, v: str) -> str:
        allowed = {"bajo", "medio", "alto"}
        if v not in allowed:
            raise ValueError(f"nivel_riesgo must be one of {allowed}, got '{v}'")
        return v


class Producto(BaseModel):
    id: str
    nombre: str
    tipo: str = Field(..., description="credito_consumo, credito_hipotecario, credito_auto, credito_educacion")
    tasa_interes: float = Field(..., description="Annual interest rate as decimal e.g. 0.12")
    monto_minimo: float
    monto_maximo: float
    plazo_minimo_meses: int
    plazo_maximo_meses: int
    requiere_sin_dicom: bool
    score_minimo: int
    descripcion: str


class ProductoRecomendado(BaseModel):
    producto: Producto
    probabilidad_aprobacion: float = Field(..., ge=0.0, le=1.0, description="Approval probability 0.0-1.0")
    costo_total_estimado: float = Field(..., description="Total cost in CLP")
    cuota_mensual_estimada: float = Field(..., description="Monthly installment in CLP")
    explicacion: str = Field(..., description="Human-readable explanation")


class RecommendationResponse(BaseModel):
    rut: str
    nombre_cliente: str
    solicitud_id: str
    recomendaciones: List[ProductoRecomendado] = Field(..., description="Top 2 recommended products")
    mensaje: str


class SolicitudPayload(BaseModel):
    rut: str
    monto: float
    proposito: str
    productos_recomendados: List[str] = Field(..., description="List of producto ids")
    score: int
    nivel_riesgo: str


class SolicitudConfirmacion(BaseModel):
    solicitud_id: str
    estado: str = Field(..., description="creada, pendiente")
    timestamp: str = Field(..., description="ISO 8601 timestamp")


class HealthResponse(BaseModel):
    status: str
    service: str
