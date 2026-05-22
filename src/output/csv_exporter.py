"""
CSV Exporter for adjusted surgery schedules.

Exports surgery schedule with conflicts resolved based on suggested times.
"""

import csv
import logging
from typing import List, Dict
from pathlib import Path

from ..data.models import SurgeryRecord, Conflict, Severity

logger = logging.getLogger(__name__)


def export_adjusted_schedule(
    surgeries: List[SurgeryRecord],
    conflicts: List[Conflict],
    output_path: str
) -> None:
    """
    Export adjusted schedule with conflict suggested times applied.

    Args:
        surgeries: List of SurgeryRecord objects
        conflicts: List of Conflict objects
        output_path: Path to output CSV file

    Raises:
        ValueError: If input data is invalid
        IOError: If file cannot be written
    """
    if not surgeries:
        raise ValueError("No surgeries to export")

    # Build conflict lookup by surgery_id (take highest severity if multiple)
    conflict_lookup: Dict[str, Conflict] = {}

    def severity_rank(sev: Severity) -> int:
        """Return numeric rank for severity comparison (higher = more severe)."""
        ranking = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}
        return ranking.get(sev.value, 0)

    for conflict in conflicts:
        existing = conflict_lookup.get(conflict.surgery_id)
        if existing is None or severity_rank(conflict.severity) > severity_rank(existing.severity):
            conflict_lookup[conflict.surgery_id] = conflict

    # Prepare output rows
    output_rows = []
    for surgery in surgeries:
        row = {
            "surgery_id": surgery.surgery_id,
            "original_surgery_time": surgery.surgery_time,
            "surgery_time": surgery.surgery_time,  # Will be updated if conflict exists
            "or_id": surgery.or_id,
            "surgery_type": surgery.surgery_type,
            "cssd_finish_time": surgery.cssd_finish_time,
            "cleaning_duration_min": surgery.cleaning_duration_min,
            "has_conflict": "false",
            "conflict_id": "",
            "conflict_type": "",
            "suggested_time": ""
        }

        # Apply adjustment if conflict exists
        conflict = conflict_lookup.get(surgery.surgery_id)
        if conflict:
            row["surgery_time"] = conflict.suggested_time
            row["has_conflict"] = "true"
            row["conflict_id"] = conflict.conflict_id
            row["conflict_type"] = conflict.conflict_type.value
            row["suggested_time"] = conflict.suggested_time

        output_rows.append(row)

    # Write CSV
    output_path_obj = Path(output_path)
    output_path_obj.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "surgery_id",
        "original_surgery_time",
        "surgery_time",
        "or_id",
        "surgery_type",
        "cssd_finish_time",
        "cleaning_duration_min",
        "has_conflict",
        "conflict_id",
        "conflict_type",
        "suggested_time"
    ]

    with open(output_path_obj, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)

    logger.info(f"Exported adjusted schedule to {output_path} ({len(output_rows)} rows)")


def export_conflicts_only(
    conflicts: List[Conflict],
    output_path: str
) -> None:
    """
    Export only conflict records (without original schedule).

    Args:
        conflicts: List of Conflict objects
        output_path: Path to output CSV file
    """
    output_path_obj = Path(output_path)
    output_path_obj.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "conflict_id",
        "surgery_id",
        "or_id",
        "conflict_type",
        "gap_min",
        "suggested_time",
        "severity"
    ]

    with open(output_path_obj, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for conflict in conflicts:
            writer.writerow({
                "conflict_id": conflict.conflict_id,
                "surgery_id": conflict.surgery_id,
                "or_id": conflict.or_id,
                "conflict_type": conflict.conflict_type.value,
                "gap_min": conflict.gap_min,
                "suggested_time": conflict.suggested_time,
                "severity": conflict.severity.value
            })

    logger.info(f"Exported {len(conflicts)} conflicts to {output_path}")