"""
CLI Entry Point for Surgical Conflict Alert.

Provides commands:
- parse-schedule: Parse surgery schedule CSV
- parse-cssd: Parse CSSD records CSV
- detect: Detect conflicts between schedule and CSSD records
- export-adjusted: Export adjusted schedule with suggested times
"""

import sys
import logging
from typing import Optional

import click

from .data.parser import parse_surgery_schedule, parse_cssd_records
from .engine.conflict_detector import ConflictDetector
from .engine.config_loader import ConfigLoader
from .output.renderer import ConflictRenderer
from .output.csv_exporter import export_adjusted_schedule

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@click.group()
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
@click.pass_context
def cli(ctx, verbose):
    """Surgical Conflict Alert - Detect scheduling conflicts between surgeries and CSSD cleaning records."""
    ctx.ensure_object(dict)
    ctx.obj['verbose'] = verbose
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)


@cli.command('parse-schedule')
@click.argument('csv_path', type=click.Path(exists=True))
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
@click.pass_context
def parse_schedule(ctx, csv_path, verbose):
    """Parse surgery schedule CSV and show statistics."""
    try:
        records, skipped = parse_surgery_schedule(csv_path)
        click.echo(f"解析成功: {len(records)} 条记录")
        if skipped:
            click.echo(f"跳过: {len(skipped)} 条")
            if ctx.obj.get('verbose') or verbose:
                for skip in skipped:
                    click.echo(f"  - {skip}")
        return 0
    except FileNotFoundError:
        click.echo(f"错误: 文件不存在 - {csv_path}", err=True)
        return 1
    except Exception as e:
        click.echo(f"错误: {str(e)}", err=True)
        return 1


@cli.command('parse-cssd')
@click.argument('csv_path', type=click.Path(exists=True))
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
@click.pass_context
def parse_cssd(ctx, csv_path, verbose):
    """Parse CSSD records CSV and show statistics."""
    try:
        records, skipped = parse_cssd_records(csv_path)
        click.echo(f"解析成功: {len(records)} 条记录")
        if skipped:
            click.echo(f"跳过: {len(skipped)} 条")
            if ctx.obj.get('verbose') or verbose:
                for skip in skipped:
                    click.echo(f"  - {skip}")
        return 0
    except FileNotFoundError:
        click.echo(f"错误: 文件不存在 - {csv_path}", err=True)
        return 1
    except Exception as e:
        click.echo(f"错误: {str(e)}", err=True)
        return 1


@cli.command('detect')
@click.option('--schedule', '-s', required=True, type=click.Path(exists=True), help='Path to surgery schedule CSV')
@click.option('--cssd', '-c', required=True, type=click.Path(exists=True), help='Path to CSSD records CSV')
@click.option('--config', type=click.Path(exists=True), help='Path to time window config JSON')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
@click.pass_context
def detect(ctx, schedule, cssd, config, verbose):
    """Detect conflicts between surgery schedule and CSSD records."""
    try:
        # Parse input files
        surgeries, skipped_s = parse_surgery_schedule(schedule)
        cssd_records, skipped_c = parse_cssd_records(cssd)

        if verbose or ctx.obj.get('verbose'):
            click.echo(f"手术排程: {len(surgeries)} 条")
            click.echo(f"CSSD记录: {len(cssd_records)} 条")

        # Load config
        if config:
            config_loader = ConfigLoader(config)
            config_dict = config_loader.to_dict()
        else:
            # Default config
            config_loader = ConfigLoader()
            config_dict = config_loader.to_dict()

        # Detect conflicts
        detector = ConflictDetector(config_dict)
        conflicts = detector.detect_conflicts(surgeries, cssd_records)

        # Render output
        renderer = ConflictRenderer(use_color=sys.stdout.isatty())
        output = renderer.render(conflicts)
        click.echo(output)

        return 0
    except FileNotFoundError as e:
        click.echo(f"错误: {str(e)}", err=True)
        return 1
    except Exception as e:
        click.echo(f"错误: {str(e)}", err=True)
        logger.exception("Error in detect command")
        return 1


@cli.command('export-adjusted')
@click.option('--schedule', '-s', required=True, type=click.Path(exists=True), help='Path to surgery schedule CSV')
@click.option('--cssd', '-c', required=True, type=click.Path(exists=True), help='Path to CSSD records CSV')
@click.option('--output', '-o', required=True, type=click.Path(), help='Path to output CSV')
@click.option('--config', type=click.Path(exists=True), help='Path to time window config JSON')
@click.pass_context
def export_adjusted(ctx, schedule, cssd, output, config):
    """Export adjusted schedule with conflict resolutions applied."""
    try:
        # Parse input files
        surgeries, _ = parse_surgery_schedule(schedule)
        cssd_records, _ = parse_cssd_records(cssd)

        # Load config
        if config:
            config_loader = ConfigLoader(config)
            config_dict = config_loader.to_dict()
        else:
            config_loader = ConfigLoader()
            config_dict = config_loader.to_dict()

        # Detect conflicts
        detector = ConflictDetector(config_dict)
        conflicts = detector.detect_conflicts(surgeries, cssd_records)

        # Export adjusted schedule
        export_adjusted_schedule(surgeries, conflicts, output)

        conflict_count = len(conflicts)
        click.echo(f"已导出调整后排程到: {output}")
        if conflict_count > 0:
            click.echo(f"已应用 {conflict_count} 条冲突调整")

        return 0
    except FileNotFoundError as e:
        click.echo(f"错误: {str(e)}", err=True)
        return 1
    except Exception as e:
        click.echo(f"错误: {str(e)}", err=True)
        logger.exception("Error in export-adjusted command")
        return 1


if __name__ == '__main__':
    sys.exit(cli(obj={}))