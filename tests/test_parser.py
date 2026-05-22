"""Unit tests for CSV parsers."""
import csv
import tempfile
from pathlib import Path

import pytest

from src.data.parser import (
    parse_surgery_schedule,
    parse_cssd_records,
    _normalize_or_id,
    _parse_time,
    SurgeryRecord,
    CSSDRecord,
)


class TestNormalizeOrId:
    def test_normalize_simple_number(self):
        assert _normalize_or_id("1") == "1"

    def test_normalize_with_chinese(self):
        assert _normalize_or_id("1号间") == "1"
        assert _normalize_or_id("3号间") == "3"
        assert _normalize_or_id("5号") == "5"

    def test_normalize_leading_zeros(self):
        assert _normalize_or_id("01") == "1"
        assert _normalize_or_id("03") == "3"

    def test_normalize_preserves_letters(self):
        assert _normalize_or_id("A1") == "A1"


class TestParseTime:
    def test_valid_time(self):
        assert _parse_time("08:30") == "08:30"
        assert _parse_time("14:00") == "14:00"

    def test_invalid_time_format_raises(self):
        """Test that invalid time format raises ValueError."""
        import pytest
        with pytest.raises(ValueError):
            _parse_time("8:30")

    def test_whitespace_stripped(self):
        assert _parse_time("  08:30  ") == "08:30"


class TestParseSurgerySchedule:
    def test_normal_parse_20_records(self, tmp_path):
        """Test parsing 20 surgery records successfully."""
        # Create test CSV
        csv_file = tmp_path / "surgery_schedule.csv"
        rows = []
        for i in range(1, 21):
            rows.append({
                'surgery_id': f'S-20260523-{i:03d}',
                'surgery_time': f'{(7 + i) % 12 + 8:02d}:{(i * 7) % 60:02d}',
                'or_id': f'{((i - 1) % 7) + 1}号间',
                'surgery_type': '腹腔镜手术' if i % 2 == 0 else '开放手术',
                'cssd_finish_time': f'{(7 + i) % 12 + 7:02d}:{(i * 5) % 60:02d}',
                'cleaning_duration_min': '30'
            })
        self._write_csv(csv_file, rows, fieldnames=[
            'surgery_id', 'surgery_time', 'or_id', 'surgery_type',
            'cssd_finish_time', 'cleaning_duration_min'
        ])

        records, skipped = parse_surgery_schedule(str(csv_file))

        assert len(records) == 20
        assert len(skipped) == 0
        assert records[0].surgery_id == 'S-20260523-001'
        assert records[0].or_id == '1'

    def test_field_validation_invalid_time(self, tmp_path):
        """Test that invalid time format raises error."""
        csv_file = tmp_path / "surgery_schedule_bad_time.csv"
        rows = [{
            'surgery_id': 'S-20260523-001',
            'surgery_time': '8:30',  # invalid - single digit
            'or_id': '1号间',
            'surgery_type': '腹腔镜手术',
            'cssd_finish_time': '08:00',
            'cleaning_duration_min': '30'
        }]
        self._write_csv(csv_file, rows, fieldnames=[
            'surgery_id', 'surgery_time', 'or_id', 'surgery_type',
            'cssd_finish_time', 'cleaning_duration_min'
        ])

        records, skipped = parse_surgery_schedule(str(csv_file))

        assert len(records) == 0
        assert len(skipped) == 1
        assert 'Invalid time format' in skipped[0]

    def test_fault_tolerance_skips_bad_rows(self, tmp_path):
        """Test that bad rows are skipped but good rows are parsed."""
        csv_file = tmp_path / "surgery_schedule_mixed.csv"
        rows = [
            {
                'surgery_id': 'S-20260523-001',
                'surgery_time': '08:00',
                'or_id': '1号间',
                'surgery_type': '腹腔镜手术',
                'cssd_finish_time': '07:30',
                'cleaning_duration_min': '30'
            },
            {
                'surgery_id': 'S-20260523-002',
                'surgery_time': 'bad_time',  # invalid
                'or_id': '2号间',
                'surgery_type': '开放手术',
                'cssd_finish_time': '08:00',
                'cleaning_duration_min': '45'
            },
            {
                'surgery_id': 'S-20260523-003',
                'surgery_time': '09:00',
                'or_id': '3号间',
                'surgery_type': '腹腔镜手术',
                'cssd_finish_time': '08:30',
                'cleaning_duration_min': '30'
            },
        ]
        self._write_csv(csv_file, rows, fieldnames=[
            'surgery_id', 'surgery_time', 'or_id', 'surgery_type',
            'cssd_finish_time', 'cleaning_duration_min'
        ])

        records, skipped = parse_surgery_schedule(str(csv_file))

        assert len(records) == 2
        assert len(skipped) == 1
        assert records[0].surgery_id == 'S-20260523-001'
        assert records[1].surgery_id == 'S-20260523-003'

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            parse_surgery_schedule('/nonexistent/path/surgery.csv')

    def _write_csv(self, path: Path, rows, fieldnames):
        with open(path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)


class TestParseCSSDRecords:
    def test_normal_parse(self, tmp_path):
        """Test parsing CSSD records successfully."""
        csv_file = tmp_path / "cssd_records.csv"
        rows = []
        for i in range(1, 21):
            rows.append({
                'surgery_id': f'S-20260523-{i:03d}',
                'cssd_finish_time': f'{(7 + i) % 12 + 7:02d}:{(i * 7) % 60:02d}',
                'cleaning_duration_min': '30'
            })
        self._write_csv(csv_file, rows, fieldnames=[
            'surgery_id', 'cssd_finish_time', 'cleaning_duration_min'
        ])

        records, skipped = parse_cssd_records(str(csv_file))

        assert len(records) == 20
        assert len(skipped) == 0

    def test_field_validation_and_fault_tolerance(self, tmp_path):
        """Test field validation and error handling."""
        csv_file = tmp_path / "cssd_records_bad.csv"
        rows = [
            {
                'surgery_id': 'S-20260523-001',
                'cssd_finish_time': '08:00',
                'cleaning_duration_min': '30'
            },
            {
                'surgery_id': 'S-20260523-002',
                'cssd_finish_time': 'invalid',  # bad time
                'cleaning_duration_min': '45'
            },
        ]
        self._write_csv(csv_file, rows, fieldnames=[
            'surgery_id', 'cssd_finish_time', 'cleaning_duration_min'
        ])

        records, skipped = parse_cssd_records(str(csv_file))

        assert len(records) == 1
        assert len(skipped) == 1

    def _write_csv(self, path: Path, rows, fieldnames):
        with open(path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)