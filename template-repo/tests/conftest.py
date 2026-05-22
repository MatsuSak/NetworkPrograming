"""Pytest fixtures for API tests."""

import os

import pytest
import httpx

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


@pytest.fixture
def api_url():
    return API_BASE_URL


@pytest.fixture
def client():
    with httpx.Client(base_url=API_BASE_URL, timeout=10) as c:
        yield c
