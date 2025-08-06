"""
Earl Box - Simple file upload website with modern UI design.
"""

import logging
from nicegui import ui, events
from fastapi.responses import FileResponse
from fastapi import HTTPException
from app.file_service import save_uploaded_file, get_file_stats, get_file_path, format_file_size


def create():
    """Create Earl Box application routes and components."""

    # Apply modern color theme
    ui.colors(
        primary="#2563eb",  # Professional blue
        secondary="#64748b",  # Subtle gray
        accent="#10b981",  # Success green
        positive="#10b981",
        negative="#ef4444",  # Error red
        warning="#f59e0b",  # Warning amber
        info="#3b82f6",  # Info blue
    )

    @ui.page("/")
    def index():
        """Main Earl Box page with upload form and statistics."""

        # Page header with gradient background
        with ui.element("div").classes("w-full bg-gradient-to-r from-blue-500 to-purple-600 p-8 text-white"):
            with ui.element("div").classes("max-w-4xl mx-auto text-center"):
                ui.label("Earl Box").classes("text-4xl font-bold mb-2")
                ui.label("Simple & Secure File Storage").classes("text-xl opacity-90")

        # Main content area
        with ui.element("div").classes("max-w-4xl mx-auto p-6"):
            # Statistics section
            stats_container = ui.element("div").classes("mb-8")

            @ui.refreshable
            def show_stats():
                """Display file upload statistics."""
                with stats_container:
                    stats_container.clear()
                    stats = get_file_stats()

                    with ui.row().classes("gap-4 w-full"):
                        # Total files card
                        with ui.card().classes(
                            "p-6 bg-white shadow-lg rounded-xl hover:shadow-xl transition-shadow flex-1"
                        ):
                            ui.label("Total Files").classes("text-sm text-gray-500 uppercase tracking-wider")
                            ui.label(f"{stats.total_files:,}").classes("text-3xl font-bold text-blue-600 mt-2")
                            ui.label("Files uploaded").classes("text-sm text-gray-600")

                        # Total size card
                        with ui.card().classes(
                            "p-6 bg-white shadow-lg rounded-xl hover:shadow-xl transition-shadow flex-1"
                        ):
                            ui.label("Storage Used").classes("text-sm text-gray-500 uppercase tracking-wider")
                            ui.label(format_file_size(stats.total_size)).classes(
                                "text-3xl font-bold text-green-600 mt-2"
                            )
                            ui.label("Total data stored").classes("text-sm text-gray-600")

            show_stats()

            # Upload section
            with ui.card().classes("p-8 shadow-xl rounded-2xl border border-gray-200"):
                ui.label("Upload Your Files").classes("text-2xl font-bold text-gray-800 mb-4")
                ui.label(
                    "Choose any file to upload. We'll store it safely and provide you with a permanent download link."
                ).classes("text-gray-600 mb-6")

                # Upload area with enhanced styling
                upload_area = ui.element("div").classes("relative")

                def handle_upload(e: events.UploadEventArguments):
                    """Handle file upload event."""
                    try:
                        # Get file content and metadata
                        content = e.content.read()
                        original_filename = e.name
                        content_type = e.type or "application/octet-stream"

                        # Validate file size (50MB limit)
                        max_size = 50 * 1024 * 1024  # 50MB
                        if len(content) > max_size:
                            ui.notify(
                                f"File too large. Maximum size is {format_file_size(max_size)}",
                                type="negative",
                                timeout=5000,
                            )
                            return

                        # Save the file
                        uploaded_file = save_uploaded_file(content, original_filename, content_type)

                        if uploaded_file is None:
                            ui.notify("Failed to upload file. Please try again.", type="negative", timeout=5000)
                            return

                        # Show success message with download link
                        file_url = f"/download/{uploaded_file.stored_filename}"

                        ui.notify(f"Successfully uploaded {original_filename}!", type="positive", timeout=3000)

                        # Display download link in a new card
                        show_download_link(uploaded_file.original_filename, file_url, uploaded_file.file_size)

                        # Refresh statistics
                        show_stats.refresh()

                    except Exception as ex:
                        logging.error(f"Upload error: {ex}")
                        ui.notify("Upload failed. Please try again.", type="negative", timeout=5000)

                # File upload component with custom styling
                with upload_area:
                    ui.upload(
                        on_upload=handle_upload,
                        multiple=False,
                        max_file_size=50 * 1024 * 1024,  # 50MB limit
                    ).classes("w-full").props('accept="*/*" color=primary').style(
                        "border: 2px dashed #cbd5e1; "
                        "border-radius: 12px; "
                        "background: #f8fafc; "
                        "min-height: 120px; "
                        "transition: all 0.3s ease;"
                    ).props("drag-over-color=blue-100")

                ui.label("Maximum file size: 50MB").classes("text-sm text-gray-500 mt-2")

            # Recent downloads section
            downloads_container = ui.element("div").classes("mt-8")

            def show_download_link(filename: str, url: str, file_size: int):
                """Display a download link card for uploaded file."""
                with downloads_container:
                    with ui.card().classes(
                        "p-6 bg-gradient-to-r from-green-50 to-blue-50 border border-green-200 shadow-md rounded-xl mb-4"
                    ):
                        with ui.row().classes("items-center justify-between w-full"):
                            with ui.column().classes("flex-1"):
                                ui.label("File Ready for Download").classes(
                                    "text-sm text-green-600 font-semibold uppercase tracking-wider"
                                )
                                ui.label(filename).classes("text-lg font-bold text-gray-800 mt-1")
                                ui.label(f"Size: {format_file_size(file_size)}").classes("text-sm text-gray-600")

                            with ui.column().classes("items-end"):
                                ui.button("Download", on_click=lambda: ui.download(url)).classes(
                                    "bg-green-500 hover:bg-green-600 text-white px-6 py-2 rounded-lg shadow-md transition-colors"
                                )

                                # Copy link button
                                ui.button(
                                    "Copy Link", on_click=lambda _=None, u=url: copy_link_to_clipboard(u)
                                ).classes(
                                    "mt-2 bg-blue-500 hover:bg-blue-600 text-white px-4 py-1 text-sm rounded transition-colors"
                                )

        # Footer
        with ui.element("div").classes("mt-16 py-8 bg-gray-800 text-white"):
            with ui.element("div").classes("max-w-4xl mx-auto text-center"):
                ui.label("Created by Earl Store❤️").classes("text-lg")

    def copy_link_to_clipboard(url: str):
        """Copy download link to clipboard."""
        # Get the base URL from the current request context
        if ui.context.client and ui.context.client.request:
            base_url = str(ui.context.client.request.base_url).rstrip("/")
            full_url = f"{base_url}{url}"
        else:
            # Fallback if context is not available
            full_url = url
        ui.run_javascript(f'navigator.clipboard.writeText("{full_url}")')
        ui.notify("Download link copied to clipboard!", type="info", timeout=2000)

    # File download endpoint
    @ui.page("/download/{filename}")
    def download_file(filename: str):
        """Serve uploaded files for download."""
        file_path = get_file_path(filename)

        if file_path is None:
            raise HTTPException(status_code=404, detail="File not found")

        # Get original filename for better download experience
        from app.file_service import get_file_by_filename

        file_record = get_file_by_filename(filename)
        original_name = file_record.original_filename if file_record else filename

        return FileResponse(path=str(file_path), filename=original_name, media_type="application/octet-stream")
