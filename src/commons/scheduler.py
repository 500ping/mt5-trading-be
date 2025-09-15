from typing import Any, Callable, Dict

from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from src.commons.configs.settings import get_settings
from src.commons.db.session import DATABASE_URL, get_db_session
from src.enums.job_enum import JobStatusEnum
from src.models.job import Job
from src.models.job_history import JobHistory

settings = get_settings()


class Scheduler:
    _instance = None

    def __new__(cls):
        """Ensure only one instance of Scheduler exists."""
        if cls._instance is None:
            cls._instance = super(Scheduler, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        """Initialize the scheduler only once when the first instance is created."""
        if not hasattr(self, "_initialized") or not self._initialized:
            self._scheduler = BackgroundScheduler()
            self._scheduler.add_jobstore(
                SQLAlchemyJobStore(url=DATABASE_URL),
                "default",
            )
            self._scheduler.add_listener(
                self._handle_job_event, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR
            )
            self._scheduler.start()
            self._initialized = True

    def _handle_job_event(self, event: Any) -> None:
        """
        Handle job events such as job execution, errors, etc.
        This method saves job execution history to the database.
        """
        try:
            # Get job from scheduler
            job_id = event.job_id

            with get_db_session() as session:
                # Find the job record by scheduler_id
                job_record = (
                    session.query(Job).filter(Job.scheduler_id == job_id).first()
                )

                if job_record:
                    # Determine status and error message
                    if event.code == EVENT_JOB_EXECUTED:
                        status = JobStatusEnum.SUCCESS
                        error_message = None
                    elif event.code == EVENT_JOB_ERROR:
                        status = JobStatusEnum.FAILURE
                        error_message = (
                            str(event.exception)
                            if hasattr(event, "exception")
                            else "Unknown error"
                        )

                    # Create job history record
                    job_history = JobHistory(
                        job_id=job_record.id, status=status, error_message=error_message
                    )

                    session.add(job_history)
                    session.commit()

        except Exception as e:
            # Log the error but don't raise to avoid affecting the scheduler
            print(f"Error saving job history: {e}")
            pass

    def get_scheduler(self) -> BackgroundScheduler:
        """
        Get the application scheduler.
        Returns the instance of the BackgroundScheduler.
        """
        return self._scheduler

    def shutdown(self) -> None:
        """
        Properly shut down the scheduler.
        This method should be called when the application is terminated.
        """
        if self._scheduler:
            self._scheduler.shutdown()
            self._scheduler = None

    def create_job(
        self,
        job_id: str,
        name: str,
        func: Callable[..., Any],
        expression: str,
        **kwargs: Dict[str, Any],
    ) -> Job:
        """
        Create a new job in the scheduler.

        Args:
            job_id (str): A unique identifier for the job.
            name (str): The name of the job.
            func (Callable[..., Any]): The function to be executed by the job.
            expression (str): A cron expression defining the job's schedule.
            **kwargs (Dict[str, Any]): Additional arguments to configure the job.

        Returns:
            Job: The created job instance.
        """
        return self._scheduler.add_job(
            id=job_id,
            func=func,
            name=name,
            trigger=CronTrigger.from_crontab(expression),
            **kwargs,
        )

    def delete_job(self, job_id: str) -> None:
        """
        Delete a job from the scheduler.

        Args:
            job_id (str): The unique identifier of the job to be deleted.
        """
        self._scheduler.remove_job(job_id)

    def change_job_status(self, job_id: str, active: bool = True) -> None:
        """
        Change the active status of a job in the scheduler.

        Args:
            job_id (str): The unique identifier of the job to modify.
            active (bool): If True, resume the job; if False, pause the job.
        """
        if active:
            self._scheduler.resume_job(job_id)
        else:
            self._scheduler.pause_job(job_id)
