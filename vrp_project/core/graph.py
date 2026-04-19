from core.distance import haversine, euclidean, road_metrics_osrm

class Graph:
    def __init__(self, use_haversine=False, distance_engine=None):
        self.nodes = {}  # id -> Node
        self.distance_matrix = {}
        self.travel_time_matrix = {}
        self.distance_warning = None
        if distance_engine:
            self.distance_engine = distance_engine
        else:
            self.distance_engine = "haversine" if use_haversine else "euclidean"

    def add_node(self, node):
        self.nodes[node.id] = node

    def get_node(self, node_id):
        return self.nodes.get(node_id)

    @property
    def use_haversine(self):
        return self.distance_engine == "haversine"

    @use_haversine.setter
    def use_haversine(self, value):
        self.set_distance_engine("haversine" if value else "euclidean")

    def set_distance_engine(self, engine):
        if engine not in {"euclidean", "haversine", "road"}:
            raise ValueError(f"Unsupported distance engine: {engine}")
        self.distance_engine = engine
        self.distance_matrix = {}
        self.travel_time_matrix = {}

    def compute_distances(self):
        self.distance_warning = None
        node_ids = list(self.nodes.keys())
        self.distance_matrix = {}
        self.travel_time_matrix = {}
        for i in node_ids:
            self.distance_matrix[i] = {}
            self.travel_time_matrix[i] = {}
            for j in node_ids:
                if i == j:
                    self.distance_matrix[i][j] = 0.0
                    self.travel_time_matrix[i][j] = 0.0
                else:
                    n1 = self.nodes[i]
                    n2 = self.nodes[j]
                    dist, travel_time = self._compute_pair_metrics(n1, n2)
                    self.distance_matrix[i][j] = dist
                    self.travel_time_matrix[i][j] = travel_time

    def _compute_pair_metrics(self, n1, n2):
        if self.distance_engine == "road":
            try:
                return road_metrics_osrm(n1.lat, n1.lon, n2.lat, n2.lon)
            except Exception as exc:
                if self.distance_warning is None:
                    self.distance_warning = (
                        "Road distance lookup failed; straight-line Haversine distance "
                        f"is being used instead.\n\nDetails: {exc}"
                    )
                distance = haversine(n1.lat, n1.lon, n2.lat, n2.lon)
                return distance, distance

        if self.distance_engine == "haversine":
            distance = haversine(n1.lat, n1.lon, n2.lat, n2.lon)
            return distance, distance

        distance = euclidean(n1.x, n1.y, n2.x, n2.y)
        return distance, distance

    def get_distance(self, id1, id2):
        if id1 not in self.distance_matrix or id2 not in self.distance_matrix[id1]:
            # Recompute if missing (e.g. after adding a node dynamically)
            self.compute_distances()
        return self.distance_matrix[id1][id2]

    def get_travel_time(self, id1, id2):
        if id1 not in self.travel_time_matrix or id2 not in self.travel_time_matrix[id1]:
            self.compute_distances()
        return self.travel_time_matrix[id1][id2]

    def clear_nodes(self):
        self.nodes = {}
        self.distance_matrix = {}
        self.travel_time_matrix = {}
        
    def get_all_customers(self):
        return [n for n in self.nodes.values() if n.type == "customer"]

    def get_depots(self):
        return sorted(
            [n for n in self.nodes.values() if n.type == "depot"],
            key=lambda node: node.id,
        )

    def get_depot(self):
        depots = self.get_depots()
        return depots[0] if depots else None

    def consume_distance_warning(self):
        warning = self.distance_warning
        self.distance_warning = None
        return warning
