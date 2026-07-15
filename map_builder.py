import folium
from folium import plugins

class MapBuilder:
    def __init__(self, G, risk_engine=None):
        self.G = G
        self.risk_engine = risk_engine

    def build_map(self, fastest_route, safest_route, source_coords, dest_coords, time_of_day):
        mid_lat = (source_coords[0] + dest_coords[0]) / 2
        mid_lon = (source_coords[1] + dest_coords[1]) / 2
        
        # Professional Dark Theme Map
        m = folium.Map(location=[mid_lat, mid_lon], zoom_start=14, tiles='CartoDB dark_matter')
        
        # Add Crime HeatMap Layer
        if self.risk_engine:
            active_crimes = self.risk_engine.get_active_crimes(time_of_day)
            if active_crimes:
                plugins.HeatMap(
                    active_crimes,
                    radius=15,
                    blur=20,
                    gradient={0.4: 'yellow', 0.65: 'orange', 1.0: 'red'},
                    name="Crime Hotspots"
                ).add_to(m)
        
        # Add modern markers
        folium.Marker(
            location=source_coords,
            popup="Origin",
            icon=folium.Icon(color="white", icon_color="#0068c9", icon="play")
        ).add_to(m)
        
        folium.Marker(
            location=dest_coords,
            popup="Destination",
            icon=folium.Icon(color="white", icon_color="#ff4b4b", icon="stop")
        ).add_to(m)
        
        # Plot Fastest Route (Grayish Blue, Static)
        if fastest_route:
            fastest_coords = [(self.G.nodes[node]['y'], self.G.nodes[node]['x']) for node in fastest_route]
            folium.PolyLine(
                fastest_coords,
                color="#555555",  
                weight=4,
                opacity=0.6,
                dash_array='10, 10',
                tooltip="Fastest Route (Standard Dijkstra)"
            ).add_to(m)
            
        # Plot Safest Route (Neon Green, Animated AntPath)
        if safest_route:
            safest_coords = [(self.G.nodes[node]['y'], self.G.nodes[node]['x']) for node in safest_route]
            
            # Draw an invisible interactive line over the path for tooltips
            for i in range(len(safest_route) - 1):
                u = safest_route[i]
                v = safest_route[i+1]
                edge_data = self.G.get_edge_data(u, v)
                if edge_data:
                    data = list(edge_data.values())[0]
                    u_coord = (self.G.nodes[u]['y'], self.G.nodes[u]['x'])
                    v_coord = (self.G.nodes[v]['y'], self.G.nodes[v]['x'])
                    
                    incidents = data.get('incident_count', 0)
                    time_cat = data.get('time_category', 'Unknown')
                    comp_score = data.get('composite_score', 0)
                    
                    tooltip_html = f"""
                    <div style="font-family: Arial; padding: 5px;">
                        <h4 style="margin-top:0; color: #28a745;">Segment Safety</h4>
                        <b>Incidents nearby:</b> {incidents}<br>
                        <b>Time Risk:</b> {time_cat}<br>
                        <b>Composite Score:</b> {comp_score}
                    </div>
                    """
                    
                    folium.PolyLine(
                        [u_coord, v_coord],
                        color="transparent",
                        weight=20,
                        opacity=0.0,
                        tooltip=folium.Tooltip(tooltip_html)
                    ).add_to(m)

            # Draw the actual Animated AntPath
            plugins.AntPath(
                locations=safest_coords,
                dash_array=[10, 20],
                delay=800,
                color="#00ff00",
                pulse_color="#ffffff",
                weight=6,
                opacity=0.9,
                tooltip="Safest Route (Risk-Weighted)"
            ).add_to(m)
                    
        return m
