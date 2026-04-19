from dataclasses import dataclass, field

from core.vehicle import Vehicle
from vrp_variants.cvrp import solve_cvrp


class SolveValidationError(ValueError):
    pass


@dataclass
class SolveResult:
    vehicles: list
    routes: list
    unvisited: list
    total_demand: int
    total_capacity: int
    simulation_steps: list = field(default_factory=list)


def build_vehicles(num_vehicles, capacity):
    return [Vehicle(f"V{i}", capacity) for i in range(num_vehicles)]


def validate_problem(graph, num_vehicles, capacity):
    customers = graph.get_all_customers()
    depots = graph.get_depots()

    if not customers:
        raise SolveValidationError("Add at least one customer node.")
    if not depots:
        raise SolveValidationError("Add at least one depot node.")

    total_demand = sum(node.demand for node in customers)
    total_capacity = num_vehicles * capacity
    if total_demand > total_capacity:
        raise SolveValidationError(
            "Total demand exceeds total fleet capacity.\n\n"
            f"Demand: {total_demand}\n"
            f"Fleet capacity: {num_vehicles} x {capacity} = {total_capacity}"
        )

    return customers, depots, total_demand, total_capacity


def solve_problem(graph, algorithm_name, num_vehicles, capacity, simulation_mode=False):
    _, _, total_demand, total_capacity = validate_problem(graph, num_vehicles, capacity)
    vehicles = build_vehicles(num_vehicles, capacity)

    steps = []
    want_steps = simulation_mode and algorithm_name.lower() == "greedy"

    if want_steps:
        routes, unvisited, steps = solve_cvrp(
            graph, vehicles, algorithm=algorithm_name.lower(), return_steps=True
        )
    else:
        routes, unvisited = solve_cvrp(
            graph, vehicles, algorithm=algorithm_name.lower()
        )

    return SolveResult(
        vehicles=vehicles,
        routes=routes,
        unvisited=unvisited,
        total_demand=total_demand,
        total_capacity=total_capacity,
        simulation_steps=steps,
    )
