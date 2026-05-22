"""
CLI Renderer for colorful conflict output.

Renders conflicts as colored tables in the terminal.
"""

from typing import List

from ..data.models import Conflict, Severity


class ConflictRenderer:
    """
    Renders conflicts in colored table format for CLI output.
    """

    # ANSI color codes
    RESET = "\033[0m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    GREEN = "\033[92m"
    BOLD = "\033[1m"

    def __init__(self, use_color: bool = True):
        """
        Initialize renderer.

        Args:
            use_color: Whether to use colors in output. Defaults to True.
        """
        self._use_color = use_color

    def _color_for_severity(self, severity: Severity) -> str:
        """Get color code for severity level."""
        if not self._use_color:
            return ""
        if severity == Severity.HIGH:
            return self.RED
        elif severity == Severity.MEDIUM:
            return self.YELLOW
        else:
            return self.GREEN

    def render_conflicts(self, conflicts: List[Conflict]) -> str:
        """
        Render list of conflicts as colored table.

        Args:
            conflicts: List of Conflict objects

        Returns:
            Formatted string with table
        """
        if not conflicts:
            return self._render_no_conflicts()

        lines = []

        # Header
        header = f"{'conflict_id':<15} {'surgery_id':<15} {'or_id':<8} {'type':<18} {'gap_min':>8} {'suggested':>10} {'severity':<8}"
        if self._use_color:
            lines.append(self.BOLD + header + self.RESET)
        else:
            lines.append(header)

        lines.append("-" * len(header))

        # Rows
        for conflict in conflicts:
            color = self._color_for_severity(conflict.severity)
            severity_str = f"{color}{conflict.severity.value:<8}{self.RESET}" if self._use_color else conflict.severity.value

            row = (
                f"{conflict.conflict_id:<15} "
                f"{conflict.surgery_id:<15} "
                f"{conflict.or_id:<8} "
                f"{conflict.conflict_type.value:<18} "
                f"{conflict.gap_min:>8} "
                f"{conflict.suggested_time:>10} "
                f"{severity_str}"
            )
            lines.append(row)

        return "\n".join(lines)

    def _render_no_conflicts(self) -> str:
        """Render message when no conflicts found."""
        msg = "未发现冲突 - 所有手术排程正常"
        if self._use_color:
            return f"{self.GREEN}{msg}{self.RESET}"
        return msg

    def render_summary(self, conflicts: List[Conflict]) -> str:
        """
        Render summary statistics.

        Args:
            conflicts: List of Conflict objects

        Returns:
            Formatted summary string
        """
        total = len(conflicts)
        if total == 0:
            return ""

        # Count by type
        unready_count = sum(1 for c in conflicts if c.conflict_type.value == "UNREADY")
        window_count = sum(1 for c in conflicts if c.conflict_type.value == "WINDOW_TOO_SHORT")

        # Count by severity
        high_count = sum(1 for c in conflicts if c.severity == Severity.HIGH)
        medium_count = sum(1 for c in conflicts if c.severity == Severity.MEDIUM)
        low_count = sum(1 for c in conflicts if c.severity == Severity.LOW)

        lines = []
        if self._use_color:
            lines.append(f"\n{self.BOLD}=== 冲突统计 ==={self.RESET}")
            lines.append(f"总数: {self.BOLD}{total}{self.RESET}")
            lines.append(f"  UNREADY: {unready_count}")
            lines.append(f"  WINDOW_TOO_SHORT: {window_count}")
            lines.append(f"严重程度: {self.RED}HIGH={high_count}{self.RESET} / {self.YELLOW}MEDIUM={medium_count}{self.RESET} / {self.GREEN}LOW={low_count}{self.RESET}")
        else:
            lines.append(f"\n=== 冲突统计 ===")
            lines.append(f"总数: {total}")
            lines.append(f"  UNREADY: {unready_count}")
            lines.append(f"  WINDOW_TOO_SHORT: {window_count}")
            lines.append(f"严重程度: HIGH={high_count} / MEDIUM={medium_count} / LOW={low_count}")

        return "\n".join(lines)

    def render(self, conflicts: List[Conflict]) -> str:
        """
        Render conflicts with summary.

        Args:
            conflicts: List of Conflict objects

        Returns:
            Complete formatted output
        """
        table = self.render_conflicts(conflicts)
        summary = self.render_summary(conflicts)

        if summary:
            return f"{table}\n{summary}"
        return table


def render_conflicts(conflicts: List[Conflict], use_color: bool = True) -> str:
    """
    Convenience function to render conflicts.

    Args:
        conflicts: List of Conflict objects
        use_color: Whether to use colors

    Returns:
        Formatted string
    """
    renderer = ConflictRenderer(use_color=use_color)
    return renderer.render(conflicts)