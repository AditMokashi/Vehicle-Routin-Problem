from ui.canvas_view import GRID_STEP


def format_distance(distance_value, view_mode):
    if view_mode == "canvas":
        return distance_value / GRID_STEP, "grids"
    return distance_value, "km"


def time_unit_for_engine(distance_engine):
    return "mins" if distance_engine == "road" else "time units"
