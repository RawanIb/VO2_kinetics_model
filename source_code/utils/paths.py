import re
import shutil
from pathlib import Path


def clear_directory(directory: Path):
    if directory.exists() and directory.is_dir():
        shutil.rmtree(directory)
    directory.mkdir(parents=True, exist_ok=True)


def sanitize_path_string(path_string: str) -> str:
    # Remove invalid characters for file paths (e.g., Windows OS invalid characters)
    sanitized = re.sub(r'[<>:"/\\|?*]', '', path_string)
    # Replace spaces with underscores
    sanitized = re.sub(r'\n', '_', sanitized)
    return sanitized
