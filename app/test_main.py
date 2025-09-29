
import pytest
from fastapi.testclient import TestClient
from app.main import app, create_access_token
from datetime import timedelta

client = TestClient(app)

def test_create_access_token():
    data = {"sub": "testuser"}
    # Test with a timedelta of 30 minutes
    expires_delta = timedelta(minutes=30)
    token = create_access_token(data, expires_delta)
    assert token is not None
    # Add more assertions here to validate the token if needed
