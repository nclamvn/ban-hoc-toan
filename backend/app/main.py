# FastAPI app entry point — CORS, health check, root redirect, router wiring
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.config import settings
from app.routers import (
    assignments as assignments_router,
    auth as auth_router,
    chat as chat_router,
    classes as classes_router,
    exercises as exercises_router,
    student_assignments as student_assignments_router,
    teacher_dashboard as teacher_dashboard_router,
)

app = FastAPI(title="Bạn Học Toán API", version="0.1.0")

# CORS — allow frontend origin(s) from env
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(classes_router.router)
app.include_router(assignments_router.router)
app.include_router(exercises_router.router)
app.include_router(student_assignments_router.router)
app.include_router(chat_router.router)
app.include_router(teacher_dashboard_router.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "ban-hoc-toan"}


@app.get("/")
async def root():
    return RedirectResponse(url="/docs")
