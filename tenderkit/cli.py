"""Command line interface for local data exports."""
import argparse
import csv
import json
import sys
from pathlib import Path
from .core import normalize, filter_tenders, parse_date, parse_amount

def _records(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        if path.suffix.lower() == ".csv":
            return list(csv.DictReader(f))
        if path.suffix.lower() == ".json":
            data = json.load(f)
            if not isinstance(data, list) or not all(isinstance(x, dict) for x in data):
                raise ValueError("JSON input must be an array of objects")
            return data
        raise ValueError("Input must be .csv or .json")

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path, help="Local CSV or JSON file with the portable schema")
    p.add_argument("--district", help="Work-site district, not the issuing office")
    p.add_argument("--min", dest="min_amount", help="Minimum INR e.g. '1 lakh'")
    p.add_argument("--max", dest="max_amount", help="Maximum INR e.g. '3 crore'")
    p.add_argument("--active-on", help="Exclude passed deadlines, date YYYY-MM-DD")
    p.add_argument("--include-unknown", action="store_true", help="Retain unknown amounts/deadlines")
    p.add_argument("--output", type=Path, help="Save normalized JSON; default stdout")
    args = p.parse_args(argv)
    try:
        records = []
        for i, row in enumerate(_records(args.input), start=1):
            try: records.append(normalize(row))
            except (ValueError, TypeError) as e: raise ValueError(f"Record {i}: {e}") from e
        result = filter_tenders(records, district=args.district,
            min_amount=parse_amount(args.min_amount), max_amount=parse_amount(args.max_amount),
            active_on=parse_date(args.active_on), include_unknown=args.include_unknown)
        text = json.dumps([r.as_json() for r in result], ensure_ascii=False, indent=2) + "\n"
        if args.output:
            if args.input.resolve() == args.output.resolve():
                raise ValueError("Output must be a different file from the input")
            args.output.write_text(text, encoding="utf-8")
        else: sys.stdout.write(text)
        return 0
    except (ValueError, OSError, TypeError) as e:
        print(f"tenderkit: {e}", file=sys.stderr)
        return 2
