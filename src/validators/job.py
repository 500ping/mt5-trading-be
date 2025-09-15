from flask_restful import fields, reqparse

from src.enums.job_enum import JobStatusEnum


class EnumField(fields.Raw):
    def __init__(self, enum_class, **kwargs):
        self.enum_class = enum_class
        super(EnumField, self).__init__(**kwargs)

    def format(self, value):
        if isinstance(value, self.enum_class):
            return value.value
        return value


job_history_fields = {
    "id": fields.String,
    "job_id": fields.String,
    "status": EnumField(JobStatusEnum),
    "error_message": fields.String,
    "created_at": fields.String,
}

job_fields = {
    "id": fields.String,
    "title": fields.String,
    "description": fields.String,
    "scheduler_id": fields.String,
    "cron_expression": fields.String,
    "active": fields.Boolean,
    "histories": fields.List(fields.Nested(job_history_fields)),
}

# Parser for jobs
job_parser = reqparse.RequestParser()
job_parser.add_argument("title", type=str, help="Title of the job", required=True)
job_parser.add_argument("description", type=str, help="Description of the job")
job_parser.add_argument(
    "cron_expression",
    type=str,
    help='Cron expression (e.g., "* * * * *")',
    required=True,
)
job_parser.add_argument("active", type=bool, help="status of the job", default=True)
job_parser.add_argument("symbol", type=str, help="Trading symbol", default="EURUSD")
