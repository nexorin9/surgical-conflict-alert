"""
Unit tests for CSV exporter module.
"""

import os
import tempfile
import csv
from pathlib import Path

import pytest

from src.data.models import (
    SurgeryRecord, CSSDRecord, Conflict,
    ConflictType, Severity
)
from src.output.csv_exporter import export_adjusted_schedule, export_conflicts_only


class TestExportAdjustedSchedule:
    """Tests for export_adjusted_schedule function."""

    def test_export_csv_file_exists(self, tmp_path):
        """Test that exported CSV file is created."""
        surgeries = [
            SurgeryRecord(
                surgery_id="S-001",
                surgery_time="08:00",
                or_id="3",
                surgery_type="腹腔镜",
                cssd_finish_time="07:30",
                cleaning_duration_min=20
            )
        ]
        output_path = tmp_path / "adjusted_schedule.csv"

        export_adjusted_schedule(surgeries, [], str(output_path))

        assert output_path.exists()

    def test_fields_complete_original_and_new_surgery_time(self, tmp_path):
        """Test that CSV contains both original_surgery_time and surgery_time fields."""
        surgeries = [
            SurgeryRecord(
                surgery_id="S-001",
                surgery_time="08:00",
                or_id="3",
                surgery_type="腹腔镜",
                cssd_finish_time="07:30",
                cleaning_duration_min=20
            )
        ]
        output_path = tmp_path / "adjusted_schedule.csv"

        export_adjusted_schedule(surgeries, [], str(output_path))

        with open(output_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 1
        assert "original_surgery_time" in reader.fieldnames
        assert "surgery_time" in reader.fieldnames
        assert rows[0]["original_surgery_time"] == "08:00"
        assert rows[0]["surgery_time"] == "08:00"

    def test_conflict_record_replacement(self, tmp_path):
        """Test that conflict suggested_time replaces surgery_time when conflict exists."""
        surgeries = [
            SurgeryRecord(
                surgery_id="S-001",
                surgery_time="14:00",
                or_id="3",
                surgery_type="腹腔镜",
                cssd_finish_time="13:55",
                cleaning_duration_min=20
            )
        ]
        conflicts = [
            Conflict(
                conflict_id="CF-20260523-001",
                surgery_id="S-001",
                or_id="3",
                conflict_type=ConflictType.UNREADY,
                gap_min=-5,
                suggested_time="14:30",
                severity=Severity.HIGH
            )
        ]
        output_path = tmp_path / "adjusted_schedule.csv"

        export_adjusted_schedule(surgeries, conflicts, str(output_path))

        with open(output_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 1
        assert rows[0]["original_surgery_time"] == "14:00"
        assert rows[0]["surgery_time"] == "14:30"
        assert rows[0]["has_conflict"] == "true"
        assert rows[0]["conflict_id"] == "CF-20260523-001"
        assert rows[0]["conflict_type"] == "UNREADY"
        assert rows[0]["suggested_time"] == "14:30"

    def test_conflict_record_takes_highest_severity(self, tmp_path):
        """Test that when same surgery_id has multiple conflicts, highest severity wins."""
        surgeries = [
            SurgeryRecord(
                surgery_id="S-001",
                surgery_time="14:00",
                or_id="3",
                surgery_type="腹腔镜",
                cssd_finish_time="13:55",
                cleaning_duration_min=20
            )
        ]
        conflicts = [
            Conflict(
                conflict_id="CF-20260523-001",
                surgery_id="S-001",
                or_id="3",
                conflict_type=ConflictType.WINDOW_TOO_SHORT,
                gap_min=10,
                suggested_time="14:15",
                severity=Severity.LOW
            ),
            Conflict(
                conflict_id="CF-20260523-002",
                surgery_id="S-001",
                or_id="3",
                conflict_type=ConflictType.UNREADY,
                gap_min=-5,
                suggested_time="14:30",
                severity=Severity.HIGH
            )
        ]
        output_path = tmp_path / "adjusted_schedule.csv"

        export_adjusted_schedule(surgeries, conflicts, str(output_path))

        with open(output_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        # HIGH severity (value=1) > LOW severity (value=2 in enum order)
        assert rows[0]["surgery_time"] == "14:30"
        assert rows[0]["conflict_id"] == "CF-20260523-002"
        assert rows[0]["conflict_type"] == "UNREADY"

    def test_csv_header_correct(self, tmp_path):
        """Test that CSV header contains all expected fields."""
        surgeries = [
            SurgeryRecord(
                surgery_id="S-001",
                surgery_time="08:00",
                or_id="3",
                surgery_type="腹腔镜",
                cssd_finish_time="07:30",
                cleaning_duration_min=20
            )
        ]
        output_path = tmp_path / "adjusted_schedule.csv"

        export_adjusted_schedule(surgeries, [], str(output_path))

        with open(output_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames

        expected_fields = [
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
        for field in expected_fields:
            assert field in fieldnames, f"Missing field: {field}"


class TestExportConflictsOnly:
    """Tests for export_conflicts_only function."""

    def test_export_conflicts_file_exists(self, tmp_path):
        """Test that conflicts-only CSV file is created."""
        conflicts = [
            Conflict(
                conflict_id="CF-20260523-001",
                surgery_id="S-001",
                or_id="3",
                conflict_type=ConflictType.UNREADY,
                gap_min=-5,
                suggested_time="14:30",
                severity=Severity.HIGH
            )
        ]
        output_path = tmp_path / "conflicts.csv"

        export_conflicts_only(conflicts, str(output_path))

        assert output_path.exists()

    def test_conflicts_only_fields(self, tmp_path):
        """Test that conflicts-only CSV has correct fields."""
        conflicts = [
            Conflict(
                conflict_id="CF-20260523-001",
                surgery_id="S-001",
                or_id="3",
                conflict_type=ConflictType.UNREADY,
                gap_min=-5,
                suggested_time="14:30",
                severity=Severity.HIGH
            )
        ]
        output_path = tmp_path / "conflicts.csv"

        export_conflicts_only(conflicts, str(output_path))

        with open(output_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 1
        assert rows[0]["conflict_id"] == "CF-20260523-001"
        assert rows[0]["surgery_id"] == "S-001"
        assert rows[0]["or_id"] == "3"
        assert rows[0]["conflict_type"] == "UNREADY"
        assert rows[0]["gap_min"] == "-5"
        assert rows[0]["suggested_time"] == "14:30"
        assert rows[0]["severity"] == "HIGH"