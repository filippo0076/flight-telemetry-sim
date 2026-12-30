import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))

from analyze_telemetry import TelemetryRow, analyze_rows, parse_rows  # noqa: E402


class FlightTelemetryTests(unittest.TestCase):
    def test_clean_stream_has_no_anomalies(self) -> None:
        rows = [
            TelemetryRow(seq=i, time_s=i * 0.1, altitude_m=100.0 + i * 0.4, pitch_deg=5.0, vbus_v=11.8)
            for i in range(20)
        ]
        self.assertEqual(analyze_rows(rows), [])

    def test_detects_gap_spike_and_freeze(self) -> None:
        csv_data = [
            "seq,time_s,altitude_m,pitch_deg,vbus_v",
            "0,0.0,100.0,2.0,11.8",
            "1,0.1,100.5,2.1,11.8",
            "4,0.4,102.0,2.2,11.8",   # PACKET_GAP (missing 2, 3)
            "5,0.5,102.5,15.0,11.8",  # SLEW_SPIKE (+12.8 deg in 0.1s = 128 deg/s)
            "6,0.6,103.0,2.5,11.8",   # SLEW_SPIKE recovery
        ]
        for s in range(7, 16):
            csv_data.append(f"{s},{s * 0.1:.1f},105.000,2.0,11.8")

        rows = parse_rows(csv_data)
        kinds = {a.kind for a in analyze_rows(rows, freeze_window=6)}
        self.assertIn("PACKET_GAP", kinds)
        self.assertIn("SLEW_SPIKE", kinds)
        self.assertIn("SENSOR_FREEZE", kinds)

    def test_cpp_generator_integration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            exe_name = "gen.exe" if sys.platform.startswith("win") else "gen"
            exe_path = tmp_path / exe_name
            csv_path = tmp_path / "flight.csv"

            subprocess.run(
                ["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror", str(ROOT / "src" / "generate_flight.cpp"), "-o", str(exe_path)],
                check=True,
            )
            subprocess.run([str(exe_path), str(csv_path)], check=True)

            with csv_path.open("r", encoding="utf-8") as fh:
                rows = parse_rows(fh)

            self.assertEqual(len(rows), 297)
            kinds = {a.kind for a in analyze_rows(rows)}
            self.assertEqual(kinds, {"PACKET_GAP", "SLEW_SPIKE", "SENSOR_FREEZE"})


if __name__ == "__main__":
    unittest.main()
