
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from backend.database.db import Base, engine
from backend.database import models
from backend.routers import (
    projects,
    requirements,
    test_cases,
    documents,
    use_cases,
    scenarios
)
from backend.routers import test_executions

# Directorio principal del backend
BASE_DIR = Path(__file__).resolve().parent

# Crear las tablas de la base de datos
Base.metadata.create_all(bind=engine)

# Configurar plantillas HTML
templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)

app = FastAPI(
    title="AI QA Agent",
    description="Plataforma inteligente para la automatización de pruebas de software",
    version="0.1.0"
)

# Archivos estáticos: CSS, JavaScript e imágenes
app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "static")),
    name="static"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Conectar módulo de proyectos
app.include_router(projects.router)
app.include_router(requirements.router)
app.include_router(test_cases.router)
app.include_router(documents.router)
app.include_router(use_cases.router)
app.include_router(scenarios.router)
app.include_router(test_executions.router)

@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={}
    )


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "AI QA Agent"
    }

