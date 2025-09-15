from enum import Enum


class JobStatusEnum(str, Enum):
    SUCCESS = "success"
    FAILURE = "failure"
