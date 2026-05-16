from __future__ import annotations
import json
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field

class AppConfig(BaseModel):
    default_format: Literal["text", "json", "html", "csv"] = "text"
    offline: bool = True
    max_file_mb: int = Field(default=50, ge=1, le=1024)
    redact_output: bool = True

def load_config(path: Path) -> AppConfig:
    text = path.read_text(encoding="utf-8")
    data = json.loads(text) if path.suffix.lower() == ".json" else {}
    if not data:
        for line in text.splitlines():
            s=line.strip()
            if s and not s.startswith("#") and "=" in s:
                k,v=s.split("=",1); c=v.strip().strip('"').strip("'"); data[k.strip()] = True if c.lower()=="true" else False if c.lower()=="false" else int(c) if c.isdigit() else c
    return AppConfig(**data)
