# Dataset Documentation

**Official Project Title:** **Machine Learning-Based Traffic Flow Optimization in Smart Cities**

## 1. Primary Dataset: UCI Metro Interstate Traffic Volume
- **Source:** UCI Machine Learning Repository (Station 301, I-94 westbound between Minneapolis and St. Paul, MN).
- **Raw Observations:** 48,204 records (from October 2012 to September 2018).
- **Target Variable:** `traffic_volume` (continuous hourly volume count: 0 to 7,280 veh/h).
- **Environmental Attributes:** `temp` (Kelvin), `rain_1h` (mm), `snow_1h` (mm), `clouds_all` (%), `weather_main`, `holiday`.

### Data Cleaning & Sensor Outlier Imputation:
1. **0 Kelvin Faults:** 10 records recorded 0.0 K (-273.15°C), an obvious hardware sensor dropout in outdoor Minnesota weather. Imputed using seasonal median (282.45 K / 9.3°C).
2. **Rainfall Sensor Spikes:** 1 outlier recorded `rain_1h = 9831.3 mm/h` (almost 10 meters of rain in 1 hour). Capped to 0.0 to prevent gradient instability.
3. **Holiday Flags:** Null holiday strings imputed with `'None'`, generating a clean binary `is_holiday` indicator.
4. **Duplicate Hourly Timestamps:** 7,629 duplicate hours merged by averaging numerical values and selecting the modal weather category.
5. **Cleaned Records:** Consolidated into 40,575 chronologically continuous rows.

---

## 2. Benchmark Intersection Dataset
- **Origin:** Simulated Multi-Approach Intersection Sensor Benchmark.
- **Corridor:** 3 Coordinated Intersections along Grand Avenue (INT_01 at 5th St, INT_02 at 8th St, INT_03 at 12th St).
- **Interval:** 15-minute aggregated counts over 30 days (8,640 records).
- **Approach Movements:** Northbound (NB), Southbound (SB), Eastbound (EB), Westbound (WB).
- **Recorded Metrics:** `total_volume`, `avg_speed_kmh`, `avg_queue_m`, `avg_delay_sec`, `congestion_level`, `dataset_type`.
- **Purpose:** Used strictly for isolated intersection signal optimization, multi-intersection coordination, and micro-simulation validation.
