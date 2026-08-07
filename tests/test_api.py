from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

FIXTURES = Path(__file__).parent / "fixtures"


def build_client(tmp_path) -> TestClient:
    app = create_app(Settings(local_storage_path=tmp_path, scheduler_enabled=False, forecast_horizon=2))
    return TestClient(app)


def test_health_and_ready(tmp_path) -> None:
    with build_client(tmp_path) as client:
        assert client.get("/health").json() == {"status": "ok"}
        ready = client.get("/ready").json()

    assert ready["status"] == "not_ready"
    assert ready["storage"] is True
    assert ready["model_loaded"] is False


def test_upload_and_get_dataset(tmp_path) -> None:
    with build_client(tmp_path) as client:
        response = client.post(
            "/datasets",
            data={
                "epidemiological_event": "dengue",
                "geographic_scope": "Brazil-SP",
                "reference_start": "2026-05-03",
                "reference_end": "2026-05-31",
                "source": "fixture",
            },
            files={"file": ("reference_input.csv", (FIXTURES / "reference_input.csv").read_bytes(), "text/csv")},
        )
        assert response.status_code == 202
        payload = response.json()
        dataset = client.get(f"/datasets/{payload['dataset_id']}").json()

    assert payload["status"] == "pending"
    assert dataset["job_id"] == payload["job_id"]
    assert dataset["status"] == "pending"


def test_missing_job_and_prediction_return_404(tmp_path) -> None:
    with build_client(tmp_path) as client:
        assert client.get("/jobs/job_missing").status_code == 404
        assert client.get("/predictions/pred_missing").status_code == 404


def test_api_key_is_enforced_when_configured(tmp_path) -> None:
    app = create_app(Settings(local_storage_path=tmp_path, scheduler_enabled=False, api_key="secret"))
    with TestClient(app) as client:
        assert client.get("/jobs/job_missing").status_code == 401
        assert client.get("/jobs/job_missing", headers={"X-API-Key": "secret"}).status_code == 404
