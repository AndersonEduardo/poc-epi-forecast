import pickle
from pathlib import Path

from app.config import Settings
from app.model.loader import ModelLoader
from app.services.storage import FilesystemStorage


class FakeNBeatsModel:
    pass


def test_model_loader_loads_artifacts_from_storage(tmp_path, monkeypatch) -> None:
    storage = FilesystemStorage(tmp_path)
    storage.write_json(
        "models/production/latest.json",
        {
            "model_id": "nbeats_norte-20260807T120000Z",
            "model_version": "20260807T120000Z",
            "model_key": "models/production/nbeats_norte/20260807T120000Z/model.pt",
            "scaler_key": "models/production/nbeats_norte/20260807T120000Z/scaler.pkl",
            "metadata_key": "models/production/nbeats_norte/20260807T120000Z/metadata.json",
        },
    )
    storage.write_bytes("models/production/nbeats_norte/20260807T120000Z/model.pt", b"model")
    storage.write_bytes("models/production/nbeats_norte/20260807T120000Z/scaler.pkl", pickle.dumps({"scale": 1}))
    storage.write_json(
        "models/production/nbeats_norte/20260807T120000Z/metadata.json",
        {"model_id": "nbeats_norte-20260807T120000Z"},
    )

    loaded_paths: list[str] = []

    def fake_load(path: str) -> FakeNBeatsModel:
        loaded_paths.append(path)
        assert Path(path).read_bytes() == b"model"
        return FakeNBeatsModel()

    monkeypatch.setattr("app.model.loader.NBEATSModel.load", fake_load)
    loader = ModelLoader(
        Settings(
            local_storage_path=tmp_path,
            scheduler_enabled=False,
            forecast_horizon=6,
            s3_bucket_name="bucket",
        ),
        storage,
    )

    assert loader.load() is True
    assert loader.loaded is True
    assert isinstance(loader.model, FakeNBeatsModel)
    assert loader.scaler == {"scale": 1}
    assert loader.info.model_id == "nbeats_norte-20260807T120000Z"
    assert loader.info.artifact_version == "20260807T120000Z"
    assert loader.info.artifact_uri == "s3://bucket/models/production/nbeats_norte/20260807T120000Z/model.pt"
    assert len(loaded_paths) == 1
