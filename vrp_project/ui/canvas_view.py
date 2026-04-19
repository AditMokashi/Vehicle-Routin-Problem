import tkinter as tk

from ui.theme import CANVAS_BG, GRID_CLR, FG, DEPOT_CLR, CUST_CLR, ROUTE_COLORS, FONT_MAIN, FONT_BOLD, FONT_SMALL
from ui.sim_controls import SimControlBar

GRID_STEP = 60


class CanvasView(tk.Canvas):
    def __init__(self, parent, on_click=None):
        super().__init__(parent, bg=CANVAS_BG, highlightthickness=0, cursor="crosshair")
        self.nodes = {}
        self.routes = []
        self.rendered_segments = []
        self.on_click = on_click
        self.total_distance = 0.0
        self._animation_job = None
        self._dist_tag = "dist_label"

        # ── Simulation state ─────────────────────────────────────────
        self._sim_active = False
        self._sim_paused = True
        self._sim_step_index = 0       # which exploration step we're at
        self._sim_phase = "probe"      # "probe" or "commit"
        self._sim_probe_delay = 600
        self._sim_commit_delay = 300
        self._exploration_steps = []
        self._exploration_routes = []
        self._exploration_vehicle_ids = []

        # ── Simulation control bar ───────────────────────────────────
        self._sim_bar = SimControlBar(
            self,
            on_play_pause=self._on_sim_play_pause,
            on_step_forward=self._on_sim_step_forward,
            on_step_back=self._on_sim_step_back,
            on_speed_change=self._on_sim_speed_change,
            on_stop=self._on_sim_stop,
        )
        # Hidden by default — shown when simulation starts
        self._sim_bar_visible = False

        self.bind("<Button-1>", self._handle_click)
        self.bind("<Configure>", lambda event: self._redraw_all())

    # ── Grid + basic drawing ─────────────────────────────────────────

    def _draw_grid(self):
        width = self.winfo_width()
        height = self.winfo_height()
        for x_pos in range(0, width, GRID_STEP):
            self.create_line(x_pos, 0, x_pos, height, fill=GRID_CLR, tags="grid")
        for y_pos in range(0, height, GRID_STEP):
            self.create_line(0, y_pos, width, y_pos, fill=GRID_CLR, tags="grid")

    def _draw_distance_label(self):
        width = self.winfo_width()
        height = self.winfo_height()
        self.delete(self._dist_tag)
        self.create_text(
            width - 10,
            height - 10,
            text=f"Total Distance: {self.total_distance:.2f}",
            anchor="se",
            fill=FG,
            font=FONT_BOLD,
            tags=self._dist_tag,
        )

    def _draw_nodes(self):
        for node_id, node in self.nodes.items():
            color = DEPOT_CLR if node.type == "depot" else CUST_CLR
            radius = 10 if node.type == "depot" else 7
            self.create_oval(
                node.x - radius,
                node.y - radius,
                node.x + radius,
                node.y + radius,
                fill=color,
                outline=FG,
                width=1.5,
                tags="node",
            )
            label = f"{node_id}" if node.type == "depot" else f"{node_id}\n({node.demand})"
            self.create_text(
                node.x,
                node.y - radius - 8,
                text=label,
                fill=FG,
                font=FONT_SMALL,
                tags="node",
            )

    def _draw_routes(self):
        self.delete("route")
        for segment in self.rendered_segments:
            self.create_line(
                segment["from"].x,
                segment["from"].y,
                segment["to"].x,
                segment["to"].y,
                fill=segment["color"],
                width=2,
                dash=(6, 4) if segment["is_return"] else None,
                arrow=None if segment["is_return"] else tk.LAST,
                arrowshape=(10, 12, 4),
                tags="route",
            )

    def _redraw_all(self):
        self.delete("all")
        self._draw_grid()
        self._draw_routes()
        self._draw_nodes()
        self._draw_distance_label()
        # Reposition the sim bar if visible
        if self._sim_bar_visible:
            self._position_sim_bar()

    def draw_graph(self, graph):
        self.nodes = dict(graph.nodes)
        self.total_distance = 0.0
        self.routes = []
        self.rendered_segments = []
        self._cancel_animation()
        self._redraw_all()

    def draw_routes(self, routes, simulate=False):
        self.routes = routes
        self.total_distance = sum(route.total_distance for route in routes)
        self._cancel_animation()
        segments = self._collect_segments()

        if simulate:
            self.rendered_segments = []
            self._redraw_all()
            self._animate_segments(segments, 0)
            return

        self.rendered_segments = segments
        self._redraw_all()

    def _cancel_animation(self):
        if self._animation_job is not None:
            self.after_cancel(self._animation_job)
            self._animation_job = None

    def _collect_segments(self):
        segments = []
        for route_index, route in enumerate(self.routes):
            color = ROUTE_COLORS[route_index % len(ROUTE_COLORS)]
            path = []
            for node in route.path_nodes():
                actual_node = self.nodes.get(node.id)
                if actual_node is not None:
                    path.append(actual_node)

            for segment_index in range(len(path) - 1):
                segments.append(
                    {
                        "from": path[segment_index],
                        "to": path[segment_index + 1],
                        "color": color,
                        "is_return": segment_index == len(path) - 2 and len(path) > 2,
                    }
                )
        return segments

    def _animate_segments(self, segments, index):
        if index >= len(segments):
            self._animation_job = None
            return

        self.rendered_segments.append(segments[index])
        self._redraw_all()
        self._animation_job = self.after(180, lambda: self._animate_segments(segments, index + 1))

    # ── Greedy Exploration Animation (with manual controls) ──────────

    PROBE_COLOR = "#FFD54F"         # amber for candidate probe lines
    PROBE_BEST_COLOR = "#66BB6A"    # green for the chosen best
    PROBE_REJECT_COLOR = "#EF5350"  # red flash when probes are rejected
    PROBE_WIDTH = 1
    PROBE_BEST_WIDTH = 3
    PROBE_TAG = "probe"
    STEP_LABEL_TAG = "step_label"

    def animate_greedy_exploration(self, steps, routes):
        """
        Start the greedy exploration simulation with interactive controls.
        The simulation starts paused so the user can step through or press play.
        """
        self._cancel_animation()
        self.routes = routes
        self.total_distance = sum(r.total_distance for r in routes)
        self.rendered_segments = []
        self._redraw_all()

        # Track vehicle → route_index for coloring
        vehicle_ids = []
        for route in routes:
            if route.vehicle_id not in vehicle_ids:
                vehicle_ids.append(route.vehicle_id)

        self._exploration_steps = steps
        self._exploration_routes = routes
        self._exploration_vehicle_ids = vehicle_ids

        # Initialize simulation state — start PAUSED so user has control
        self._sim_active = True
        self._sim_paused = True
        self._sim_step_index = 0
        self._sim_phase = "probe"

        # Get speed from control bar
        self._sim_probe_delay, self._sim_commit_delay = self._sim_bar.get_current_delays()

        # Show simulation control bar
        self._show_sim_bar()
        self._sim_bar.reset()
        self._sim_bar.update_progress(0, len(steps), "⏸ Paused — press ▶ or ⏭")

        # Draw the first step's probes immediately so the user sees something
        self._draw_probe_phase(0)

    def _show_sim_bar(self):
        """Show the simulation control bar at the bottom of the canvas."""
        self._sim_bar_visible = True
        self._position_sim_bar()

    def _position_sim_bar(self):
        """Place the sim bar at the bottom-center of the canvas."""
        self._sim_bar.place_forget()
        canvas_width = self.winfo_width()
        canvas_height = self.winfo_height()
        self._sim_bar.update_idletasks()
        bar_width = self._sim_bar.winfo_reqwidth()
        bar_height = self._sim_bar.winfo_reqheight()
        x = max(0, (canvas_width - bar_width) // 2)
        y = max(0, canvas_height - bar_height - 16)
        self._sim_bar.place(x=x, y=y)

    def _hide_sim_bar(self):
        """Hide the simulation control bar."""
        self._sim_bar_visible = False
        self._sim_bar.place_forget()

    # ── Sim control callbacks ────────────────────────────────────────

    def _on_sim_play_pause(self, is_playing):
        """Toggle between auto-play and paused."""
        if not self._sim_active:
            return

        self._sim_paused = not is_playing
        if is_playing:
            # Resume auto-play from current state
            self._auto_advance()
        else:
            # Pause: cancel any pending animation
            self._cancel_animation()

    def _on_sim_step_forward(self):
        """Manually advance one step (probe → commit → next probe)."""
        if not self._sim_active:
            return

        # Pause auto-play if running
        self._sim_paused = True
        self._sim_bar.set_playing(False)
        self._cancel_animation()

        if self._sim_phase == "probe":
            # Currently showing probes — commit this step
            self._execute_commit_phase(self._sim_step_index)
        elif self._sim_phase == "commit":
            # Currently showing committed — advance to next probe
            next_index = self._sim_step_index + 1
            if next_index >= len(self._exploration_steps):
                self._finish_simulation()
            else:
                self._sim_step_index = next_index
                self._sim_phase = "probe"
                self._draw_probe_phase(next_index)
                self._sim_bar.update_progress(
                    next_index, len(self._exploration_steps),
                    "Probing candidates..."
                )

    def _on_sim_step_back(self):
        """Go back one step if possible."""
        if not self._sim_active:
            return

        # Pause auto-play
        self._sim_paused = True
        self._sim_bar.set_playing(False)
        self._cancel_animation()

        if self._sim_phase == "commit":
            # Go back to the probe phase of the current step
            # Remove the last committed segment
            if self.rendered_segments:
                self.rendered_segments.pop()
            self._sim_phase = "probe"
            self._redraw_all()
            self._draw_probe_phase(self._sim_step_index)
            self._sim_bar.update_progress(
                self._sim_step_index, len(self._exploration_steps),
                "Probing candidates..."
            )
        elif self._sim_step_index > 0:
            # Go back to the previous step's probe phase
            # Remove the last committed segment (from the previous step)
            if self.rendered_segments:
                self.rendered_segments.pop()
            self._sim_step_index -= 1
            self._sim_phase = "probe"
            self._redraw_all()
            self._draw_probe_phase(self._sim_step_index)
            self._sim_bar.update_progress(
                self._sim_step_index, len(self._exploration_steps),
                "Probing candidates..."
            )

    def _on_sim_speed_change(self, probe_delay, commit_delay):
        """Update animation speed."""
        self._sim_probe_delay = probe_delay
        self._sim_commit_delay = commit_delay

    def _on_sim_stop(self):
        """Stop the simulation and show final routes."""
        self._cancel_animation()
        self._sim_active = False
        self._sim_paused = True
        self._hide_sim_bar()

        # Clear probes and show final routes
        self.delete(self.PROBE_TAG)
        self.delete(self.STEP_LABEL_TAG)

        # Draw all committed route segments
        self.rendered_segments = []
        segments = self._collect_segments()
        self.rendered_segments = segments
        self._redraw_all()

    # ── Auto-advance logic ───────────────────────────────────────────

    def _auto_advance(self):
        """Auto-step through the simulation while playing."""
        if not self._sim_active or self._sim_paused:
            return

        if self._sim_phase == "probe":
            # Probes are already displayed — schedule commit
            self._animation_job = self.after(
                self._sim_probe_delay,
                self._auto_commit,
            )
        elif self._sim_phase == "commit":
            # Commit is already displayed — schedule next probe
            self._animation_job = self.after(
                self._sim_commit_delay,
                self._auto_next_probe,
            )

    def _auto_commit(self):
        """Auto-play: execute commit phase then continue."""
        if not self._sim_active or self._sim_paused:
            return
        self._execute_commit_phase(self._sim_step_index)
        # Schedule next advance
        self._auto_advance()

    def _auto_next_probe(self):
        """Auto-play: advance to next probe phase then continue."""
        if not self._sim_active or self._sim_paused:
            return

        next_index = self._sim_step_index + 1
        if next_index >= len(self._exploration_steps):
            self._finish_simulation()
            return

        self._sim_step_index = next_index
        self._sim_phase = "probe"
        self._draw_probe_phase(next_index)
        self._sim_bar.update_progress(
            next_index, len(self._exploration_steps),
            "▶ Playing..."
        )
        # Schedule next advance
        self._auto_advance()

    # ── Drawing phases ───────────────────────────────────────────────

    def _draw_probe_phase(self, step_index):
        """Phase 1: Draw all probe lines for this step."""
        if step_index >= len(self._exploration_steps):
            self._finish_simulation()
            return

        step = self._exploration_steps[step_index]
        current = step["current_node"]
        candidates = step["candidates"]      # list of (node, distance)
        chosen = step["chosen_node"]
        vehicle_id = step["vehicle_id"]

        # Look up the actual canvas node objects (with correct x/y)
        current_canvas = self.nodes.get(current.id, current)

        # Delete any leftover probes
        self.delete(self.PROBE_TAG)
        self.delete(self.STEP_LABEL_TAG)

        # Draw step info label
        vid_index = self._exploration_vehicle_ids.index(vehicle_id) if vehicle_id in self._exploration_vehicle_ids else 0
        route_color = ROUTE_COLORS[vid_index % len(ROUTE_COLORS)]

        self.create_text(
            10, 10,
            text=f"Step {step_index + 1}/{len(self._exploration_steps)}  |  {vehicle_id}  |  From: {current.id}  |  Evaluating {len(candidates)} candidates...",
            anchor="nw",
            fill=FG,
            font=FONT_BOLD,
            tags=self.STEP_LABEL_TAG,
        )

        # Draw probe lines to every candidate
        for candidate_node, dist in candidates:
            canvas_node = self.nodes.get(candidate_node.id, candidate_node)
            is_best = (candidate_node.id == chosen.id)

            color = self.PROBE_BEST_COLOR if is_best else self.PROBE_COLOR
            width = self.PROBE_BEST_WIDTH if is_best else self.PROBE_WIDTH

            # Draw probe line
            self.create_line(
                current_canvas.x, current_canvas.y,
                canvas_node.x, canvas_node.y,
                fill=color,
                width=width,
                dash=(4, 4) if not is_best else None,
                arrow=tk.LAST,
                arrowshape=(8, 10, 3),
                tags=self.PROBE_TAG,
            )

            # Draw distance label at midpoint
            mid_x = (current_canvas.x + canvas_node.x) / 2
            mid_y = (current_canvas.y + canvas_node.y) / 2
            label_text = f"{dist:.1f}"
            if is_best:
                label_text = f"✓ {dist:.1f}"

            self.create_text(
                mid_x, mid_y - 8,
                text=label_text,
                fill=color,
                font=FONT_BOLD if is_best else FONT_SMALL,
                tags=self.PROBE_TAG,
            )

            # Highlight the chosen node with a ring
            if is_best:
                self.create_oval(
                    canvas_node.x - 14,
                    canvas_node.y - 14,
                    canvas_node.x + 14,
                    canvas_node.y + 14,
                    outline=self.PROBE_BEST_COLOR,
                    width=2,
                    dash=(3, 3),
                    tags=self.PROBE_TAG,
                )

    def _execute_commit_phase(self, step_index):
        """Phase 2: Clear probes, draw committed route segment."""
        step = self._exploration_steps[step_index]
        current = step["current_node"]
        chosen = step["chosen_node"]
        vehicle_id = step["vehicle_id"]

        current_canvas = self.nodes.get(current.id, current)
        chosen_canvas = self.nodes.get(chosen.id, chosen)

        vid_index = self._exploration_vehicle_ids.index(vehicle_id) if vehicle_id in self._exploration_vehicle_ids else 0
        route_color = ROUTE_COLORS[vid_index % len(ROUTE_COLORS)]

        # Clear probes
        self.delete(self.PROBE_TAG)
        self.delete(self.STEP_LABEL_TAG)

        # Add committed segment
        self.rendered_segments.append({
            "from": current_canvas,
            "to": chosen_canvas,
            "color": route_color,
            "is_return": False,
        })

        # Redraw everything with the new committed segment
        self._redraw_all()

        # Update state
        self._sim_phase = "commit"
        self._sim_bar.update_progress(
            step_index + 1, len(self._exploration_steps),
            "Committed ✓"
        )

    def _finish_simulation(self):
        """All steps done — draw return-to-depot segments and mark complete."""
        self._draw_return_segments()
        self._sim_active = False
        self._animation_job = None
        self._sim_bar.set_finished()
        self._sim_bar.update_progress(
            len(self._exploration_steps),
            len(self._exploration_steps),
            "✓ Complete"
        )

    def _draw_return_segments(self):
        """Draw dashed return-to-depot lines for all routes after exploration completes."""
        for route_index, route in enumerate(self._exploration_routes):
            if not route.nodes:
                continue
            color = ROUTE_COLORS[route_index % len(ROUTE_COLORS)]

            last_node = route.nodes[-1]
            depot = route.end_depot or route.start_depot
            if depot is None:
                continue

            last_canvas = self.nodes.get(last_node.id, last_node)
            depot_canvas = self.nodes.get(depot.id, depot)

            self.rendered_segments.append({
                "from": last_canvas,
                "to": depot_canvas,
                "color": color,
                "is_return": True,
            })

        self._redraw_all()

    def _handle_click(self, event):
        if self.on_click:
            self.on_click(event.x, event.y)
