#!/usr/bin/env python3
"""
Convert RaceCapture-style .log files to clean CSVs.

The first line of each .log holds channel metadata in the form
    "Name"|"Unit"|min|max|sample_rate
This script turns that into a normal header row (e.g. "Speed (mph)")
and writes everything else through unchanged.

Usage:
    python rc_log_to_csv.py file1.log file2.log        # specific files
    python rc_log_to_csv.py /path/to/folder            # every .log in folder
    python rc_log_to_csv.py /path/to/folder -o out/    # write CSVs to out/
    python rc_log_to_csv.py /path/to/folder --ffill    # forward-fill blanks
    python rc_log_to_csv.py /path/to/folder --combine  # also make one merged CSV
"""
import argparse
import csv
import sys
from pathlib import Path


def clean_header(raw_header, with_units=True):
    names = []
    for cell in raw_header:
        parts = [p.strip().strip('"') for p in cell.split("|")]
        name = parts[0]
        unit = parts[1] if len(parts) > 1 else ""
        names.append(f"{name} ({unit})" if with_units and unit else name)
    return names


def convert(path, out_dir, with_units=True, ffill=False):
    out_path = out_dir / (path.stem + ".csv")
    with open(path, newline="") as src, open(out_path, "w", newline="") as dst:
        reader = csv.reader(src)
        writer = csv.writer(dst)
        header = next(reader)
        writer.writerow(clean_header(header, with_units))
        last = [""] * len(header)
        n = 0
        for row in reader:
            if not row:
                continue
            if ffill:
                row = [v if v != "" else last[i] for i, v in enumerate(row)]
                last = row
            writer.writerow(row)
            n += 1
    return out_path, n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("inputs", nargs="+", help=".log files and/or folders")
    ap.add_argument("-o", "--out", default=None, help="output folder (default: next to each log)")
    ap.add_argument("--no-units", action="store_true", help="header = channel name only")
    ap.add_argument("--ffill", action="store_true", help="forward-fill blank cells (channels logged at lower rates)")
    ap.add_argument("--combine", action="store_true", help="also write combined.csv with a source_file column")
    args = ap.parse_args()

    files = []
    for item in args.inputs:
        p = Path(item)
        files += sorted(p.glob("*.log")) if p.is_dir() else [p]
    if not files:
        sys.exit("No .log files found.")

    out_dir = Path(args.out) if args.out else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    outputs = []
    for f in files:
        dest = out_dir or f.parent
        out, n = convert(f, dest, not args.no_units, args.ffill)
        outputs.append(out)
        print(f"{f.name} -> {out}  ({n} rows)")

    if args.combine:
        combined = (out_dir or files[0].parent) / "combined.csv"
        with open(combined, "w", newline="") as dst:
            writer = csv.writer(dst)
            header_written = False
            for out in outputs:
                with open(out, newline="") as src:
                    r = csv.reader(src)
                    h = next(r)
                    if not header_written:
                        writer.writerow(["source_file"] + h)
                        header_written = True
                    for row in r:
                        writer.writerow([out.stem] + row)
        print(f"Combined -> {combined}")


if __name__ == "__main__":
    main()
