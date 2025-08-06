"""
File service for Earl Box - handles file upload, storage, and retrieval operations.
"""

import uuid
import logging
from pathlib import Path
from typing import Optional
from sqlmodel import select, func
from app.database import get_session
from app.models import UploadedFile, FileStatsResponse


UPLOADS_DIR = Path("uploads")


def ensure_uploads_directory() -> None:
    """Create uploads directory if it doesn't exist."""
    UPLOADS_DIR.mkdir(exist_ok=True)


def generate_unique_filename(original_filename: str) -> str:
    """Generate a unique filename to prevent collisions."""
    file_extension = Path(original_filename).suffix
    unique_id = str(uuid.uuid4())
    return f"{unique_id}{file_extension}"


def save_uploaded_file(content: bytes, original_filename: str, content_type: str) -> Optional[UploadedFile]:
    """Save uploaded file to disk and database."""
    ensure_uploads_directory()

    # Generate unique filename
    stored_filename = generate_unique_filename(original_filename)
    upload_path = UPLOADS_DIR / stored_filename

    try:
        # Write file to disk
        with open(upload_path, "wb") as f:
            f.write(content)

        # Save to database
        file_record = UploadedFile(
            original_filename=original_filename,
            stored_filename=stored_filename,
            file_size=len(content),
            content_type=content_type,
            upload_path=str(upload_path),
        )

        with get_session() as session:
            session.add(file_record)
            session.commit()
            session.refresh(file_record)
            return file_record

    except Exception as e:
        # Clean up file if database save fails
        if upload_path.exists():
            upload_path.unlink()
        logging.error(f"Error saving file {original_filename}: {e}")
        raise  # Re-raise for debugging in tests


def get_file_stats() -> FileStatsResponse:
    """Get statistics about uploaded files."""
    with get_session() as session:
        # Get total count
        total_files_result = session.exec(select(func.count()).select_from(UploadedFile)).first()
        total_files = total_files_result if total_files_result is not None else 0

        # Get total size
        total_size_result = session.exec(select(func.coalesce(func.sum(UploadedFile.file_size), 0))).first()
        total_size = total_size_result if total_size_result is not None else 0

        return FileStatsResponse(total_files=total_files, total_size=total_size)


def get_file_by_filename(stored_filename: str) -> Optional[UploadedFile]:
    """Retrieve file record by stored filename."""
    with get_session() as session:
        return session.exec(select(UploadedFile).where(UploadedFile.stored_filename == stored_filename)).first()


def get_file_path(stored_filename: str) -> Optional[Path]:
    """Get the full path to a stored file."""
    file_record = get_file_by_filename(stored_filename)
    if file_record is None:
        return None

    file_path = Path(file_record.upload_path)
    if file_path.exists():
        return file_path

    return None


def format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable format."""
    if size_bytes == 0:
        return "0 B"

    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    size = float(size_bytes)

    while size >= 1024.0 and i < len(size_names) - 1:
        size /= 1024.0
        i += 1

    return f"{size:.1f} {size_names[i]}"
