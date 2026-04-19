import math
import json
import urllib.error
import urllib.request

OSRM_BASE_URL = "https://router.project-osrm.org"

def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0 # Earth radius in kilometers
    
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    distance = R * c
    return distance

def euclidean(x1, y1, x2, y2):
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)


def road_metrics_osrm(lat1, lon1, lat2, lon2, base_url=OSRM_BASE_URL, timeout=5):
    if lat1 == lat2 and lon1 == lon2:
        return 0.0, 0.0

    url = (
        f"{base_url}/route/v1/driving/"
        f"{lon1},{lat1};{lon2},{lat2}?overview=false"
    )
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "vrp-solver/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise ConnectionError(f"Unable to reach OSRM: {exc}") from exc

    routes = payload.get("routes") or []
    if not routes:
        raise ValueError("OSRM returned no drivable route.")

    best_route = routes[0]
    distance_km = best_route["distance"] / 1000.0
    duration_minutes = best_route["duration"] / 60.0
    return distance_km, duration_minutes
