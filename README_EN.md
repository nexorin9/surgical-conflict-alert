# Surgical Conflict Alert System

## Project Overview

Surgical Conflict Alert (SCA) automatically detects conflicts between surgery scheduling and CSSD sterilization completion times, helping OR (Operating Room) head nurses efficiently verify daily schedules and avoid surgery delays caused by unavailable sterilization packs or insufficient time windows.

## Target Users

- **OR Head Nurse**: Used daily at 07:30 — import the day's schedule scan + CSSD sterilization records; the system automatically detects conflicts and outputs adjustment suggestions
- **CSSD Administrator**: For collaborative reference, to understand sterilization completion time and schedule matching

## Features

- **Surgery Schedule CSV Parsing**: Supports standard-format surgery schedule import, auto-normalizes OR numbers (e.g., 1号间 → 1)
- **CSSD Sterilization Record CSV Parsing**: Parses sterilization completion time and cleaning duration records
- **OCR Scan Parsing**: Supports direct OCR recognition of PDF/scan table data, with regex as primary and fallback, providing manual entry as backup
- **Time Window Conflict Detection**: Differentiated time window threshold configuration by surgery type (laparoscopy 30min, open surgery 45min, etc.), detecting both UNREADY and WINDOW_TOO_SHORT conflict types
- **Adjusted Schedule Export**: One-click export of adjusted schedule CSV, preserving original time records

## Tech Stack

- Python 3.10+
- Pydantic (data validation)
- Click (CLI)
- pytesseract + Pillow (OCR)

## Directory Structure

```
surgical-conflict-alert/
├── src/
│   ├── data/           # Data parsing module
│   │   ├── models.py   # Pydantic data models
│   │   ├── parser.py   # CSV parser
│   │   └── ocr_engine.py  # OCR scan parsing engine
│   ├── engine/          # Conflict detection engine
│   │   ├── conflict_detector.py  # Conflict detection algorithm
│   │   └── config_loader.py      # Rule DSL config loader
│   └── output/          # Output module
│       ├── renderer.py # CLI color rendering
│       └── csv_exporter.py  # CSV export
├── data/
│   ├── config/
│   │   └── time_windows.json  # Time window threshold config
│   └── sample_surgery_schedule.csv  # Sample surgery schedule data
│   └── sample_cssd_records.csv       # Sample CSSD sterilization records
├── tests/              # Test suite
├── README.md
└── requirements.txt
```

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Subcommand Overview

| Subcommand | Description |
|------------|-------------|
| `parse-schedule <csv_path>` | Parse surgery schedule CSV, output statistics |
| `parse-cssd <csv_path>` | Parse CSSD sterilization record CSV, output statistics |
| `detect --schedule <path> --cssd <path> [--config <path>]` | Detect conflicts and output color table |
| `export-adjusted --schedule <path> --cssd <path> -o <output_path>` | Export adjusted schedule CSV |

### Conflict Detection Example

```bash
python -m src.cli detect --schedule data/sample_surgery_schedule.csv --cssd data/sample_cssd_records.csv
```

Output example (3 conflicts):

```
Conflict Detection Results
┌─────────────┬───────────┬─────────┬────────────────────┬─────────┬─────────────┬──────────┐
│ conflict_id │ surgery_id│ or_id   │ conflict_type      │ gap_min │ suggested_time│ severity │
├─────────────┼───────────┼─────────┼────────────────────┼─────────┼─────────────┼──────────┤
│ CF-20260523-001 │ S-20260523-003 │ 3号间 │ WINDOW_TOO_SHORT  │   5     │ 14:30       │ HIGH     │
│ CF-20260523-002 │ S-20260523-005 │ 5号间 │ WINDOW_TOO_SHORT  │  10     │ 10:00       │ HIGH     │
│ CF-20260523-003 │ S-20260523-007 │ 7号间 │ UNREADY           │  -5     │ 16:15       │ HIGH     │
└─────────────┴───────────┴─────────┴────────────────────┴─────────┴─────────────┴──────────┘
Summary: 3 conflicts total (3 HIGH / 0 MEDIUM / 0 LOW)
```

### Export Adjusted Schedule Example

```bash
python -m src.cli export-adjusted --schedule data/sample_surgery_schedule.csv --cssd data/sample_cssd_records.csv -o adjusted_schedule.csv
```

## Acceptance Criteria

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run conflict detection (verify 3 conflicts output)
python -m src.cli detect --schedule data/sample_surgery_schedule.csv --cssd data/sample_cssd_records.csv

# 3. Export adjusted schedule CSV
python -m src.cli export-adjusted --schedule data/sample_surgery_schedule.csv --cssd data/sample_cssd_records.csv -o adjusted_schedule.csv
```

## Configuration

`data/config/time_windows.json` defines time window thresholds for each surgery type:

```json
{
  "default_window_min": 30,
  "surgery_types": {
    "腹腔镜": 30,
    "开放手术": 45,
    "微创手术": 25
  }
}
```

## FAQ

**Q: What to do if OCR recognition accuracy is insufficient?**
A: The system prioritizes regex parsing for clear table rows; when confidence falls below threshold, it automatically marks `LOW_CONFIDENCE` and prompts for manual entry.

**Q: How to add time windows for a new surgery type?**
A: Simply add a new entry in `surgery_types` in `data/config/time_windows.json`.

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
