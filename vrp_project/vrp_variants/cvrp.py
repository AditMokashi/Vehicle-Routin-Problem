from algorithms.greedy import solve_greedy, solve_greedy_steps
from algorithms.two_opt import apply_two_opt

def solve_cvrp(graph, vehicles, algorithm="greedy", apply_opt=True, return_steps=False):
    """
    Solves Capacitated VRP.

    When return_steps=True and algorithm is "greedy", returns
    (routes, unvisited, steps) instead of (routes, unvisited).
    """
    steps = []

    if algorithm == "greedy":
        if return_steps:
            routes, unvisited, steps = solve_greedy_steps(graph, vehicles)
        else:
            routes, unvisited = solve_greedy(graph, vehicles)
    else:
        raise ValueError(f"Unknown algorithm {algorithm}")
        
    if apply_opt:
        for r in routes:
            apply_two_opt(graph, r)

    if return_steps:
        return routes, unvisited, steps
    return routes, unvisited
