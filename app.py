import streamlit as st
from streamlit_folium import st_folium
from route_finder import RouteFinder
from map_builder import MapBuilder
from geopy.geocoders import Nominatim

st.set_page_config(page_title="Safe Route Recommender", page_icon="🛡️", layout="wide")

# --- Custom Premium CSS ---
st.markdown("""
<style>
    /* Main Background & Text */
    .stApp {
        background-color: #0b0f19;
        color: #FAFAFA;
    }
    
    /* Remove padding for edge-to-edge feel */
    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 0rem !important;
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        max-width: 100%;
    }
    
    /* Headers */
    h1, h2, h3 {
        color: #FFFFFF !important;
        font-family: 'Inter', sans-serif;
    }
    
    /* Metric Cards */
    div[data-testid="metric-container"] {
        background: linear-gradient(145deg, #1e2233 0%, #151824 100%);
        border: 1px solid rgba(255,255,255,0.05);
        border-radius: 12px;
        padding: 20px;
        backdrop-filter: blur(10px);
        box-shadow: 0 10px 20px rgba(0,0,0,0.4);
        transition: transform 0.2s;
    }
    div[data-testid="metric-container"]:hover {
        transform: translateY(-2px);
    }
    
    div[data-testid="stMetricValue"] {
        font-size: 1.8rem !important;
        font-weight: 700;
        color: #4ade80 !important;
    }
    
    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #111520;
        border-right: 1px solid rgba(255,255,255,0.05);
    }
    
    /* Buttons */
    div.stButton > button:first-child {
        background: linear-gradient(90deg, #3b82f6 0%, #2563eb 100%);
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        letter-spacing: 0.5px;
        padding: 0.6rem;
        transition: all 0.3s ease;
    }
    div.stButton > button:first-child:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(59, 130, 246, 0.4);
    }
    
    /* Make map edge-to-edge */
    iframe[title="streamlit_folium.st_folium"] {
        border-radius: 12px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.5);
    }
</style>
""", unsafe_allow_html=True)

# --- City Configurations ---
CITIES = {
    "Coimbatore": {
        "lat": 11.0168, "lon": 76.9558,
        "locations": {
            "Gandhipuram Bus Stand": (11.0183, 76.9664),
            "Peelamedu": (11.0261, 77.0028),
            "RS Puram": (11.0096, 76.9458),
            "Coimbatore Railway Station": (10.9942, 76.9647),
            "Custom (Use Text Input)": None
        }
    },
    "Chennai": {
        "lat": 13.0827, "lon": 80.2707,
        "locations": {
            "T Nagar": (13.0405, 80.2337),
            "Marina Beach": (13.0500, 80.2824),
            "Velachery": (12.9750, 80.2208),
            "Chennai Central": (13.0827, 80.2757),
            "Custom (Use Text Input)": None
        }
    },
    "Madurai": {
        "lat": 9.9252, "lon": 78.1198,
        "locations": {
            "Meenakshi Temple": (9.9195, 78.1193),
            "Mattuthavani Bus Stand": (9.9405, 78.1568),
            "Anna Nagar": (9.9283, 78.1465),
            "Custom (Use Text Input)": None
        }
    },
    "Salem": {
        "lat": 11.6643, "lon": 78.1460,
        "locations": {
            "New Bus Stand": (11.6745, 78.1362),
            "Salem Junction": (11.6760, 78.1180),
            "Hasthampatti": (11.6811, 78.1542),
            "Custom (Use Text Input)": None
        }
    },
    "Tiruchirappalli": {
        "lat": 10.7905, "lon": 78.7047,
        "locations": {
            "Chatram Bus Stand": (10.8285, 78.6946),
            "Srirangam Temple": (10.8624, 78.6871),
            "Tiruchirappalli Fort": (10.8282, 78.6917),
            "Custom (Use Text Input)": None
        }
    }
}

@st.cache_resource
def get_geocoder():
    return Nominatim(user_agent="safe_route_app")

def geocode_location(address, city):
    try:
        geolocator = get_geocoder()
        location = geolocator.geocode(f"{address}, {city}, Tamil Nadu")
        if location:
            return (location.latitude, location.longitude)
    except:
        pass
    return None

# Load Graph for selected city - highly optimized
@st.cache_resource(show_spinner=False)
def load_route_finder(city_name):
    cd = CITIES[city_name]
    return RouteFinder(city_name, cd["lat"], cd["lon"])

# --- UI Layout ---
st.title("🛡️ Advanced Safe Route Engine")

with st.sidebar:
    st.header("🌍 Region Selection")
    city_choice = st.selectbox("Select City", list(CITIES.keys()))
    city_data = CITIES[city_choice]
    
    st.header("📍 Route Setup")
    locations = city_data["locations"]
    
    origin_choice = st.selectbox("Select Origin", list(locations.keys()))
    if origin_choice == "Custom (Use Text Input)":
        origin_text = st.text_input(f"Origin Address in {city_choice}")
        origin_coords = geocode_location(origin_text, city_choice) if origin_text else None
    else:
        origin_coords = locations[origin_choice]
        
    dest_choice = st.selectbox("Select Destination", list(locations.keys()), index=1)
    if dest_choice == "Custom (Use Text Input)":
        dest_text = st.text_input(f"Destination Address in {city_choice}")
        dest_coords = geocode_location(dest_text, city_choice) if dest_text else None
    else:
        dest_coords = locations[dest_choice]
        
    st.header("⏰ Environmental Factors")
    time_of_day = st.slider("Time of Day (Hour)", 0, 23, 21, help="Adjust to see real-time shifts in crime heatmaps and routing algorithms.")
    find_route = st.button("Calculate Optimal Route", type="primary", use_container_width=True)

if find_route:
    if not origin_coords or not dest_coords:
        st.error("Please provide valid Origin and Destination locations.")
    elif origin_coords == dest_coords:
        st.warning("Origin and Destination are the same.")
    else:
        with st.spinner(f"Compiling fast topological graph for {city_choice} (5km radius)..."):
            route_finder = load_route_finder(city_choice)
            
            # 1. Fastest Route
            fastest_route, fastest_length = route_finder.get_fastest_route(
                origin_coords[0], origin_coords[1], dest_coords[0], dest_coords[1]
            )
            
            # 2. Safest Route
            safest_route, safest_stats = route_finder.get_safest_route(
                origin_coords[0], origin_coords[1], dest_coords[0], dest_coords[1], time_of_day
            )
            
            if fastest_route is None or safest_route is None:
                st.error(f"Could not find a valid walking route between these points in {city_choice}.")
            else:
                # Dashboard Metrics
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Standard Distance", f"{fastest_length/1000:.2f} km")
                
                delta_km = (safest_stats['length'] - fastest_length)/1000
                delta_str = f"+{delta_km:.2f} km penalty" if delta_km > 0.01 else "Optimal Match"
                col2.metric("Safe Route Distance", f"{safest_stats['length']/1000:.2f} km", delta=delta_str, delta_color="inverse" if delta_km > 0.01 else "normal")
                
                col3.metric("Composite Risk Score", f"{safest_stats['risk_score']:.1f}")
                col4.metric("Incidents Encountered", f"{safest_stats['total_incidents']}", delta="Minimized", delta_color="normal")
                
                st.markdown("<br>", unsafe_allow_html=True)
                
                # Dynamic Map Rendering
                map_builder = MapBuilder(route_finder.G, route_finder.risk_engine)
                m = map_builder.build_map(fastest_route, safest_route, origin_coords, dest_coords, time_of_day)
                st_folium(m, use_container_width=True, height=650, returned_objects=[])

else:
    st.info("👈 Use the dashboard controls to compile a state-of-the-art secure routing plan.")
