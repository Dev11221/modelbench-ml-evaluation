from datetime import datetime
from pathlib import Path
from uuid import uuid4
import json
import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, joinedload
from app.core.config import settings
from app.database.session import get_db
from app.database.models import Dataset, Experiment, ModelRun
from app.schemas.experiment import ExperimentCreate
from app.services.dataset_service import read_csv,profile,preview
from app.ml.trainer import train_models
router=APIRouter()
def dataset_json(d): return {"id":d.id,"name":d.name,"filename":d.filename,"rows_count":d.rows_count,"columns_count":d.columns_count,"column_metadata":d.column_metadata,"created_at":d.created_at.isoformat()}
def experiment_json(e): return {"id":e.id,"dataset_id":e.dataset_id,"dataset_name":e.dataset.name,"name":e.name,"target_column":e.target_column,"test_size":e.test_size,"random_state":e.random_state,"status":e.status,"created_at":e.created_at.isoformat(),"completed_at":e.completed_at.isoformat() if e.completed_at else None,"runs":[{"id":r.id,"algorithm":r.algorithm,"metrics":r.metrics,"confusion_matrix":r.confusion_matrix,"class_labels":(r.metrics or {}).get("class_labels",[]),"roc_data":r.roc_data,"feature_importance":r.feature_importance,"training_time":r.training_time,"status":r.status,"error_message":r.error_message} for r in e.runs]}
@router.post("/datasets/upload")
async def upload(file:UploadFile=File(...),db:Session=Depends(get_db)):
    if not file.filename or Path(file.filename).suffix.lower()!=".csv": raise HTTPException(415,"Upload a .csv file")
    content=await file.read(settings.max_upload_mb*1024*1024+1)
    if len(content)>settings.max_upload_mb*1024*1024: raise HTTPException(413,f"Maximum upload size is {settings.max_upload_mb} MB")
    path=settings.data_dir/"uploads"/f"{uuid4().hex}.csv"; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(content)
    try: df=read_csv(path)
    except Exception: path.unlink(missing_ok=True); raise
    p=profile(df); row=Dataset(name=Path(file.filename).stem[:200],filename=Path(file.filename).name[:255],file_path=str(path.resolve()),rows_count=p["rows"],columns_count=p["columns"],column_metadata=p["column_metadata"]); db.add(row); db.commit(); db.refresh(row)
    return {**dataset_json(row),**p,"preview":preview(df)}
@router.get("/datasets")
def datasets(db:Session=Depends(get_db)): return [dataset_json(x) for x in db.query(Dataset).order_by(Dataset.created_at.desc()).all()]
@router.get("/datasets/{dataset_id}")
def dataset_detail(dataset_id:int,db:Session=Depends(get_db)):
    d=db.get(Dataset,dataset_id)
    if not d: raise HTTPException(404,"Dataset not found")
    return dataset_json(d)
@router.get("/datasets/{dataset_id}/preview")
def dataset_preview(dataset_id:int,db:Session=Depends(get_db)):
    d=db.get(Dataset,dataset_id)
    if not d: raise HTTPException(404,"Dataset not found")
    df=read_csv(d.file_path); return {**profile(df),**preview(df)}
@router.delete("/datasets/{dataset_id}",status_code=204)
def delete_dataset(dataset_id:int,db:Session=Depends(get_db)):
    d=db.get(Dataset,dataset_id)
    if not d: raise HTTPException(404,"Dataset not found")
    Path(d.file_path).unlink(missing_ok=True); db.delete(d); db.commit()
@router.post("/experiments")
def create_experiment(payload:ExperimentCreate,db:Session=Depends(get_db)):
    d=db.get(Dataset,payload.dataset_id)
    if not d: raise HTTPException(404,"Dataset not found")
    if payload.target_column not in [x["name"] for x in d.column_metadata]: raise HTTPException(422,"Target column is not in this dataset")
    if len(set(payload.algorithms))!=len(payload.algorithms): raise HTTPException(422,"Choose each algorithm only once")
    e=Experiment(dataset_id=d.id,name=payload.name,target_column=payload.target_column,test_size=payload.test_size,random_state=payload.random_state,status="RUNNING"); db.add(e); db.flush()
    try:
        df=read_csv(d.file_path); results=train_models(df,payload.target_column,payload.algorithms,payload.test_size,payload.random_state)
        for result in results:
            metrics={**result["metrics"],"class_labels":result["class_labels"]}
            db.add(ModelRun(experiment_id=e.id,algorithm=result["algorithm"],metrics=metrics,confusion_matrix=result["confusion_matrix"],roc_data=result["roc_data"],feature_importance=result["feature_importance"],training_time=result["training_time"],status="COMPLETED"))
        e.status="COMPLETED"; e.completed_at=datetime.utcnow()
    except Exception as exc:
        e.status="FAILED"; e.completed_at=datetime.utcnow(); db.add(ModelRun(experiment_id=e.id,algorithm=payload.algorithms[0],status="FAILED",error_message=str(exc)[:1000]))
    db.commit(); e=db.query(Experiment).options(joinedload(Experiment.dataset),joinedload(Experiment.runs)).filter_by(id=e.id).first()
    return experiment_json(e)
@router.get("/experiments")
def experiments(db:Session=Depends(get_db)):
    rows=db.query(Experiment).options(joinedload(Experiment.dataset),joinedload(Experiment.runs)).order_by(Experiment.created_at.desc()).all(); return [experiment_json(e) for e in rows]
@router.get("/experiments/{experiment_id}")
def experiment_detail(experiment_id:int,db:Session=Depends(get_db)):
    e=db.query(Experiment).options(joinedload(Experiment.dataset),joinedload(Experiment.runs)).filter_by(id=experiment_id).first()
    if not e: raise HTTPException(404,"Experiment not found")
    return experiment_json(e)
@router.get("/experiments/{experiment_id}/compare")
def compare(experiment_id:int,db:Session=Depends(get_db)):
    e=db.query(Experiment).options(joinedload(Experiment.dataset),joinedload(Experiment.runs)).filter_by(id=experiment_id).first()
    if not e: raise HTTPException(404,"Experiment not found")
    return {"experiment_id":e.id,"name":e.name,"models":[{"algorithm":r.algorithm,"metrics":r.metrics,"training_time":r.training_time,"status":r.status} for r in e.runs]}
@router.get("/experiments/{experiment_id}/report")
def report(experiment_id:int,db:Session=Depends(get_db)):
    e=db.query(Experiment).options(joinedload(Experiment.dataset),joinedload(Experiment.runs)).filter_by(id=experiment_id).first()
    if not e: raise HTTPException(404,"Experiment not found")
    return JSONResponse(experiment_json(e),headers={"Content-Disposition":f'attachment; filename="modelbench-experiment-{e.id}.json"'})
