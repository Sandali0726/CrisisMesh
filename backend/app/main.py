from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from .core.config import settings
from .core.request_logging import RequestLogging
from .core.database import engine
from .core.security import Principal, Role, current_user, require_roles
from .core.exceptions import BusinessError, business_error_handler
from .api.v1.router import api_router
from .schemas.common import Principal as PrincipalResponse, Check

app = FastAPI(title='CrisisMesh API', version='0.1.0')
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings().cors_origins.split(',') if x.strip()], allow_methods=['GET','POST','PUT','PATCH','DELETE'], allow_headers=['Authorization','Content-Type','Idempotency-Key'])
app.add_middleware(RequestLogging)
app.add_exception_handler(BusinessError, business_error_handler)

@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    return JSONResponse(status_code=503, content={'detail':'Database unavailable'})

@app.get('/api/v1/health')
def health():
    return {'status':'ok'}

@app.get('/api/v1/ready')
def ready():
    with engine().connect() as conn:
        conn.execute(text('SELECT 1'))
    return {'database':'ok'}

@app.get('/api/v1/auth/me', response_model=PrincipalResponse)
def me(user: Principal = Depends(current_user)):
    return user

@app.get('/api/v1/auth/coordinator-check', response_model=Check)
def coordinator_check(user: Principal = Depends(require_roles(Role.coordinator))):
    return {'authorized':True}

app.include_router(api_router, prefix='/api/v1')
