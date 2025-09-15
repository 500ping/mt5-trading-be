import uuid
from typing import Any, Dict, List, Tuple

from flask_restful import abort
from sqlalchemy.orm import joinedload

from src.commons.db.session import get_db_session
from src.commons.scheduler import Scheduler
from src.commons.trade_client.mt5_client import MT5Client
from src.commons.trading_bot.bot import Bot
from src.models.job import Job

trading_client = MT5Client()
trading_client.connect()


class JobService:
    def __init__(self) -> None:
        self.scheduler = Scheduler()
        self.trading_bot = Bot(trading_client)

    def create_job(self, request: Dict[str, Any]) -> Tuple[Job, int]:
        # Create the job and persist to database
        with get_db_session() as session:
            try:
                scheduler_id = str(uuid.uuid4())

                title = request.get("title")
                description = request.get("description", "")
                cron_expression = request.get("cron_expression")
                symbol = request.get("symbol", "EURUSD")

                # Create job record in database
                db_job = Job(
                    title=title,
                    description=description,
                    cron_expression=cron_expression,
                    active=True,
                    scheduler_id=scheduler_id,
                )
                session.add(db_job)
                session.commit()
                session.refresh(db_job)

                # Add job to scheduler
                self.scheduler.create_job(
                    func=self.trading_bot.start,
                    expression=cron_expression,
                    job_id=scheduler_id,
                    name=title,
                    kwargs={"symbol": symbol, "job_id": db_job.id},
                )

                session.expunge(db_job)
                return db_job, 201
            except Exception:
                raise

    @staticmethod
    def get_jobs() -> List[Job]:
        with get_db_session() as session:
            result = session.query(Job).options(joinedload(Job.histories)).all()
        return result

    @staticmethod
    def get_job(job_id: str) -> Job:
        with get_db_session() as session:
            job = (
                session.query(Job)
                .filter(Job.id == int(job_id))
                .options(joinedload(Job.histories))
                .first()
            )
            if not job:
                abort(404, message=f"Job {job_id} not found")
        return job

    def update_job(self, job_id: str, request: Dict[str, Any]) -> Job | None:
        with get_db_session() as session:
            try:
                db_job = session.query(Job).filter(Job.id == int(job_id)).one()
                if not db_job:
                    abort(404, message=f"Job {job_id} not found")

                title = request.get("title")
                cron_expression = request.get("cron_expression")
                symbol = request.get("symbol", "EURUSD")

                # Update job properties
                db_job.title = title
                db_job.cron_expression = cron_expression
                db_job.active = request.get("active", True)

                session.add(db_job)
                session.commit()
                session.refresh(db_job)

                # Remove old job from scheduler
                scheduler_id = db_job.scheduler_id
                self.scheduler.delete_job(job_id)

                # Create new job
                job = self.scheduler.create_job(
                    func=self.trading_bot.start,
                    expression=cron_expression,
                    job_id=scheduler_id,
                    name=title,
                    kwargs={"symbol": symbol, "job_id": int(job_id)},
                )

                session.expunge(db_job)
                return job
            except Exception:
                raise

    def delete_job(self, job_id: str) -> None:
        with get_db_session() as session:
            try:
                db_job = session.query(Job).filter(Job.id == int(job_id)).one()
                if not db_job:
                    abort(404, message=f"Job {job_id} not found")

                scheduler_id = db_job.scheduler_id

                session.delete(db_job)

                # Delete scheduler job
                self.scheduler.delete_job(scheduler_id)
            except Exception:
                raise
