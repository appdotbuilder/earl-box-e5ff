from sqlmodel import SQLModel, Field
from datetime import datetime
from typing import Optional


class UploadedFile(SQLModel, table=True):
    """Model for tracking uploaded files in the Earl Box system."""

    __tablename__ = "uploaded_files"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    original_filename: str = Field(max_length=255)
    stored_filename: str = Field(max_length=255, unique=True)
    file_size: int = Field(ge=0)  # Size in bytes, must be >= 0
    content_type: str = Field(max_length=100)
    upload_path: str = Field(max_length=500)  # Path relative to uploads folder
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)


class FileUploadRequest(SQLModel, table=False):
    """Schema for validating file upload requests."""

    original_filename: str = Field(max_length=255)
    content_type: str = Field(max_length=100)
    file_size: int = Field(ge=0)


class FileUploadResponse(SQLModel, table=False):
    """Schema for file upload response with access information."""

    id: int
    original_filename: str
    stored_filename: str
    file_size: int
    content_type: str
    access_url: str
    uploaded_at: str  # ISO format datetime string


class FileStatsResponse(SQLModel, table=False):
    """Schema for file statistics response."""

    total_files: int
    total_size: int  # Total size in bytes
