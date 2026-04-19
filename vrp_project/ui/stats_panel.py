import tkinter as tk
from tkinter import ttk

from controllers.report_controller import format_distance, time_unit_for_engine
from ui.theme import ACCENT, FG, FG_DIM, SURFACE, FONT_MAIN, FONT_BOLD, FONT_LARGE, FONT_SMALL


class StatsPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, width=320, bg=SURFACE)
        self.pack_propagate(False)
        self._build()

    def _build(self):
        ttk.Style().configure(
            "Load.Horizontal.TProgressbar",
            troughcolor="#1f1f1f",
            background=ACCENT,
            bordercolor="#1f1f1f",
            lightcolor=ACCENT,
            darkcolor=ACCENT,
        )

        tk.Label(
            self,
            text="Statistics",
            bg=SURFACE,
            fg=ACCENT,
            font=FONT_LARGE,
        ).pack(anchor="nw", padx=10, pady=(12, 2))
        tk.Frame(self, bg="#444444", height=1).pack(fill=tk.X, padx=10, pady=(0, 6))

        self.summary_label = tk.Label(
            self,
            text="No routes yet.\n\nRight-click on the map\nto place nodes.\n\nThen solve to view route metrics.",
            justify=tk.LEFT,
            bg=SURFACE,
            fg=FG,
            font=FONT_MAIN,
            anchor="nw",
        )
        self.summary_label.pack(fill=tk.X, padx=10, pady=(0, 10))

        self.routes_frame = tk.Frame(self, bg=SURFACE)
        self.routes_frame.pack(fill=tk.BOTH, expand=True, padx=10)

        self.hint_label = tk.Label(
            self,
            text="Map: Right-click\nCanvas: Left-click",
            bg=SURFACE,
            fg=FG_DIM,
            font=FONT_SMALL,
            justify=tk.LEFT,
        )
        self.hint_label.pack(side=tk.BOTTOM, anchor="sw", padx=10, pady=8)

    def show_placeholder(self, text):
        self.summary_label.config(text=text)
        self._clear_route_cards()

    def update_stats(self, routes, view_mode, distance_engine):
        if not routes:
            self.show_placeholder("No routes yet.")
            return

        total_distance = sum(route.total_distance for route in routes)
        distance_value, distance_unit = format_distance(total_distance, view_mode)
        total_time = sum(route.total_time for route in routes)
        time_unit = time_unit_for_engine(distance_engine)

        self.summary_label.config(
            text=(
                f"Total Distance: {distance_value:.2f} {distance_unit}\n"
                f"Total Duration: {total_time:.2f} {time_unit}\n"
                f"Vehicles Used: {len(routes)}"
            )
        )

        self._clear_route_cards()
        for route in routes:
            self._add_route_card(route, view_mode, time_unit)

    def _clear_route_cards(self):
        for child in self.routes_frame.winfo_children():
            child.destroy()

    def _add_route_card(self, route, view_mode, time_unit):
        distance_value, distance_unit = format_distance(route.total_distance, view_mode)
        depot_id = route.start_depot.id if route.start_depot else "N/A"

        card = tk.Frame(self.routes_frame, bg="#252525", highlightbackground="#3a3a3a", highlightthickness=1)
        card.pack(fill=tk.X, pady=4)

        tk.Label(
            card,
            text=f"{route.vehicle_id} | Depot {depot_id}",
            bg="#252525",
            fg=FG,
            font=FONT_BOLD,
            anchor="w",
        ).pack(fill=tk.X, padx=8, pady=(8, 2))

        tk.Label(
            card,
            text=(
                f"{len(route.nodes)} stops | "
                f"Distance {distance_value:.2f} {distance_unit} | "
                f"Duration {route.total_time:.2f} {time_unit}"
            ),
            bg="#252525",
            fg=FG_DIM,
            font=FONT_SMALL,
            anchor="w",
        ).pack(fill=tk.X, padx=8)

        tk.Label(
            card,
            text=f"Vehicle Load Percentage: {route.total_load}/{route.vehicle_capacity} ({route.load_percentage:.1f}%)",
            bg="#252525",
            fg=FG,
            font=FONT_SMALL,
            anchor="w",
        ).pack(fill=tk.X, padx=8, pady=(8, 2))

        progress = ttk.Progressbar(
            card,
            style="Load.Horizontal.TProgressbar",
            orient=tk.HORIZONTAL,
            mode="determinate",
            maximum=100,
            value=route.load_percentage,
        )
        progress.pack(fill=tk.X, padx=8, pady=(0, 8))
