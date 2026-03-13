"""Unit tests for project key generation."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))


def test_api_key_format():
    from src.api.routers.projects import _generate_api_key
    key = _generate_api_key()
    assert key.startswith("aw_")
    assert len(key) > 20


def test_api_key_uniqueness():
    from src.api.routers.projects import _generate_api_key
    keys = {_generate_api_key() for _ in range(100)}
    assert len(keys) == 100
