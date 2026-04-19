from dataclasses import dataclass, field

from core.route import Route


@dataclass
class StopDetail:
    node: object
    travel_distance: float
    travel_time: float
    arrival_time: float
    service_start: float
    departure_time: float
    cumulative_load: int


@dataclass
class RouteEvaluation:
    feasible: bool
    total_distance: float = 0.0
    total_time: float = 0.0
    total_load: int = 0
    return_distance: float = 0.0
    return_travel_time: float = 0.0
    stop_details: list = field(default_factory=list)
    error: str | None = None


def evaluate_route(graph, start_depot, nodes, end_depot=None, vehicle_capacity=None):
    if end_depot is None:
        end_depot = start_depot

    if start_depot is None and nodes:
        return RouteEvaluation(False, error="A route with stops must have a start depot.")

    current_node = start_depot
    current_time = 0.0
    total_distance = 0.0
    total_load = 0
    stop_details = []

    for node in nodes:
        total_load += node.demand
        if vehicle_capacity is not None and total_load > vehicle_capacity:
            return RouteEvaluation(False, error=f"Capacity exceeded at {node.id}.")

        distance = graph.get_distance(current_node.id, node.id)
        travel_time = graph.get_travel_time(current_node.id, node.id)
        arrival_time = current_time + travel_time
        service_start = max(arrival_time, node.tw_earliest)
        if service_start > node.tw_latest:
            return RouteEvaluation(False, error=f"Time window violated at {node.id}.")

        departure_time = service_start + node.service_time
        total_distance += distance
        stop_details.append(
            StopDetail(
                node=node,
                travel_distance=distance,
                travel_time=travel_time,
                arrival_time=arrival_time,
                service_start=service_start,
                departure_time=departure_time,
                cumulative_load=total_load,
            )
        )

        current_time = departure_time
        current_node = node

    return_distance = 0.0
    return_travel_time = 0.0
    if nodes and end_depot is not None:
        return_distance = graph.get_distance(current_node.id, end_depot.id)
        return_travel_time = graph.get_travel_time(current_node.id, end_depot.id)
        total_distance += return_distance
        current_time += return_travel_time

    return RouteEvaluation(
        True,
        total_distance=total_distance,
        total_time=current_time,
        total_load=total_load,
        return_distance=return_distance,
        return_travel_time=return_travel_time,
        stop_details=stop_details,
    )


def build_route(graph, vehicle_id, start_depot, nodes, vehicle_capacity, end_depot=None):
    route = Route(vehicle_id)
    route.nodes = list(nodes)
    route.start_depot = start_depot
    route.end_depot = end_depot or start_depot
    route.vehicle_capacity = vehicle_capacity

    evaluation = evaluate_route(
        graph,
        route.start_depot,
        route.nodes,
        route.end_depot,
        vehicle_capacity=vehicle_capacity,
    )
    if not evaluation.feasible:
        raise ValueError(evaluation.error or "Route is infeasible.")

    apply_evaluation(route, evaluation)
    return route


def apply_evaluation(route, evaluation):
    route.total_distance = evaluation.total_distance
    route.total_time = evaluation.total_time
    route.total_load = evaluation.total_load
    route.stop_details = evaluation.stop_details
