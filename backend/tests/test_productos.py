"""Tests for GET /productos endpoint."""

import os
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient


ENV = {
    "MOCK_CLIENTES_URL": "http://mock-services:8001",
    "MOCK_EVALUACION_URL": "http://mock-services:8001",
    "MOCK_SOLICITUDES_URL": "http://mock-services:8001",
    "FIRESTORE_PROJECT_ID": "test-project",
    "FIRESTORE_ENABLED": "false",
}

MOCK_PRODUCTOS = [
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
]

REQUIRED_FIELDS = [
    "id", "nombre", "tipo", "tasa_interes", "monto_minimo", "monto_maximo",
    "plazo_minimo_meses", "plazo_maximo_meses", "requiere_sin_dicom", "score_minimo", "descripcion",
]


def _get_client():
    with patch.dict(os.environ, ENV, clear=True):
        from importlib import reload
        import app.config as cfg
        reload(cfg)
        import app.main as main_mod
        reload(main_mod)
        return TestClient(main_mod.app)


def test_get_productos_success_returns_200_and_list_of_producto():
    from app.models import Producto

    productos = [Producto(**p) for p in MOCK_PRODUCTOS]

    with patch("app.routers.productos.get_productos", return_value=productos):
        client = _get_client()
        response = client.get("/productos")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0
    for item in data:
        for field in REQUIRED_FIELDS:
            assert field in item, f"Missing field '{field}' in producto"


def test_get_productos_empty_list_returns_200_with_empty_array():
    with patch("app.routers.productos.get_productos", return_value=[]):
        client = _get_client()
        response = client.get("/productos")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 0


def test_get_productos_internal_error_returns_500():
    with patch("app.routers.productos.get_productos", side_effect=RuntimeError("Firestore unavailable")):
        client = _get_client()
        response = client.get("/productos")

    assert response.status_code == 500
    assert response.json() == {"detail": "Error interno del servidor"}
