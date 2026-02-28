"""Sandboxed file and directory operations for BSML.

Implements <cffile> and <cfdirectory> tag functionality with
path traversal prevention, confining all operations to a
configurable sandbox root directory.
"""

from __future__ import annotations

import fnmatch
import logging
import mimetypes
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, BinaryIO

from bsml.runtime.exceptions import BSMLError


logger: logging.Logger = logging.getLogger(__name__)


class FileServiceError(BSMLError):
    """Raised when a file service operation fails."""
    pass


class SandboxViolationError(FileServiceError):
    """Raised when a path operation attempts to escape the sandbox."""
    pass


class FileService:
    """Sandboxed file and directory operations.

    All path parameters are resolved relative to the sandbox root.
    Any attempt to access paths outside the sandbox will raise
    SandboxViolationError.
    """

    def __init__(self, sandbox_root: str | Path):
        self._sandbox_root: Path = Path(sandbox_root).resolve()
        if not self._sandbox_root.is_dir():
            raise FileServiceError(
                f"Sandbox root does not exist or is not a directory: {self._sandbox_root}"
            )

    @property
    def sandbox_root(self) -> Path:
        """Return the resolved sandbox root directory."""
        return self._sandbox_root

    def _resolve_path(self, path: str | Path) -> Path:
        """Resolve a path and validate it lies within the sandbox.

        The path is resolved against the sandbox root. After resolution,
        the resulting absolute path must be equal to or a child of the
        sandbox root -- otherwise a SandboxViolationError is raised.
        """
        candidate: Path = Path(path)
        if not candidate.is_absolute():
            candidate = self._sandbox_root / candidate
        resolved: Path = candidate.resolve()

        # The resolved path must start with the sandbox root
        try:
            resolved.relative_to(self._sandbox_root)
        except ValueError:
            raise SandboxViolationError(
                f"Path '{path}' resolves to '{resolved}' which is outside "
                f"the sandbox root '{self._sandbox_root}'"
            )

        return resolved

    # ------------------------------------------------------------------
    # File operations
    # ------------------------------------------------------------------

    def read_file(self, path: str | Path, charset: str = "utf-8") -> str:
        """Read and return the contents of a file as a string."""
        resolved: Path = self._resolve_path(path)
        try:
            return resolved.read_text(encoding=charset)
        except Exception as e:
            logger.error("Failed to read file '%s': %s: %s", resolved, type(e).__name__, str(e))
            raise FileServiceError(f"Cannot read file '{resolved}': {type(e).__name__}: {str(e)}") from e

    def write_file(self, path: str | Path, content: str, charset: str = "utf-8") -> None:
        """Write content to a file, creating parent directories as needed."""
        resolved: Path = self._resolve_path(path)
        try:
            resolved.parent.mkdir(parents=True, exist_ok=True)
            resolved.write_text(content, encoding=charset)
        except Exception as e:
            logger.error("Failed to write file '%s': %s: %s", resolved, type(e).__name__, str(e))
            raise FileServiceError(f"Cannot write file '{resolved}': {type(e).__name__}: {str(e)}") from e

    def append_file(self, path: str | Path, content: str, charset: str = "utf-8") -> None:
        """Append content to a file, creating it if it does not exist."""
        resolved: Path = self._resolve_path(path)
        try:
            resolved.parent.mkdir(parents=True, exist_ok=True)
            with open(resolved, "a", encoding=charset) as f:
                f.write(content)
        except Exception as e:
            logger.error("Failed to append to file '%s': %s: %s", resolved, type(e).__name__, str(e))
            raise FileServiceError(f"Cannot append to file '{resolved}': {type(e).__name__}: {str(e)}") from e

    def delete_file(self, path: str | Path) -> None:
        """Delete a file."""
        resolved: Path = self._resolve_path(path)
        try:
            resolved.unlink()
        except Exception as e:
            logger.error("Failed to delete file '%s': %s: %s", resolved, type(e).__name__, str(e))
            raise FileServiceError(f"Cannot delete file '{resolved}': {type(e).__name__}: {str(e)}") from e

    def rename_file(self, source: str | Path, destination: str | Path) -> None:
        """Rename (move) a file within the sandbox."""
        resolved_src: Path = self._resolve_path(source)
        resolved_dst: Path = self._resolve_path(destination)
        try:
            resolved_dst.parent.mkdir(parents=True, exist_ok=True)
            resolved_src.rename(resolved_dst)
        except Exception as e:
            logger.error(
                "Failed to rename '%s' to '%s': %s: %s",
                resolved_src, resolved_dst, type(e).__name__, str(e),
            )
            raise FileServiceError(
                f"Cannot rename '{resolved_src}' to '{resolved_dst}': {type(e).__name__}: {str(e)}"
            ) from e

    def copy_file(self, source: str | Path, destination: str | Path) -> None:
        """Copy a file within the sandbox."""
        resolved_src: Path = self._resolve_path(source)
        resolved_dst: Path = self._resolve_path(destination)
        try:
            resolved_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(resolved_src), str(resolved_dst))
        except Exception as e:
            logger.error(
                "Failed to copy '%s' to '%s': %s: %s",
                resolved_src, resolved_dst, type(e).__name__, str(e),
            )
            raise FileServiceError(
                f"Cannot copy '{resolved_src}' to '{resolved_dst}': {type(e).__name__}: {str(e)}"
            ) from e

    def upload_file(self, file_field: BinaryIO, destination: str | Path) -> dict[str, Any]:
        """Save an uploaded file to the sandbox and return metadata.

        The file_field should be a file-like object (e.g. from
        Flask's request.files). The destination is the directory
        where the file should be saved.

        Returns a dict matching ColdFusion's cffile upload result:
            serverFile, serverDirectory, serverFileExt, fileSize, contentType
        """
        resolved_dir: Path = self._resolve_path(destination)

        # Extract the original filename from the file field
        filename: str = getattr(file_field, "filename", None) or "upload"
        # Sanitize: strip directory components from the uploaded filename
        filename = Path(filename).name

        resolved_file: Path = resolved_dir / filename
        # Validate the final file path is still inside the sandbox
        self._resolve_path(resolved_file)

        try:
            resolved_dir.mkdir(parents=True, exist_ok=True)
            with open(resolved_file, "wb") as out:
                # Read in chunks to handle large files
                while True:
                    chunk: bytes = file_field.read(8192)
                    if not chunk:
                        break
                    out.write(chunk)

            file_ext: str = resolved_file.suffix.lstrip(".")
            content_type: str = (
                getattr(file_field, "content_type", None)
                or mimetypes.guess_type(filename)[0]
                or "application/octet-stream"
            )
            file_size: int = resolved_file.stat().st_size

            result: dict[str, Any] = {
                "serverFile": resolved_file.name,
                "serverDirectory": str(resolved_dir),
                "serverFileExt": file_ext,
                "fileSize": file_size,
                "contentType": content_type,
            }
            return result

        except Exception as e:
            logger.error("Failed to upload file to '%s': %s: %s", resolved_dir, type(e).__name__, str(e))
            raise FileServiceError(
                f"Cannot upload file to '{resolved_dir}': {type(e).__name__}: {str(e)}"
            ) from e

    # ------------------------------------------------------------------
    # Directory operations
    # ------------------------------------------------------------------

    def list_directory(self, path: str | Path, filter: str = "*") -> list[dict[str, Any]]:
        """List the contents of a directory, optionally filtered by a glob pattern.

        Returns a list of dicts with keys: name, directory, size, type, dateLastModified.
        """
        resolved: Path = self._resolve_path(path)
        if not resolved.is_dir():
            raise FileServiceError(f"Not a directory: '{resolved}'")

        entries: list[dict[str, Any]] = []
        try:
            for item in sorted(resolved.iterdir()):
                if not fnmatch.fnmatch(item.name, filter):
                    continue

                stat: os.stat_result = item.stat()
                entry_type: str = "dir" if item.is_dir() else "file"
                date_modified: datetime = datetime.fromtimestamp(
                    stat.st_mtime, tz=timezone.utc
                )

                entry: dict[str, Any] = {
                    "name": item.name,
                    "directory": str(resolved),
                    "size": stat.st_size,
                    "type": entry_type,
                    "dateLastModified": date_modified,
                }
                entries.append(entry)
        except Exception as e:
            logger.error("Failed to list directory '%s': %s: %s", resolved, type(e).__name__, str(e))
            raise FileServiceError(
                f"Cannot list directory '{resolved}': {type(e).__name__}: {str(e)}"
            ) from e

        return entries

    def create_directory(self, path: str | Path) -> None:
        """Create a directory (and any missing parents) within the sandbox."""
        resolved: Path = self._resolve_path(path)
        try:
            resolved.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            logger.error("Failed to create directory '%s': %s: %s", resolved, type(e).__name__, str(e))
            raise FileServiceError(
                f"Cannot create directory '{resolved}': {type(e).__name__}: {str(e)}"
            ) from e

    def delete_directory(self, path: str | Path) -> None:
        """Delete a directory and all its contents within the sandbox."""
        resolved: Path = self._resolve_path(path)
        if not resolved.is_dir():
            raise FileServiceError(f"Not a directory: '{resolved}'")
        # Prevent deleting the sandbox root itself
        if resolved == self._sandbox_root:
            raise SandboxViolationError("Cannot delete the sandbox root directory")
        try:
            shutil.rmtree(str(resolved))
        except Exception as e:
            logger.error("Failed to delete directory '%s': %s: %s", resolved, type(e).__name__, str(e))
            raise FileServiceError(
                f"Cannot delete directory '{resolved}': {type(e).__name__}: {str(e)}"
            ) from e

    # ------------------------------------------------------------------
    # Existence checks
    # ------------------------------------------------------------------

    def file_exists(self, path: str | Path) -> bool:
        """Return True if the path points to an existing file inside the sandbox."""
        try:
            resolved: Path = self._resolve_path(path)
        except SandboxViolationError:
            return False
        return resolved.is_file()

    def directory_exists(self, path: str | Path) -> bool:
        """Return True if the path points to an existing directory inside the sandbox."""
        try:
            resolved: Path = self._resolve_path(path)
        except SandboxViolationError:
            return False
        return resolved.is_dir()
