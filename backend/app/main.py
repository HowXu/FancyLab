import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware

from app.api import router as api_router
from app.common.exception import (
    ServiceException,
    global_exception_handler,
    http_exception_handler,
    service_exception_handler,
    validation_exception_handler,
)
from app.config import UPLOAD_DIR
from app.database import Base, engine
from app.models.equipment import Equipment
from app.models.lab import Lab
from app.models.reservation import Reservation
from app.models.user import User
from app.services import kb_service, reservation_service


@asynccontextmanager
async def lifeCycle(_: FastAPI):
    # 额外添加一个life cycle启动rag的http缓存
    with kb_service.retrieval_client():
        await asyncio.to_thread(kb_service.warmup)
        try:
            task = asyncio.create_task(reservation_service.run_expire_scan())
            yield
        finally:
            task.cancel()


app = FastAPI(lifespan=lifeCycle)
app.include_router(api_router)
Base.metadata.create_all(bind=engine)

app.add_exception_handler(ServiceException, service_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, global_exception_handler)

origins = ["http://localhost:5173", "http://127.0.0.1:5173"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


@app.get("/")
def root():
    return {"message": "Hello FastAPI"}
