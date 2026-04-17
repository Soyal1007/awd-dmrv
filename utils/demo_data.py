"""
Demo Data Generator
Creates realistic synthetic satellite and field data
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta


class DemoDataGenerator:

    def __init__(self, seed=42):
        np.random.seed(seed)
        self.n_fields = 50
        self.n_days = 120
        self.season_start = datetime(2024, 6, 1)

    def generate_all_fields(self):
        fields = []
        for i in range(self.n_fields):
            fields.append(self._generate_single_field(i))
        return fields

    def _generate_single_field(self, index):
        lat = 10.0 + np.random.uniform(-0.5, 0.5)
        lon = 106.0 + np.random.uniform(-0.5, 0.5)
        area_ha = round(np.random.uniform(0.3, 3.0), 2)

        is_compliant = np.random.random() < 0.7

        if is_compliant:
            n_cycles = np.random.randint(3, 6)
            water_level = self._simulate_awd_water(n_cycles)
            ch4_total = round(np.random.uniform(80, 140), 1)
            compliance_score = round(np.random.uniform(0.7, 0.98), 3)
        else:
            n_cycles = 0
            water_level = self._simulate_continuous_flood()
            ch4_total = round(np.random.uniform(180, 250), 1)
            compliance_score = round(np.random.uniform(0.1, 0.4), 3)

        vv_backscatter = self._water_to_sar_vv(water_level)
        vh_backscatter = self._water_to_sar_vh(water_level)
        ndvi = self._simulate_ndvi()
        precipitation = self._simulate_precipitation()
        temperature = self._simulate_temperature()
        dates = [self.season_start + timedelta(days=d) for d in range(self.n_days)]

        ch4_baseline = 220
        ch4_reduction = ch4_baseline - ch4_total
        co2e_credits = round(ch4_reduction * area_ha * 28 / 1000, 3)

        ch4_daily = self._simulate_daily_ch4(water_level, temperature, ndvi)

        return {
            'field_id': f'VN-MD-{index:04d}',
            'lat': round(lat, 6),
            'lon': round(lon, 6),
            'area_ha': area_ha,
            'is_compliant': is_compliant,
            'compliance_score': compliance_score,
            'n_cycles': n_cycles,
            'dates': dates,
            'water_level': water_level.tolist(),
            'vv_backscatter': vv_backscatter.tolist(),
            'vh_backscatter': vh_backscatter.tolist(),
            'ndvi': ndvi.tolist(),
            'precipitation': precipitation.tolist(),
            'temperature': temperature.tolist(),
            'ch4_total': ch4_total,
            'ch4_baseline': ch4_baseline,
            'ch4_daily': ch4_daily.tolist(),
            'co2e_credits': co2e_credits,
            'uncertainty_pct': round(np.random.uniform(5, 20), 1),
        }

    def _simulate_awd_water(self, n_cycles):
        water = np.zeros(self.n_days)
        cycle_length = self.n_days // n_cycles

        for c in range(n_cycles):
            start = c * cycle_length
            end = min(start + cycle_length, self.n_days)
            peak = np.random.uniform(50, 80)
            flood_day = start + np.random.randint(0, 3)

            for d in range(start, end):
                if d <= flood_day + 1:
                    water[d] = peak * min(1, (d - start + 1) / 2)
                else:
                    days_since = d - flood_day - 1
                    decay = np.random.uniform(0.12, 0.18)
                    water[d] = peak * np.exp(-decay * days_since)
                    water[d] += np.random.normal(0, 3)
                    water[d] = max(water[d], -25)
        return water

    def _simulate_continuous_flood(self):
        base = np.random.uniform(40, 80)
        water = base + np.cumsum(np.random.normal(0, 2, self.n_days))
        return np.clip(water, 20, 100)

    def _water_to_sar_vv(self, water):
        n = len(water)
        vv = np.where(
            water > 10,
            -20 + np.random.normal(0, 1.5, n),
            np.where(
                water > 0,
                -14 + np.random.normal(0, 2, n),
                -8 + np.random.normal(0, 2, n)
            )
        )
        return vv

    def _water_to_sar_vh(self, water):
        n = len(water)
        return np.where(
            water > 10,
            -26 + np.random.normal(0, 1.5, n),
            -15 + np.random.normal(0, 2, n)
        )

    def _simulate_ndvi(self):
        days = np.arange(self.n_days)
        ndvi = 0.2 + 0.6 / (1 + np.exp(-0.1 * (days - 40)))
        ndvi[80:] = ndvi[80] * np.exp(-0.02 * (days[80:] - 80))
        ndvi += np.random.normal(0, 0.03, self.n_days)
        return np.clip(ndvi, 0, 1)

    def _simulate_precipitation(self):
        precip = np.zeros(self.n_days)
        for d in range(self.n_days):
            if np.random.random() < 0.35:
                precip[d] = np.random.exponential(8)
        return precip

    def _simulate_temperature(self):
        base = 28 + 3 * np.sin(2 * np.pi * np.arange(self.n_days) / 365)
        return base + np.random.normal(0, 1.5, self.n_days)

    def _simulate_daily_ch4(self, water, temperature, ndvi):
        is_flooded = (np.array(water) > 0).astype(float)
        temp_factor = 2 ** ((np.array(temperature) - 25) / 10)
        biomass = 0.5 + np.array(ndvi)
        ch4 = 1.5 * is_flooded * temp_factor * biomass
        ch4 += np.random.normal(0, 0.1, len(ch4))
        return np.clip(ch4, 0, None)

    def generate_methane_heatmap(self, grid_size=60):
        grid = np.random.uniform(0.3, 0.8, (grid_size, grid_size))

        for _ in range(8):
            cx = np.random.randint(5, grid_size - 5)
            cy = np.random.randint(5, grid_size - 5)
            size = np.random.randint(3, 8)
            for dx in range(-size, size):
                for dy in range(-size, size):
                    x, y = cx + dx, cy + dy
                    if 0 <= x < grid_size and 0 <= y < grid_size:
                        dist = np.sqrt(dx**2 + dy**2)
                        if dist < size:
                            grid[x, y] += np.random.uniform(1, 3) * (1 - dist/size)

        for _ in range(12):
            cx = np.random.randint(5, grid_size - 5)
            cy = np.random.randint(5, grid_size - 5)
            size = np.random.randint(2, 5)
            for dx in range(-size, size):
                for dy in range(-size, size):
                    x, y = cx + dx, cy + dy
                    if 0 <= x < grid_size and 0 <= y < grid_size:
                        grid[x, y] *= 0.3
        return grid

    def generate_sensor_availability(self):
        dates = pd.date_range('2024-06-01', periods=120, freq='D')
        return pd.DataFrame({
            'date': dates,
            'sar_available': [True] * 120,
            'optical_available': [np.random.random() > 0.4 for _ in range(120)],
            'cloud_cover_pct': [np.random.uniform(0, 100) for _ in range(120)],
            'sar_acquisition': [(i % 6 == 0) for i in range(120)],
        })