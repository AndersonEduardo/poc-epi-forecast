from apscheduler.schedulers.background import BackgroundScheduler

from app.scheduler.processing_job import ProcessingJobRunner


def build_scheduler(runner: ProcessingJobRunner, interval_seconds: int) -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(
        runner.process_next_pending,
        "interval",
        seconds=interval_seconds,
        id="process_pending_forecast_job",
        max_instances=1,
        coalesce=True,
    )
    return scheduler
