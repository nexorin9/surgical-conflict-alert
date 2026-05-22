"""
Conflict Detection Engine for surgical schedule conflicts.

Detects two types of conflicts:
1. UNREADY: CSSD finish time is after surgery start time
2. WINDOW_TOO_SHORT: Gap between CSSD finish and surgery start is below threshold

The detection uses configurable time windows per surgery type (DSL).
"""

import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta

from ..data.models import Conflict, ConflictType, Severity

logger = logging.getLogger(__name__)


def _time_to_minutes(time_str: str) -> int:
    """Convert HH:MM time string to minutes since midnight."""
    parts = time_str.split(":")
    return int(parts[0]) * 60 + int(parts[1])


def _minutes_to_time(minutes: int) -> str:
    """Convert minutes since midnight to HH:MM time string."""
    hours = minutes // 60
    mins = minutes % 60
    return f"{hours:02d}:{mins:02d}"


class ConflictDetector:
    """
    Detects conflicts between surgical schedule and CSSD cleaning records.

    A conflict occurs when:
    - UNREADY: CSSD finish time is AFTER surgery start time (gap < 0)
    - WINDOW_TOO_SHORT: Gap between CSSD finish and surgery start is below threshold
    """

    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize ConflictDetector with configuration.

        Args:
            config: Configuration dict with time_window thresholds per surgery_type.
                   Example: {"腹腔镜": 30, "开放手术": 45, "default": 30}
        """
        self._config = config or {}
        self._default_window = self._config.get("default", 30)

    def _get_time_window(self, surgery_type: str) -> int:
        """Get time window threshold for a surgery type."""
        return self._config.get(surgery_type, self._default_window)

    def _compute_gap(self, cssd_finish_time: str, surgery_time: str) -> int:
        """
        Compute gap in minutes between CSSD finish and surgery start.

        Args:
            cssd_finish_time: CSSD finish time in HH:MM format
            surgery_time: Surgery scheduled time in HH:MM format

        Returns:
            Gap in minutes (surgery_time - cssd_finish_time). Positive means CSSD finished early.
        """
        cssd_minutes = _time_to_minutes(cssd_finish_time)
        surgery_minutes = _time_to_minutes(surgery_time)
        return surgery_minutes - cssd_minutes

    def _compute_suggested_time(
        self,
        cssd_finish_time: str,
        surgery_type: str,
        conflict_type: ConflictType
    ) -> str:
        """
        Compute suggested rescheduled time.

        For UNREADY: add recovery time (15 min default) to CSSD finish time
        For WINDOW_TOO_SHORT: add safety time window to CSSD finish time

        Args:
            cssd_finish_time: CSSD finish time in HH:MM format
            surgery_type: Type of surgery
            conflict_type: Type of conflict detected

        Returns:
            Suggested time in HH:MM format
        """
        cssd_minutes = _time_to_minutes(cssd_finish_time)

        if conflict_type == ConflictType.UNREADY:
            # Add 15 minutes recovery time
            suggested_minutes = cssd_minutes + 15
        else:  # WINDOW_TOO_SHORT
            # Add safety window for surgery type
            window = self._get_time_window(surgery_type)
            suggested_minutes = cssd_minutes + window

        # Cap at 23:59
        if suggested_minutes > 23 * 60 + 59:
            suggested_minutes = 23 * 60 + 59

        return _minutes_to_time(suggested_minutes)

    def _compute_severity(self, gap_min: int, conflict_type: ConflictType) -> Severity:
        """
        Compute severity of conflict.

        Args:
            gap_min: Gap in minutes
            conflict_type: Type of conflict

        Returns:
            Severity level
        """
        if conflict_type == ConflictType.UNREADY or gap_min < -30:
            return Severity.HIGH
        elif gap_min < 0 or abs(gap_min) < 10:
            return Severity.MEDIUM
        else:
            return Severity.LOW

    def detect_conflicts(
        self,
        surgeries: List,  # List of SurgeryRecord or dict
        cssd_records: List,  # List of CSSDRecord or dict
        config: Optional[Dict] = None
    ) -> List[Conflict]:
        """
        Detect conflicts between surgeries and CSSD records.

        Args:
            surgeries: List of SurgeryRecord objects or dicts
            cssd_records: List of CSSDRecord objects or dicts
            config: Optional configuration override

        Returns:
            List of Conflict objects
        """
        # Merge config
        effective_config = self._config.copy()
        if config:
            effective_config.update(config)

        # Build CSSD lookup by surgery_id
        cssd_lookup: Dict[str, str] = {}
        for record in cssd_records:
            if isinstance(record, dict):
                cssd_lookup[record["surgery_id"]] = record["cssd_finish_time"]
            else:
                cssd_lookup[record.surgery_id] = record.cssd_finish_time

        conflicts: List[Conflict] = []
        conflict_counter = 0

        for surgery in surgeries:
            if isinstance(surgery, dict):
                surgery_id = surgery["surgery_id"]
                surgery_time = surgery["surgery_time"]
                or_id = surgery["or_id"]
                surgery_type = surgery.get("surgery_type", "default")
                cssd_finish_time = surgery.get("cssd_finish_time", "")
            else:
                surgery_id = surgery.surgery_id
                surgery_time = surgery.surgery_time
                or_id = surgery.or_id
                surgery_type = surgery.surgery_type
                cssd_finish_time = surgery.cssd_finish_time

            # Skip if no CSSD finish time
            if not cssd_finish_time:
                # Try to find from CSSD records
                cssd_finish_time = cssd_lookup.get(surgery_id, "")

            if not cssd_finish_time:
                logger.debug(f"No CSSD finish time for {surgery_id}, skipping")
                continue

            # Compute gap
            gap_min = self._compute_gap(cssd_finish_time, surgery_time)

            # Determine conflict type
            if gap_min < 0:
                conflict_type = ConflictType.UNREADY
            else:
                threshold = self._get_time_window(surgery_type)
                if gap_min < threshold:
                    conflict_type = ConflictType.WINDOW_TOO_SHORT
                else:
                    continue  # No conflict

            # Compute suggested time
            suggested_time = self._compute_suggested_time(
                cssd_finish_time, surgery_type, conflict_type
            )

            # Compute severity
            severity = self._compute_severity(gap_min, conflict_type)

            # Generate conflict ID
            conflict_counter += 1
            conflict_id = f"CF-{datetime.now().strftime('%Y%m%d')}-{conflict_counter:03d}"

            conflict = Conflict(
                conflict_id=conflict_id,
                surgery_id=surgery_id,
                or_id=or_id,
                conflict_type=conflict_type,
                gap_min=gap_min,
                suggested_time=suggested_time,
                severity=severity
            )
            conflicts.append(conflict)

        return conflicts


def detect_conflicts(
    surgeries: List,
    cssd_records: List,
    config: Optional[Dict] = None
) -> List[Conflict]:
    """
    Convenience function to detect conflicts.

    Args:
        surgeries: List of SurgeryRecord
        cssd_records: List of CSSDRecord
        config: Optional configuration dict

    Returns:
        List of Conflict objects
    """
    detector = ConflictDetector(config)
    return detector.detect_conflicts(surgeries, cssd_records, config)