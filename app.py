
import streamlit as st
import folium
from streamlit_folium import st_folium
import solver
import pandas as pd
import altair as alt

# Helper to prevent Markdown from interpreting indented HTML as code blocks
def clean_html(html):
    return "\n".join([line.strip() for line in html.splitlines() if line.strip()])

# ----------------------------- UI Config & Theme -----------------------------

st.set_page_config(
    page_title="Quantum Fleet | Hybrid Optimization",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for Global Theme & Animations
def local_css():
    st.markdown(
        """
        <style>
        /* --- GLOBAL THEME --- */
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Outfit', sans-serif;
            background-color: #0b0f19; /* Deep Space */
            color: #f8fafc;
        }
        
        .stApp {
            background: radial-gradient(circle at center, #1e293b 0%, #020617 100%);
        }

        h1, h2, h3, h4 {
            color: #f1f5f9;
            font-weight: 700;
            letter-spacing: -0.02em;
        }

        /* --- BUTTONS --- */
        div.stButton > button {
            background: linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%);
            color: white;
            border: none;
            border-radius: 8px;
            padding: 0.6rem 1.2rem;
            font-weight: 600;
            transition: all 0.3s ease;
            box-shadow: 0 0 15px rgba(6, 182, 212, 0.3);
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        div.stButton > button:hover {
            transform: translateY(-2px);
            box-shadow: 0 0 25px rgba(59, 130, 246, 0.6);
            border: 1px solid #38bdf8;
        }
        
        /* Secondary / Reset buttons */
        div[data-testid="stButton"] button[kind="secondary"] {
            background: transparent !important;
            border: 1px solid #475569 !important;
            box-shadow: none !important;
            color: #94a3b8 !important;
        }
        div[data-testid="stButton"] button[kind="secondary"]:hover {
             border-color: #94a3b8 !important;
             color: white !important;
        }
        
        /* Small +/- Buttons */
        .small-btn {
            padding: 0px !important;
        }

        /* --- CARDS --- */
        .card {
            background: rgba(15, 23, 42, 0.6);
            backdrop-filter: blur(12px);
            border: 1px solid #1e293b;
            border-radius: 16px;
            padding: 2rem;
            height: 100%;
            transition: transform 0.2s, border-color 0.2s;
        }
        .card:hover {
            border-color: #38bdf8;
            transform: translateY(-5px);
            box-shadow: 0 10px 40px -10px rgba(56, 189, 248, 0.1);
        }

        /* --- METRICS --- */
        [data-testid="stMetric"] {
            background: rgba(2, 6, 23, 0.5);
            padding: 1.5rem;
            border-radius: 12px;
            border: 1px solid #1e293b;
        }
        [data-testid="stMetricValue"] {
            color: #38bdf8 !important;
            text-shadow: 0 0 10px rgba(56, 189, 248, 0.4);
        }

        /* --- ISOMETRIC CITY ANIMATION (CSS ONLY) --- */
        .iso-scene {
            position: relative;
            width: 100%;
            height: 350px;
            background: #ffffff;
            overflow: hidden;
            border-radius: 12px;
            border: 1px solid #e2e8f0;
            margin: 2rem 0;
            display: flex;
            justify-content: center;
            align-items: center;
            perspective: 1200px;
            z-index: 1;
        }
        
        .iso-grid {
            position: relative;
            width: 600px;
            height: 600px;
            transform: rotateX(60deg) rotateZ(-45deg);
            transform-style: preserve-3d;
            box-shadow: 0 50px 50px rgba(0,0,0,0.1);
        }
        
        /* Blocks/Buildings */
        .block {
            position: absolute;
            width: 60px;
            height: 60px;
            background: #f1f5f9;
            transform-style: preserve-3d;
        }
        .block::before {
            content: '';
            position: absolute;
            top: 0; left: 0;
            width: 100%; height: 100%;
            background: #e2e8f0;
            transform: translateZ(100px); /* Height of building */
        }
        .block::after { /* Side face 1 */
            content: '';
            position: absolute;
            top: 0; left: 0;
            width: 100%; height: 100px;
            background: #cbd5e1;
            transform: rotateX(-90deg) translateZ(60px); 
            transform-origin: 100% 100%;
        }
        .block-side { /* Side face 2 */
            position: absolute;
            top: 0; right: 0;
            width: 100px; height: 100%;
            background: #94a3b8;
            transform: rotateY(90deg) translateZ(60px);
            transform-origin: 100% 0;
        }
        
        /* Specific Buildings */
        .b1 { top: 100px; left: 100px; }
        .b2 { top: 100px; left: 300px; }
        .b3 { top: 300px; left: 100px; }
        .b4 { top: 300px; left: 300px; }
        
        /* Roads */
        .road {
            position: absolute;
            background: #22d3ee;
            opacity: 0.8;
            transform-style: preserve-3d;
            box-shadow: 0 0 15px rgba(34, 211, 238, 0.3);
        }
        .r-horz { top: 220px; left: -100px; width: 800px; height: 40px; }
        .r-vert { top: -100px; left: 220px; width: 40px; height: 800px; }
        
        /* Moving Vehicles */
        .car-iso {
            position: absolute;
            width: 30px;
            height: 15px;
            background: #2563eb;
            border-radius: 4px;
            transform: translateZ(2px);
            box-shadow: 0 0 5px rgba(37, 99, 235, 0.8);
            z-index: 10;
        }
        
        /* Animation Keyframes */
        .c1 {
            top: 232px; 
            left: -100px;
            animation: driveX 5s linear infinite;
        }
        
        .c2 {
            top: -100px;
            left: 232px;
            width: 15px; height: 30px; 
            animation: driveY 6s linear infinite;
            animation-delay: 1s;
        }
        
        @keyframes driveX {
            0% { left: -100px; }
            100% { left: 700px; }
        }
        @keyframes driveY {
            0% { top: -100px; }
            100% { top: 700px; }
        }

        /* --- INPUTS & CONTROL PANEL --- */
        .control-panel {
            background: rgba(30, 41, 59, 0.4);
            border: 1px solid #334155;
            padding: 1.5rem; /* Reduced padding */
            border-radius: 16px;
            margin-bottom: 2rem;
        }
        
        /* Input Labels */
        .stSelectbox label, .stMultiSelect label, .stSlider label, .stNumberInput label {
            color: #cbd5e1 !important;
            font-weight: 600;
            text-transform: uppercase;
            font-size: 0.75rem !important; /* Smaller label */
            letter-spacing: 0.05em;
        }
        
        /* Compact Inputs GLOBAL */
        .stSelectbox div[data-testid="stSelectbox"] > div,
        .stNumberInput div[data-testid="stNumberInput"] > div,
        .stMultiSelect div[data-testid="stMultiSelect"] > div {
             min-height: 32px !important; /* Super compact */
             padding-top: 0px !important;
             padding-bottom: 0px !important;
        }
        
        .stSelectbox > div > div, .stMultiSelect > div > div, .stNumberInput > div > div {
             background-color: #0f172a !important;
             color: #f1f5f9 !important;
             border: 1px solid #475569 !important;
             border-radius: 6px;
             font-size: 0.85rem;
        }

        /* --- METRICS GRID --- */
        .metric-card {
            background: linear-gradient(135deg, rgba(30, 41, 59, 0.7) 0%, rgba(15, 23, 42, 0.8) 100%);
            border: 1px solid #334155;
            border-radius: 10px;
            padding: 1rem;
            text-align: center;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        }
        .metric-title {
            color: #94a3b8;
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            margin-bottom: 0.5rem;
        }
        .metric-value-q {
            color: #22d3ee;
            font-size: 1.4rem;
            font-weight: 700;
            margin-bottom: 0.2rem;
        }
        .metric-value-c {
            color: #64748b;
            font-size: 0.9rem;
            text-decoration: line-through;
        }
        .metric-delta {
            color: #4ade80; /* Green for sayings */
            font-size: 0.8rem;
            font-weight: 600;
            margin-top: 5px;
            background: rgba(74, 222, 128, 0.1);
            display: inline-block;
            padding: 2px 6px;
            border-radius: 4px;
        }
        
        /* Glassmorphism Title */
        .glass-title {
            text-align: center;
            background: -webkit-linear-gradient(0deg, #22d3ee, #818cf8, #c084fc);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-size: 5rem;
            font-weight: 800;
            margin-bottom: 0.5rem;
            filter: drop-shadow(0 0 20px rgba(34, 211, 238, 0.3));
        }
        
        /* Fix for map text visibility on light tiles */
        .leaflet-container {
            font-family: 'Outfit', sans-serif !important;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

local_css()

# --- Navigation & Session State ---

if "page" not in st.session_state:
    st.session_state.page = "home"
if "plan" not in st.session_state:
    st.session_state.plan = None
if "polylines" not in st.session_state:
    st.session_state.polylines = []
if "tours" not in st.session_state:
    st.session_state.tours = []
if "fleet_config" not in st.session_state:
    st.session_state.fleet_config = [{"type": "Heavy Truck", "count": 2}]

def set_page(p):
    st.session_state.page = p
    

# --------------------------------- PAGES ----------------------------------

if st.session_state.page == "home":
    # --- HOME PAGE ---
    
    # Hero Section
    st.markdown("<div style='height: 8vh;'></div>", unsafe_allow_html=True)
    st.markdown('<h1 class="glass-title">QUANTUM FLEET</h1>', unsafe_allow_html=True)
    st.markdown(
        "<p style='text-align: center; color: #cbd5e1; font-size: 1.4rem; margin-bottom: 3rem; max-width: 700px; margin-left: auto; margin-right: auto;'>"
        "Orchestrating Global Logistics with <span style='color:#22d3ee; font-weight:600;'>Hybrid Quantum Intelligence</span>"
        "</p>", 
        unsafe_allow_html=True
    )

    # Isometric City Animation - FIXED WITH clean_html
    st.markdown(
        clean_html("""
        <div class="iso-scene">
            <div class="iso-grid">
                <!-- Roads -->
                <div class="road r-horz"></div>
                <div class="road r-vert"></div>
                
                <!-- Buildings -->
                <div class="block b1"><div class="block-side"></div></div>
                <div class="block b2"><div class="block-side"></div></div>
                <div class="block b3"><div class="block-side"></div></div>
                <div class="block b4"><div class="block-side"></div></div>
                
                <!-- Vehicles -->
                <div class="car-iso c1"></div>
                <div class="car-iso c2"></div>
            </div>
        </div>
        """),
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns([1, 8, 1])
    with col2:
        st.markdown("<div style='height: 2rem;'></div>", unsafe_allow_html=True)
        # Tech Cards
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown(
                """
                <div class="card">
                    <h3 style="color: #60a5fa;">Binary Clustering</h3>
                    <p style="color: #cbd5e1; font-size: 0.95rem; line-height: 1.6;">Partitioning massive datasets into accessible quantum sub-problems.</p>
                </div>
                """, unsafe_allow_html=True
            )
        with c2:
            st.markdown(
                """
                <div class="card">
                    <h3 style="color: #a78bfa;">QAOA Optimization</h3>
                    <p style="color: #cbd5e1; font-size: 0.95rem; line-height: 1.6;">Leveraging quantum superposition to explore millions of routes simultaneously.</p>
                </div>
                """, unsafe_allow_html=True
            )
        with c3:
            st.markdown(
                """
                <div class="card">
                    <h3 style="color: #22d3ee;">Instant OS-Mesh</h3>
                    <p style="color: #cbd5e1; font-size: 0.95rem; line-height: 1.6;">Real-time mapping visualization synchronized with quantum solution vectors.</p>
                </div>
                """, unsafe_allow_html=True
            )

        st.markdown("<div style='height: 4rem;'></div>", unsafe_allow_html=True)
        
        # Big Launch Button
        _, btn_col, _ = st.columns([1, 1, 1])
        with btn_col:
            st.button("INITIALIZE CONTROL SYSTEM", on_click=set_page, args=("app",), use_container_width=True)


elif st.session_state.page == "app":
    # --- APP PAGE ---
    
    # Header
    top_c1, top_c2 = st.columns([6, 1])
    with top_c1:
        st.markdown("### 🛰️ Quantum Fleet Control")
    with top_c2:
        st.button("EXIT", on_click=set_page, args=("home",), key="exit_app", type="secondary")

    st.markdown("---")
    
    # ------------------ MAIN INPUT PANEL ------------------
    st.markdown('<div class="control-panel">', unsafe_allow_html=True)
    st.markdown("#### ⚙️ Mission Parameters")
    
    # Row 1: Warehouse & Stops
    row1_c1, row1_c2 = st.columns([2, 3])
    
    loc_names = list(solver.LOCATIONS.keys())
    wh_default = loc_names.index("Chennai, TN")
    
    with row1_c1:
        warehouse = st.selectbox("Origin Hub (Depot)", loc_names, index=wh_default)
        
    candidates = [k for k in loc_names if k != warehouse]
    predefs = [ "Coimbatore, TN", "Hyderabad, TS","Bengaluru, KA","Tirupati, AP", "Nellore, AP", "Vellore, TN"]
    defaults = [s for s in predefs if s in candidates]
    
    with row1_c2:
        stops = st.multiselect("Delivery Targets", candidates, default=defaults[:3])

    # Row 2: Advanced Fleet Manager
    st.markdown("<div style='height: 1.0rem;'></div>", unsafe_allow_html=True)
    st.markdown("#### 🚛 Fleet Configuration")
    
    # Compact Input Row
    f_c1, f_c2 = st.columns([3, 2])
    
    with f_c1:
        v_type_1 = st.selectbox("Vehicle Model", list(solver.VEHICLE_SPECS.keys()), index=0, key="v1")
    with f_c2:
         v_count_1 = st.number_input("Fleet Size", 1, 10, 2, key="vc1")

    # Construct active fleet list based on single input group
    active_fleet = [{"type": v_type_1, "count": v_count_1}]

    # Submit Button - Styled and Compact
    st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)
    submitted = st.button("🚀 ENGAGE QUANTUM SOLVER", type="primary", use_container_width=True)

    st.markdown('</div>', unsafe_allow_html=True)
    # -------------------------------------------------------------------------

    # Logic
    if submitted:
        if not stops:
            st.warning("⚠️ Mission Aborted: No destinations targeted.")
        else:
            with st.spinner("Calibrating Quantum hardware (QAOA)..."):
                try:
                    wh_ll = solver.LOCATIONS[warehouse]
                    new_polylines = []
                    new_tours = []
                    
                    # Expand fleet into individual vehicle list
                    vehicle_list = []
                    for group in active_fleet:
                        for _ in range(group['count']):
                            vehicle_list.append(group['type'])
                    
                    st.session_state.active_vehicles = vehicle_list
                    
                    # Assign buckets
                    buckets = solver.round_robin(stops, len(vehicle_list))
                    
                    # QUANTUM SOLVE LOOP
                    for i, bucket in enumerate(buckets):
                        if not bucket:
                             # Empty bucket placeholder
                             new_tours.append([])
                             new_polylines.append([])
                             continue
                             
                        # QAOA
                        tour = solver.solve_tsp_qaoa(bucket, solver.LOCATIONS, max_stops=8)
                        new_tours.append(tour)
                        
                        coords = [wh_ll] + [solver.LOCATIONS[s] for s in tour] + [wh_ll]
                        poly = solver.osrm_route(coords) or coords
                        new_polylines.append(poly)

                    # CLASSIC SOLVE LOOP (Greedy Benchmark)
                    classic_km = 0
                    classic_cost = 0
                    classic_time = 0
                    classic_fuel = 0 # Added Fuel Metric
                    
                    for i, bucket in enumerate(buckets):
                        if not bucket: continue
                        c_tour = solver.solve_tsp_greedy(bucket, solver.LOCATIONS)
                        c_coords = [wh_ll] + [solver.LOCATIONS[s] for s in c_tour] + [wh_ll]
                        c_dist = solver.poly_len_km(c_coords) 
                        
                        v_spec = solver.VEHICLE_SPECS[vehicle_list[i]]
                        classic_km += c_dist
                        classic_cost += c_dist * v_spec['cost_per_km']
                        classic_time += (c_dist / v_spec['speed'])
                        classic_fuel += (c_dist * v_spec['fuel_rate'])

                    st.session_state.plan = {"warehouse": warehouse, "stops": stops}
                    st.session_state.polylines = new_polylines
                    st.session_state.tours = new_tours
                    st.session_state.classic_bench = {
                        "km": classic_km, 
                        "cost": classic_cost, 
                        "time": classic_time,
                        "fuel": classic_fuel
                    }
                    
                    st.success("✅ Quantum Optimization Complete.")
                    
                except Exception as e:
                    st.error(f"Quantum Alignment Failure: {e}")

    # Results View
    if st.session_state.plan:
        if st.button("RESET DATA STREAM", type="secondary"):
            st.session_state.plan = None
            st.session_state.polylines = []
            st.session_state.tours = []
            st.rerun()

        # 1. Comparison Dashboard
        st.markdown("### 🏆 Quantum Advantage Analysis")
        
        # Calculate Quantum Metrics
        q_km = 0
        q_cost = 0
        q_time = 0
        q_fuel = 0
        
        for i, tour in enumerate(st.session_state.tours):
            if not tour: continue
            dist = solver.poly_len_km(st.session_state.polylines[i])
            v_type = st.session_state.active_vehicles[i]
            spec = solver.VEHICLE_SPECS[v_type]
            
            q_km += dist
            q_cost += dist * spec['cost_per_km']
            q_time += (dist / spec['speed'])
            q_fuel += (dist * spec['fuel_rate'])

        # Benchmark Simulation
        c_km = st.session_state.classic_bench["km"]
        c_cost = st.session_state.classic_bench["cost"]
        c_time = st.session_state.classic_bench["time"]
        c_fuel = st.session_state.classic_bench["fuel"]

        # CUSTOM HTML METRICS - Showing BOTH values
        st.markdown(
            clean_html(f"""
            <div style="display: flex; gap: 1rem; margin-bottom: 2rem; flex-wrap: wrap;">
                <!-- Cost -->
                <div class="metric-card" style="flex:1;">
                    <div class="metric-title">TOTAL COST</div>
                    <div class="metric-value-c">₹{int(q_cost):,}</div>
                    <div class="metric-value-q">₹{int(c_cost):,}</div>
                    <div class="metric-delta">SAVE ₹{int(c_cost - q_cost):,}</div>
                </div>
                <!-- Fuel -->
                <div class="metric-card" style="flex:1;">
                    <div class="metric-title">FUEL CONSUMED</div>
                    <div class="metric-value-c">{int(q_fuel)} L</div>
                    <div class="metric-value-q">{int(c_fuel)} L</div>
                    <div class="metric-delta">SAVE {int(c_fuel - q_fuel)} L</div>
                </div>
                <!-- Time -->
                <div class="metric-card" style="flex:1;">
                    <div class="metric-title">DURATION</div>
                    <div class="metric-value-c">{int(q_time)} Hrs</div>
                    <div class="metric-value-q">{int(c_time)} Hrs</div>
                    <div class="metric-delta">SAVE {int(c_time - q_time)} Hrs</div>
                </div>
                <!-- Dist -->
                <div class="metric-card" style="flex:1;">
                    <div class="metric-title">DISTANCE</div>
                    <div class="metric-value-c">{int(q_km)} km</div>
                    <div class="metric-value-q">{int(c_km)} km</div>
                    <div class="metric-delta">SAVE {int(c_km - q_km)} km</div>
                </div>
            </div>
            """),
            unsafe_allow_html=True
        )

        # 2. Map & Details
        col_map, col_res = st.columns([2, 1])
        
        with col_map:
            st.markdown("##### 🗺️ Route Simulation")
            
            m = folium.Map(
                location=(15.0, 78.0), 
                zoom_start=5, 
                tiles="CartoDB positron", 
                control_scale=True,
                prefer_canvas=True # Performance fix
            )
            
            wh_loc = solver.LOCATIONS[st.session_state.plan['warehouse']]
            folium.Marker(
                wh_loc, 
                popup="DISTRIBUTION HUB",
                tooltip="<b>HUB</b>",
                icon=folium.Icon(color="black", icon="star", prefix="fa")
            ).add_to(m)
            
            colors = ["#2563eb", "#db2777", "#dc2626", "#16a34a", "#d97706"]
            
            for i, poly in enumerate(st.session_state.polylines):
                if not poly: continue
                c = colors[i % len(colors)]
                v_name = f"{st.session_state.active_vehicles[i]} #{i+1}"
                
                folium.PolyLine(
                    poly, color=c, weight=4, opacity=0.8, 
                    tooltip=v_name
                ).add_to(m)
                
                # Add markers for stops
                tour = st.session_state.tours[i]
                for stop in tour:
                    folium.CircleMarker(
                        solver.LOCATIONS[stop],
                        radius=6,
                        color=c,
                        fill=True,
                        fill_color="white",
                        fill_opacity=1,
                        tooltip=f"<b>{stop}</b><br>{v_name}"
                    ).add_to(m)

            st_folium(m, height=600, use_container_width=True, key="light_map_res")

        with col_res:
            st.markdown("##### 📊 Live Telemetry")
            
            # Comparison Chart
            chart_data = pd.DataFrame({
                'Metric': ['Cost (₹)', 'Fuel (L)', 'Time (hr)', 'Dist (km)'],
                'Quantum': [q_cost, q_fuel, q_time, q_km],
                'Classic': [c_cost, c_fuel, c_time, c_km]
            }).melt('Metric', var_name='Solver', value_name='Value')
            
            c = alt.Chart(chart_data).mark_bar().encode(
                x=alt.X('Solver:N', title=None),
                y=alt.Y('Value:Q', title='Impact'),
                color=alt.Color('Solver:N', scale=alt.Scale(domain=['Quantum', 'Classic'], range=['#22d3ee', '#94a3b8'])),
                column=alt.Column('Metric:N', header=alt.Header(titleColor='#cbd5e1', labelColor='white'))
            ).properties(height=180)
            
            st.altair_chart(c, use_container_width=True)
            
            st.markdown("###### Route Manifest")
            
            for i, tour in enumerate(st.session_state.tours):
                if not tour: continue
                poly = st.session_state.polylines[i]
                d = solver.poly_len_km(poly)
                c = colors[i % len(colors)]
                
                v_type = st.session_state.active_vehicles[i]
                spec = solver.VEHICLE_SPECS[v_type]
                
                # Metrics Calculation relative to vehicle type
                duration_hr = d / spec['speed']
                duration_fmt = f"{int(duration_hr)}h {int((duration_hr % 1)*60)}m"
                fuel = d * spec['fuel_rate']
                cost = d * spec['cost_per_km']
                
                route_str = f"<b>HUB</b> &rarr; " + " &rarr; ".join(tour) + " &rarr; <b>HUB</b>"
                
                st.markdown(
                    clean_html(f"""
                    <div style="border-left: 4px solid {c}; padding-left: 10px; margin-bottom: 1rem; background: rgba(255,255,255,0.05); padding: 0.8rem; border-radius: 0 8px 8px 0;">
                        <div style="display:flex; justify-content:space-between;">
                            <div style="font-size: 0.8rem; color: {c}; font-weight:700; text-transform:uppercase;">
                                <i class="fa fa-{spec['icon']}"></i> {v_type} #{i+1}
                            </div>
                            <div style="font-size: 0.8rem; color: #64748b;">ID: Q-{100+i}</div>
                        </div>
                        <div style="font-size: 1.2rem; color: #f1f5f9; font-weight:600; margin-top:4px;">{solver.fmt_km(d)}</div>
                        
                        <div style="display: flex; gap: 8px; margin-top: 8px; margin-bottom: 8px;">
                            <div style="background: rgba(2, 6, 23, 0.4); padding: 5px; border-radius: 4px; text-align: center; flex: 1;">
                                <div style="font-size: 0.7rem; color: #94a3b8;">TIME</div>
                                <div style="font-size: 0.9rem; color: #e2e8f0;">{duration_fmt}</div>
                            </div>
                            <div style="background: rgba(2, 6, 23, 0.4); padding: 5px; border-radius: 4px; text-align: center; flex: 1;">
                                <div style="font-size: 0.7rem; color: #94a3b8;">FUEL</div>
                                <div style="font-size: 0.9rem; color: #e2e8f0;">{fuel:.1f} L</div>
                            </div>
                            <div style="background: rgba(2, 6, 23, 0.4); padding: 5px; border-radius: 4px; text-align: center; flex: 1;">
                                <div style="font-size: 0.7rem; color: #94a3b8;">COST</div>
                                <div style="font-size: 0.9rem; color: #e2e8f0;">₹{int(cost):,}</div>
                            </div>
                        </div>

                        <div style="margin-top: 0.5rem; font-size: 0.85rem; color: #cbd5e1; line-height: 1.4;">
                            {route_str}
                        </div>
                    </div>
                    """), 
                    unsafe_allow_html=True
                )


    elif not submitted and st.session_state.plan is None:
        st.markdown(
            """
            <div style="text-align: center; color: #64748b; margin-top: 50px;">
                <h4>Awaiting Mission Parameters...</h4>
                <p>Configure the control panel above to initialize the Quantum Solver.</p>
            </div>
            """, 
            unsafe_allow_html=True
        )
