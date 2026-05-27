"""Tests for the matching engine service."""

import os
import pytest
from unittest.mock import patch

from app.models import ClienteData, EvaluacionData, Producto, ProductoRecomendado


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_env(**overrides):
    base = {
        "MOCK_CLIENTES_URL": "http://mock-services:8001",
        "MOCK_EVALUACION_URL": "http://mock-services:8001",
        "MOCK_SOLICITUDES_URL": "http://mock-services:8001",
        "FIRESTORE_PROJECT_ID": "test-project",
        "FIRESTORE_ENABLED": "false",
    }
    base.update(overrides)
    return base


def make_cliente(**overrides) -> ClienteData:
    defaults = {
        "rut": "12345678-9",
        "nombre": "Juan P\u00e9rez",
        "score": 720,
        "dicom": False,
        "ingreso_mensual": 1500000.0,
        "edad": 35,
    }
    defaults.update(overrides)
    return ClienteData(**defaults)


def make_evaluacion(**overrides) -> EvaluacionData:
    defaults = {
        "rut": "12345678-9",
        "nivel_riesgo": "bajo",
        "deuda_total": 0.0,
        "capacidad_pago": 500000.0,
    }
    defaults.update(overrides)
    return EvaluacionData(**defaults)


def make_producto(**overrides) -> Producto:
    defaults = {
        "id": "prod_001",
        "nombre": "Cr\u00e9dito Consumo Flex",
        "tipo": "credito_consumo",
        "tasa_interes": 0.18,
        "monto_minimo": 500000.0,
        "monto_maximo": 15000000.0,
        "plazo_minimo_meses": 12,
        "plazo_maximo_meses": 60,
        "requiere_sin_dicom": False,
        "score_minimo": 500,
        "descripcion": "Cr\u00e9dito de consumo flexible.",
    }
    defaults.update(overrides)
    return Producto(**defaults)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_calcular_recomendaciones_returns_top_2_sorted_by_probability():
    env = make_env()
    with patch.dict(os.environ, env, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        import app.services.matching_engine as me_module
        reload(me_module)

        cliente = make_cliente()
        evaluacion = make_evaluacion()

        # Three eligible products with different scores to produce different probabilities
        p1 = make_producto(id="prod_001", score_minimo=500)
        p2 = make_producto(id="prod_002", score_minimo=600)
        p3 = make_producto(id="prod_003", score_minimo=400)

        result = me_module.calcular_recomendaciones(
            cliente=cliente,
            evaluacion=evaluacion,
            productos=[p1, p2, p3],
            monto=5000000.0,
            proposito="consumo",
        )

        assert len(result) == 2, f"Expected 2 recommendations, got {len(result)}"

        # Verify sorted descending by probabilidad_aprobacion
        probs = [r.probabilidad_aprobacion for r in result]
        assert probs == sorted(probs, reverse=True), "Results not sorted by probabilidad_aprobacion descending"

        # Verify all required fields are present
        required_fields = ["producto", "probabilidad_aprobacion", "costo_total_estimado", "cuota_mensual_estimada", "explicacion"]
        for rec in result:
            for field in required_fields:
                assert hasattr(rec, field), f"Missing field: {field}"


def test_calcular_recomendaciones_filters_by_requiere_sin_dicom_and_score_minimo():
    env = make_env()
    with patch.dict(os.environ, env, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        import app.services.matching_engine as me_module
        reload(me_module)

        # Client has DICOM and low score
        cliente = make_cliente(dicom=True, score=400)
        evaluacion = make_evaluacion()

        # Product requires no DICOM
        p1 = make_producto(id="prod_001", requiere_sin_dicom=True, score_minimo=300)
        # Product requires score > client's score
        p2 = make_producto(id="prod_002", requiere_sin_dicom=False, score_minimo=600)

        result = me_module.calcular_recomendaciones(
            cliente=cliente,
            evaluacion=evaluacion,
            productos=[p1, p2],
            monto=5000000.0,
            proposito="consumo",
        )

        assert len(result) == 0, f"Expected 0 recommendations, got {len(result)}"


def test_calcular_recomendaciones_filters_by_monto_and_tipo():
    env = make_env()
    with patch.dict(os.environ, env, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        import app.services.matching_engine as me_module
        reload(me_module)

        cliente = make_cliente()
        evaluacion = make_evaluacion()

        # Product with monto range that excludes the requested amount
        p1 = make_producto(id="prod_001", monto_minimo=10000000.0, monto_maximo=50000000.0)
        # Product with wrong tipo for proposito
        p2 = make_producto(id="prod_002", tipo="credito_hipotecario", monto_minimo=500000.0, monto_maximo=15000000.0)

        result = me_module.calcular_recomendaciones(
            cliente=cliente,
            evaluacion=evaluacion,
            productos=[p1, p2],
            monto=5000000.0,
            proposito="consumo",
        )

        assert len(result) == 0, f"Expected 0 recommendations, got {len(result)}"


def test_calcular_recomendaciones_computes_probabilidad_and_cuota_and_explicacion():
    env = make_env()
    with patch.dict(os.environ, env, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        import app.services.matching_engine as me_module
        reload(me_module)

        cliente = make_cliente(score=720, dicom=False)
        evaluacion = make_evaluacion(nivel_riesgo="bajo", capacidad_pago=500000.0)
        producto = make_producto()

        result = me_module.calcular_recomendaciones(
            cliente=cliente,
            evaluacion=evaluacion,
            productos=[producto],
            monto=5000000.0,
            proposito="consumo",
        )

        assert len(result) == 1, f"Expected 1 recommendation, got {len(result)}"
        rec = result[0]

        # probabilidad_aprobacion must be in [0, 1]
        assert 0.0 <= rec.probabilidad_aprobacion <= 1.0

        # cuota_mensual_estimada must be positive
        assert rec.cuota_mensual_estimada > 0

        # costo_total_estimado must be >= monto
        assert rec.costo_total_estimado >= 5000000.0

        # explicacion must be a non-empty string in Spanish (contains Spanish words)
        assert isinstance(rec.explicacion, str)
        assert len(rec.explicacion) > 0
        spanish_indicators = ["score", "Tu", "nivel", "riesgo", "DICOM", "Probabilidad"]
        assert any(word in rec.explicacion for word in spanish_indicators), (
            f"Explanation does not appear to be in Spanish: {rec.explicacion}"
        )


def test_calcular_recomendaciones_empty_product_list_returns_empty():
    env = make_env()
    with patch.dict(os.environ, env, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        import app.services.matching_engine as me_module
        reload(me_module)

        cliente = make_cliente()
        evaluacion = make_evaluacion()

        result = me_module.calcular_recomendaciones(
            cliente=cliente,
            evaluacion=evaluacion,
            productos=[],
            monto=5000000.0,
            proposito="consumo",
        )

        assert len(result) == 0, f"Expected 0 recommendations, got {len(result)}"
