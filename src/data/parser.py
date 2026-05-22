import re
import csv
from datetime import datetime, time
from enum import Enum
from typing import Optional, List, Tuple
from pathlib import Path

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


def _normalize_or_id(or_id: str) -> str:
    """Normalize or_id: remove 号间, leading zeros, etc."""
    # Remove 号间, 号, 间
    cleaned = re.sub(r"号间|号|间", "", or_id).strip()
    # Try to convert to integer then back to string to remove leading zeros
    try:
        cleaned = str(int(cleaned))
    except ValueError:
        pass
    return cleaned


def _parse_time(time_str: str) -> str:
    """Parse and validate time string in HH:MM format."""
    time_str = time_str.strip()
    if not re.match(r"^\d{2}:\d{2}$", time_str):
        raise ValueError(f"Invalid time format: {time_str}, expected HH:MM")
    return time_str


def parse_surgery_schedule(filepath: str) -> Tuple[List[SurgeryRecord], List[str]]:
    """
    Parse surgery schedule CSV file.

    Returns:
        Tuple of (list of SurgeryRecord, list of skipped row info)
    """
    records: List[SurgeryRecord] = []
    skipped_rows: List[str] = []

    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row_num, row in enumerate(reader, start=2):  # start=2 because row 1 is header
            try:
                # Map CSV columns to SurgeryRecord fields
                surgery_id = row.get('surgery_id', '').strip()
                surgery_time = _parse_time(row.get('surgery_time', ''))
                or_id = _normalize_or_id(row.get('or_id', ''))
                surgery_type = row.get('surgery_type', '').strip()
                cssd_finish_time = _parse_time(row.get('cssd_finish_time', ''))
                cleaning_duration_min = int(row.get('cleaning_duration_min', '0'))

                record = SurgeryRecord(
                    surgery_id=surgery_id,
                    surgery_time=surgery_time,
                    or_id=or_id,
                    surgery_type=surgery_type,
                    cssd_finish_time=cssd_finish_time,
                    cleaning_duration_min=cleaning_duration_min
                )
                records.append(record)
            except Exception as e:
                skipped_rows.append(f"Row {row_num}: {str(e)}")

    return records, skipped_rows


def parse_cssd_records(filepath: str) -> Tuple[List[CSSDRecord], List[str]]:
    """
    Parse CSSD records CSV file.

    Returns:
        Tuple of (list of CSSDRecord, list of skipped row info)
    """
    records: List[CSSDRecord] = []
    skipped_rows: List[str] = []

    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row_num, row in enumerate(reader, start=2):  # start=2 because row 1 is header
            try:
                surgery_id = row.get('surgery_id', '').strip()
                cssd_finish_time = _parse_time(row.get('cssd_finish_time', ''))
                cleaning_duration_min = int(row.get('cleaning_duration_min', '0'))

                record = CSSDRecord(
                    surgery_id=surgery_id,
                    cssd_finish_time=cssd_finish_time,
                    cleaning_duration_min=cleaning_duration_min
                )
                records.append(record)
            except Exception as e:
                skipped_rows.append(f"Row {row_num}: {str(e)}")

    return records, skipped_rows