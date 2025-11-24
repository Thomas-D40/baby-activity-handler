from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

# Activity Schemas
class ActivityBase(BaseModel):
    type: str
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    details: Optional[str] = None

class ActivityCreate(ActivityBase):
    pass

class Activity(ActivityBase):
    id: int
    baby_id: int

    class Config:
        orm_mode = True

# Baby Schemas
class BabyBase(BaseModel):
    name: str
    dob: Optional[datetime] = None

class BabyCreate(BabyBase):
    pass

class Baby(BabyBase):
    id: int
    activities: List[Activity] = []

    class Config:
        orm_mode = True
