import numpy as np
import requests
import warnings
from typing import List, Tuple, Dict, Optional
import socket

# Suppress warnings
warnings.filterwarnings("ignore")

# ----------------------------- Types & Constants -----------------------------

LatLon = Tuple[float, float]
OSRM_BASE = "http://router.project-osrm.org"

# Demo locations (India)
LOCATIONS: Dict[str, LatLon] = {
    "Coimbatore, TN": (11.0168, 76.9558),
    "Bengaluru, KA": (12.9716, 77.5946),
    "Chennai, TN": (13.0827, 80.2707),
    "Madurai, TN": (9.9252, 78.1198),
    "Hyderabad, TS": (17.3850, 78.4867),
    "Tirupati, AP": (13.6288, 79.4192),
    "Kochi, KL": (9.9312, 76.2673),
    "Vijayawada, AP": (16.5062, 80.6480),
    "Nellore, AP": (14.4426, 79.9865),
    "Vellore, TN": (12.9165, 79.1325),
    "Salem, TN": (11.6643, 78.1460),
    "Trichy, TN": (10.7905, 78.7047)
}

# Vehicle Specifications (Cost in INR/km approx)
VEHICLE_SPECS = {
    "Heavy Truck": {"speed": 60, "fuel_rate": 0.4, "cost_per_km": 45, "icon": "truck"},
    "Speed Van": {"speed": 90, "fuel_rate": 0.15, "cost_per_km": 25, "icon": "shuttle-van"},
    "Quantum Drone": {"speed": 150, "fuel_rate": 0.05, "cost_per_km": 80, "icon": "plane"},
    "Autonomous Pod": {"speed": 40, "fuel_rate": 0.0, "cost_per_km": 15, "icon": "robot"}
}

# ----------------------------- Qiskit Setup -----------------------------

QISKIT_AVAILABLE = False
IBM_REACHABLE = False

try:
    from qiskit_optimization import QuadraticProgram
    from qiskit_optimization.algorithms import MinimumEigenOptimizer
    from qiskit_algorithms import QAOA
    from qiskit_algorithms.optimizers import COBYLA
    from qiskit_ibm_runtime import QiskitRuntimeService, Sampler, Session, Options
    import os

    QISKIT_AVAILABLE = True

    # ---- QUICK NETWORK CHECK TO IBM AUTH ----
    try:
        socket.gethostbyname("auth.quantum-computing.ibm.com")
        IBM_REACHABLE = True
    except Exception:
        IBM_REACHABLE = False

except ImportError:
    QISKIT_AVAILABLE = False
    IBM_REACHABLE = False
    print("⚠️ Qiskit or IBM Runtime not installed — quantum will fall back to simulation.")

# ⚠️ YOUR API KEY (as you explicitly requested)
IBM_TOKEN = "oWvPHZ1y_0dhCp_vz1AH6uEE9cT1K6GkeKENFM9JmUYy"

# --------------------------------- Helpers ----------------------------------

def to_lonlat(lat: float, lon: float) -> str:
    return f"{lon},{lat}"

def el_dist(c1: LatLon, c2: LatLon) -> float:
    return np.sqrt((c1[0]-c2[0])**2 + (c1[1]-c2[1])**2) * 111.0

def poly_len_km(poly: List[LatLon]) -> float:
    d = 0
    for i in range(len(poly)-1):
        d += el_dist(poly[i], poly[i+1])
    return d

def fmt_km(x: float) -> str:
    return f"{x:,.1f} km"

def osrm_route(coords_latlon: List[LatLon]) -> Optional[List[LatLon]]:
    try:
        if len(coords_latlon) < 2:
            return None
        locs = ";".join(to_lonlat(a, b) for a, b in coords_latlon)
        url = f"{OSRM_BASE}/route/v1/driving/{locs}?overview=full&geometries=geojson"
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            data = r.json()
            if 'routes' in data and data['routes']:
                return [[p[1], p[0]] for p in data['routes'][0]['geometry']['coordinates']]
    except:
        return None
    return None

def round_robin(locations, n_vehicles):
    buckets = [[] for _ in range(n_vehicles)]
    for i, loc in enumerate(locations):
        buckets[i % n_vehicles].append(loc)
    return buckets

# ----------------------------- SOLVERS -----------------------------

def solve_tsp_greedy(nodes: List[str], stops_map: Dict[str, LatLon]) -> List[str]:
    """Nearest Neighbor Heuristic (Classic)."""
    if not nodes:
        return []
    cities = list(nodes)
    path = [cities.pop(0)]
    while cities:
        curr = path[-1]
        c_coords = stops_map[curr]
        nearest = min(cities, key=lambda c: el_dist(c_coords, stops_map[c]))
        path.append(nearest)
        cities.remove(nearest)
    return path


def _quantum_fallback(nodes, stops_map):
    """Deterministic geo-sort fallback (keeps your app alive)."""
    print("[QAOA] Using deterministic fallback (no real quantum).")
    return sorted(nodes, key=lambda x: (stops_map[x][1], stops_map[x][0]))


def solve_tsp_qaoa(nodes: List[str], stops_map: Dict[str, LatLon], max_stops: int = 8) -> List[str]:
    """
    QFLEET Quantum Solver:
    - Uses REAL IBM Quantum when possible
    - Falls back safely when:
        • Qiskit not installed
        • IBM blocked on network
        • Problem too large
        • Hardware errors
    """

    n = len(nodes)
    if n < 2:
        return nodes

    # ---- SAFETY GATES ----
    if not QISKIT_AVAILABLE:
        print("⚠️ Qiskit not installed → fallback.")
        return _quantum_fallback(nodes, stops_map)

    if not IBM_REACHABLE:
        print("⚠️ IBM Quantum not reachable on this network → fallback.")
        return _quantum_fallback(nodes, stops_map)

    if n > 5:
        print(f"[QAOA] Cluster too big for real hardware (n={n}) → fallback.")
        return _quantum_fallback(nodes, stops_map)

    try:
        # --------------------------------------------------
        # 1) CONNECT TO REAL IBM QUANTUM
        # --------------------------------------------------
        service = QiskitRuntimeService(
            channel="ibm_quantum",
            token=IBM_TOKEN
        )

        backend = service.least_busy(operational=True, simulator=False)

        print("\n================ IBM QUANTUM =================")
        print(f"Backend        : {backend.name}")
        print(f"Qubits         : {backend.num_qubits}")
        print("=============================================\n")

        # --------------------------------------------------
        # 2) BUILD DISTANCE MATRIX
        # --------------------------------------------------
        keys = list(nodes)
        dist_matrix = np.zeros((n, n))

        for i in range(n):
            for j in range(n):
                dist_matrix[i][j] = el_dist(
                    stops_map[keys[i]],
                    stops_map[keys[j]]
                )

        # --------------------------------------------------
        # 3) FORMULATE TSP AS QUBO
        # --------------------------------------------------
        try:
            from qiskit_optimization.applications import Tsp
            tsp = Tsp(dist_matrix)
            qp = tsp.to_quadratic_program()
        except Exception as e:
            print(f"TSP formulation failed: {e}")
            return _quantum_fallback(nodes, stops_map)

        # --------------------------------------------------
        # 4) RUN QAOA ON REAL HARDWARE
        # --------------------------------------------------
        options = Options()
        options.execution.shots = 1024
        options.optimization_level = 1
        options.resilience_level = 1

        with Session(service=service, backend=backend) as session:
            sampler = Sampler(session=session)

            optimizer = COBYLA(maxiter=25)
            qaoa = QAOA(
                sampler=sampler,
                optimizer=optimizer,
                reps=1
            )

            meo = MinimumEigenOptimizer(qaoa)

            print("[QAOA] Submitting job to real IBM Quantum...")

            result = meo.solve(qp)

        # --------------------------------------------------
        # 5) DECODE RESULT
        # --------------------------------------------------
        if result.x is not None:
            decoded_path = tsp.interpret(result)
            ordered_nodes = [keys[i] for i in decoded_path]
            print("[QAOA] Quantum route:", ordered_nodes)
            return ordered_nodes

        else:
            print("[QAOA] No valid quantum solution.")
            return _quantum_fallback(nodes, stops_map)

    except Exception as e:
        print(f"\n[QAOA ERROR] {e}")
        print("Falling back to safe route.\n")
        return _quantum_fallback(nodes, stops_map)
