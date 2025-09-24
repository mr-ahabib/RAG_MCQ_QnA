import os
import re
import aiofiles
from typing import List
import uuid


def clean_text(s: str) -> str:
    if not s:
        return ""
    # Replace unwanted characters
    s = s.replace("\r", " ").replace("\u00a0", " ")
    # Strip each line
    s = "\n".join(line.strip() for line in s.splitlines())
    # Collapse multiple spaces
    s = " ".join(s.split())
    return s.strip()

async def save_uploaded_file(file, file_id: str) -> str:
    # Ensure the upload folder exists
    upload_dir = "data/uploaded_files"
    os.makedirs(upload_dir, exist_ok=True)

    file_path = os.path.join(upload_dir, f"{file_id}.pdf")
    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)
    return file_path


def generate_file_id() -> str:
    return str(uuid.uuid4())
