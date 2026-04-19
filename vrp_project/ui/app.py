import tkinter as tk
from tkinter import messagebox

from controllers.solver_controller import SolveValidationError, solve_problem
from controllers.scenario_controller import (
    create_graph_for_view,
    recalculate_canvas_coords,
    resolve_distance_engine,
)
from core.node import Node
from ui.canvas_view import CanvasView
from ui.controls import ControlPanel
from ui.dialogs import _ask_node_properties, _ask_node_type, _ask_remove_node
from ui.stats_panel import StatsPanel
from ui.theme import BG
from utils.logger import logger

try:
    from ui.map_view import MapView

    MAP_AVAILABLE = True
except ImportError:
    MAP_AVAILABLE = False


class VRPApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("VRP Solver")
        self.geometry("1400x900")
        self.configure(bg=BG)

        self.current_view_mode = "map" if MAP_AVAILABLE else "canvas"
        self.graph = create_graph_for_view(self.current_view_mode, road_distances_enabled=False)
        self.vehicles = []
        self.routes = []
        self._node_counter = 0

        self._setup_ui()
        if not MAP_AVAILABLE:
            messagebox.showwarning(
                "Map Unavailable",
                "tkintermapview not found. Starting in Canvas mode.",
            )

    def _setup_ui(self):
        self.control_panel = ControlPanel(
            self,
            on_solve=self.on_solve,
            on_reset=self.on_reset,
            on_toggle_view=self.on_toggle_view,
            on_remove_node=self.on_remove_node,
            on_toggle_distance_mode=self.on_toggle_distance_mode,
        )
        self.control_panel.pack(side=tk.TOP, fill=tk.X)

        self.view_container = tk.Frame(self, bg=BG)
        self.view_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas_view = CanvasView(self.view_container, on_click=self._on_canvas_click)

        self.map_view = None
        if MAP_AVAILABLE:
            self.map_view = MapView(self.view_container, on_click=self._on_map_click)
            self.map_view.pack(fill=tk.BOTH, expand=True)
        else:
            self.canvas_view.pack(fill=tk.BOTH, expand=True)

        self.stats_panel = StatsPanel(self)
        self.stats_panel.pack(side=tk.RIGHT, fill=tk.Y)

    def _on_canvas_click(self, x, y):
        lat = 40.7128 + (y - 400) * 0.001
        lon = -74.0060 + (x - 400) * 0.001
        self._handle_node_request(x, y, lat, lon)

    def _on_map_click(self, lat, lon):
        x = 400 + (lon + 74.0060) * 1000
        y = 400 + (lat - 40.7128) * 1000
        self._handle_node_request(x, y, lat, lon)

    def _handle_node_request(self, x, y, lat, lon):
        node_type = _ask_node_type(self)
        if not node_type:
            return

        props = _ask_node_properties(self, node_type)
        if not props:
            return

        demand, tw_earliest, tw_latest, service_time = props
        self._add_node(node_type, x, y, lat, lon, demand, tw_earliest, tw_latest, service_time)

    def _add_node(self, node_type, x, y, lat, lon, demand, tw_earliest, tw_latest, service_time):
        self._node_counter += 1
        prefix = "D" if node_type == "depot" else "C"
        node_id = f"{prefix}{self._node_counter}"
        node = Node(
            node_id,
            lat,
            lon,
            x,
            y,
            demand=demand,
            tw_earliest=tw_earliest,
            tw_latest=tw_latest,
            service_time=service_time,
            node_type=node_type,
        )
        self.graph.add_node(node)
        self.graph.compute_distances()
        self._show_distance_warning_if_needed()
        self.routes = []
        self._refresh_view()
        logger.info(
            "Added %s %s (demand=%s, TW=[%s,%s], service=%s)",
            node_type,
            node_id,
            demand,
            tw_earliest,
            tw_latest,
            service_time,
        )

    def on_remove_node(self):
        node_ids = list(self.graph.nodes.keys())
        chosen = _ask_remove_node(self, node_ids)
        if not chosen:
            return

        del self.graph.nodes[chosen]
        self.graph.compute_distances()
        self._show_distance_warning_if_needed()
        self.routes = [
            route for route in self.routes
            if all(node.id != chosen for node in route.nodes)
            and (route.start_depot is None or route.start_depot.id != chosen)
            and (route.end_depot is None or route.end_depot.id != chosen)
        ]
        self._refresh_view()
        logger.info("Removed node %s", chosen)

    def on_solve(self, algorithm_name, variant_name="CVRP"):
        del variant_name
        try:
            control_state = self.control_panel.get_control_state()
            self._apply_distance_engine(control_state["road_distances_enabled"])
            result = solve_problem(
                self.graph,
                algorithm_name,
                control_state["num_vehicles"],
                control_state["capacity"],
                simulation_mode=control_state["simulation_mode"],
            )
        except SolveValidationError as exc:
            title = "Capacity Exceeded" if "fleet capacity" in str(exc) else "Cannot Solve"
            messagebox.showerror(title, str(exc))
            return
        except ValueError as exc:
            messagebox.showerror("Invalid Fleet Config", str(exc))
            return
        except Exception as exc:
            logger.exception("Solver error")
            messagebox.showerror("Solver Error", str(exc))
            return

        self.vehicles = result.vehicles
        self.routes = result.routes
        self._show_distance_warning_if_needed()

        if result.unvisited:
            names = ", ".join(node.id for node in result.unvisited)
            messagebox.showwarning(
                "Partial Solution",
                f"Unassigned customers: {names}\nAdd more vehicles or relax the constraints.",
            )

        # Use greedy exploration animation if we have steps and are in canvas mode
        if (
            result.simulation_steps
            and control_state["simulation_mode"]
            and self.current_view_mode == "canvas"
        ):
            self.canvas_view.draw_graph(self.graph)
            self.canvas_view.animate_greedy_exploration(
                result.simulation_steps, result.routes
            )
            self.stats_panel.update_stats(
                self.routes, self.current_view_mode, self.graph.distance_engine
            )
        else:
            self._refresh_view(simulate=control_state["simulation_mode"])

    def on_reset(self):
        road_distances_enabled = self.control_panel.road_dist_var.get()
        self.routes = []
        self.vehicles = []
        self.graph = create_graph_for_view(self.current_view_mode, road_distances_enabled)
        self._node_counter = 0
        self._refresh_view()
        self.stats_panel.show_placeholder("Reset.\n\nAdd nodes to start a new scenario.")

    def on_toggle_view(self):
        if not MAP_AVAILABLE:
            messagebox.showwarning("Map Unavailable", "tkintermapview is not installed.")
            return

        if self.current_view_mode == "map":
            self.map_view.pack_forget()
            self.canvas_view.pack(fill=tk.BOTH, expand=True)
            self.current_view_mode = "canvas"
            recalculate_canvas_coords(self.graph)
        else:
            self.canvas_view.pack_forget()
            self.map_view.pack(fill=tk.BOTH, expand=True)
            self.current_view_mode = "map"

        self._apply_distance_engine(self.control_panel.road_dist_var.get())
        self._refresh_view()

    def on_toggle_distance_mode(self):
        self._apply_distance_engine(self.control_panel.road_dist_var.get())
        self._refresh_view()

    def _sync_active_view(self):
        if self.current_view_mode == "map" and self.map_view is not None:
            self.canvas_view.pack_forget()
            self.map_view.pack(fill=tk.BOTH, expand=True)
        else:
            if self.map_view is not None:
                self.map_view.pack_forget()
            self.canvas_view.pack(fill=tk.BOTH, expand=True)
            self.current_view_mode = "canvas"

    def _apply_distance_engine(self, road_distances_enabled):
        engine = resolve_distance_engine(self.current_view_mode, road_distances_enabled)
        self.graph.set_distance_engine(engine)
        self.graph.compute_distances()

    def _show_distance_warning_if_needed(self):
        warning = self.graph.consume_distance_warning()
        if warning:
            messagebox.showwarning("Distance Engine Fallback", warning)

    def _refresh_view(self, simulate=False):
        if self.current_view_mode == "canvas":
            self.canvas_view.draw_graph(self.graph)
            if self.routes:
                self.canvas_view.draw_routes(self.routes, simulate=simulate)
        else:
            if self.map_view is not None:
                self.map_view.draw_graph(self.graph)
                if self.routes:
                    self.map_view.draw_routes(self.routes)

        self.stats_panel.update_stats(self.routes, self.current_view_mode, self.graph.distance_engine)
