from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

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
def read_babies(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    babies = db.query(models.Baby).offset(skip).limit(limit).all()
    return babies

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
def read_activities(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    activities = db.query(models.Activity).offset(skip).limit(limit).all()
    return activities
