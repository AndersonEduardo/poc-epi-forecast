from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import datasets, health, jobs, model, predictions
from app.config import Settings, get_settings
from app.model.loader import ModelLoader
from app.scheduler.processing_job import ProcessingJobRunner
from app.scheduler.scheduler import build_scheduler
from app.services.metadata_service import MetadataService
from app.services.prediction_service import PredictionRepository
from app.services.storage import build_storage


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = resolved_settings
        app.state.storage = build_storage(resolved_settings)
        app.state.metadata_service = MetadataService(app.state.storage)
        app.state.prediction_repository = PredictionRepository(app.state.storage)
        app.state.model_loader = ModelLoader(resolved_settings, app.state.storage)
        app.state.model_loader.load()
        app.state.metadata_service.requeue_processing_jobs("Application restarted while job was processing")
        app.state.processing_runner = ProcessingJobRunner(
            resolved_settings,
            app.state.storage,
            app.state.metadata_service,
            app.state.prediction_repository,
            app.state.model_loader,
        )
        app.state.scheduler = None
        if resolved_settings.scheduler_enabled:
            app.state.scheduler = build_scheduler(
                app.state.processing_runner,
                resolved_settings.scheduler_interval_seconds,
            )
            app.state.scheduler.start()
        yield
        if app.state.scheduler is not None:
            app.state.scheduler.shutdown(wait=False)

    app = FastAPI(
        title="Epidemiological Forecast API",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.include_router(health.router)
    app.include_router(datasets.router)
    app.include_router(jobs.router)
    app.include_router(predictions.router)
    app.include_router(model.router)
    return app


app = create_app()
