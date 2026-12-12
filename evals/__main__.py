import argparse
import json
from pathlib import Path

from .benchmark import blind, submission_sheets, summarize
from .tuning import GRID, settings_json, tune


def main(argv=None):
    parser = argparse.ArgumentParser(description="Meltdown agent benchmark and tuning tools")
    commands = parser.add_subparsers(dest="command", required=True)
    sheets = commands.add_parser("sheets", help="write manual agent submission sheets")
    sheets.add_argument("output_dir", type=Path)
    review = commands.add_parser("blind", help="shuffle responses into a blind review packet")
    review.add_argument("sheets_dir", type=Path)
    review.add_argument("packet", type=Path)
    review.add_argument("key", type=Path)
    review.add_argument("--seed", type=int, help="reproduce pair order and A/B positions")
    summary = commands.add_parser("summarize", help="unblind judgments as a Markdown table")
    summary.add_argument("judgments", type=Path)
    summary.add_argument("key", type=Path)
    commands.add_parser("grid", help="print the settings grid to run through the pipeline")
    tuning = commands.add_parser("tune", help="compare labeled clips against pipeline outputs")
    tuning.add_argument("runs", type=Path)
    tuning.add_argument("labels_dir", type=Path)
    args = parser.parse_args(argv)

    try:
        if args.command == "sheets":
            submission_sheets(args.output_dir)
        elif args.command == "blind":
            blind(args.sheets_dir, args.packet, args.key, args.seed)
        elif args.command == "summarize":
            print(summarize(args.judgments, args.key))
        elif args.command == "grid":
            print(json.dumps([settings_json(settings) for settings in GRID], indent=2))
        elif args.command == "tune":
            report = tune(args.runs, args.labels_dir)
            print(json.dumps(report, indent=2))
            return int(report["selected"] is None)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
