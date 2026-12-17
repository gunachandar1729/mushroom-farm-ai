from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text
from sqlalchemy.sql import func

from ..core.database import Base


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    deduplication_key = Column(String(255), nullable=False, index=True)
    rule = Column(String(100), nullable=False, index=True)
    severity = Column(String(20), nullable=False, default="warning")
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    source = Column(String(50), nullable=False, default="deterministic")
    value = Column(Float, nullable=True)
    threshold = Column(Float, nullable=True)
    status = Column(String(20), nullable=False, default="open", index=True)
    read_at = Column(DateTime(timezone=True), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(255), nullable=False, unique=True, index=True)
    name = Column(String(255), nullable=True)
    platform = Column(String(50), nullable=True)
    push_token = Column(String(512), nullable=False)
    active = Column(Boolean, nullable=False, default=True)
    last_seen_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"

    id = Column(Integer, primary_key=True, index=True)
    preference_key = Column(String(255), nullable=False, unique=True, index=True, default="default")
    enabled = Column(Boolean, nullable=False, default=True)
    minimum_severity = Column(String(20), nullable=False, default="warning")
    alert_notifications = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
