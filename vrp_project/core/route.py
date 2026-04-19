class Route:
    def __init__(self, vehicle_id):
        self.vehicle_id = vehicle_id
        self.nodes = []
        self.total_distance = 0.0
        self.total_time = 0.0
        self.total_load = 0
        self.vehicle_capacity = 0
        self.start_depot = None
        self.end_depot = None
        self.stop_details = []

    def append_node(self, node, distance=0.0, time=0.0):
        self.nodes.append(node)
        self.total_distance += distance
        self.total_time += time
        self.total_load += node.demand

    @property
    def load_percentage(self):
        if not self.vehicle_capacity:
            return 0.0
        return min(100.0, (self.total_load / self.vehicle_capacity) * 100.0)

    def path_nodes(self):
        path = []
        if self.start_depot is not None:
            path.append(self.start_depot)
        path.extend(self.nodes)
        if self.end_depot is not None:
            path.append(self.end_depot)
        return path

    def __repr__(self):
        node_ids = [n.id for n in self.nodes]
        depot_id = self.start_depot.id if self.start_depot else "?"
        return (
            f"Route(Vehicle {self.vehicle_id}, depot={depot_id}, "
            f"nodes={node_ids}, dist={self.total_distance:.2f}, load={self.total_load})"
        )
