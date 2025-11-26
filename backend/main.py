from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import datetime

import models, schemas, database

models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="Baby Activity Tracker API")

# Dependency
def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def read_root():
    return {"message": "Welcome to the Baby Activity Tracker API"}

# Baby Endpoints
@app.post("/babies/", response_model=schemas.Baby)
def create_baby(baby: schemas.BabyCreate, db: Session = Depends(get_db)):
    db_baby = models.Baby(name=baby.name, dob=baby.dob)
    db.add(db_baby)
    db.commit()
    db.refresh(db_baby)
    return db_baby

@app.get("/babies/", response_model=List[schemas.Baby])
def read_babies(
    name: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    query = db.query(models.Baby)
    if name:
        query = query.filter(models.Baby.name.ilike(f"%{name}%"))
    return query.offset(skip).limit(limit).all()

@app.get("/babies/{baby_id}", response_model=schemas.Baby)
def read_baby(baby_id: int, db: Session = Depends(get_db)):
    db_baby = db.query(models.Baby).filter(models.Baby.id == baby_id).first()
    if db_baby is None:
        raise HTTPException(status_code=404, detail="Baby not found")
    return db_baby

# Activity Endpoints
@app.post("/babies/{baby_id}/activities/", response_model=schemas.Activity)
def create_activity_for_baby(
    baby_id: int, activity: schemas.ActivityCreate, db: Session = Depends(get_db)
):
    db_baby = db.query(models.Baby).filter(models.Baby.id == baby_id).first()
    if db_baby is None:
        raise HTTPException(status_code=404, detail="Baby not found")
    
    db_activity = models.Activity(**activity.dict(), baby_id=baby_id)
    db.add(db_activity)
    db.commit()
    db.refresh(db_activity)
    return db_activity

@app.get("/activities/", response_model=List[schemas.Activity])
def read_activities(
    baby_id: Optional[int] = None,
    date: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    query = db.query(models.Activity)

    if baby_id:
        query = query.filter(models.Activity.baby_id == baby_id)

    if date:
        target_date = datetime.strptime(date, "%Y-%m-%d").date()
        query = query.filter(func.date(models.Activity.start_time) == target_date)

    if start_date:
        query = query.filter(models.Activity.start_time >= datetime.strptime(start_date, "%Y-%m-%d"))

    if end_date:
        query = query.filter(models.Activity.start_time <= datetime.strptime(end_date, "%Y-%m-%d"))

    return query.offset(skip).limit(limit).all()
