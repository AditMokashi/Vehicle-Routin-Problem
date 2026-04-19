import tkinter as tk

from ui.theme import SURFACE, FG, FG_DIM, BORDER, ACCENT, BTN_OK, BTN_WARN, FONT_MAIN, FONT_BOLD, FONT_LARGE, FONT_SMALL


class SimControlBar(tk.Frame):
    """
    A floating control bar for simulation playback.
    Provides Play/Pause, Step Forward, Step Back, Speed slider,
    and a progress indicator.
    """

    # Speed presets: label → delay in ms per phase
    SPEED_PRESETS = {
        "0.25x": (2400, 1200),
        "0.5x":  (1200, 600),
        "1x":    (600, 300),
        "2x":    (300, 150),
        "4x":    (150, 75),
    }
    SPEED_LABELS = ["0.25x", "0.5x", "1x", "2x", "4x"]
    DEFAULT_SPEED_INDEX = 2   # "1x"

    def __init__(self, parent, on_play_pause, on_step_forward, on_step_back,
                 on_speed_change, on_stop):
        super().__init__(parent, bg="#1a1a1a", highlightbackground=BORDER,
                         highlightthickness=1, padx=12, pady=8)

        self.on_play_pause = on_play_pause
        self.on_step_forward = on_step_forward
        self.on_step_back = on_step_back
        self.on_speed_change = on_speed_change
        self.on_stop = on_stop

        self._is_playing = False
        self._speed_index = self.DEFAULT_SPEED_INDEX
        self._total_steps = 0
        self._current_step = 0

        self._build()

    def _build(self):
        # ── Row 1: Playback buttons ──────────────────────────────────
        btn_row = tk.Frame(self, bg="#1a1a1a")
        btn_row.pack(fill=tk.X)

        btn_style = dict(
            bg="#333333", fg=FG, activebackground="#444444",
            activeforeground=FG, relief=tk.FLAT,
            font=FONT_LARGE, width=3, cursor="hand2",
        )

        self.btn_step_back = tk.Button(
            btn_row, text="⏮", command=self.on_step_back, **btn_style,
        )
        self.btn_step_back.pack(side=tk.LEFT, padx=2)

        play_style = dict(btn_style, bg=BTN_OK, activebackground="#388e3c")
        self.btn_play_pause = tk.Button(
            btn_row, text="▶", command=self._toggle_play_pause, **play_style,
        )
        self.btn_play_pause.pack(side=tk.LEFT, padx=2)

        self.btn_step_forward = tk.Button(
            btn_row, text="⏭", command=self.on_step_forward, **btn_style,
        )
        self.btn_step_forward.pack(side=tk.LEFT, padx=2)

        # Separator
        tk.Frame(btn_row, bg=BORDER, width=2).pack(side=tk.LEFT, fill=tk.Y, padx=8)

        # Speed controls
        self.btn_speed_down = tk.Button(
            btn_row, text="−", command=self._speed_down,
            bg="#333333", fg=FG, activebackground="#444444",
            relief=tk.FLAT, font=("Consolas", 14, "bold"), width=2, cursor="hand2",
        )
        self.btn_speed_down.pack(side=tk.LEFT, padx=2)

        self.speed_label = tk.Label(
            btn_row, text=self.SPEED_LABELS[self._speed_index],
            bg="#1a1a1a", fg=ACCENT, font=FONT_BOLD, width=5,
        )
        self.speed_label.pack(side=tk.LEFT, padx=2)

        self.btn_speed_up = tk.Button(
            btn_row, text="+", command=self._speed_up,
            bg="#333333", fg=FG, activebackground="#444444",
            relief=tk.FLAT, font=FONT_LARGE, width=2, cursor="hand2",
        )
        self.btn_speed_up.pack(side=tk.LEFT, padx=2)

        # Separator
        tk.Frame(btn_row, bg=BORDER, width=2).pack(side=tk.LEFT, fill=tk.Y, padx=8)

        # Stop button
        self.btn_stop = tk.Button(
            btn_row, text="⏹", command=self.on_stop,
            bg=BTN_WARN, fg="white", activebackground="#c62828",
            relief=tk.FLAT, font=FONT_LARGE, width=3, cursor="hand2",
        )
        self.btn_stop.pack(side=tk.LEFT, padx=2)

        # ── Row 2: Progress bar and step counter ─────────────────────
        progress_row = tk.Frame(self, bg="#1a1a1a")
        progress_row.pack(fill=tk.X, pady=(6, 0))

        self.step_label = tk.Label(
            progress_row, text="Step 0 / 0",
            bg="#1a1a1a", fg=FG_DIM, font=FONT_SMALL,
        )
        self.step_label.pack(side=tk.LEFT, padx=(0, 8))

        # Custom progress bar via canvas
        self.progress_canvas = tk.Canvas(
            progress_row, bg="#333333", height=6, highlightthickness=0,
        )
        self.progress_canvas.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.phase_label = tk.Label(
            progress_row, text="",
            bg="#1a1a1a", fg=FG_DIM, font=FONT_SMALL,
        )
        self.phase_label.pack(side=tk.RIGHT, padx=(8, 0))

    def _toggle_play_pause(self):
        self._is_playing = not self._is_playing
        self._update_play_button()
        self.on_play_pause(self._is_playing)

    def _update_play_button(self):
        if self._is_playing:
            self.btn_play_pause.config(text="⏸", bg="#e65100", activebackground="#bf360c")
        else:
            self.btn_play_pause.config(text="▶", bg=BTN_OK, activebackground="#388e3c")

    def _speed_down(self):
        if self._speed_index > 0:
            self._speed_index -= 1
            self._update_speed()

    def _speed_up(self):
        if self._speed_index < len(self.SPEED_LABELS) - 1:
            self._speed_index += 1
            self._update_speed()

    def _update_speed(self):
        label = self.SPEED_LABELS[self._speed_index]
        self.speed_label.config(text=label)
        probe_delay, commit_delay = self.SPEED_PRESETS[label]
        self.on_speed_change(probe_delay, commit_delay)

    def get_current_delays(self):
        """Return (probe_delay, commit_delay) for the current speed setting."""
        label = self.SPEED_LABELS[self._speed_index]
        return self.SPEED_PRESETS[label]

    def update_progress(self, current_step, total_steps, phase=""):
        """Update the progress indicator."""
        self._current_step = current_step
        self._total_steps = total_steps
        self.step_label.config(text=f"Step {current_step} / {total_steps}")
        self.phase_label.config(text=phase)

        # Redraw progress bar
        self.progress_canvas.delete("all")
        if total_steps > 0:
            width = self.progress_canvas.winfo_width()
            filled = int((current_step / total_steps) * width)
            self.progress_canvas.create_rectangle(
                0, 0, filled, 8, fill=ACCENT, outline="",
            )

    def set_playing(self, is_playing):
        """Externally set the play/pause state."""
        self._is_playing = is_playing
        self._update_play_button()

    def set_finished(self):
        """Called when simulation completes."""
        self._is_playing = False
        self._update_play_button()
        self.phase_label.config(text="✓ Complete")
        self.btn_play_pause.config(state=tk.DISABLED)
        self.btn_step_forward.config(state=tk.DISABLED)

    def reset(self):
        """Reset the control bar state."""
        self._is_playing = False
        self._speed_index = self.DEFAULT_SPEED_INDEX
        self._update_play_button()
        self.speed_label.config(text=self.SPEED_LABELS[self._speed_index])
        self.step_label.config(text="Step 0 / 0")
        self.phase_label.config(text="")
        self.btn_play_pause.config(state=tk.NORMAL)
        self.btn_step_forward.config(state=tk.NORMAL)
        self.progress_canvas.delete("all")
