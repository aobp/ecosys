from fastapi.testclient import TestClient

from app.main import app


def test_homepage_loads():
    with TestClient(app) as client:
        response = client.get("/")
        assert response.status_code == 200
        assert "多角色电商世界地图" in response.text


def test_world_api_returns_products():
    with TestClient(app) as client:
        response = client.get("/api/world")
        assert response.status_code == 200
        payload = response.json()
        assert payload["metrics"]["products"] >= 1


def test_create_order():
    with TestClient(app) as client:
        response = client.post(
            "/api/orders",
            json={
                "customer_name": "测试用户",
                "product_id": 101,
                "quantity": 1,
                "address": "上海市静安区测试路 1 号",
                "payment_method": "MockPay",
            },
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["payment"]["status"] == "success"
