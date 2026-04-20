"""
File Manager Tool — Create, read, edit files and directories.
Used by agents to save their output.
"""
import os
from datetime import datetime


class FileManager:
    """Manages file system operations."""

    def __init__(self, base_dir: str = "./workspace"):
        self.base_dir = base_dir
        os.makedirs(base_dir, exist_ok=True)

    def create_directory(self, dir_path: str) -> str:
        full_path = os.path.join(self.base_dir, dir_path)
        os.makedirs(full_path, exist_ok=True)
        return f"Directory created: {full_path}"

    def write_file(self, file_path: str, content: str) -> str:
        full_path = os.path.join(self.base_dir, file_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        size = os.path.getsize(full_path)
        return f"File saved: {full_path} ({size:,} bytes)"

    def read_file(self, file_path: str) -> str:
        full_path = os.path.join(self.base_dir, file_path)
        if not os.path.exists(full_path):
            return f"[Error] File not found: {full_path}"
        with open(full_path, "r", encoding="utf-8") as f:
            return f.read()

    def append_file(self, file_path: str, content: str) -> str:
        full_path = os.path.join(self.base_dir, file_path)
        with open(full_path, "a", encoding="utf-8") as f:
            f.write(content)
        return f"Content appended: {full_path}"

    def list_files(self, dir_path: str = "") -> list[str]:
        full_path = os.path.join(self.base_dir, dir_path)
        if not os.path.exists(full_path):
            return []
        files = []
        for root, dirs, filenames in os.walk(full_path):
            for filename in filenames:
                rel_path = os.path.relpath(os.path.join(root, filename), self.base_dir)
                files.append(rel_path)
        return files

    def file_exists(self, file_path: str) -> bool:
        return os.path.exists(os.path.join(self.base_dir, file_path))

    def get_file_info(self, file_path: str) -> dict:
        full_path = os.path.join(self.base_dir, file_path)
        if not os.path.exists(full_path):
            return {"error": "File not found"}
        stat = os.stat(full_path)
        return {
            "path": full_path,
            "size_bytes": stat.st_size,
            "created": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        }
