"""
Tests for the file service module.
"""

import pytest
from pathlib import Path
from app.file_service import (
    generate_unique_filename,
    save_uploaded_file,
    get_file_stats,
    get_file_by_filename,
    get_file_path,
    format_file_size,
    ensure_uploads_directory,
    UPLOADS_DIR,
)
from app.models import FileStatsResponse
from app.database import reset_db


@pytest.fixture
def clean_db():
    """Reset database and clean up files before each test."""
    reset_db()
    # Clean up uploads directory
    if UPLOADS_DIR.exists():
        for file in UPLOADS_DIR.iterdir():
            if file.is_file():
                file.unlink()
    yield
    # Clean up after test
    if UPLOADS_DIR.exists():
        for file in UPLOADS_DIR.iterdir():
            if file.is_file():
                file.unlink()


class TestFileNaming:
    """Test file naming and path handling."""

    def test_generate_unique_filename_preserves_extension(self):
        """Test that unique filename generation preserves file extensions."""
        original = "test.pdf"
        unique = generate_unique_filename(original)
        assert unique.endswith(".pdf")
        assert unique != original
        assert len(unique) > len(original)

    def test_generate_unique_filename_no_extension(self):
        """Test unique filename generation for files without extensions."""
        original = "README"
        unique = generate_unique_filename(original)
        assert not unique.endswith(".")
        assert unique != original

    def test_generate_unique_filename_multiple_extensions(self):
        """Test handling of multiple extensions."""
        original = "backup.tar.gz"
        unique = generate_unique_filename(original)
        assert unique.endswith(".gz")

    def test_unique_filenames_are_different(self):
        """Test that consecutive calls generate different filenames."""
        filename1 = generate_unique_filename("test.txt")
        filename2 = generate_unique_filename("test.txt")
        assert filename1 != filename2


class TestFileUpload:
    """Test file upload and storage functionality."""

    def test_save_uploaded_file_success(self, clean_db):
        """Test successful file upload and storage."""
        content = b"Hello, Earl Box!"
        original_filename = "greeting.txt"
        content_type = "text/plain"

        result = save_uploaded_file(content, original_filename, content_type)

        assert result is not None
        assert result.original_filename == original_filename
        assert result.content_type == content_type
        assert result.file_size == len(content)
        assert result.stored_filename != original_filename
        assert result.id is not None

        # Verify file was actually written to disk
        file_path = Path(result.upload_path)
        assert file_path.exists()
        assert file_path.read_bytes() == content

    def test_save_uploaded_file_creates_directory(self, clean_db):
        """Test that uploads directory is created if it doesn't exist."""
        # Remove directory if it exists
        if UPLOADS_DIR.exists():
            for file in UPLOADS_DIR.iterdir():
                file.unlink()
            UPLOADS_DIR.rmdir()

        content = b"Test content"
        result = save_uploaded_file(content, "test.txt", "text/plain")

        assert result is not None
        assert UPLOADS_DIR.exists()

    def test_save_large_file(self, clean_db):
        """Test uploading a larger file."""
        content = b"x" * 10240  # 10KB file
        original_filename = "large_file.bin"
        content_type = "application/octet-stream"

        result = save_uploaded_file(content, original_filename, content_type)

        assert result is not None
        assert result.file_size == 10240

        # Verify file content
        file_path = Path(result.upload_path)
        assert file_path.read_bytes() == content

    def test_save_file_with_special_characters(self, clean_db):
        """Test uploading files with special characters in filename."""
        content = b"Special file content"
        original_filename = "файл с пробелами & символами.txt"
        content_type = "text/plain"

        result = save_uploaded_file(content, original_filename, content_type)

        assert result is not None
        assert result.original_filename == original_filename
        # Stored filename should be safe (UUID-based)
        assert result.stored_filename.endswith(".txt")


class TestFileRetrieval:
    """Test file retrieval functionality."""

    def test_get_file_by_filename_exists(self, clean_db):
        """Test retrieving an existing file by filename."""
        content = b"Test content"
        uploaded = save_uploaded_file(content, "test.txt", "text/plain")
        assert uploaded is not None

        retrieved = get_file_by_filename(uploaded.stored_filename)

        assert retrieved is not None
        assert retrieved.id == uploaded.id
        assert retrieved.original_filename == uploaded.original_filename

    def test_get_file_by_filename_not_exists(self, clean_db):
        """Test retrieving a non-existent file."""
        result = get_file_by_filename("nonexistent.txt")
        assert result is None

    def test_get_file_path_exists(self, clean_db):
        """Test getting path to an existing file."""
        content = b"Test content"
        uploaded = save_uploaded_file(content, "test.txt", "text/plain")
        assert uploaded is not None

        file_path = get_file_path(uploaded.stored_filename)

        assert file_path is not None
        assert file_path.exists()
        assert file_path.read_bytes() == content

    def test_get_file_path_not_exists(self, clean_db):
        """Test getting path to a non-existent file."""
        result = get_file_path("nonexistent.txt")
        assert result is None


class TestFileStats:
    """Test file statistics functionality."""

    def test_get_file_stats_empty(self, clean_db):
        """Test getting stats when no files are uploaded."""
        stats = get_file_stats()

        assert isinstance(stats, FileStatsResponse)
        assert stats.total_files == 0
        assert stats.total_size == 0

    def test_get_file_stats_single_file(self, clean_db):
        """Test getting stats with one file uploaded."""
        content = b"Hello World"
        save_uploaded_file(content, "hello.txt", "text/plain")

        stats = get_file_stats()

        assert stats.total_files == 1
        assert stats.total_size == len(content)

    def test_get_file_stats_multiple_files(self, clean_db):
        """Test getting stats with multiple files uploaded."""
        files = [
            (b"File 1 content", "file1.txt", "text/plain"),
            (b"File 2 has more content", "file2.txt", "text/plain"),
            (b"x" * 1000, "file3.bin", "application/octet-stream"),
        ]

        total_size = 0
        for content, filename, content_type in files:
            save_uploaded_file(content, filename, content_type)
            total_size += len(content)

        stats = get_file_stats()

        assert stats.total_files == 3
        assert stats.total_size == total_size


class TestUtilities:
    """Test utility functions."""

    def test_format_file_size_bytes(self):
        """Test file size formatting for bytes."""
        assert format_file_size(0) == "0 B"
        assert format_file_size(512) == "512.0 B"
        assert format_file_size(1023) == "1023.0 B"

    def test_format_file_size_kilobytes(self):
        """Test file size formatting for kilobytes."""
        assert format_file_size(1024) == "1.0 KB"
        assert format_file_size(1536) == "1.5 KB"
        assert format_file_size(1048575) == "1024.0 KB"

    def test_format_file_size_megabytes(self):
        """Test file size formatting for megabytes."""
        assert format_file_size(1048576) == "1.0 MB"
        assert format_file_size(1572864) == "1.5 MB"

    def test_format_file_size_gigabytes(self):
        """Test file size formatting for gigabytes."""
        assert format_file_size(1073741824) == "1.0 GB"
        assert format_file_size(1610612736) == "1.5 GB"

    def test_ensure_uploads_directory_exists(self):
        """Test that ensure_uploads_directory creates directory."""
        # Remove directory if it exists
        if UPLOADS_DIR.exists():
            for file in UPLOADS_DIR.iterdir():
                if file.is_file():
                    file.unlink()
            UPLOADS_DIR.rmdir()

        ensure_uploads_directory()
        assert UPLOADS_DIR.exists()
        assert UPLOADS_DIR.is_dir()

    def test_ensure_uploads_directory_already_exists(self):
        """Test that ensure_uploads_directory doesn't fail if directory exists."""
        ensure_uploads_directory()
        ensure_uploads_directory()  # Should not raise
        assert UPLOADS_DIR.exists()


class TestErrorHandling:
    """Test error handling in file operations."""

    def test_save_uploaded_file_empty_content(self, clean_db):
        """Test uploading an empty file."""
        content = b""
        result = save_uploaded_file(content, "empty.txt", "text/plain")

        assert result is not None
        assert result.file_size == 0

        file_path = Path(result.upload_path)
        assert file_path.exists()
        assert file_path.stat().st_size == 0
