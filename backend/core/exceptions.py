from fastapi import Request
from fastapi.responses import JSONResponse

class BusinessError(Exception):
    def __init__(self, status: int, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.status = status
        self.detail = {"code": code, "message": message, "details": details or {}}

async def business_error_handler(request: Request, exc: BusinessError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.detail})
