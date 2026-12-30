# flight-telemetry-sim

Seeded C++17 flight telemetry generator and zero-dependency Python anomaly analyzer. Models a 30-second flight profile (climb, cruise, descent at 10 Hz) with injected transport and sensor faults so detection rules can be tested deterministically.

## Structure

- `src/generate_flight.cpp` — Generates reproducible `CSV` logs (`seq,time_s,altitude_m,pitch_deg,vbus_v`) with three injected faults: dropped frames, a single-sample pitch spike, and a stuck altitude sensor register.
- `analysis/analyze_telemetry.py` — Checks sequence continuity (`PACKET_GAP`), physical slew-rate limits (`SLEW_SPIKE`), bus voltage bounds (`LOW_VBUS`), and repeated flatlined readings (`SENSOR_FREEZE`).
- `tests/test_analyzer.py` — Unit and integration tests compiling the C++ generator and verifying the Python detector.

## Quick Start

```bash
g++ -std=c++17 -Wall -Wextra -Werror src/generate_flight.cpp -o generate_flight
./generate_flight sample_flight.csv
python analysis/analyze_telemetry.py sample_flight.csv
```

Example output:

```text
Frames analyzed: 297
Anomalies found: 4
  [PACKET_GAP   ] seq=98   t=  9.8s | Missing 3 frame(s) between seq 94 and 98
  [SLEW_SPIKE   ] seq=150  t= 15.0s | Pitch rate 258.9 deg/s exceeds 45.0 deg/s limit
  [SLEW_SPIKE   ] seq=151  t= 15.1s | Pitch rate 259.6 deg/s exceeds 45.0 deg/s limit
  [SENSOR_FREEZE] seq=217  t= 21.7s | Altitude stuck at 198.487 m for >= 8 samples
```

## Run Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT
