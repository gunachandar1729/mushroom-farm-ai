from sqlalchemy import Column, DateTime, Float, Integer, String
from sqlalchemy.sql import func

from ..core.database import Base


class ContaminationAlert(Base):
    __tablename__ = "contamination_alerts"

    id = Column(Integer, primary_key=True, index=True)
    image_url = Column(String(2048), nullable=False, unique=True)
    confidence = Column(Float, nullable=False)
    region_count = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
