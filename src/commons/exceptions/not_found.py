from src.commons.exceptions.api_exception import APIException


class ResourceNotFoundException(APIException):
    status_code = 404
    message = "Resource not found"
