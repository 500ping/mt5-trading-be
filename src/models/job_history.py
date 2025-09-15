from typing import TYPE_CHECKING, Optional

from sqlalchemy import Enum, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.enums.job_enum import JobStatusEnum
from src.models.base import BaseModel

if TYPE_CHECKING:
    from src.models.job import Job


class JobHistory(BaseModel):
    __tablename__ = "job_histories"

    job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("jobs.id", ondelete="CASCADE"), index=True
    )
    job: Mapped["Job"] = relationship("Job", back_populates="histories", lazy="noload")

    status: Mapped[str] = mapped_column(
        Enum(JobStatusEnum), nullable=False, default=JobStatusEnum.SUCCESS
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
