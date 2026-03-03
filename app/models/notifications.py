from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, UTC

from app.database.database import Base


class Event(Base):
    __tablename__ = 'events'
    id = Column(Integer, primary_key=True)
    event_id = Column(String(36), unique=True, nullable=False, index=True)  # UUID from SecurityEvent
    source_id = Column(String(100), nullable=False, index=True)  # Simple string: "camera-1", "video", "dji"
    captured_at = Column(DateTime, nullable=False, index=True)  # Real capture time from frame
    timestamp = Column(Float, nullable=False)  # Frame timestamp
    detections_count = Column(Integer, nullable=False, default=0)
    model_name = Column(String(50), nullable=False)
    saved_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC))

    def __repr__(self):
        return f"<Event(event_id={self.event_id}, source={self.source_id}, count={self.detections_count})>"
