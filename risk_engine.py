import os
import pandas as pd
import numpy as np
from scipy.spatial import cKDTree

class RiskEngine:
    def __init__(self, city_name, center_lat, center_lon):
        self.city_name = city_name
        self.center_lat = center_lat
        self.center_lon = center_lon
        self.data_path = os.path.join(os.path.dirname(__file__), 'data', f'crime_data_{self.city_name.lower()}.csv')
        self.crime_data = self._load_or_generate_data()
        self._build_spatial_index()

    def _load_or_generate_data(self):
        if os.path.exists(self.data_path):
            return pd.read_csv(self.data_path)
        
        # Generate mock data for the city
        print(f"Generating mock crime data for {self.city_name}...")
        os.makedirs(os.path.dirname(self.data_path), exist_ok=True)
        
        np.random.seed(42)
        n_samples = 10000 # Massive sample size for full city coverage
        
        # Approximate bounds for the city (roughly 15km radius)
        lat_min, lat_max = self.center_lat - 0.15, self.center_lat + 0.15
        lon_min, lon_max = self.center_lon - 0.15, self.center_lon + 0.15
        
        lats = np.random.uniform(lat_min, lat_max, n_samples)
        lons = np.random.uniform(lon_min, lon_max, n_samples)
        
        crime_types = ['Harassment', 'Theft', 'Assault', 'Stalking']
        
        # Bias towards evening/night hours
        hours = np.random.choice(np.arange(24), n_samples, p=[
            0.05, 0.05, 0.04, 0.03, 0.02, 0.02, # 0-5
            0.02, 0.02, 0.02, 0.02, 0.02, 0.02, # 6-11
            0.03, 0.03, 0.04, 0.04, 0.05, 0.05, # 12-17
            0.07, 0.08, 0.08, 0.08, 0.07, 0.05  # 18-23
        ])
        
        data = pd.DataFrame({
            'latitude': lats,
            'longitude': lons,
            'crime_type': np.random.choice(crime_types, n_samples),
            'year': 2023,
            'hour': hours
        })
        
        data.to_csv(self.data_path, index=False)
        return data

    def _build_spatial_index(self):
        coords = self.crime_data[['latitude', 'longitude']].values
        self.kdtree = cKDTree(coords)

    def get_active_crimes(self, time_of_day):
        """Returns coordinates of crimes active within a 4-hour window of the selected time."""
        time_mask = (self.crime_data['hour'] >= (time_of_day - 2) % 24) & \
                    (self.crime_data['hour'] <= (time_of_day + 2) % 24)
        active_crimes = self.crime_data[time_mask]
        return active_crimes[['latitude', 'longitude']].values.tolist()

    def get_time_multiplier(self, hour):
        if 20 <= hour <= 23 or 0 <= hour <= 5:
            return 4.0 # Increased risk multiplier for night
        elif 18 <= hour < 20:
            return 2.5
        return 1.0

    def calculate_edge_risk(self, u_lat, u_lon, v_lat, v_lon, length, time_of_day):
        mid_lat = (u_lat + v_lat) / 2
        mid_lon = (u_lon + v_lon) / 2
        
        radius_deg = 0.005 # ~500 meters
        indices = self.kdtree.query_ball_point([mid_lat, mid_lon], radius_deg)
        
        nearby_crimes = self.crime_data.iloc[indices]
        time_mask = (nearby_crimes['hour'] >= (time_of_day - 2) % 24) & \
                    (nearby_crimes['hour'] <= (time_of_day + 2) % 24)
        
        incident_count = time_mask.sum()
        time_multiplier = self.get_time_multiplier(time_of_day)
        
        base_risk = length
        crime_density_penalty = 1 + (incident_count * 0.8) # Stronger penalty for crimes
        edge_risk = base_risk * crime_density_penalty * time_multiplier
        
        time_category = "High Risk (Night)" if time_multiplier >= 4.0 else \
                        "Moderate Risk (Evening)" if time_multiplier >= 2.5 else "Low Risk (Day)"
        
        return {
            'risk_weight': edge_risk,
            'incident_count': int(incident_count),
            'time_category': time_category,
            'composite_score': round(edge_risk, 2)
        }
