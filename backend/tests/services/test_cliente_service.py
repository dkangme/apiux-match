import os
import pytest
from unittest.mock import patch, MagicMock
from fastapi import HTTPException
import httpx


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


VALID_CLIENTE_DATA = {
    "rut": "12345678-9",
    "nombre": "Juan Pérez",
    "score": 720,
    "dicom": False,
    "ingreso_mensual": 1500000.0,
    "edad": 35,
}


def test_get_cliente_valid_rut_returns_cliente_data():
    env = make_env()
    with patch.dict(os.environ, env, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        import app.services.cliente_service as cs_module
        reload(cs_module)

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = VALID_CLIENTE_DATA

        mock_client_instance = MagicMock()
        mock_client_instance.get.return_value = mock_response
        mock_client_instance.__enter__ = MagicMock(return_value=mock_client_instance)
        mock_client_instance.__exit__ = MagicMock(return_value=False)

        with patch("app.services.cliente_service.httpx.Client", return_value=mock_client_instance):
            cliente = cs_module.get_cliente("12345678-9")

        assert cliente.rut == "12345678-9"
        assert cliente.nombre == "Juan Pérez"
        assert cliente.score == 720
        assert cliente.dicom is False
        assert cliente.ingreso_mensual == 1500000.0
        assert cliente.edad == 35

        expected_fields = ["rut", "nombre", "score", "dicom", "ingreso_mensual", "edad"]
        for field in expected_fields:
            assert hasattr(cliente, field), f"Missing field: {field}"


def test_get_cliente_not_found_raises_404():
    env = make_env()
    with patch.dict(os.environ, env, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        import app.services.cliente_service as cs_module
        reload(cs_module)

        mock_response = MagicMock()
        mock_response.status_code = 404

        mock_client_instance = MagicMock()
        mock_client_instance.get.return_value = mock_response
        mock_client_instance.__enter__ = MagicMock(return_value=mock_client_instance)
        mock_client_instance.__exit__ = MagicMock(return_value=False)

        with patch("app.services.cliente_service.httpx.Client", return_value=mock_client_instance):
            with pytest.raises(HTTPException) as exc_info:
                cs_module.get_cliente("99999999-9")

        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Cliente no encontrado"


def test_get_cliente_invalid_json_response_raises_exception():
    env = make_env()
    with patch.dict(os.environ, env, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        import app.services.cliente_service as cs_module
        reload(cs_module)

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.side_effect = ValueError("Invalid JSON")

        mock_client_instance = MagicMock()
        mock_client_instance.get.return_value = mock_response
        mock_client_instance.__enter__ = MagicMock(return_value=mock_client_instance)
        mock_client_instance.__exit__ = MagicMock(return_value=False)

        with patch("app.services.cliente_service.httpx.Client", return_value=mock_client_instance):
            with pytest.raises(Exception):
                cs_module.get_cliente("12345678-9")


def test_get_cliente_httpx_error_raises_exception():
    env = make_env()
    with patch.dict(os.environ, env, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        import app.services.cliente_service as cs_module
        reload(cs_module)

        mock_client_instance = MagicMock()
        mock_client_instance.get.side_effect = httpx.RequestError("Connection refused", request=MagicMock())
        mock_client_instance.__enter__ = MagicMock(return_value=mock_client_instance)
        mock_client_instance.__exit__ = MagicMock(return_value=False)

        with patch("app.services.cliente_service.httpx.Client", return_value=mock_client_instance):
            with pytest.raises(Exception):
                cs_module.get_cliente("12345678-9")
