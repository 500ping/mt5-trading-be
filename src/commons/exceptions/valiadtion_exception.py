from src.commons.exceptions.api_exception import APIException


class ValidationException(APIException):
    status_code = 400
    message = "Validation error"
