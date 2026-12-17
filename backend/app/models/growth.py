from sqlalchemy import Column, DateTime, Float, Integer, String
from sqlalchemy.sql import func

from ..core.database import Base


class GrowthMeasurement(Base):
    __tablename__ = "growth_measurements"

    id = Column(Integer, primary_key=True, index=True)
    image_url = Column(String(2048), nullable=True, index=True)
    camera_angle = Column(String(64), nullable=False)
    stack_row = Column(Integer, nullable=True)
    stack_col = Column(Integer, nullable=True)
    center_x = Column(Float, nullable=False)
    center_y = Column(Float, nullable=False)
    diameter_px = Column(Float, nullable=False)
    diameter_cm = Column(Float, nullable=True)
    confidence = Column(Float, nullable=False)
    captured_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
