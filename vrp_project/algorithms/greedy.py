from core.route_metrics import build_route

def solve_greedy(graph, vehicles):
    """
    Nearest-neighbor algorithm with multi-depot and time-window support.
    """
    unvisited = graph.get_all_customers()
    unvisited = sorted(unvisited, key=lambda x: x.id)
    depots = graph.get_depots()
    if not depots:
        return [], unvisited

    routes = []

    for vehicle in vehicles:
        vehicle.reset()
        current_node = None
        current_time = 0.0
        current_load = 0
        route_nodes = []
        start_depot = None

        while unvisited:
            best_choice = None

            if current_node is None:
                for depot in depots:
                    for node in unvisited:
                        distance = graph.get_distance(depot.id, node.id)
                        travel_time = graph.get_travel_time(depot.id, node.id)
                        arrival_time = current_time + travel_time
                        service_start = max(arrival_time, node.tw_earliest)

                        if current_load + node.demand > vehicle.capacity:
                            continue
                        if service_start > node.tw_latest:
                            continue

                        choice_key = (distance, service_start, depot.id, node.id)
                        if best_choice is None or choice_key < best_choice[0]:
                            best_choice = (
                                choice_key,
                                depot,
                                node,
                                travel_time,
                                service_start,
                            )
            else:
                for node in unvisited:
                    distance = graph.get_distance(current_node.id, node.id)
                    travel_time = graph.get_travel_time(current_node.id, node.id)
                    arrival_time = current_time + travel_time
                    service_start = max(arrival_time, node.tw_earliest)

                    if current_load + node.demand > vehicle.capacity:
                        continue
                    if service_start > node.tw_latest:
                        continue

                    choice_key = (distance, service_start, node.id)
                    if best_choice is None or choice_key < best_choice[0]:
                        best_choice = (
                            choice_key,
                            current_node,
                            node,
                            travel_time,
                            service_start,
                        )

            if best_choice is None:
                break

            _, origin, best_node, _, service_start = best_choice
            if start_depot is None:
                start_depot = origin
                vehicle.start_depot = start_depot

            current_load += best_node.demand
            current_time = service_start + best_node.service_time
            current_node = best_node
            route_nodes.append(best_node)
            unvisited.remove(best_node)

        if route_nodes:
            routes.append(
                build_route(
                    graph,
                    vehicle.id,
                    start_depot,
                    route_nodes,
                    vehicle.capacity,
                    end_depot=start_depot,
                )
            )

    return routes, unvisited


def solve_greedy_steps(graph, vehicles):
    """
    Same logic as solve_greedy, but also records each decision step
    for visual simulation.

    Returns (routes, unvisited, steps) where steps is a list of dicts:
        {
            "vehicle_id": str,
            "current_node": Node,
            "candidates": [(node, distance), ...],
            "chosen_node": Node,
            "chosen_distance": float,
        }
    """
    unvisited = graph.get_all_customers()
    unvisited = sorted(unvisited, key=lambda x: x.id)
    depots = graph.get_depots()
    if not depots:
        return [], unvisited, []

    routes = []
    steps = []

    for vehicle in vehicles:
        vehicle.reset()
        current_node = None
        current_time = 0.0
        current_load = 0
        route_nodes = []
        start_depot = None

        while unvisited:
            best_choice = None
            candidates = []

            if current_node is None:
                # First node: evaluate from each depot
                for depot in depots:
                    for node in unvisited:
                        distance = graph.get_distance(depot.id, node.id)
                        travel_time = graph.get_travel_time(depot.id, node.id)
                        arrival_time = current_time + travel_time
                        service_start = max(arrival_time, node.tw_earliest)

                        if current_load + node.demand > vehicle.capacity:
                            continue
                        if service_start > node.tw_latest:
                            continue

                        candidates.append((node, distance, depot))

                        choice_key = (distance, service_start, depot.id, node.id)
                        if best_choice is None or choice_key < best_choice[0]:
                            best_choice = (
                                choice_key,
                                depot,
                                node,
                                travel_time,
                                service_start,
                            )
            else:
                for node in unvisited:
                    distance = graph.get_distance(current_node.id, node.id)
                    travel_time = graph.get_travel_time(current_node.id, node.id)
                    arrival_time = current_time + travel_time
                    service_start = max(arrival_time, node.tw_earliest)

                    if current_load + node.demand > vehicle.capacity:
                        continue
                    if service_start > node.tw_latest:
                        continue

                    candidates.append((node, distance, current_node))

                    choice_key = (distance, service_start, node.id)
                    if best_choice is None or choice_key < best_choice[0]:
                        best_choice = (
                            choice_key,
                            current_node,
                            node,
                            travel_time,
                            service_start,
                        )

            if best_choice is None:
                break

            _, origin, best_node, _, service_start = best_choice
            if start_depot is None:
                start_depot = origin
                vehicle.start_depot = start_depot

            # Record the step
            origin_for_step = start_depot if current_node is None else current_node
            steps.append({
                "vehicle_id": vehicle.id,
                "current_node": origin_for_step,
                "candidates": [(c[0], c[1]) for c in candidates],
                "chosen_node": best_node,
                "chosen_distance": best_choice[0][0],
            })

            current_load += best_node.demand
            current_time = service_start + best_node.service_time
            current_node = best_node
            route_nodes.append(best_node)
            unvisited.remove(best_node)

        if route_nodes:
            routes.append(
                build_route(
                    graph,
                    vehicle.id,
                    start_depot,
                    route_nodes,
                    vehicle.capacity,
                    end_depot=start_depot,
                )
            )

    return routes, unvisited, steps
