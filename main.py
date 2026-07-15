import os
import sys
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional

# Add the parent directory so our modules can be found
sys.path.insert(0, os.path.dirname(__file__))

from route_finder import RouteFinder
from risk_engine import RiskEngine

app = FastAPI(title="Safe Route Recommender API")

# Allow React dev server to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- City Configurations ---
CITIES = {
    "Coimbatore": {
        "lat": 11.0168, "lon": 76.9558,
        "locations": {
            "Gandhipuram Bus Stand": [11.0183, 76.9664],
            "Peelamedu": [11.0261, 77.0028],
            "RS Puram": [11.0096, 76.9458],
            "Coimbatore Railway Station": [10.9942, 76.9647],
            "Singanallur": [10.9961, 77.0270],
            "Saravanampatti": [11.0757, 77.0191],
        }
    },
    "Chennai": {
        "lat": 13.0827, "lon": 80.2707,
        "locations": {
            "T Nagar": [13.0405, 80.2337],
            "Marina Beach": [13.0500, 80.2824],
            "Velachery": [12.9750, 80.2208],
            "Chennai Central": [13.0827, 80.2757],
            "Egmore": [13.0732, 80.2609],
            "Adyar": [13.0067, 80.2567],
        }
    },
    "Madurai": {
        "lat": 9.9252, "lon": 78.1198,
        "locations": {
            "Meenakshi Temple": [9.9195, 78.1193],
            "Mattuthavani Bus Stand": [9.9405, 78.1568],
            "Anna Nagar": [9.9283, 78.1465],
            "Periyar Bus Stand": [9.9221, 78.1152],
        }
    },
    "Salem": {
        "lat": 11.6643, "lon": 78.1460,
        "locations": {
            "New Bus Stand": [11.6745, 78.1362],
            "Salem Junction": [11.6760, 78.1180],
            "Hasthampatti": [11.6811, 78.1542],
            "Fairlands": [11.6621, 78.1393],
        }
    },
    "Tiruchirappalli": {
        "lat": 10.7905, "lon": 78.7047,
        "locations": {
            "Chatram Bus Stand": [10.8285, 78.6946],
            "Srirangam Temple": [10.8624, 78.6871],
            "Tiruchirappalli Fort": [10.8282, 78.6917],
            "Thillai Nagar": [10.8108, 78.6891],
        }
    }
}

# Cache route finders so graphs are only loaded once
_route_finders = {}

def get_route_finder(city_name: str) -> RouteFinder:
    if city_name not in _route_finders:
        cd = CITIES[city_name]
        _route_finders[city_name] = RouteFinder(city_name, cd["lat"], cd["lon"])
    return _route_finders[city_name]


@app.get("/api/cities")
def get_cities():
    """Return all available cities and their locations."""
    return CITIES


class RouteRequest(BaseModel):
    city: str
    origin_lat: float
    origin_lon: float
    dest_lat: float
    dest_lon: float
    time_of_day: int


@app.post("/api/route")
def calculate_route(req: RouteRequest):
    """Calculate fastest and safest routes, return coordinates + stats."""
    rf = get_route_finder(req.city)
    
    # Prepare the dynamic graph based on the specific route's bounding box
    rf.prepare_graph(req.origin_lat, req.origin_lon, req.dest_lat, req.dest_lon)

    # Fastest route
    fastest_route, fastest_length = rf.get_fastest_route(
        req.origin_lat, req.origin_lon, req.dest_lat, req.dest_lon
    )

    # Safest route
    safest_route, safest_stats = rf.get_safest_route(
        req.origin_lat, req.origin_lon, req.dest_lat, req.dest_lon, req.time_of_day
    )

    if fastest_route is None or safest_route is None:
        return {"error": "Could not find a valid walking route between these points."}

    # Convert node lists to coordinate arrays
    fastest_coords = [
        [rf.G.nodes[n]["y"], rf.G.nodes[n]["x"]] for n in fastest_route
    ]
    safest_coords = [
        [rf.G.nodes[n]["y"], rf.G.nodes[n]["x"]] for n in safest_route
    ]

    # Build per-segment safety info for safest route
    segments = []
    for u, v in zip(safest_route[:-1], safest_route[1:]):
        edge_data = rf.G.get_edge_data(u, v)
        data = list(edge_data.values())[0]
        segments.append({
            "from": [rf.G.nodes[u]["y"], rf.G.nodes[u]["x"]],
            "to": [rf.G.nodes[v]["y"], rf.G.nodes[v]["x"]],
            "incident_count": data.get("incident_count", 0),
            "time_category": data.get("time_category", "Unknown"),
            "composite_score": data.get("composite_score", 0),
        })

    # Crime heatmap data
    heatmap_data = rf.risk_engine.get_active_crimes(req.time_of_day)

    return {
        "fastest": {
            "coords": fastest_coords,
            "distance_km": round(fastest_length / 1000, 2),
        },
        "safest": {
            "coords": safest_coords,
            "distance_km": round(safest_stats["length"] / 1000, 2),
            "risk_score": round(safest_stats["risk_score"], 1),
            "total_incidents": safest_stats["total_incidents"],
            "segments": segments,
        },
        "heatmap": heatmap_data,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
