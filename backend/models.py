from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class Baby(Base):
    __tablename__ = "babies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    dob = Column(DateTime, nullable=True)
    
    activities = relationship("Activity", back_populates="baby")

class Activity(Base):
    __tablename__ = "activities"

    id = Column(Integer, primary_key=True, index=True)
    baby_id = Column(Integer, ForeignKey("babies.id"))
    type = Column(String, index=True)  # e.g., "sleep", "eat", "diaper"
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    details = Column(Text, nullable=True)  # JSON string or plain text
    
    baby = relationship("Baby", back_populates="activities")
