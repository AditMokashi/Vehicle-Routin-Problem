from core.graph import Graph


def resolve_distance_engine(view_mode, road_distances_enabled=False):
    if view_mode == "canvas":
        return "euclidean"
    return "road" if road_distances_enabled else "haversine"


def create_graph_for_view(view_mode, road_distances_enabled=False):
    return Graph(distance_engine=resolve_distance_engine(view_mode, road_distances_enabled))


def recalculate_canvas_coords(graph, canvas_width=1000, canvas_height=700, padding=100):
    nodes = list(graph.nodes.values())
    if not nodes:
        return

    min_lat = min(node.lat for node in nodes)
    max_lat = max(node.lat for node in nodes)
    min_lon = min(node.lon for node in nodes)
    max_lon = max(node.lon for node in nodes)

    lat_range = max_lat - min_lat if max_lat != min_lat else 0.01
    lon_range = max_lon - min_lon if max_lon != min_lon else 0.01

    for node in nodes:
        node.x = padding + ((node.lon - min_lon) / lon_range) * (canvas_width - 2 * padding)
        node.y = (canvas_height - padding) - ((node.lat - min_lat) / lat_range) * (canvas_height - 2 * padding)
