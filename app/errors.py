class AppError(Exception):
    status_code = 400
    error = "error"

    def __init__(self, detail: str):
        self.detail = detail


class NotFound(AppError):
    status_code = 404
    error = "not_found"


class Forbidden(AppError):
    status_code = 403
    error = "forbidden"


class NotAllowed(AppError):
    status_code = 409
    error = "action_not_allowed"


class ConditionFailed(AppError):
    status_code = 422
    error = "condition_failed"
