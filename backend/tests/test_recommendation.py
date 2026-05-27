"""Tests for POST /recommendation endpoint."""

import os
import json
import logging
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


ENV = {
    "MOCK_CLIENTES_URL": "http://mock-services:8001",
    "MOCK_EVALUACION_URL": "http://mock-services:8001",
    "MOCK_SOLICITUDES_URL": "http://mock-services:8001",
    "FIRESTORE_PROJECT_ID": "test-project",
    "FIRESTORE_ENABLED": "false",
}

VALID_CLIENTE = {
    "rut": "12345678-9",
    "nombre": "Juan Pérez",
    "score": 720,
    "dicom": False,
    "ingreso_mensual": 1500000.0,
    "edad": 35,
}

VALID_EVALUACION = {
    "rut": "12345678-9",
    "nivel_riesgo": "bajo",
    "deuda_total": 500000.0,
    "capacidad_pago": 400000.0,
}

VALID_PRODUCTOS = [
    {
        "id": "prod_001",
        "nombre": "Crédito Consumo Flex",
        "tipo": "credito_consumo",
        "tasa_interes": 0.18,
        "monto_minimo": 500000.0,
        "monto_maximo": 15000000.0,
        "plazo_minimo_meses": 12,
        "plazo_maximo_meses": 60,
        "requiere_sin_dicom": False,
        "score_minimo": 500,
        "descripcion": "Crédito de consumo flexible.",
    },
    {
        "id": "prod_002",
        "nombre": "Crédito Hipotecario Plus",
        "tipo": "credito_hipotecario",
        "tasa_interes": 0.045,
        "monto_minimo": 20000000.0,
        "monto_maximo": 500000000.0,
        "plazo_minimo_meses": 120,
        "plazo_maximo_meses": 360,
        "requiere_sin_dicom": True,
        "score_minimo": 650,
        "descripcion": "Crédito hipotecario.",
    },
    {
        "id": "prod_003",
        "nombre": "Crédito Auto Express",
        "tipo": "credito_auto",
        "tasa_interes": 0.09,
        "monto_minimo": 3000000.0,
        "monto_maximo": 30000000.0,
        "plazo_minimo_meses": 24,
        "plazo_maximo_meses": 72,
        "requiere_sin_dicom": True,
        "score_minimo": 580,
        "descripcion": "Financiamiento para vehículos.",
    },
]

VALID_SOLICITUD_CONFIRMACION = {
    "solicitud_id": "SOL-20240101-abc123",
    "estado": "creada",
    "timestamp": "2024-01-01T00:00:00",
}


def _make_producto_recomendado(producto_dict):
    from app.models import Producto, ProductoRecomendado
    return ProductoRecomendado(
        producto=Producto(**producto_dict),
        probabilidad_aprobacion=0.87,
        costo_total_estimado=6200000.0,
        cuota_mensual_estimada=172222.0,
        explicacion="Tu score supera el mínimo requerido.",
    )


@pytest.fixture(autouse=True)
def reload_modules():
    """Reload modules to pick up env patches."""
    with patch.dict(os.environ, ENV, clear=True):
        from importlib import reload
        import app.config as cfg
        reload(cfg)
        import app.main as main_mod
        reload(main_mod)
        yield


def _get_client():
    with patch.dict(os.environ, ENV, clear=True):
        from importlib import reload
        import app.config as cfg
        reload(cfg)
        import app.main as main_mod
        reload(main_mod)
        return TestClient(main_mod.app)


def test_post_recommendation_success_returns_200_and_recommendation_response():
    from app.models import ClienteData, EvaluacionData, Producto, ProductoRecomendado, SolicitudConfirmacion

    recomendaciones = [
        _make_producto_recomendado(VALID_PRODUCTOS[0]),
        _make_producto_recomendado(VALID_PRODUCTOS[2]),
    ]
    confirmacion = SolicitudConfirmacion(**VALID_SOLICITUD_CONFIRMACION)

    with patch("app.routers.recommendation.get_cliente", return_value=ClienteData(**VALID_CLIENTE)), \
         patch("app.routers.recommendation.get_evaluacion", return_value=EvaluacionData(**VALID_EVALUACION)), \
         patch("app.routers.recommendation.get_productos", return_value=[Producto(**p) for p in VALID_PRODUCTOS]), \
         patch("app.routers.recommendation.calcular_recomendaciones", return_value=recomendaciones), \
         patch("app.routers.recommendation.crear_solicitud", return_value=confirmacion):
        client = _get_client()
        response = client.post("/recommendation", json={"rut": "12345678-9", "monto": 5000000, "proposito": "consumo"})

    assert response.status_code == 200
    data = response.json()
    for field in ["rut", "nombre_cliente", "solicitud_id", "recomendaciones", "mensaje"]:
        assert field in data, f"Missing field: {field}"
    assert len(data["recomendaciones"]) == 2
    assert data["rut"] == "12345678-9"
    assert data["nombre_cliente"] == "Juan Pérez"
    assert data["solicitud_id"] == "SOL-20240101-abc123"


def test_post_recommendation_cliente_not_found_returns_404():
    from fastapi import HTTPException

    with patch("app.routers.recommendation.get_cliente", side_effect=HTTPException(status_code=404, detail="Cliente no encontrado")):
        client = _get_client()
        response = client.post("/recommendation", json={"rut": "99999999-9", "monto": 5000000, "proposito": "consumo"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Cliente no encontrado"}


def test_post_recommendation_missing_required_field_returns_422():
    client = _get_client()
    response = client.post("/recommendation", json={"monto": 5000000, "proposito": "consumo"})
    assert response.status_code == 422


def test_post_recommendation_invalid_field_type_returns_422():
    client = _get_client()
    response = client.post("/recommendation", json={"rut": "12345678-9", "monto": "not_a_number", "proposito": "consumo"})
    assert response.status_code == 422


def test_post_recommendation_internal_error_returns_500():
    with patch("app.routers.recommendation.get_cliente", side_effect=RuntimeError("Unexpected DB failure")):
        client = _get_client()
        response = client.post("/recommendation", json={"rut": "12345678-9", "monto": 5000000, "proposito": "consumo"})

    assert response.status_code == 500
    data = response.json()
    assert data == {"detail": "Error interno del servidor"}
    # Must not expose stack trace
    assert "Unexpected DB failure" not in str(data)
    assert "Traceback" not in str(data)


def test_post_recommendation_logs_each_step_as_json(caplog):
    from app.models import ClienteData, EvaluacionData, Producto, ProductoRecomendado, SolicitudConfirmacion

    recomendaciones = [
        _make_producto_recomendado(VALID_PRODUCTOS[0]),
        _make_producto_recomendado(VALID_PRODUCTOS[2]),
    ]
    confirmacion = SolicitudConfirmacion(**VALID_SOLICITUD_CONFIRMACION)

    with patch("app.routers.recommendation.get_cliente", return_value=ClienteData(**VALID_CLIENTE)), \
         patch("app.routers.recommendation.get_evaluacion", return_value=EvaluacionData(**VALID_EVALUACION)), \
         patch("app.routers.recommendation.get_productos", return_value=[Producto(**p) for p in VALID_PRODUCTOS]), \
         patch("app.routers.recommendation.calcular_recomendaciones", return_value=recomendaciones), \
         patch("app.routers.recommendation.crear_solicitud", return_value=confirmacion):
        with caplog.at_level(logging.INFO, logger="app.routers.recommendation"):
            client = _get_client()
            response = client.post("/recommendation", json={"rut": "12345678-9", "monto": 5000000, "proposito": "consumo"})

    assert response.status_code == 200
    log_text = caplog.text
    expected_steps = ["get_cliente", "get_evaluacion", "get_productos", "calcular_recomendaciones", "crear_solicitud", "response"]
    for step in expected_steps:
        assert step in log_text, f"Expected log step '{step}' not found in logs"


def test_post_recommendation_returns_exactly_2_recommendations_even_if_more_available():
    from app.models import ClienteData, EvaluacionData, Producto, ProductoRecomendado, SolicitudConfirmacion

    # Return 3 recommendations from matching engine
    recomendaciones = [
        _make_producto_recomendado(VALID_PRODUCTOS[0]),
        _make_producto_recomendado(VALID_PRODUCTOS[2]),
        _make_producto_recomendado(VALID_PRODUCTOS[1]),
    ]
    confirmacion = SolicitudConfirmacion(**VALID_SOLICITUD_CONFIRMACION)

    with patch("app.routers.recommendation.get_cliente", return_value=ClienteData(**VALID_CLIENTE)), \
         patch("app.routers.recommendation.get_evaluacion", return_value=EvaluacionData(**VALID_EVALUACION)), \
         patch("app.routers.recommendation.get_productos", return_value=[Producto(**p) for p in VALID_PRODUCTOS]), \
         patch("app.routers.recommendation.calcular_recomendaciones", return_value=recomendaciones), \
         patch("app.routers.recommendation.crear_solicitud", return_value=confirmacion):
        client = _get_client()
        response = client.post("/recommendation", json={"rut": "12345678-9", "monto": 5000000, "proposito": "consumo"})

    assert response.status_code == 200
    assert len(response.json()["recomendaciones"]) == 2


def test_post_recommendation_returns_less_than_2_recommendations_if_only_one_available():
    from app.models import ClienteData, EvaluacionData, Producto, ProductoRecomendado, SolicitudConfirmacion

    recomendaciones = [
        _make_producto_recomendado(VALID_PRODUCTOS[0]),
    ]
    confirmacion = SolicitudConfirmacion(**VALID_SOLICITUD_CONFIRMACION)

    with patch("app.routers.recommendation.get_cliente", return_value=ClienteData(**VALID_CLIENTE)), \
         patch("app.routers.recommendation.get_evaluacion", return_value=EvaluacionData(**VALID_EVALUACION)), \
         patch("app.routers.recommendation.get_productos", return_value=[Producto(**p) for p in VALID_PRODUCTOS]), \
         patch("app.routers.recommendation.calcular_recomendaciones", return_value=recomendaciones), \
         patch("app.routers.recommendation.crear_solicitud", return_value=confirmacion):
        client = _get_client()
        response = client.post("/recommendation", json={"rut": "12345678-9", "monto": 5000000, "proposito": "consumo"})

    assert response.status_code == 200
    assert len(response.json()["recomendaciones"]) == 1
