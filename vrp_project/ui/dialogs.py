import tkinter as tk
from tkinter import messagebox
from ui.theme import SURFACE, FG, ACCENT, BTN_WARN, FONT_MAIN, FONT_BOLD, FONT_LARGE

def _ask_node_type(parent):
    """Asks user if they want to add a Depot or Customer."""
    win = tk.Toplevel(parent)
import tkinter as tk
from tkinter import messagebox
from ui.theme import SURFACE, FG, ACCENT, BTN_WARN, FONT_MAIN, FONT_BOLD, FONT_LARGE

def _ask_node_type(parent):
    """Asks user if they want to add a Depot or Customer."""
    win = tk.Toplevel(parent)
    win.title("Add Node")
    win.configure(bg=SURFACE)
    win.resizable(False, False)
    win.grab_set()
    result = tk.StringVar(value="")

    tk.Label(win, text="What kind of node?", bg=SURFACE, fg=FG,
             font=FONT_MAIN).pack(pady=(12, 6), padx=20)

    btn_frame = tk.Frame(win, bg=SURFACE)
    btn_frame.pack(pady=(0, 12), padx=20)

    def pick(val):
        result.set(val)
        win.destroy()

    tk.Button(btn_frame, text="  Depot  ",  command=lambda: pick("depot"),
              bg="#c62828", fg="white", relief=tk.FLAT, cursor="hand2",
              font=FONT_MAIN, padx=12, pady=6).pack(side=tk.LEFT, padx=6)
    tk.Button(btn_frame, text="Customer", command=lambda: pick("customer"),
              bg="#1565c0", fg="white", relief=tk.FLAT, cursor="hand2",
              font=FONT_MAIN, padx=12, pady=6).pack(side=tk.LEFT, padx=6)
    tk.Button(btn_frame, text="Cancel",   command=lambda: pick(""),
              bg="#444444", fg=FG, relief=tk.FLAT, cursor="hand2",
              font=FONT_MAIN, padx=12, pady=6).pack(side=tk.LEFT, padx=6)

    win.wait_window()
    return result.get() or None

def _ask_node_properties(parent, node_type):
    """Returns (demand, tw_earliest, tw_latest, service_time) or None if cancelled."""
    win = tk.Toplevel(parent)
    win.title(f"Configure {node_type.capitalize()}")
    win.configure(bg=SURFACE)
    win.resizable(False, False)
    win.grab_set()

    result = []
    tk.Label(win, text=f"Properties for {node_type}:", bg=SURFACE, fg=FG,
             font=FONT_BOLD).grid(row=0, column=0, columnspan=2, pady=10, padx=20)

   
    def add_row(parent, label, row, default):
        tk.Label(parent, text=label, bg=SURFACE, fg=FG, font=FONT_MAIN).grid(row=row, column=0, padx=20, pady=5, sticky="e")
        ent = tk.Entry(parent, bg="#3a3a3a", fg=FG, insertbackground=FG, relief=tk.FLAT, width=10)
        ent.insert(0, default)
        ent.grid(row=row, column=1, padx=20, pady=5, sticky="w")
        return ent

    demand_entry = add_row(win, "Demand/Weight:", 1, "10" if node_type == "customer" else "0")

    def confirm():
        try:
            d = int(demand_entry.get())
            te = 0.0
            tl = 1000.0
            service_time = 5.0 if node_type == "customer" else 0.0
            result.extend([d, te, tl, service_time])
            win.destroy()
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid number.")

    btn_frame = tk.Frame(win, bg=SURFACE)
    btn_frame.grid(row=2, column=0, columnspan=2, pady=15)
    tk.Button(btn_frame, text="  OK  ", command=confirm, bg="#2e7d32", fg="white", relief=tk.FLAT, font=FONT_MAIN, padx=12, pady=6, cursor="hand2").pack(side=tk.LEFT, padx=10)
    tk.Button(btn_frame, text="Cancel", command=win.destroy, bg="#444444", fg=FG, relief=tk.FLAT, font=FONT_MAIN, padx=12, pady=6, cursor="hand2").pack(side=tk.LEFT, padx=10)

    win.wait_window()
    return tuple(result) if result else None

def _ask_remove_node(parent, node_ids):
    """Show a listbox to pick which node to delete."""
    if not node_ids:
        messagebox.showinfo("Nothing to remove", "No nodes placed yet.")
        return None

    win = tk.Toplevel(parent)
    win.title("Remove Node")
    win.configure(bg=SURFACE)
    win.resizable(False, False)
    win.grab_set()
    result = tk.StringVar(value="")

    tk.Label(win, text="Select a node to remove:", bg=SURFACE, fg=FG, font=FONT_MAIN).pack(pady=(10, 4), padx=16)
    lb_frame = tk.Frame(win, bg=SURFACE)
    lb_frame.pack(padx=16, fill=tk.BOTH, expand=True)

    lb = tk.Listbox(lb_frame, bg="#3a3a3a", fg=FG, selectbackground=ACCENT, font=FONT_MAIN, height=min(12, len(node_ids)))
    lb.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    sb = tk.Scrollbar(lb_frame, command=lb.yview)
    sb.pack(side=tk.RIGHT, fill=tk.Y)
    lb.configure(yscrollcommand=sb.set)

    for nid in sorted(node_ids):
        lb.insert(tk.END, nid)

    def confirm():
        sel = lb.curselection()
        if sel: result.set(lb.get(sel[0]))
        win.destroy()

    btn_frame = tk.Frame(win, bg=SURFACE)
    btn_frame.pack(pady=10, padx=16)
    tk.Button(btn_frame, text="Remove", command=confirm, bg=BTN_WARN, fg="white", relief=tk.FLAT, cursor="hand2", font=FONT_MAIN, padx=12, pady=6).pack(side=tk.LEFT, padx=6)
    tk.Button(btn_frame, text="Cancel", command=win.destroy, bg="#444444", fg=FG, relief=tk.FLAT, cursor="hand2", font=FONT_MAIN, padx=12, pady=6).pack(side=tk.LEFT, padx=6)

    win.wait_window()
    return result.get() or None
