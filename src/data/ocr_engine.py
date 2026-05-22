"""
OCR Engine for parsing surgical schedule from scanned PDFs/images.

Uses regex for clear table parsing first, falls back to pytesseract OCR,
and provides manual entry prompt as final fallback.
"""

import re
import logging
from typing import List, Optional, Tuple
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)

# Pattern for clear table rows in surgical schedule
# Format: surgery_id<tab>time<tab>or_id<tab>surgery_type
TABLE_ROW_PATTERN = re.compile(
    r"([ST]-\d{8}-\d{3})\s+(\d{2}:\d{2})\s+(\d+号间?)\s+(.+)"
)

# Confidence threshold below which we mark as LOW_CONFIDENCE
CONFIDENCE_THRESHOLD = 0.7


class OCREngine:
    """
    OCR engine for parsing surgical schedules from PDFs/scanned images.

    Strategy:
    1. Try regex parsing for clearly formatted text
    2. Fall back to pytesseract with image preprocessing
    3. Final fallback: manual entry prompt
    """

    def __init__(self, pytesseract=None):
        """
        Initialize OCR engine.

        Args:
            pytesseract: Optional pytesseract module for testing. If None, uses real pytesseract.
        """
        self._pytesseract = pytesseract
        self._image_processing_available = False

        # Try to import and verify pytesseract availability
        if pytesseract is None:
            try:
                import pytesseract as pt
                self._pytesseract = pt
                self._image_processing_available = True
            except ImportError:
                logger.warning("pytesseract not available, OCR will use regex only")

    @property
    def pytesseract(self):
        """Get pytesseract module."""
        return self._pytesseract

    def _preprocess_image(self, image):
        """
        Preprocess image for better OCR accuracy.

        Steps:
        1. Convert to grayscale
        2. Apply noise reduction
        3. Increase contrast

        Args:
            image: PIL Image object

        Returns:
            Preprocessed PIL Image object
        """
        from PIL import Image, ImageFilter

        # Convert to grayscale
        gray = image.convert('L')

        # Apply median filter for noise reduction
        denoised = gray.filter(ImageFilter.MedianFilter(size=3))

        # Apply contrast enhancement
        from PIL import ImageEnhance
        enhancer = ImageEnhance.Contrast(denoised)
        enhanced = enhancer.enhance(2.0)

        return enhanced

    def _extract_table_structure(self, lines: List[str]) -> List[Tuple[str, float]]:
        """
        Extract table rows from text lines and estimate confidence.

        Returns:
            List of (row_text, confidence) tuples
        """
        results = []
        for line in lines:
            match = TABLE_ROW_PATTERN.search(line)
            if match:
                # High confidence for pattern match
                results.append((line, 0.95))
            elif self._looks_like_table_row(line):
                # Medium confidence for similar format
                results.append((line, 0.6))
        return results

    def _looks_like_table_row(self, line: str) -> bool:
        """Check if line looks like a table row (has enough tabular separators)."""
        # Has timestamp-like pattern
        has_time = bool(re.search(r"\d{2}:\d{2}", line))
        # Has surgery ID-like pattern
        has_id = bool(re.search(r"[ST]-\d{8}-\d{3}", line))
        return has_time and has_id

    def _parse_extracted_row(self, row_text: str) -> Optional[dict]:
        """
        Parse extracted table row into SurgeryRecord fields.

        Args:
            row_text: The text of a table row

        Returns:
            Dict with fields or None if parsing failed
        """
        match = TABLE_ROW_PATTERN.search(row_text)
        if not match:
            # Try alternative patterns
            return self._parse_alternative_format(row_text)

        surgery_id, time_str, or_id, surgery_type = match.groups()

        # Normalize or_id
        or_id_clean = re.sub(r"号间|号|间", "", or_id).strip()
        try:
            or_id_clean = str(int(or_id_clean))
        except ValueError:
            pass

        return {
            "surgery_id": surgery_id.strip(),
            "surgery_time": time_str.strip(),
            "or_id": or_id_clean,
            "surgery_type": surgery_type.strip(),
            "cssd_finish_time": "",  # Not in OCR text, need CSSD CSV
            "cleaning_duration_min": 0
        }

    def _parse_alternative_format(self, row_text: str) -> Optional[dict]:
        """Try alternative parsing formats."""
        # Try tab-separated format
        parts = re.split(r'[\t,]+', row_text)
        if len(parts) >= 4:
            try:
                return {
                    "surgery_id": parts[0].strip(),
                    "surgery_time": parts[1].strip(),
                    "or_id": re.sub(r"号间|号|间", "", parts[2]).strip(),
                    "surgery_type": parts[3].strip(),
                    "cssd_finish_time": "",
                    "cleaning_duration_min": 0
                }
            except (ValueError, IndexError):
                pass
        return None

    def parse_pdf_schedule(self, pdf_path: str) -> Tuple[List[dict], List[str]]:
        """
        Parse surgical schedule from PDF or image file.

        Args:
            pdf_path: Path to PDF or image file

        Returns:
            Tuple of (list of parsed record dicts, list of warnings/low confidence items)
        """
        from PIL import Image

        warnings = []
        parsed_records = []

        if self._pytesseract is None:
            warnings.append("OCR not available - pytesseract not installed")
            return [], warnings

        path = Path(pdf_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {pdf_path}")

        try:
            # For PDF, we would need pdf2image to convert pages to images
            # For now, support image files directly
            image = Image.open(path)

            # Preprocess image
            preprocessed = self._preprocess_image(image)

            # Perform OCR
            ocr_text = self._pytesseract.image_to_string(preprocessed, lang='eng+chi')

            # Extract table rows
            lines = ocr_text.split('\n')
            table_rows = self._extract_table_structure(lines)

            # Parse each row
            for row_text, confidence in table_rows:
                record = self._parse_extracted_row(row_text)
                if record:
                    if confidence < CONFIDENCE_THRESHOLD:
                        record['_confidence'] = confidence
                        record['_low_confidence'] = True
                        warnings.append(
                            f"Low confidence ({confidence:.2f}) for: {record.get('surgery_id', row_text[:20])}"
                        )
                    else:
                        record['_confidence'] = confidence
                        record['_low_confidence'] = False
                    parsed_records.append(record)
                else:
                    warnings.append(f"Failed to parse: {row_text[:50]}...")

        except Exception as e:
            warnings.append(f"OCR processing error: {str(e)}")

        return parsed_records, warnings

    def parse_text_block(self, text: str) -> Tuple[List[dict], List[str]]:
        """
        Parse surgical schedule from text block (for testing with mock data).

        Args:
            text: Raw text containing table data

        Returns:
            Tuple of (list of parsed record dicts, list of warnings)
        """
        warnings = []
        parsed_records = []

        lines = text.split('\n')
        table_rows = self._extract_table_structure(lines)

        for row_text, confidence in table_rows:
            record = self._parse_extracted_row(row_text)
            if record:
                if confidence < CONFIDENCE_THRESHOLD:
                    record['_confidence'] = confidence
                    record['_low_confidence'] = True
                    warnings.append(
                        f"Low confidence ({confidence:.2f}) for: {record.get('surgery_id', row_text[:20])}"
                    )
                else:
                    record['_confidence'] = confidence
                    record['_low_confidence'] = False
                parsed_records.append(record)

        return parsed_records, warnings

    def get_manual_entry_prompt(self) -> str:
        """
        Get prompt for manual data entry when OCR fails completely.

        Returns:
            String prompt instructing user to enter data manually
        """
        return (
            "OCR解析失败，请手动录入手术排程数据。\n"
            "所需字段：手术编号(surgery_id)、手术时间(surgery_time)、\n"
            "手术室(or_id)、手术类型(surgery_type)\n"
            "格式示例：S-20260523-001 08:00 3 腹腔镜\n"
            "或者提供CSV文件路径使用 --schedule 参数直接导入。"
        )


# Convenience function for simple usage
def parse_schedule_from_file(filepath: str) -> Tuple[List[dict], List[str], str]:
    """
    Parse surgical schedule from file (PDF/image) or provide manual entry prompt.

    Args:
        filepath: Path to PDF/image file

    Returns:
        Tuple of (parsed_records, warnings, manual_prompt)
    """
    engine = OCREngine()
    try:
        records, warnings = engine.parse_pdf_schedule(filepath)
        prompt = "" if records else engine.get_manual_entry_prompt()
        return records, warnings, prompt
    except FileNotFoundError:
        raise
    except Exception as e:
        return [], [str(e)], engine.get_manual_entry_prompt()