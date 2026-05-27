"""Tests for seed_firestore.py."""

import os
import sys
import pytest
from unittest.mock import patch, MagicMock, call


def make_env(**overrides):
    base = {
        "FIRESTORE_PROJECT_ID": "test-project",
        "FIRESTORE_ENABLED": "false",
        "MOCK_CLIENTES_URL": "http://mock-services:8001",
        "MOCK_EVALUACION_URL": "http://mock-services:8001",
        "MOCK_SOLICITUDES_URL": "http://mock-services:8001",
    }
    base.update(overrides)
    return base


def _make_mock_firestore_client():
    """Build a mock Firestore client that tracks set() calls per document."""
    doc_store: dict = {}

    def make_doc_ref(doc_id):
        doc_ref = MagicMock()
        doc_ref.id = doc_id

        def set_side_effect(data):
            doc_store[doc_id] = data

        doc_ref.set.side_effect = set_side_effect
        return doc_ref

    collection_ref = MagicMock()
    collection_ref.document.side_effect = make_doc_ref

    db = MagicMock()
    db.collection.return_value = collection_ref
    db._doc_store = doc_store
    return db


def test_seed_firestore_inserts_4_products_idempotently():
    env = make_env()
    with patch.dict(os.environ, env, clear=True):
        # Reload seed module to pick up env
        if "seed_firestore" in sys.modules:
            del sys.modules["seed_firestore"]

        mock_db = _make_mock_firestore_client()

        mock_firestore_module = MagicMock()
        mock_firestore_module.Client.return_value = mock_db

        with patch.dict("sys.modules", {"google.cloud": MagicMock(), "google.cloud.firestore": mock_firestore_module}):
            import importlib
            import importlib.util
            import pathlib

            seed_path = pathlib.Path(__file__).parent.parent / "seed_firestore.py"
            spec = importlib.util.spec_from_file_location("seed_firestore", seed_path)
            seed_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(seed_module)

            # First run
            count1 = seed_module.seed(project_id="test-project")
            assert count1 == 4, f"Expected 4 products, got {count1}"

            # Second run (idempotent — set() overwrites)
            count2 = seed_module.seed(project_id="test-project")
            assert count2 == 4, f"Expected 4 products on second run, got {count2}"

            # Verify no duplicates: doc_store should have exactly 4 unique keys
            assert len(mock_db._doc_store) == 4, (
                f"Expected 4 unique products in store, got {len(mock_db._doc_store)}"
            )


def test_seed_firestore_reads_project_id_from_env():
    """seed_firestore.py must raise if FIRESTORE_PROJECT_ID is not set."""
    env = make_env()
    del env["FIRESTORE_PROJECT_ID"]

    with patch.dict(os.environ, env, clear=True):
        if "seed_firestore" in sys.modules:
            del sys.modules["seed_firestore"]

        import importlib
        import importlib.util
        import pathlib

        seed_path = pathlib.Path(__file__).parent.parent / "seed_firestore.py"
        spec = importlib.util.spec_from_file_location("seed_firestore", seed_path)
        seed_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(seed_module)

        with pytest.raises(Exception):
            seed_module.seed()  # no project_id arg, reads from env which is missing


def test_seed_firestore_firestore_connection_error_raises_exception():
    """If Firestore connection fails, seed() must raise an exception."""
    env = make_env()
    with patch.dict(os.environ, env, clear=True):
        if "seed_firestore" in sys.modules:
            del sys.modules["seed_firestore"]

        mock_firestore_module = MagicMock()
        mock_firestore_module.Client.side_effect = ConnectionError("Firestore unavailable")

        with patch.dict("sys.modules", {"google.cloud": MagicMock(), "google.cloud.firestore": mock_firestore_module}):
            import importlib
            import importlib.util
            import pathlib

            seed_path = pathlib.Path(__file__).parent.parent / "seed_firestore.py"
            spec = importlib.util.spec_from_file_location("seed_firestore", seed_path)
            seed_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(seed_module)

            with pytest.raises(Exception):
                seed_module.seed(project_id="test-project")
