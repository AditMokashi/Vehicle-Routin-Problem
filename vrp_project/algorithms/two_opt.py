from core.route_metrics import apply_evaluation, evaluate_route

def two_opt_swap(route_nodes, i, k):
    new_route = route_nodes[0:i]
    new_route.extend(reversed(route_nodes[i:k + 1]))
    new_route.extend(route_nodes[k + 1:])
    return new_route

def apply_two_opt(graph, route):
    """
    Applies 2-opt optimization to a single route.
    """
    if len(route.nodes) < 3:
        return route

    start_depot = route.start_depot or graph.get_depot()
    end_depot = route.end_depot or start_depot
    nodes = list(route.nodes)
    best_eval = evaluate_route(
        graph,
        start_depot,
        nodes,
        end_depot,
        vehicle_capacity=route.vehicle_capacity or None,
    )
    if not best_eval.feasible:
        return route

    improved = True
    
    while improved:
        improved = False
        for i in range(0, len(nodes) - 1):
            for k in range(i + 1, len(nodes)):
                new_nodes = two_opt_swap(nodes, i, k)
                candidate_eval = evaluate_route(
                    graph,
                    start_depot,
                    new_nodes,
                    end_depot,
                    vehicle_capacity=route.vehicle_capacity or None,
                )
                
                if candidate_eval.feasible and candidate_eval.total_distance < best_eval.total_distance - 1e-6:
                    best_eval = candidate_eval
                    nodes = new_nodes
                    improved = True
                    break
            if improved:
                break
                
    route.nodes = nodes
    apply_evaluation(route, best_eval)
    return route
