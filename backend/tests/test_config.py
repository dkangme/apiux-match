import pytest
from pydantic import ValidationError
from unittest.mock import patch
import os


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


def test_settings_reads_all_env_vars():
    env = make_env()
    with patch.dict(os.environ, env, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        settings = config_module.Settings()
        assert settings.MOCK_CLIENTES_URL == "http://mock-services:8001"
        assert settings.MOCK_EVALUACION_URL == "http://mock-services:8001"
        assert settings.MOCK_SOLICITUDES_URL == "http://mock-services:8001"
        assert settings.FIRESTORE_PROJECT_ID == "test-project"
        assert isinstance(settings.FIRESTORE_ENABLED, bool)
        required_fields = [
            "MOCK_CLIENTES_URL",
            "MOCK_EVALUACION_URL",
            "MOCK_SOLICITUDES_URL",
            "FIRESTORE_PROJECT_ID",
            "FIRESTORE_ENABLED",
        ]
        for field in required_fields:
            assert hasattr(settings, field)


def test_settings_missing_required_env_var_crashes_on_startup():
    env = make_env()
    del env["MOCK_CLIENTES_URL"]
    with patch.dict(os.environ, env, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        with pytest.raises((ValidationError, Exception)):
            config_module.Settings()


def test_settings_invalid_firestore_enabled_value():
    env = make_env(FIRESTORE_ENABLED="not_a_bool")
    with patch.dict(os.environ, env, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        with pytest.raises((ValidationError, Exception)):
            config_module.Settings()


def test_settings_firestore_enabled_boolean_coercion():
    env_true = make_env(FIRESTORE_ENABLED="true")
    with patch.dict(os.environ, env_true, clear=True):
        from importlib import reload
        import app.config as config_module
        reload(config_module)
        settings_true = config_module.Settings()
        assert settings_true.FIRESTORE_ENABLED is True

    env_false = make_env(FIRESTORE_ENABLED="false")
    with patch.dict(os.environ, env_false, clear=True):
        reload(config_module)
        settings_false = config_module.Settings()
        assert settings_false.FIRESTORE_ENABLED is False
