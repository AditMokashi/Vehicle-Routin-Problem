import tkinter as tk
import tkintermapview
from ui.theme import BG, DEPOT_CLR, CUST_CLR, ROUTE_COLORS

class MapView(tk.Frame):
    def __init__(self, parent, on_click=None):
        super().__init__(parent, bg=BG, highlightthickness=0)
        self.on_click = on_click   
        self.nodes = {}
        self.markers = []

        self.map_widget = tkintermapview.TkinterMapView(self, corner_radius=0)
        self.map_widget.pack(fill=tk.BOTH, expand=True)

        self.map_widget.canvas.bind("<Button-3>", self._handle_right_click)

    def draw_graph(self, graph):
        self.map_widget.delete_all_marker()
        self.map_widget.delete_all_path()
        self.nodes = dict(graph.nodes)
        self.markers.clear()

        depot_loc = None
        for n_id, node in self.nodes.items():
            text = f"[D] {n_id}" if node.type == "depot" else f"{n_id} (w:{node.demand})"
            marker_color = DEPOT_CLR if node.type == "depot" else CUST_CLR
            m = self.map_widget.set_marker(node.lat, node.lon, text=text)
            self.markers.append(m)
            if node.type == "depot":
                depot_loc = (node.lat, node.lon)

        if depot_loc:
            self.map_widget.set_position(*depot_loc)
            self.map_widget.set_zoom(14)

    def draw_routes(self, routes):
        self.map_widget.delete_all_path()

        for idx, route in enumerate(routes):
            if not route.nodes:
                continue
            color = ROUTE_COLORS[idx % len(ROUTE_COLORS)]
            path_coords = []
            for node in route.path_nodes():
                actual_node = self.nodes.get(node.id)
                if actual_node is not None:
                    path_coords.append((actual_node.lat, actual_node.lon))
            if len(path_coords) >= 2:
                self.map_widget.set_path(path_coords, color=color, width=3)

   
    def _handle_right_click(self, event):
        """Convert canvas pixel → lat/lon, then fire on_click."""
        if self.on_click:
            lat, lon = self.map_widget.convert_canvas_coords_to_decimal_coords(
                event.x, event.y)
            self.on_click(lat, lon)
