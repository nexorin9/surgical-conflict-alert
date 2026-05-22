"""
Tests for ConflictDetector and ConfigLoader.

Tests cover:
1. ConflictDetector normal case (3 records, 1 conflict)
2. Time window threshold configuration (laparoscopic 30min, open surgery 45min)
3. suggested_time calculation (UNREADY / WINDOW_TOO_SHORT)
4. Conflict.conflict_id uniqueness
5. ConfigLoader parses JSON DSL
6. Missing config uses default values
"""

import pytest
import json
import tempfile
from pathlib import Path

from src.engine.conflict_detector import ConflictDetector, detect_conflicts
from src.engine.config_loader import ConfigLoader, load_config
from src.data.models import Conflict, ConflictType, Severity


class TestConflictDetector:
    """Test ConflictDetector class."""

    def test_normal_case_three_records_one_conflict(self):
        """Test ConflictDetector with 3 records where 1 has conflict."""
        config = {"default": 30}

        surgeries = [
            {"surgery_id": "S-001", "surgery_time": "09:00", "or_id": "1",
             "surgery_type": "腹腔镜", "cssd_finish_time": "08:20"},
            {"surgery_id": "S-002", "surgery_time": "10:00", "or_id": "2",
             "surgery_type": "腹腔镜", "cssd_finish_time": "09:20"},
            {"surgery_id": "S-003", "surgery_time": "11:00", "or_id": "3",
             "surgery_type": "腹腔镜", "cssd_finish_time": "10:50"},  # gap=10min, window=30, conflict
        ]

        cssd_records = [
            {"surgery_id": "S-001", "cssd_finish_time": "08:20"},
            {"surgery_id": "S-002", "cssd_finish_time": "09:20"},
            {"surgery_id": "S-003", "cssd_finish_time": "10:50"},
        ]

        detector = ConflictDetector(config)
        conflicts = detector.detect_conflicts(surgeries, cssd_records)

        # Only S-003 should have conflict (gap=10min < window=30min)
        assert len(conflicts) == 1
        assert conflicts[0].surgery_id == "S-003"
        assert conflicts[0].conflict_type == ConflictType.WINDOW_TOO_SHORT

    def test_time_window_laparoscopic_30min(self):
        """Test laparoscopic surgery uses 30min window."""
        config = {"default": 30, "腹腔镜": 30}

        surgeries = [
            {"surgery_id": "S-001", "surgery_time": "09:00", "or_id": "1",
             "surgery_type": "腹腔镜", "cssd_finish_time": "08:40"},  # gap=20min, <30, conflict
        ]

        cssd_records = [{"surgery_id": "S-001", "cssd_finish_time": "08:40"}]

        detector = ConflictDetector(config)
        conflicts = detector.detect_conflicts(surgeries, cssd_records)

        assert len(conflicts) == 1
        assert conflicts[0].gap_min == 20

    def test_time_window_open_surgery_45min(self):
        """Test open surgery uses 45min window."""
        config = {"default": 30, "开放手术": 45}

        # gap=35min, which is <45 for open surgery but >30 default
        surgeries = [
            {"surgery_id": "S-001", "surgery_time": "10:00", "or_id": "1",
             "surgery_type": "开放手术", "cssd_finish_time": "09:25"},
        ]

        cssd_records = [{"surgery_id": "S-001", "cssd_finish_time": "09:25"}]

        detector = ConflictDetector(config)
        conflicts = detector.detect_conflicts(surgeries, cssd_records)

        # gap=35min, <45 (open surgery window), so conflict
        assert len(conflicts) == 1
        assert conflicts[0].gap_min == 35

        # Same gap with default 30 would not be a conflict
        config_default30 = {"default": 30}
        detector2 = ConflictDetector(config_default30)
        conflicts2 = detector2.detect_conflicts(surgeries, cssd_records)
        # 35 >= 30, no conflict with default
        assert len(conflicts2) == 0

    def test_suggested_time_unready(self):
        """Test suggested_time for UNREADY conflict = cssd_finish_time + 15min."""
        config = {"default": 30}

        # CSSD finishes at 10:00, surgery at 09:30 -> UNREADY, gap=-30
        surgeries = [
            {"surgery_id": "S-001", "surgery_time": "09:30", "or_id": "1",
             "surgery_type": "腹腔镜", "cssd_finish_time": "10:00"},
        ]

        cssd_records = [{"surgery_id": "S-001", "cssd_finish_time": "10:00"}]

        detector = ConflictDetector(config)
        conflicts = detector.detect_conflicts(surgeries, cssd_records)

        assert len(conflicts) == 1
        assert conflicts[0].conflict_type == ConflictType.UNREADY
        assert conflicts[0].gap_min == -30
        # UNREADY: suggested_time = cssd_finish_time + 15min = 10:00 + 15 = 10:15
        assert conflicts[0].suggested_time == "10:15"

    def test_suggested_time_window_too_short(self):
        """Test suggested_time for WINDOW_TOO_SHORT = cssd_finish_time + safety_window."""
        config = {"default": 30, "腹腔镜": 30}

        # gap=10min < 30min window
        surgeries = [
            {"surgery_id": "S-001", "surgery_time": "09:00", "or_id": "1",
             "surgery_type": "腹腔镜", "cssd_finish_time": "08:50"},
        ]

        cssd_records = [{"surgery_id": "S-001", "cssd_finish_time": "08:50"}]

        detector = ConflictDetector(config)
        conflicts = detector.detect_conflicts(surgeries, cssd_records)

        assert len(conflicts) == 1
        assert conflicts[0].conflict_type == ConflictType.WINDOW_TOO_SHORT
        assert conflicts[0].gap_min == 10
        # WINDOW_TOO_SHORT: suggested_time = cssd_finish_time + 30 = 08:50 + 30 = 09:20
        assert conflicts[0].suggested_time == "09:20"

    def test_conflict_id_uniqueness(self):
        """Test that conflict IDs are unique."""
        config = {"default": 30}

        surgeries = [
            {"surgery_id": f"S-{i:03d}", "surgery_time": f"0{i}:00", "or_id": str(i),
             "surgery_type": "腹腔镜", "cssd_finish_time": f"08:3{i}"}
            for i in range(1, 6)
        ]

        cssd_records = [
            {"surgery_id": f"S-{i:03d}", "cssd_finish_time": f"08:3{i}"}
            for i in range(1, 6)
        ]

        detector = ConflictDetector(config)
        conflicts = detector.detect_conflicts(surgeries, cssd_records)

        conflict_ids = [c.conflict_id for c in conflicts]
        assert len(conflict_ids) == len(set(conflict_ids)), "Conflict IDs must be unique"

    def test_no_conflict_when_gap_sufficient(self):
        """Test no conflict when gap >= time window."""
        config = {"default": 30}

        # gap=35min >= 30min window, no conflict
        surgeries = [
            {"surgery_id": "S-001", "surgery_time": "09:00", "or_id": "1",
             "surgery_type": "腹腔镜", "cssd_finish_time": "08:25"},
        ]

        cssd_records = [{"surgery_id": "S-001", "cssd_finish_time": "08:25"}]

        detector = ConflictDetector(config)
        conflicts = detector.detect_conflicts(surgeries, cssd_records)

        assert len(conflicts) == 0


class TestConfigLoader:
    """Test ConfigLoader class."""

    def test_parse_json_dsl(self):
        """Test ConfigLoader parses JSON DSL correctly."""
        config_data = {
            "default": 30,
            "腹腔镜": 30,
            "开放手术": 45,
            "微创手术": 25
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            assert loader.get_time_window("腹腔镜") == 30
            assert loader.get_time_window("开放手术") == 45
            assert loader.get_time_window("微创手术") == 25
            assert loader.get_time_window("未知类型") == 30  # fallback to default
        finally:
            Path(temp_path).unlink()

    def test_missing_config_uses_default_values(self):
        """Test missing config uses hardcoded default values."""
        loader = ConfigLoader()  # No path, uses defaults

        assert loader.get_time_window("腹腔镜") == 30
        assert loader.get_time_window("开放手术") == 45
        assert loader.get_time_window("骨科") == 35
        assert loader.get_time_window("未知类型") == 30

    def test_config_file_not_found(self):
        """Test ConfigLoader raises FileNotFoundError for missing file."""
        with pytest.raises(FileNotFoundError):
            ConfigLoader("/nonexistent/path/config.json")

    def test_invalid_threshold_raises_error(self):
        """Test ConfigLoader raises ValueError for invalid threshold."""
        config_data = {
            "default": -5,  # negative
            "腹腔镜": 30
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(config_data, f)
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="positive int"):
                ConfigLoader(temp_path)
        finally:
            Path(temp_path).unlink()

    def test_load_config_function(self):
        """Test convenience load_config function."""
        config_data = {"default": 30, "神经外科": 40}

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(config_data, f)
            temp_path = f.name

        try:
            result = load_config(temp_path)
            assert result["神经外科"] == 40
            assert result["default"] == 30
        finally:
            Path(temp_path).unlink()


class TestIntegration:
    """Integration tests for conflict detection with config."""

    def test_different_surgery_types_different_windows(self):
        """Test same gap triggers conflict only for some surgery types."""
        config = {"default": 30, "腹腔镜": 30, "开放手术": 45}

        # gap=25min
        surgeries = [
            {"surgery_id": "S-001", "surgery_time": "10:00", "or_id": "1",
             "surgery_type": "腹腔镜", "cssd_finish_time": "09:35"},
            {"surgery_id": "S-002", "surgery_time": "10:00", "or_id": "2",
             "surgery_type": "开放手术", "cssd_finish_time": "09:35"},
        ]

        cssd_records = [
            {"surgery_id": "S-001", "cssd_finish_time": "09:35"},
            {"surgery_id": "S-002", "cssd_finish_time": "09:35"},
        ]

        detector = ConflictDetector(config)
        conflicts = detector.detect_conflicts(surgeries, cssd_records)

        # Laparoscopic (25 < 30): conflict
        # Open surgery (25 < 45): conflict
        assert len(conflicts) == 2

        # Change gap to 35min
        surgeries[0]["surgery_time"] = "10:10"
        surgeries[1]["surgery_time"] = "10:10"

        conflicts2 = detector.detect_conflicts(surgeries, cssd_records)

        # Laparoscopic (35 >= 30): no conflict
        # Open surgery (35 < 45): conflict
        assert len(conflicts2) == 1
        assert conflicts2[0].surgery_id == "S-002"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])