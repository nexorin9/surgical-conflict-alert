import re
from datetime import datetime, time
from enum import Enum
from typing import Optional

from pydantic import BaseModel, field_validator


class ConflictType(str, Enum):
    UNREADY = "UNREADY"
    WINDOW_TOO_SHORT = "WINDOW_TOO_SHORT"


class Severity(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class SurgeryRecord(BaseModel):
    surgery_id: str
    surgery_time: str  # HH:MM format
    or_id: str
    surgery_type: str
    cssd_finish_time: str  # HH:MM format
    cleaning_duration_min: int

    @field_validator("surgery_time", "cssd_finish_time")
    @classmethod
    def validate_time_format(cls, v: str) -> str:
        if not re.match(r"^\d{2}:\d{2}$", v):
            raise ValueError(f"Invalid time format: {v}, expected HH:MM")
        return v

    @field_validator("or_id")
    @classmethod
    def normalize_or_id(cls, v: str) -> str:
        # Remove Chinese characters like 号间
        v = re.sub(r"号间", "", v).strip()
        return v


class CSSDRecord(BaseModel):
    surgery_id: str
    cssd_finish_time: str  # HH:MM format
    cleaning_duration_min: int

    @field_validator("cssd_finish_time")
    @classmethod
    def validate_time_format(cls, v: str) -> str:
        if not re.match(r"^\d{2}:\d{2}$", v):
            raise ValueError(f"Invalid time format: {v}, expected HH:MM")
        return v


class Conflict(BaseModel):
    conflict_id: str
    surgery_id: str
    or_id: str
    conflict_type: ConflictType
    gap_min: int
    suggested_time: str  # HH:MM format
    severity: Severity

    @field_validator("suggested_time")
    @classmethod
    def validate_time_format(cls, v: str) -> str:
        if not re.match(r"^\d{2}:\d{2}$", v):
            raise ValueError(f"Invalid time format: {v}, expected HH:MM")
        return v
