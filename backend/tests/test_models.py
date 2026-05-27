import pytest
from pydantic import ValidationError
from app.models import (
    RecommendationRequest,
    ClienteData,
    EvaluacionData,
    Producto,
    ProductoRecomendado,
    RecommendationResponse,
    HealthResponse,
)


PRODUCTO_DATA = {
    "id": "prod_001",
    "nombre": "Credito Consumo Flex",
    "tipo": "credito_consumo",
    "tasa_interes": 0.12,
    "monto_minimo": 100000.0,
    "monto_maximo": 5000000.0,
    "plazo_minimo_meses": 6,
    "plazo_maximo_meses": 60,
    "requiere_sin_dicom": True,
    "score_minimo": 600,
    "descripcion": "Credito de consumo flexible",
}


def test_recommendation_request_valid_data():
    req = RecommendationRequest(rut="12345678-9", monto=5000000.0, proposito="consumo")
    assert req.rut == "12345678-9"
    assert req.monto == 5000000.0
    assert req.proposito == "consumo"
    fields = list(req.model_fields.keys())
    assert set(fields) == {"rut", "monto", "proposito"}


def test_recommendation_request_missing_field_raises_validation_error():
    with pytest.raises(ValidationError) as exc_info:
        RecommendationRequest(rut="12345678-9", proposito="consumo")
    errors = exc_info.value.errors()
    missing = [e["loc"][0] for e in errors if e["type"] == "missing"]
    assert "monto" in missing


def test_cliente_data_score_out_of_range():
    base = {
        "rut": "12345678-9",
        "nombre": "Juan",
        "dicom": False,
        "ingreso_mensual": 1000000.0,
        "edad": 30,
    }
    # score=300 valid
    c1 = ClienteData(**base, score=300)
    assert c1.score == 300

    # score=850 valid
    c2 = ClienteData(**base, score=850)
    assert c2.score == 850

    # score=851 invalid
    with pytest.raises(ValidationError):
        ClienteData(**base, score=851)


def test_producto_required_fields_and_types():
    p = Producto(**PRODUCTO_DATA)
    assert isinstance(p.tasa_interes, float)
    assert isinstance(p.plazo_minimo_meses, int)
    expected_fields = [
        "id", "nombre", "tipo", "tasa_interes", "monto_minimo", "monto_maximo",
        "plazo_minimo_meses", "plazo_maximo_meses", "requiere_sin_dicom", "score_minimo", "descripcion",
    ]
    for field in expected_fields:
        assert field in p.model_fields


def test_producto_missing_required_field_raises_validation_error():
    data = {k: v for k, v in PRODUCTO_DATA.items() if k != "nombre"}
    with pytest.raises(ValidationError) as exc_info:
        Producto(**data)
    errors = exc_info.value.errors()
    missing = [e["loc"][0] for e in errors if e["type"] == "missing"]
    assert "nombre" in missing


def test_recommendation_response_nested_models():
    producto = Producto(**PRODUCTO_DATA)
    recomendado = ProductoRecomendado(
        producto=producto,
        probabilidad_aprobacion=0.87,
        costo_total_estimado=6200000.0,
        cuota_mensual_estimada=172222.0,
        explicacion="Tu score supera el minimo requerido.",
    )
    response = RecommendationResponse(
        rut="12345678-9",
        nombre_cliente="Juan Perez",
        solicitud_id="SOL-001",
        recomendaciones=[recomendado],
        mensaje="Se encontraron recomendaciones.",
    )
    assert response.rut == "12345678-9"
    assert response.nombre_cliente == "Juan Perez"
    assert response.solicitud_id == "SOL-001"
    assert len(response.recomendaciones) == 1
    assert response.mensaje
    rec = response.recomendaciones[0]
    nested_fields = ["producto", "probabilidad_aprobacion", "costo_total_estimado", "cuota_mensual_estimada", "explicacion"]
    for field in nested_fields:
        assert field in rec.model_fields


def test_health_response_fields():
    h = HealthResponse(status="ok", service="apiux-match-backend")
    assert h.status == "ok"
    assert h.service == "apiux-match-backend"
    assert "status" in h.model_fields
    assert "service" in h.model_fields


def test_evaluacion_data_invalid_nivel_riesgo():
    with pytest.raises(ValidationError) as exc_info:
        EvaluacionData(
            rut="12345678-9",
            nivel_riesgo="muy_alto",
            deuda_total=500000.0,
            capacidad_pago=200000.0,
        )
    errors = exc_info.value.errors()
    invalid_fields = [e["loc"][0] for e in errors]
    assert "nivel_riesgo" in invalid_fields
