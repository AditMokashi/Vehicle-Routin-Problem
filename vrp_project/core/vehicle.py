class Vehicle:
    def __init__(self, vehicle_id, capacity):
        self.id = vehicle_id
        self.capacity = capacity
        self.start_depot = None
        
        # State
        self.current_load = 0
        self.route = []  # List of Node objects
        self.current_time = 0.0
        self.total_distance = 0.0
        
    def reset(self):
        self.start_depot = None
        self.current_load = 0
        self.route = []
        self.current_time = 0.0
        self.total_distance = 0.0

    def can_visit(self, node, travel_time, distance):
        if self.current_load + node.demand > self.capacity:
            return False
            
        arrival_time = max(self.current_time + travel_time, node.tw_earliest)
        if arrival_time > node.tw_latest:
            return False
            
        return True
        
    def visit(self, node, travel_time, distance):
        self.current_load += node.demand
        arrival_time = max(self.current_time + travel_time, node.tw_earliest)
        self.current_time = arrival_time + node.service_time
        self.total_distance += distance
        self.route.append(node)
