import os
import networkx as nx
import osmnx as ox
from risk_engine import RiskEngine

class RouteFinder:
    def __init__(self, city_name, center_lat, center_lon):
        self.city_name = city_name
        self.center_lat = center_lat
        self.center_lon = center_lon
        self.risk_engine = RiskEngine(city_name, center_lat, center_lon)
        self.G = None

    def prepare_graph(self, source_lat, source_lon, dest_lat, dest_lon):
        from geopy.distance import geodesic
        mid_lat = (source_lat + dest_lat) / 2
        mid_lon = (source_lon + dest_lon) / 2
        
        # Calculate distance between origin and destination in meters
        dist_meters = geodesic((source_lat, source_lon), (dest_lat, dest_lon)).meters
        # Radius encapsulates half the distance plus a 2km buffer for route deviations
        radius = max(dist_meters / 2 + 2000, 3000)
        
        print(f"Fetching dynamic graph for {self.city_name} (Radius: {radius:.0f}m)...")
        G = ox.graph_from_point((mid_lat, mid_lon), dist=radius, network_type="walk")
        
        # Ensure we only keep the largest connected component to prevent routing failures
        G_undir = G.to_undirected()
        largest_cc = max(nx.connected_components(G_undir), key=len)
        self.G = G.subgraph(largest_cc).copy()

    def get_nearest_node(self, lat, lon):
        return ox.distance.nearest_nodes(self.G, lon, lat)

    def apply_risk_weights(self, time_of_day):
        for u, v, key, data in self.G.edges(keys=True, data=True):
            u_lat, u_lon = self.G.nodes[u]['y'], self.G.nodes[u]['x']
            v_lat, v_lon = self.G.nodes[v]['y'], self.G.nodes[v]['x']
            length = data.get('length', 10.0)
            
            risk_info = self.risk_engine.calculate_edge_risk(
                u_lat, u_lon, v_lat, v_lon, length, time_of_day
            )
            
            data['risk_weight'] = risk_info['risk_weight']
            data['incident_count'] = risk_info['incident_count']
            data['time_category'] = risk_info['time_category']
            data['composite_score'] = risk_info['composite_score']

    def get_fastest_route(self, source_lat, source_lon, dest_lat, dest_lon):
        source_node = self.get_nearest_node(source_lat, source_lon)
        dest_node = self.get_nearest_node(dest_lat, dest_lon)
        
        try:
            route = nx.shortest_path(self.G, source_node, dest_node, weight='length')
            total_length = 0
            for u, v in zip(route[:-1], route[1:]):
                edge_data = self.G.get_edge_data(u, v)
                total_length += list(edge_data.values())[0].get('length', 0)
                
            return route, total_length
        except nx.NetworkXNoPath:
            return None, 0

    def get_safest_route(self, source_lat, source_lon, dest_lat, dest_lon, time_of_day):
        self.apply_risk_weights(time_of_day)
        source_node = self.get_nearest_node(source_lat, source_lon)
        dest_node = self.get_nearest_node(dest_lat, dest_lon)
        
        try:
            route = nx.shortest_path(self.G, source_node, dest_node, weight='risk_weight')
            
            total_length = 0
            total_risk = 0
            total_incidents = 0
            
            for u, v in zip(route[:-1], route[1:]):
                edge_data = self.G.get_edge_data(u, v)
                data = list(edge_data.values())[0]
                
                total_length += data.get('length', 0)
                total_risk += data.get('risk_weight', 0)
                total_incidents += data.get('incident_count', 0)
                
            return route, {
                'length': total_length,
                'risk_score': total_risk,
                'total_incidents': total_incidents
            }
        except nx.NetworkXNoPath:
            return None, {}
