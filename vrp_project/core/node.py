class Node:
    def __init__(self, node_id, lat, lon, x, y, demand=0, tw_earliest=0, tw_latest=float('inf'), service_time=0, node_type="customer"):
        self.id = node_id
        self.lat = lat
        self.lon = lon
        self.x = x
        self.y = y
        self.demand = demand
        self.tw_earliest = tw_earliest
        self.tw_latest = tw_latest
        self.service_time = service_time
        self.type = node_type  # depot, customer, pickup, delivery

    def __repr__(self):
        return f"Node({self.id}, type={self.type}, d={self.demand})"

    def to_dict(self):
        return {
            "id": self.id,
            "lat": self.lat,
            "lon": self.lon,
            "x": self.x,
            "y": self.y,
            "demand": self.demand,
            "tw_earliest": self.tw_earliest,
            "tw_latest": None if self.tw_latest == float("inf") else self.tw_latest,
            "service_time": self.service_time,
            "node_type": self.type,
        }

    @classmethod
    def from_dict(cls, data):
        tw_latest = data.get("tw_latest")
        if tw_latest is None:
            tw_latest = float("inf")

        return cls(
            data["id"],
            data["lat"],
            data["lon"],
            data.get("x", 0),
            data.get("y", 0),
            demand=data.get("demand", 0),
            tw_earliest=data.get("tw_earliest", 0),
            tw_latest=tw_latest,
            service_time=data.get("service_time", 0),
            node_type=data.get("node_type", "customer"),
        )
