#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>

int main(int argc, char *argv[]) {
    const std::string out_path = (argc > 1) ? argv[1] : "sample_flight.csv";
    std::ofstream out(out_path);
    if (!out) {
        std::cerr << "Failed to open output file: " << out_path << "\n";
        return 1;
    }

    std::mt19937 rng(42u);
    std::normal_distribution<double> alt_noise(0.0, 0.18);
    std::normal_distribution<double> pitch_noise(0.0, 0.12);
    std::normal_distribution<double> vbus_noise(0.0, 0.01);

    out << "seq,time_s,altitude_m,pitch_deg,vbus_v\n";
    out << std::fixed << std::setprecision(3);

    const int total_steps = 300;
    const double dt = 0.1; // 10 Hz telemetry rate
    double frozen_altitude = 0.0;

    for (int step = 0; step < total_steps; ++step) {
        // Fault 1: Simulate 3 dropped telemetry packets around t = 9.5 s
        if (step >= 95 && step <= 97) {
            continue;
        }

        const double t = step * dt;
        double altitude = 0.0;
        double pitch = 0.0;

        if (t < 12.0) {
            // Climb phase
            altitude = 120.0 + 6.5 * t + alt_noise(rng);
            pitch = 8.0 + 0.6 * std::sin(t * 0.7) + pitch_noise(rng);
        } else if (t < 22.0) {
            // Cruise phase
            altitude = 198.0 + 0.8 * std::sin((t - 12.0) * 0.5) + alt_noise(rng);
            pitch = 1.2 + 0.5 * std::cos(t * 0.6) + pitch_noise(rng);
        } else {
            // Controlled descent
            altitude = 198.0 - 4.2 * (t - 22.0) + alt_noise(rng);
            pitch = -4.5 + 0.4 * std::sin(t * 0.8) + pitch_noise(rng);
        }

        // Fault 2: Single-frame EMI pitch spike at step 150
        if (step == 150) {
            pitch += 26.0;
        }

        // Fault 3: Frozen altitude sensor register for 12 frames (steps 210..221)
        if (step == 210) {
            frozen_altitude = altitude;
        }
        if (step >= 210 && step <= 221) {
            altitude = frozen_altitude;
        }

        const double vbus = 11.85 - 0.008 * t + vbus_noise(rng);

        out << step << ","
            << t << ","
            << altitude << ","
            << pitch << ","
            << vbus << "\n";
    }

    std::cout << "Generated flight telemetry log: " << out_path << "\n";
    return 0;
}
