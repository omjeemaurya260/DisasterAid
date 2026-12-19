from fastapi.testclient import TestClient

from backend.main import app


client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["simulated"] is True
    assert response.json()["database"] == "connected"


def test_dashboard_is_database_backed():
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    data = response.json()
    assert data["affected_areas"] >= 5
    assert data["total_resources"] >= 0


def test_resource_crud_and_validation():
    areas = client.get("/api/areas").json()
    payload = {
        "name": "Test Relief Water",
        "category": "Drinking Water",
        "area_id": areas[0]["id"],
        "available_quantity": 100,
        "unit": "litres",
        "daily_consumption": 20,
    }
    created = client.post("/api/resources", json=payload)
    assert created.status_code == 201
    resource_id = created.json()["id"]

    updated = client.put(f"/api/resources/{resource_id}", json={"available_quantity": 150})
    assert updated.status_code == 200
    assert client.delete(f"/api/resources/{resource_id}").status_code == 204


def test_prediction_generation():
    response = client.post("/api/predictions/generate")
    assert response.status_code == 200
    assert response.json()["predictions_generated"] > 0
    predictions = client.get("/api/predictions")
    assert predictions.status_code == 200
    assert any(item["predicted_demand"] > 0 for item in predictions.json())
    assert client.get("/api/alerts").json()


def test_alerts_and_report():
    alerts = client.get("/api/alerts")
    assert alerts.status_code == 200
    report = client.get("/api/reports/export")
    assert report.status_code == 200
    assert "text/csv" in report.headers["content-type"]
    assert "SIMULATED DATA" in report.text
