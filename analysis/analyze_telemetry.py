#!/usr/bin/env python3
"""
Parses flight telemetry CSV logs and flags transport gaps and sensor anomalies.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, List, Optional


@dataclass
class TelemetryRow:
    seq: int
    time_s: float
    altitude_m: float
    pitch_deg: float
    vbus_v: float


@dataclass
class Anomaly:
    kind: str
    seq: int
    time_s: float
    detail: str


def parse_rows(csv_lines: Iterable[str]) -> List[TelemetryRow]:
    reader = csv.DictReader(csv_lines)
    rows: List[TelemetryRow] = []
    for raw in reader:
        rows.append(
            TelemetryRow(
                seq=int(raw["seq"]),
                time_s=float(raw["time_s"]),
                altitude_m=float(raw["altitude_m"]),
                pitch_deg=float(raw["pitch_deg"]),
                vbus_v=float(raw["vbus_v"]),
            )
        )
    return rows


def analyze_rows(
    rows: List[TelemetryRow],
    max_pitch_rate_deg_s: float = 45.0,
    freeze_window: int = 8,
    min_vbus_v: float = 10.5,
) -> List[Anomaly]:
    anomalies: List[Anomaly] = []
    prev: Optional[TelemetryRow] = None
    identical_alt_streak = 1

    for row in rows:
        if row.vbus_v < min_vbus_v:
            anomalies.append(
                Anomaly("LOW_VBUS", row.seq, row.time_s, f"Bus voltage dropped to {row.vbus_v:.2f} V")
            )

        if prev is not None:
            if row.seq != prev.seq + 1:
                missing = row.seq - prev.seq - 1
                anomalies.append(
                    Anomaly(
                        "PACKET_GAP",
                        row.seq,
                        row.time_s,
                        f"Missing {missing} frame(s) between seq {prev.seq} and {row.seq}",
                    )
                )

            dt = row.time_s - prev.time_s
            if dt > 0:
                pitch_rate = abs(row.pitch_deg - prev.pitch_deg) / dt
                if pitch_rate > max_pitch_rate_deg_s:
                    anomalies.append(
                        Anomaly(
                            "SLEW_SPIKE",
                            row.seq,
                            row.time_s,
                            f"Pitch rate {pitch_rate:.1f} deg/s exceeds {max_pitch_rate_deg_s:.1f} deg/s limit",
                        )
                    )

            if abs(row.altitude_m - prev.altitude_m) < 1e-9:
                identical_alt_streak += 1
                if identical_alt_streak == freeze_window:
                    anomalies.append(
                        Anomaly(
                            "SENSOR_FREEZE",
                            row.seq,
                            row.time_s,
                            f"Altitude stuck at {row.altitude_m:.3f} m for >= {freeze_window} samples",
                        )
                    )
            else:
                identical_alt_streak = 1

        prev = row

    return anomalies


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze flight telemetry CSV for anomalies.")
    parser.add_argument("csv_file", type=Path, help="Path to telemetry CSV file")
    parser.add_argument("--json", action="store_true", help="Print findings as JSON")
    args = parser.parse_args()

    if not args.csv_file.exists():
        print(f"Error: file not found: {args.csv_file}", file=sys.stderr)
        return 1

    with args.csv_file.open("r", encoding="utf-8") as fh:
        rows = parse_rows(fh)

    anomalies = analyze_rows(rows)

    if args.json:
        print(json.dumps([asdict(a) for a in anomalies], indent=2))
        return 0

    print(f"Frames analyzed: {len(rows)}")
    print(f"Anomalies found: {len(anomalies)}")
    for item in anomalies:
        print(f"  [{item.kind:<13}] seq={item.seq:<4} t={item.time_s:>5.1f}s | {item.detail}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
