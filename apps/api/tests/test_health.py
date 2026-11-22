from fastapi.testclient import TestClient

from app.main import create_app


def test_health_returns_ok_without_auth() -> None:
    # Arrange
    client = TestClient(create_app())

    # Act
    response = client.get("/health")

    # Assert
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
