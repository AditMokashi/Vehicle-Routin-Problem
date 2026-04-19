import tkinter as tk
from tkinter import ttk

from ui.theme import BORDER, FG, SURFACE, BTN_OK, BTN_WARN, FONT_MAIN, FONT_BOLD


class ControlPanel(tk.Frame):
    def __init__(
        self,
        parent,
        on_solve,
        on_reset,
        on_toggle_view,
        on_remove_node,
        on_toggle_distance_mode,
    ):
        super().__init__(parent, bg=SURFACE, pady=10)

        self.on_solve_callback = on_solve
        self.on_reset_callback = on_reset
        self.on_toggle_view_callback = on_toggle_view
        self.on_remove_node_callback = on_remove_node
        self.on_toggle_distance_mode_callback = on_toggle_distance_mode

        self._build()

    def _lbl(self, text):
        return tk.Label(self, text=text, bg=SURFACE, fg=FG, font=FONT_MAIN)

    def _entry(self, default, width=7):
        entry = tk.Entry(
            self,
            bg="#3a3a3a",
            fg=FG,
            insertbackground=FG,
            relief=tk.FLAT,
            bd=4,
            width=width,
            font=FONT_MAIN,
        )
        entry.insert(0, default)
        return entry

    def _sep(self, parent):
        tk.Frame(parent, bg=BORDER, width=2).pack(side=tk.LEFT, fill=tk.Y, padx=8)

    def _build(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Dark.TCombobox",
            fieldbackground="#3a3a3a",
            background="#3a3a3a",
            foreground="#e0e0e0",
            selectbackground="#3a3a3a",
            selectforeground="#e0e0e0",
            arrowcolor="#e0e0e0",
            bordercolor=BORDER,
            lightcolor=BORDER,
            darkcolor=BORDER,
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", "#3a3a3a")],
            foreground=[("readonly", "#e0e0e0")],
            background=[("readonly", "#3a3a3a")],
        )

        options_row = tk.Frame(self, bg=SURFACE)
        options_row.pack(fill=tk.X)
        actions_row = tk.Frame(self, bg=SURFACE)
        actions_row.pack(fill=tk.X, pady=(6, 0))

        self._lbl("Algorithm:").pack(in_=options_row, side=tk.LEFT, padx=(10, 2))
        self.alg_var = tk.StringVar(value="Greedy")
        ttk.Combobox(
            options_row,
            textvariable=self.alg_var,
            values=["Greedy"],
            state="readonly",
            width=9,
            style="Dark.TCombobox",
        ).pack(side=tk.LEFT, padx=2)

        self._sep(options_row)

        self._lbl("Vehicles:").pack(in_=options_row, side=tk.LEFT, padx=(0, 2))
        self.num_vehicles_entry = self._entry("5", width=4)
        self.num_vehicles_entry.pack(in_=options_row, side=tk.LEFT, padx=2)

        self._lbl("Capacity:").pack(in_=options_row, side=tk.LEFT, padx=(6, 2))
        self.capacity_entry = self._entry("50", width=6)
        self.capacity_entry.pack(in_=options_row, side=tk.LEFT, padx=2)

        self._sep(options_row)

        self.simulation_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            options_row,
            text="Simulation",
            variable=self.simulation_var,
            bg=SURFACE,
            fg=FG,
            selectcolor="#3a3a3a",
            activebackground=SURFACE,
            activeforeground=FG,
            font=FONT_MAIN,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=4)

        self.road_dist_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            options_row,
            text="Road Distances",
            variable=self.road_dist_var,
            command=self.on_toggle_distance_mode_callback,
            bg=SURFACE,
            fg=FG,
            selectcolor="#3a3a3a",
            activebackground=SURFACE,
            activeforeground=FG,
            font=FONT_MAIN,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=4)

        tk.Button(
            actions_row,
            text="  Solve  ",
            command=self._handle_solve,
            bg=BTN_OK,
            fg="white",
            activebackground="#388e3c",
            relief=tk.FLAT,
            font=FONT_BOLD,
            padx=12,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(10, 6))

        tk.Button(
            actions_row,
            text="Reset All",
            command=self.on_reset_callback,
            bg=BTN_WARN,
            fg="white",
            activebackground="#c62828",
            relief=tk.FLAT,
            font=FONT_MAIN,
            padx=12,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=4)

        tk.Button(
            actions_row,
            text="Remove Node",
            command=self.on_remove_node_callback,
            bg="#5d4037",
            fg="white",
            activebackground="#4e342e",
            relief=tk.FLAT,
            font=FONT_MAIN,
            padx=12,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=4)

        tk.Button(
            actions_row,
            text="Toggle Map/Canvas",
            command=self.on_toggle_view_callback,
            bg="#1565c0",
            fg="white",
            activebackground="#0d47a1",
            relief=tk.FLAT,
            font=FONT_MAIN,
            padx=12,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.RIGHT, padx=12)

    def get_fleet_config(self):
        try:
            num_vehicles = int(self.num_vehicles_entry.get())
            capacity = int(self.capacity_entry.get())
            if num_vehicles <= 0 or capacity <= 0:
                raise ValueError
            return num_vehicles, capacity
        except ValueError:
            raise ValueError("Vehicles and Capacity must be positive integers.")

    def get_control_state(self):
        num_vehicles, capacity = self.get_fleet_config()
        return {
            "algorithm": self.alg_var.get(),
            "num_vehicles": num_vehicles,
            "capacity": capacity,
            "simulation_mode": self.simulation_var.get(),
            "road_distances_enabled": self.road_dist_var.get(),
        }

    def set_control_state(self, algorithm, num_vehicles, capacity, simulation_mode, road_distances_enabled):
        self.alg_var.set(algorithm)
        self.num_vehicles_entry.delete(0, tk.END)
        self.num_vehicles_entry.insert(0, str(num_vehicles))
        self.capacity_entry.delete(0, tk.END)
        self.capacity_entry.insert(0, str(capacity))
        self.simulation_var.set(simulation_mode)
        self.road_dist_var.set(road_distances_enabled)

    def _handle_solve(self):
        self.on_solve_callback(self.alg_var.get(), "CVRP")
