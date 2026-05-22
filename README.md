# 手术消毒冲突预警系统

## 项目简介

手术消毒冲突预警系统（Surgical Conflict Alert）用于自动检测手术排程与 CSSD 消毒完成时间之间的冲突，帮助手术室护士长每日高效核查排程，避免消毒包未到位或时间窗不足导致的手术延误。

## 目标岗位

- **手术室护士长**：每日 07:30 使用，导入当日排程扫描件 + CSSD 消毒记录，系统自动检测冲突并输出调整建议
- **CSSD 管理员**：协同参考，了解消毒完成时间与排程匹配情况

## 功能特性

- **手术排程 CSV 解析**：支持标准格式手术排程导入，自动标准化手术室编号（如 1号间 → 1）
- **CSSD 消毒记录 CSV 解析**：解析消毒完成时间与清洗时长记录
- **OCR 扫描件解析**：支持 PDF/扫描件表格直接 OCR 识别，优先正则降级，提供手动录入兜底
- **时间窗冲突检测**：按手术类型差异化配置时间窗阈值（腹腔镜 30min、开放手术 45min 等），检测 UNREADY 与 WINDOW_TOO_SHORT 两类冲突
- **调整后排程导出**：一键导出调整后的排程 CSV，保留原始时间记录

## 技术栈

- Python 3.10+
- Pydantic（数据校验）
- Click（CLI 命令行）
- pytesseract + Pillow（OCR）

## 目录结构

```
surgical-conflict-alert/
├── src/
│   ├── data/           # 数据解析模块
│   │   ├── models.py   # Pydantic 数据模型
│   │   ├── parser.py   # CSV 解析器
│   │   └── ocr_engine.py  # OCR 扫描件解析引擎
│   ├── engine/          # 冲突检测引擎
│   │   ├── conflict_detector.py  # 冲突检测算法
│   │   └── config_loader.py      # 规则 DSL 配置加载器
│   └── output/          # 输出模块
│       ├── renderer.py # CLI 彩色渲染
│       └── csv_exporter.py  # CSV 导出
├── data/
│   ├── config/
│   │   └── time_windows.json  # 时间窗阈值配置
│   └── sample_surgery_schedule.csv  # 样例排程数据
│   └── sample_cssd_records.csv       # 样例 CSSD 消毒记录
├── tests/              # 测试套件
├── README.md
└── requirements.txt
```

## 安装方式

```bash
pip install -r requirements.txt
```

## 使用说明

### 子命令概览

| 子命令 | 说明 |
|--------|------|
| `parse-schedule <csv_path>` | 解析手术排程 CSV，输出统计 |
| `parse-cssd <csv_path>` | 解析 CSSD 消毒记录 CSV，输出统计 |
| `detect --schedule <path> --cssd <path> [--config <path>]` | 检测冲突并输出彩色表格 |
| `export-adjusted --schedule <path> --cssd <path> -o <output_path>` | 导出调整后排程 CSV |

### 冲突检测示例

```bash
python -m src.cli detect --schedule data/sample_surgery_schedule.csv --cssd data/sample_cssd_records.csv
```

输出示例（3条冲突）：

```
冲突检测结果
┌─────────────┬───────────┬─────────┬────────────────────┬─────────┬─────────────┬──────────┐
│ conflict_id │ surgery_id│ or_id   │ conflict_type      │ gap_min │ suggested_time│ severity │
├─────────────┼───────────┼─────────┼────────────────────┼─────────┼─────────────┼──────────┤
│ CF-20260523-001 │ S-20260523-003 │ 3号间 │ WINDOW_TOO_SHORT  │   5     │ 14:30       │ HIGH     │
│ CF-20260523-002 │ S-20260523-005 │ 5号间 │ WINDOW_TOO_SHORT  │  10     │ 10:00       │ HIGH     │
│ CF-20260523-003 │ S-20260523-007 │ 7号间 │ UNREADY           │  -5     │ 16:15       │ HIGH     │
└─────────────┴───────────┴─────────┴────────────────────┴─────────┴─────────────┴──────────┘
摘要：共 3 条冲突（3 HIGH / 0 MEDIUM / 0 LOW）
```

### 导出调整后排程示例

```bash
python -m src.cli export-adjusted --schedule data/sample_surgery_schedule.csv --cssd data/sample_cssd_records.csv -o adjusted_schedule.csv
```

## 验收路径

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 运行冲突检测（验证输出 3 条冲突）
python -m src.cli detect --schedule data/sample_surgery_schedule.csv --cssd data/sample_cssd_records.csv

# 3. 导出调整后排程 CSV
python -m src.cli export-adjusted --schedule data/sample_surgery_schedule.csv --cssd data/sample_cssd_records.csv -o adjusted_schedule.csv
```

## 配置说明

`data/config/time_windows.json` 定义各手术类型的时间窗阈值：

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

## 常见问题

**Q: OCR 识别精度不足怎么办？**
A: 系统优先使用正则解析清晰表格行；当置信度低于阈值时自动标注 `LOW_CONFIDENCE`，并提示可手动录入。

**Q: 如何添加新的手术类型时间窗？**
A: 在 `data/config/time_windows.json` 的 `surgery_types` 中添加新条目即可。

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
