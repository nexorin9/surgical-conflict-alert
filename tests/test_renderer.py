"""
Tests for the ConflictRenderer module.
"""

import pytest
from src.data.models import Conflict, ConflictType, Severity
from src.output.renderer import ConflictRenderer, render_conflicts


class TestConflictRendererOutputFormat:
    """Test output format of ConflictRenderer."""

    def test_single_conflict_renders_correct_table_row_count(self):
        """Table has 1 conflict row + 1 header + 1 separator = 3 lines."""
        conflicts = [
            Conflict(
                conflict_id="CF-20260523-001",
                surgery_id="S-20260523-001",
                or_id="3",
                conflict_type=ConflictType.UNREADY,
                gap_min=-5,
                suggested_time="14:30",
                severity=Severity.HIGH,
            )
        ]
        renderer = ConflictRenderer(use_color=False)
        output = renderer.render_conflicts(conflicts)

        lines = output.strip().split("\n")
        # Header line + separator line + 1 data row = 3 lines
        assert len(lines) == 3

    def test_multiple_conflicts_render_correct_table_row_count(self):
        """Table has N conflict rows + 1 header + 1 separator."""
        conflicts = [
            Conflict(
                conflict_id=f"CF-20260523-{i:03d}",
                surgery_id=f"S-20260523-{i:03d}",
                or_id=str(i),
                conflict_type=ConflictType.UNREADY,
                gap_min=-5,
                suggested_time="14:30",
                severity=Severity.HIGH,
            )
            for i in range(1, 4)
        ]
        renderer = ConflictRenderer(use_color=False)
        output = renderer.render_conflicts(conflicts)

        lines = output.strip().split("\n")
        # Header line + separator line + 3 data rows = 5 lines
        assert len(lines) == 5

    def test_no_conflicts_renders_message(self):
        """When no conflicts, renders appropriate message."""
        renderer = ConflictRenderer(use_color=False)
        output = renderer.render_conflicts([])

        assert "未发现冲突" in output


class TestConflictRendererColors:
    """Test color annotation in ConflictRenderer."""

    def test_high_severity_contains_red_ansi_code(self):
        """HIGH severity includes RED ANSI code when color is enabled."""
        conflicts = [
            Conflict(
                conflict_id="CF-20260523-001",
                surgery_id="S-20260523-001",
                or_id="3",
                conflict_type=ConflictType.UNREADY,
                gap_min=-5,
                suggested_time="14:30",
                severity=Severity.HIGH,
            )
        ]
        renderer = ConflictRenderer(use_color=True)
        output = renderer.render_conflicts(conflicts)

        # RED ANSI code is \033[91m
        assert "\033[91m" in output
        assert "HIGH" in output

    def test_medium_severity_contains_yellow_ansi_code(self):
        """MEDIUM severity includes YELLOW ANSI code when color is enabled."""
        conflicts = [
            Conflict(
                conflict_id="CF-20260523-001",
                surgery_id="S-20260523-001",
                or_id="3",
                conflict_type=ConflictType.WINDOW_TOO_SHORT,
                gap_min=10,
                suggested_time="09:45",
                severity=Severity.MEDIUM,
            )
        ]
        renderer = ConflictRenderer(use_color=True)
        output = renderer.render_conflicts(conflicts)

        # YELLOW ANSI code is \033[93m
        assert "\033[93m" in output
        assert "MEDIUM" in output

    def test_low_severity_contains_green_ansi_code(self):
        """LOW severity includes GREEN ANSI code when color is enabled."""
        conflicts = [
            Conflict(
                conflict_id="CF-20260523-001",
                surgery_id="S-20260523-001",
                or_id="3",
                conflict_type=ConflictType.WINDOW_TOO_SHORT,
                gap_min=20,
                suggested_time="09:45",
                severity=Severity.LOW,
            )
        ]
        renderer = ConflictRenderer(use_color=True)
        output = renderer.render_conflicts(conflicts)

        # GREEN ANSI code is \033[92m
        assert "\033[92m" in output
        assert "LOW" in output

    def test_color_disabled_removes_ansi_codes(self):
        """When color is disabled, no ANSI codes in output."""
        conflicts = [
            Conflict(
                conflict_id="CF-20260523-001",
                surgery_id="S-20260523-001",
                or_id="3",
                conflict_type=ConflictType.UNREADY,
                gap_min=-5,
                suggested_time="14:30",
                severity=Severity.HIGH,
            )
        ]
        renderer = ConflictRenderer(use_color=False)
        output = renderer.render_conflicts(conflicts)

        # No ANSI escape codes
        assert "\033[" not in output


class TestConflictRendererSummary:
    """Test summary statistics in ConflictRenderer."""

    def test_summary_total_count(self):
        """Summary shows correct total count."""
        conflicts = [
            Conflict(
                conflict_id=f"CF-20260523-{i:03d}",
                surgery_id=f"S-20260523-{i:03d}",
                or_id=str(i),
                conflict_type=ConflictType.UNREADY,
                gap_min=-5,
                suggested_time="14:30",
                severity=Severity.HIGH,
            )
            for i in range(1, 4)
        ]
        renderer = ConflictRenderer(use_color=False)
        output = renderer.render_summary(conflicts)

        assert "总数: 3" in output

    def test_summary_type_distribution_unready(self):
        """Summary correctly counts UNREADY conflicts."""
        conflicts = [
            Conflict(
                conflict_id="CF-20260523-001",
                surgery_id="S-20260523-001",
                or_id="3",
                conflict_type=ConflictType.UNREADY,
                gap_min=-5,
                suggested_time="14:30",
                severity=Severity.HIGH,
            ),
            Conflict(
                conflict_id="CF-20260523-002",
                surgery_id="S-20260523-002",
                or_id="5",
                conflict_type=ConflictType.UNREADY,
                gap_min=-3,
                suggested_time="10:00",
                severity=Severity.HIGH,
            ),
        ]
        renderer = ConflictRenderer(use_color=False)
        output = renderer.render_summary(conflicts)

        assert "UNREADY: 2" in output
        assert "WINDOW_TOO_SHORT: 0" in output

    def test_summary_type_distribution_mixed(self):
        """Summary correctly counts mixed UNREADY and WINDOW_TOO_SHORT."""
        conflicts = [
            Conflict(
                conflict_id="CF-20260523-001",
                surgery_id="S-20260523-001",
                or_id="3",
                conflict_type=ConflictType.UNREADY,
                gap_min=-5,
                suggested_time="14:30",
                severity=Severity.HIGH,
            ),
            Conflict(
                conflict_id="CF-20260523-002",
                surgery_id="S-20260523-002",
                or_id="5",
                conflict_type=ConflictType.WINDOW_TOO_SHORT,
                gap_min=10,
                suggested_time="09:45",
                severity=Severity.MEDIUM,
            ),
            Conflict(
                conflict_id="CF-20260523-003",
                surgery_id="S-20260523-003",
                or_id="7",
                conflict_type=ConflictType.WINDOW_TOO_SHORT,
                gap_min=15,
                suggested_time="16:15",
                severity=Severity.LOW,
            ),
        ]
        renderer = ConflictRenderer(use_color=False)
        output = renderer.render_summary(conflicts)

        assert "UNREADY: 1" in output
        assert "WINDOW_TOO_SHORT: 2" in output

    def test_summary_severity_distribution(self):
        """Summary shows severity distribution (HIGH/MEDIUM/LOW)."""
        conflicts = [
            Conflict(
                conflict_id="CF-20260523-001",
                surgery_id="S-20260523-001",
                or_id="3",
                conflict_type=ConflictType.UNREADY,
                gap_min=-5,
                suggested_time="14:30",
                severity=Severity.HIGH,
            ),
            Conflict(
                conflict_id="CF-20260523-002",
                surgery_id="S-20260523-002",
                or_id="5",
                conflict_type=ConflictType.WINDOW_TOO_SHORT,
                gap_min=10,
                suggested_time="09:45",
                severity=Severity.MEDIUM,
            ),
            Conflict(
                conflict_id="CF-20260523-003",
                surgery_id="S-20260523-003",
                or_id="7",
                conflict_type=ConflictType.WINDOW_TOO_SHORT,
                gap_min=20,
                suggested_time="16:15",
                severity=Severity.LOW,
            ),
        ]
        renderer = ConflictRenderer(use_color=False)
        output = renderer.render_summary(conflicts)

        assert "HIGH=1" in output
        assert "MEDIUM=1" in output
        assert "LOW=1" in output

    def test_empty_conflicts_summary_returns_empty(self):
        """Empty conflict list returns empty string for summary."""
        renderer = ConflictRenderer(use_color=False)
        output = renderer.render_summary([])

        assert output == ""


class TestRenderConflictsFunction:
    """Test the convenience render_conflicts function."""

    def test_render_conflicts_convenience_function(self):
        """render_conflicts function works correctly."""
        conflicts = [
            Conflict(
                conflict_id="CF-20260523-001",
                surgery_id="S-20260523-001",
                or_id="3",
                conflict_type=ConflictType.UNREADY,
                gap_min=-5,
                suggested_time="14:30",
                severity=Severity.HIGH,
            )
        ]
        output = render_conflicts(conflicts, use_color=True)

        assert "CF-20260523-001" in output
        assert "S-20260523-001" in output
        assert "UNREADY" in output