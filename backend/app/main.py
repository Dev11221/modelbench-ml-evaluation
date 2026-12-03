from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from app.database.session import init_db
from app.api.routes import router
from app.core.config import settings
app=FastAPI(title="ModelBench API",version="1.0.0",description="Train. Evaluate. Compare. Understand.")
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in settings.cors_origins.split(",") if x.strip()],allow_methods=["*"],allow_headers=["*"])
app.include_router(router,prefix="/api")
@app.on_event("startup")
def startup():
    settings.data_dir.mkdir(parents=True,exist_ok=True); (settings.data_dir/"uploads").mkdir(parents=True,exist_ok=True); init_db()
@app.get("/api/health")
def health(): return {"status":"ok","service":"ModelBench"}
front=Path(__file__).resolve().parents[1]/"frontend_dist"
if front.exists(): app.mount("/",StaticFiles(directory=front,html=True),name="frontend")
