from flask import Flask, request
from flask_cors import CORS
from flask_restful import Api

from src.commons.configs.settings import get_settings
from src.commons.handlers.error_handler import register_error_handlers
from src.commons.handlers.log_handler import get_logger, set_request_id, setup_logging
from src.commons.scheduler import Scheduler
from src.routers.v1.health_check import HealthCheck
from src.routers.v1.job.job import Job
from src.routers.v1.job.job_list import JobList
from src.utils.startup_checks import perform_startup_checks

settings = get_settings()

setup_logging()
logger = get_logger(__name__)

# Perform startup checks
perform_startup_checks()

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes
api = Api(app)

# Register error handlers
register_error_handlers(app)


# Add logging middleware
@app.before_request
def log_request():
    set_request_id()
    logger.info(f"Incoming request: {request.method} {request.url}")


@app.after_request
def log_response(response):
    logger.info(f"Outgoing response: {response.status_code}")
    return response


# Register the routes
api_v1 = "/api/v1/"

# Root level health check
api.add_resource(HealthCheck, "/health-check")
api.add_resource(JobList, f"{api_v1}/jobs")
api.add_resource(Job, f"{api_v1}/jobs/<string:job_id>")

if __name__ == "__main__":
    try:
        app.run(
            host=settings.APP_HOST,
            port=settings.APP_PORT,
            debug=settings.DEBUG,
            use_reloader=settings.DEBUG,
        )
    finally:
        # Properly shut down the scheduler when the app is terminated
        scheduler = Scheduler()
        scheduler.shutdown()
