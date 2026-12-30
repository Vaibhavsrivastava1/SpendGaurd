from routers.claims import router as claims_router
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers.flags import router as flags_router
from routers.dashboard import router  as dashboard_router
from routers.resolution import router as resolution_router
from routers.auth import router as auth_router
from routers.ai import router as ai_router
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi import HTTPException
from middleware.request_context import (
    configure_logging,
    request_id_middleware
)

from exception_handlers import (
    http_exception_handler,
    validation_exception_handler,
    general_exception_handler
)

app = FastAPI(
    title="SpendGuard API",
    description="Corporate Expense Policy and Anomaly Detection System",
    version="1.0.0"
)
configure_logging()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173" , "http://127.0.0.1:5173","http://localhost"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.middleware("http")(request_id_middleware)
app.add_exception_handler(
    HTTPException,
    http_exception_handler
)

app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler
)

app.add_exception_handler(
    Exception,
    general_exception_handler
)
app.include_router(claims_router)
app.include_router(flags_router)
app.include_router(resolution_router)
app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(ai_router)



@app.get("/")
def root():
    return {
        "message": "Welcome to SpendGuard API",
        "status": "running"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}

