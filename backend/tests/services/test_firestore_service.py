import os
import pytest
from unittest.mock import MagicMock, patch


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


def test_get_productos_firestore_disabled_returns_mock_products():
    env = make_env(FIRESTORE_ENABLED="false")
    with patch.dict(os.environ, env, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        import app.services.firestore_service as fs_module
        reload(fs_module)

        productos = fs_module.get_productos()

        assert len(productos) == 4
        tipos = [p.tipo for p in productos]
        assert "credito_consumo" in tipos
        assert "credito_hipotecario" in tipos
        assert "credito_auto" in tipos
        assert "credito_educacion" in tipos

        result = {
            "productos_count": len(productos),
            "tipos": sorted(tipos),
        }
        expected_tipos = sorted(["credito_consumo", "credito_hipotecario", "credito_auto", "credito_educacion"])
        assert result["productos_count"] == 4
        assert result["tipos"] == expected_tipos


def test_get_productos_firestore_enabled_reads_from_firestore():
    env = make_env(FIRESTORE_ENABLED="true")

    mock_doc = MagicMock()
    mock_doc.id = "prod_001"
    mock_doc.to_dict.return_value = {
        "id": "prod_001",
        "nombre": "Crédito Consumo Flex",
        "tipo": "credito_consumo",
        "tasa_interes": 0.12,
        "monto_minimo": 500000.0,
        "monto_maximo": 20000000.0,
        "plazo_minimo_meses": 6,
        "plazo_maximo_meses": 60,
        "requiere_sin_dicom": True,
        "score_minimo": 500,
        "descripcion": "Crédito de consumo flexible.",
    }

    mock_collection = MagicMock()
    mock_collection.stream.return_value = [mock_doc]

    mock_client = MagicMock()
    mock_client.collection.return_value = mock_collection

    mock_firestore_module = MagicMock()
    mock_firestore_module.Client.return_value = mock_client

    with patch.dict(os.environ, env, clear=True):
        with patch.dict("sys.modules", {"google.cloud": MagicMock(), "google.cloud.firestore": mock_firestore_module}):
            from importlib import reload
            import app.config as config_module
            reload(config_module)
            import app.services.firestore_service as fs_module

            # Patch the firestore import inside the function
            with patch("app.services.firestore_service.get_settings") as mock_settings:
                settings_obj = MagicMock()
                settings_obj.FIRESTORE_ENABLED = True
                settings_obj.FIRESTORE_PROJECT_ID = "test-project"
                mock_settings.return_value = settings_obj

                with patch("builtins.__import__", side_effect=lambda name, *args, **kwargs: mock_firestore_module if name == "google.cloud.firestore" else __import__(name, *args, **kwargs)):
                    pass  # inner patch not needed with approach below

            # Use a direct approach: mock the google.cloud.firestore import
            import sys
            google_mock = MagicMock()
            google_cloud_mock = MagicMock()
            google_cloud_mock.firestore = mock_firestore_module
            google_mock.cloud = google_cloud_mock

            with patch.dict("sys.modules", {
                "google": google_mock,
                "google.cloud": google_cloud_mock,
                "google.cloud.firestore": mock_firestore_module,
            }):
                reload(config_module)
                reload(fs_module)

                with patch("app.services.firestore_service.get_settings") as mock_get_settings:
                    settings_obj = MagicMock()
                    settings_obj.FIRESTORE_ENABLED = True
                    settings_obj.FIRESTORE_PROJECT_ID = "test-project"
                    mock_get_settings.return_value = settings_obj

                    productos = fs_module.get_productos()

                assert len(productos) == 1
                producto = productos[0]
                expected_fields = [
                    "id", "nombre", "tipo", "tasa_interes", "monto_minimo",
                    "monto_maximo", "plazo_minimo_meses", "plazo_maximo_meses",
                    "requiere_sin_dicom", "score_minimo", "descripcion",
                ]
                for field in expected_fields:
                    assert hasattr(producto, field), f"Missing field: {field}"


def test_get_productos_firestore_enabled_empty_collection_returns_empty_list():
    env = make_env(FIRESTORE_ENABLED="true")

    mock_collection = MagicMock()
    mock_collection.stream.return_value = []

    mock_client = MagicMock()
    mock_client.collection.return_value = mock_collection

    mock_firestore_module = MagicMock()
    mock_firestore_module.Client.return_value = mock_client

    with patch.dict(os.environ, env, clear=True):
        import sys
        google_mock = MagicMock()
        google_cloud_mock = MagicMock()
        google_cloud_mock.firestore = mock_firestore_module
        google_mock.cloud = google_cloud_mock

        with patch.dict("sys.modules", {
            "google": google_mock,
            "google.cloud": google_cloud_mock,
            "google.cloud.firestore": mock_firestore_module,
        }):
            from importlib import reload
            import app.config as config_module
            reload(config_module)
            import app.services.firestore_service as fs_module
            reload(fs_module)

            with patch("app.services.firestore_service.get_settings") as mock_get_settings:
                settings_obj = MagicMock()
                settings_obj.FIRESTORE_ENABLED = True
                settings_obj.FIRESTORE_PROJECT_ID = "test-project"
                mock_get_settings.return_value = settings_obj

                productos = fs_module.get_productos()

            assert len(productos) == 0


def test_get_productos_firestore_connection_error_raises_exception():
    env = make_env(FIRESTORE_ENABLED="true")

    mock_firestore_module = MagicMock()
    mock_firestore_module.Client.side_effect = Exception("Connection refused")

    with patch.dict(os.environ, env, clear=True):
        import sys
        google_mock = MagicMock()
        google_cloud_mock = MagicMock()
        google_cloud_mock.firestore = mock_firestore_module
        google_mock.cloud = google_cloud_mock

        with patch.dict("sys.modules", {
            "google": google_mock,
            "google.cloud": google_cloud_mock,
            "google.cloud.firestore": mock_firestore_module,
        }):
            from importlib import reload
            import app.config as config_module
            reload(config_module)
            import app.services.firestore_service as fs_module
            reload(fs_module)

            with patch("app.services.firestore_service.get_settings") as mock_get_settings:
                settings_obj = MagicMock()
                settings_obj.FIRESTORE_ENABLED = True
                settings_obj.FIRESTORE_PROJECT_ID = "test-project"
                mock_get_settings.return_value = settings_obj

                with pytest.raises(Exception):
                    fs_module.get_productos()
