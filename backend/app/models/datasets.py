from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.sql import func

from ..core.database import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(String(36), primary_key=True)
    dataset_name = Column(String(255), nullable=False)
    dataset_version = Column(Integer, nullable=False, default=1)
    upload_date = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    source_filename = Column(String(255), nullable=False)
    source_archive_path = Column(Text, nullable=True)
    dataset_type = Column(String(50), nullable=False)
    image_count = Column(Integer, nullable=False, default=0)
    annotation_count = Column(Integer, nullable=False, default=0)
    class_count = Column(Integer, nullable=False, default=0)
    status = Column(String(50), nullable=False, default="Imported")
    metadata_json = Column(Text, nullable=False, default="{}")


class DatasetImage(Base):
    __tablename__ = "dataset_images"

    id = Column(String(36), primary_key=True)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    relative_path = Column(Text, nullable=False)
    image_path = Column(Text, nullable=False)
    width = Column(Integer, nullable=False)
    height = Column(Integer, nullable=False)
    split = Column(String(20), nullable=True)
    classification_label = Column(String(255), nullable=True)
    source_label_path = Column(Text, nullable=True)
    original_label_text = Column(Text, nullable=False, default="")
    review_status = Column(String(30), nullable=False, default="needs_review")


class DatasetClass(Base):
    __tablename__ = "dataset_classes"
    __table_args__ = (UniqueConstraint("dataset_id", "class_id", name="uq_dataset_class_id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    class_id = Column(Integer, nullable=False)
    name = Column(String(80), nullable=False)
    display_name = Column(String(120), nullable=False)
    description = Column(Text, nullable=False, default="")
    color = Column(String(7), nullable=False, default="#d9f178")
    sort_order = Column(Integer, nullable=False, default=0)


class ImageAnnotation(Base):
    __tablename__ = "image_annotations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    image_id = Column(String(36), ForeignKey("dataset_images.id", ondelete="CASCADE"), nullable=False, index=True)
    class_id = Column(Integer, nullable=False)
    class_name = Column(String(100), nullable=False)
    x_center = Column(Float, nullable=False)
    y_center = Column(Float, nullable=False)
    width = Column(Float, nullable=False)
    height = Column(Float, nullable=False)
    coordinate_scale = Column(String(20), nullable=False, default="normalized")


class AnnotationProvenance(Base):
    __tablename__ = "annotation_provenance"

    annotation_id = Column(Integer, ForeignKey("image_annotations.id", ondelete="CASCADE"), primary_key=True)
    source = Column(String(30), nullable=False, default="manual")
    confidence = Column(Float, nullable=True)
    verified = Column(Boolean, nullable=False, default=True)


class AnnotationRevision(Base):
    __tablename__ = "annotation_revisions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    image_id = Column(String(36), ForeignKey("dataset_images.id", ondelete="CASCADE"), nullable=False, index=True)
    revision_number = Column(Integer, nullable=False)
    annotation_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class AnnotationReviewEvent(Base):
    __tablename__ = "annotation_review_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    image_id = Column(String(36), ForeignKey("dataset_images.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_status = Column(String(30), nullable=True)
    review_status = Column(String(30), nullable=False)
    annotator = Column(String(120), nullable=False, default="")
    notes = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class DatasetInspection(Base):
    __tablename__ = "dataset_inspections"

    id = Column(String(36), primary_key=True)
    source_filename = Column(String(255), nullable=False)
    original_archive_path = Column(Text, nullable=False)
    inspection_json = Column(Text, nullable=False)
    imported_dataset_id = Column(String(36), ForeignKey("datasets.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
