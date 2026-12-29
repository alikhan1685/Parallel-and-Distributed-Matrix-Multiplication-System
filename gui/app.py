import math
import re
import subprocess
import threading
from datetime import datetime
from pathlib import Path
import tkinter.messagebox as messagebox

import customtkinter as ctk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ============================================================
# MATRIXLAB — dark infrastructure-dashboard inspired interface
# ============================================================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

BASE_DIR = Path(__file__).resolve().parent.parent
BIN_DIR = BASE_DIR / "bin"

EXECUTABLES = {
    "Sequential": BIN_DIR / "gui_sequential.exe",
    "OpenMP": BIN_DIR / "gui_parallel.exe",
    "MPI": BIN_DIR / "gui_distributed.exe",
}

COLORS = {
    "bg": "#171719",
    "panel": "#202024",
    "panel2": "#25252A",
    "panel3": "#2B2B30",
    "border": "#303036",
    "text": "#F4F4F5",
    "muted": "#A1A1AA",
    "purple": "#8961E9",
    "teal": "#55B9AA",
    "coral": "#E87968",
    "yellow": "#F1D36D",
    "blue": "#79BFE8",
    "green": "#55B98C",
    "red": "#E87968",
}


class MatrixLab(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("MatrixLab | Parallel & Distributed Computing")
        self.geometry("1500x960")
        self.minsize(1180, 780)
        self.configure(fg_color=COLORS["bg"])

        self.busy = False
        self.chart_canvas = None
        self.donut_canvas = None
        self.last_results = None
        self.last_matrices = None

        self.mode = ctk.StringVar(value="Sequential")
        self.threads = ctk.StringVar(value="4")
        self.processes = ctk.StringVar(value="4")
        self.rows_a = ctk.StringVar(value="2")
        self.cols_a = ctk.StringVar(value="3")
        self.rows_b = ctk.StringVar(value="3")
        self.cols_b = ctk.StringVar(value="2")

        self.build_dashboard()
        self.log_event("Dashboard initialized", "SUCCESS")
        self.log_event("Sequential, OpenMP and MPI backends configured", "INFO")

    # ------------------------- UI helpers -------------------------

    def card(self, parent, title, subtitle=None, **grid_args):
        frame = ctk.CTkFrame(
            parent, fg_color=COLORS["panel"], corner_radius=17,
            border_width=1, border_color=COLORS["border"]
        )
        frame.grid(**grid_args)
        head = ctk.CTkFrame(frame, fg_color="transparent")
        head.pack(fill="x", padx=17, pady=(14, 0))
        ctk.CTkLabel(
            head, text=title, text_color=COLORS["text"],
            font=("Segoe UI", 15, "bold")
        ).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(
                head, text=subtitle, text_color=COLORS["muted"],
                font=("Segoe UI", 11)
            ).pack(anchor="w", pady=(3, 0))
        body = ctk.CTkFrame(frame, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=17, pady=12)
        return frame, body

    def small_label(self, parent, text):
        return ctk.CTkLabel(
            parent, text=text, text_color=COLORS["muted"],
            font=("Segoe UI", 10)
        )

    def metric_tile(self, parent, title, value_var, accent, note=""):
        tile = ctk.CTkFrame(
            parent, fg_color=COLORS["panel2"], corner_radius=13
        )
        ctk.CTkLabel(
            tile, text=title, text_color=COLORS["muted"],
            font=("Segoe UI", 10)
        ).pack(anchor="w", padx=12, pady=(11, 2))
        ctk.CTkLabel(
            tile, textvariable=value_var, text_color=COLORS["text"],
            font=("Segoe UI", 22, "bold")
        ).pack(anchor="w", padx=12)
        if note:
            ctk.CTkLabel(
                tile, text=note, text_color=accent,
                font=("Segoe UI", 9)
            ).pack(anchor="w", padx=12, pady=(0, 9))
        else:
            ctk.CTkFrame(tile, height=8, fg_color="transparent").pack()
        return tile

    def make_entry(self, parent, label, variable, width=65):
        wrap = ctk.CTkFrame(parent, fg_color="transparent")
        self.small_label(wrap, label).pack(anchor="w", pady=(0, 4))
        ctk.CTkEntry(
            wrap, textvariable=variable, width=width, height=32,
            fg_color=COLORS["panel3"], border_color=COLORS["border"],
            text_color=COLORS["text"], corner_radius=8
        ).pack(fill="x")
        return wrap

    def build_dashboard(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 10))
        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            left, text="MATRIXLAB", text_color=COLORS["purple"],
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            left, text="Parallel Computing Operations",
            text_color=COLORS["text"], font=("Segoe UI", 25, "bold")
        ).pack(anchor="w", pady=(1, 0))
        ctk.CTkLabel(
            left,
            text="Sequential  /  Shared-memory parallelism  /  Distributed execution",
            text_color=COLORS["muted"], font=("Segoe UI", 11)
        ).pack(anchor="w", pady=(2, 0))

        header_right = ctk.CTkFrame(header, fg_color="transparent")
        header_right.pack(side="right")
        self.live_badge = ctk.CTkLabel(
            header_right, text="●  SYSTEM READY",
            text_color=COLORS["teal"], fg_color="#263B38",
            corner_radius=8, padx=12, pady=7,
            font=("Segoe UI", 10, "bold")
        )
        self.live_badge.pack(side="left", padx=5)
        ctk.CTkOptionMenu(
            header_right, values=["Dark", "Light"],
            command=ctk.set_appearance_mode,
            width=95, height=32, fg_color=COLORS["panel2"],
            button_color=COLORS["purple"]
        ).pack(side="left", padx=5)
                # Always-visible execution buttons
        self.top_run_btn = ctk.CTkButton(
            header_right,
            text="▶ RUN SELECTED",
            width=135,
            height=34,
            fg_color=COLORS["purple"],
            hover_color="#7650D1",
            command=self.run_selected
        )
        self.top_run_btn.pack(side="left", padx=5)

        self.top_compare_btn = ctk.CTkButton(
            header_right,
            text="⇄ COMPARE ALL",
            width=135,
            height=34,
            fg_color="#287F78",
            hover_color="#216B65",
            command=self.compare_all
        )
        self.top_compare_btn.pack(side="left", padx=5)

        # Main dashboard grid
        area = ctk.CTkFrame(self, fg_color="transparent")
        area.pack(fill="both", expand=True, padx=15, pady=(3, 15))
        area.grid_columnconfigure(0, weight=11, uniform="col")
        area.grid_columnconfigure(1, weight=15, uniform="col")
        area.grid_columnconfigure(2, weight=11, uniform="col")
        area.grid_rowconfigure(0, weight=10)
        area.grid_rowconfigure(1, weight=11)

        # TOP LEFT: Matrix input
        self.matrix_card, matrix_body = self.card(
            area, "Matrix workspace", "Define input dimensions and values",
            row=0, column=0, sticky="nsew", padx=5, pady=5
        )
        dimrow = ctk.CTkFrame(matrix_body, fg_color="transparent")
        dimrow.pack(fill="x", pady=(0, 10))
        for label, var in [
            ("Rows A", self.rows_a), ("Cols A", self.cols_a),
            ("Rows B", self.rows_b), ("Cols B", self.cols_b)
        ]:
            self.make_entry(dimrow, label, var, 57).pack(
                side="left", expand=True, fill="x", padx=3
            )

        self.small_label(matrix_body, "MATRIX A  ·  VALUES").pack(anchor="w")
        self.input_a = ctk.CTkTextbox(
            matrix_body, height=95, corner_radius=9,
            fg_color="#19191D", border_color=COLORS["border"],
            border_width=1, font=("Consolas", 12)
        )
        self.input_a.pack(fill="x", pady=(4, 10))
        self.input_a.insert("1.0", "1 2 3\n4 5 6")

        self.small_label(matrix_body, "MATRIX B  ·  VALUES").pack(anchor="w")
        self.input_b = ctk.CTkTextbox(
            matrix_body, height=95, corner_radius=9,
            fg_color="#19191D", border_color=COLORS["border"],
            border_width=1, font=("Consolas", 12)
        )
        self.input_b.pack(fill="x", pady=(4, 8))
        self.input_b.insert("1.0", "7 8\n9 10\n11 12")

        ctk.CTkLabel(
            matrix_body, text="Enter row values separated by spaces.",
            text_color=COLORS["muted"], font=("Segoe UI", 9)
        ).pack(anchor="w")

        # TOP CENTER: workload / execution distribution
        self.work_card, work_body = self.card(
            area, "Execution workload", "Execution engine overview",
            row=0, column=1, sticky="nsew", padx=5, pady=5
        )
        top_metrics = ctk.CTkFrame(work_body, fg_color="transparent")
        top_metrics.pack(fill="x")
        for i in range(2):
            top_metrics.grid_columnconfigure(i, weight=1)

        self.status_var = ctk.StringVar(value="Ready")
        self.elapsed_var = ctk.StringVar(value="— ms")
        self.mode_var = ctk.StringVar(value="Not run")
        self.shape_var = ctk.StringVar(value="2 × 3  ·  3 × 2")

        self.metric_tile(
            top_metrics, "SYSTEM STATUS", self.status_var,
            COLORS["teal"], "● backend interface"
        ).grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        self.metric_tile(
            top_metrics, "LAST EXECUTION", self.elapsed_var,
            COLORS["purple"], "measured C++ runtime"
        ).grid(row=0, column=1, sticky="ew", padx=4, pady=4)
        self.metric_tile(
            top_metrics, "ACTIVE MODE", self.mode_var,
            COLORS["yellow"], "selected execution engine"
        ).grid(row=1, column=0, sticky="ew", padx=4, pady=4)
        self.metric_tile(
            top_metrics, "MATRIX SHAPE", self.shape_var,
            COLORS["teal"], "A × B dimensions"
        ).grid(row=1, column=1, sticky="ew", padx=4, pady=4)

        ctk.CTkLabel(
            work_body, text="ENGINE ALLOCATION",
            text_color=COLORS["muted"], font=("Segoe UI", 10, "bold")
        ).pack(anchor="w", pady=(12, 7))
        self.engine_bars = {}
        for name, color in [
            ("Sequential", COLORS["purple"]),
            ("OpenMP", COLORS["teal"]),
            ("MPI", COLORS["coral"])
        ]:
            line = ctk.CTkFrame(work_body, fg_color="transparent")
            line.pack(fill="x", pady=5)
            ctk.CTkLabel(
                line, text=name, width=85, anchor="w",
                text_color=COLORS["text"], font=("Segoe UI", 10)
            ).pack(side="left")
            bar = ctk.CTkProgressBar(
                line, height=8, progress_color=color,
                fg_color=COLORS["panel3"], corner_radius=5
            )
            bar.pack(side="left", fill="x", expand=True, padx=8)
            bar.set({"Sequential": 0.34, "OpenMP": 0.67, "MPI": 0.48}[name])
            self.engine_bars[name] = bar
            ctk.CTkLabel(
                line, text="READY", width=48,
                text_color=COLORS["muted"], font=("Segoe UI", 9)
            ).pack(side="right")

        self.work_note = ctk.CTkLabel(
            work_body,
            text="Awaiting a matrix execution request.",
            fg_color=COLORS["panel2"], corner_radius=9,
            text_color=COLORS["teal"], anchor="w",
            padx=12, pady=10, font=("Segoe UI", 10)
        )
        self.work_note.pack(fill="x", pady=(12, 0))

        # TOP RIGHT: events
        self.events_card, events_body = self.card(
            area, "Realtime alerts & events", "Application event feed",
            row=0, column=2, sticky="nsew", padx=5, pady=5
        )
        self.events = ctk.CTkTextbox(
            events_body, corner_radius=9, fg_color="#19191D",
            border_width=1, border_color=COLORS["border"],
            font=("Segoe UI", 10), wrap="word"
        )
        self.events.pack(fill="both", expand=True)
        self.events.configure(state="disabled")
        self.event_footer = ctk.CTkLabel(
            events_body, text="Last event: just now",
            text_color=COLORS["muted"], font=("Segoe UI", 9)
        )
        self.event_footer.pack(anchor="w", pady=(8, 0))

        # BOTTOM LEFT: matrix preview / heatmap-like table
        self.preview_card, preview_body = self.card(
            area, "Matrix preview", "Input and output overview",
            row=1, column=0, sticky="nsew", padx=5, pady=5
        )
        self.preview_text = ctk.CTkTextbox(
            preview_body, corner_radius=9, fg_color="#19191D",
            border_color=COLORS["border"], border_width=1,
            font=("Consolas", 11)
        )
        self.preview_text.pack(fill="both", expand=True)
        self.preview_text.insert(
            "1.0",
            "MATRIX A\n[ 1   2   3 ]\n[ 4   5   6 ]\n\n"
            "MATRIX B\n[ 7   8 ]\n[ 9  10 ]\n[11  12]\n\n"
            "RESULT C\nRun an execution to display the output."
        )
        self.preview_text.configure(state="disabled")

        # BOTTOM CENTER: performance chart
        self.chart_card, chart_body = self.card(
            area, "Performance comparison",
            "Measured runtime across execution modes",
            row=1, column=1, sticky="nsew", padx=5, pady=5
        )
        self.chart_area = ctk.CTkFrame(
            chart_body, fg_color="#19191D", corner_radius=10
        )
        self.chart_area.pack(fill="both", expand=True)
        ctk.CTkLabel(
            self.chart_area,
            text="Run “Compare all modes” to plot actual execution times.",
            text_color=COLORS["muted"], font=("Segoe UI", 11)
        ).pack(expand=True)

        # BOTTOM RIGHT: configuration and actions
        self.control_card, control_body = self.card(
            area, "Runtime controls", "Configure and launch computation",
            row=1, column=2, sticky="nsew", padx=5, pady=5
        )
        self.small_label(control_body, "EXECUTION MODE").pack(anchor="w")
        self.mode_picker = ctk.CTkSegmentedButton(
            control_body, values=["Sequential", "OpenMP", "MPI"],
            variable=self.mode, height=34,
            selected_color=COLORS["purple"],
            selected_hover_color="#7650D1",
            unselected_color=COLORS["panel3"]
        )
        self.mode_picker.pack(fill="x", pady=(5, 12))

        settings = ctk.CTkFrame(control_body, fg_color="transparent")
        settings.pack(fill="x")
        settings.grid_columnconfigure((0, 1), weight=1)
        self.make_entry(settings, "OPENMP THREADS", self.threads, 70).grid(
            row=0, column=0, sticky="ew", padx=(0, 5)
        )
        self.make_entry(settings, "MPI PROCESSES", self.processes, 70).grid(
            row=0, column=1, sticky="ew", padx=(5, 0)
        )

        self.run_btn = ctk.CTkButton(
            control_body, text="▶  RUN SELECTED MODE",
            height=39, corner_radius=9,
            fg_color=COLORS["purple"], hover_color="#7650D1",
            font=("Segoe UI", 11, "bold"), command=self.run_selected
        )
        self.run_btn.pack(fill="x", pady=(16, 7))

        self.compare_btn = ctk.CTkButton(
            control_body, text="⇄  COMPARE ALL MODES",
            height=39, corner_radius=9,
            fg_color="#287F78", hover_color="#216B65",
            font=("Segoe UI", 11, "bold"), command=self.compare_all
        )
        self.compare_btn.pack(fill="x", pady=5)

        self.clear_btn = ctk.CTkButton(
            control_body, text="CLEAR RESULTS",
            height=33, corner_radius=8,
            fg_color=COLORS["panel3"], hover_color="#3A3A42",
            font=("Segoe UI", 10), command=self.clear_results
        )
        self.clear_btn.pack(fill="x", pady=5)

        self.progress = ctk.CTkProgressBar(
            control_body, height=7, mode="indeterminate",
            progress_color=COLORS["teal"]
        )
        self.progress.pack(fill="x", pady=(12, 4))
        self.progress.set(0)

        ctk.CTkLabel(
            control_body,
            text="C++ backends  ·  Python dashboard",
            text_color=COLORS["muted"], font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(5, 0))

    # ------------------------- Events -------------------------

    def log_event(self, message, level="INFO"):
        stamp = datetime.now().strftime("%H:%M:%S")
        line = f"{stamp}   {level:<7}  {message}\n"
        self.events.configure(state="normal")
        self.events.insert("end", line)
        self.events.see("end")
        self.events.configure(state="disabled")
        self.event_footer.configure(text=f"Last event: {stamp}")

    # ------------------------- Validation -------------------------

    def get_matrices(self):
        try:
            ra = int(self.rows_a.get())
            ca = int(self.cols_a.get())
            rb = int(self.rows_b.get())
            cb = int(self.cols_b.get())
        except ValueError:
            raise ValueError("Matrix dimensions must be whole numbers.")

        if any(x < 1 or x > 1000 for x in (ra, ca, rb, cb)):
            raise ValueError("Each matrix dimension must be between 1 and 1000.")
        if ca != rb:
            raise ValueError("Columns of Matrix A must equal rows of Matrix B.")

        try:
            av = [float(x) for x in self.input_a.get("1.0", "end").split()]
            bv = [float(x) for x in self.input_b.get("1.0", "end").split()]
        except ValueError:
            raise ValueError("Matrix entries must be valid numeric values.")

        if len(av) != ra * ca:
            raise ValueError(f"Matrix A needs exactly {ra * ca} values.")
        if len(bv) != rb * cb:
            raise ValueError(f"Matrix B needs exactly {rb * cb} values.")
        if not all(math.isfinite(x) for x in av + bv):
            raise ValueError("Matrix values must be finite numbers.")

        A = [av[i * ca:(i + 1) * ca] for i in range(ra)]
        B = [bv[i * cb:(i + 1) * cb] for i in range(rb)]
        return ra, ca, rb, cb, av, bv, A, B

    # ------------------------- Backend execution -------------------------

    def run_backend(self, mode, data):
        ra, ca, rb, cb, av, bv = data[:6]
        exe = EXECUTABLES[mode]
        if not exe.exists():
            raise FileNotFoundError(f"Missing backend executable:\n{exe}")

        dimensions = f"{ra} {ca} {rb} {cb}"

        if mode == "OpenMP":
            try:
                count = int(self.threads.get())
            except ValueError:
                raise ValueError("OpenMP thread count must be an integer.")
            if not 1 <= count <= 256:
                raise ValueError("OpenMP thread count must be between 1 and 256.")
            first_line = f"{dimensions} {count}"
            command = [str(exe)]
        elif mode == "MPI":
            try:
                count = int(self.processes.get())
            except ValueError:
                raise ValueError("MPI process count must be an integer.")
            if not 1 <= count <= 256:
                raise ValueError("MPI process count must be between 1 and 256.")
            first_line = dimensions
            command = ["mpiexec", "-n", str(count), str(exe)]
        else:
            first_line = dimensions
            command = [str(exe)]

        payload = (
            first_line + "\n"
            + " ".join(map(str, av)) + "\n"
            + " ".join(map(str, bv)) + "\n"
        )

        completed = subprocess.run(
            command, input=payload, capture_output=True,
            text=True, cwd=str(BASE_DIR), timeout=180
        )
        if completed.returncode != 0:
            raise RuntimeError(
                completed.stderr.strip() or completed.stdout.strip()
                or f"{mode} backend returned exit code {completed.returncode}."
            )

        match = re.search(r"TIME\s+([0-9.eE+-]+)", completed.stdout)
        if not match:
            raise RuntimeError("Could not read TIME from backend output.")

        elapsed = float(match.group(1))
        if "RESULT" not in completed.stdout:
            raise RuntimeError("Backend did not return a RESULT matrix.")

        result_values = [
            float(x) for x in completed.stdout.split("RESULT", 1)[1].split()
        ]
        expected = ra * cb
        if len(result_values) != expected:
            raise RuntimeError(
                f"Expected {expected} result values, received {len(result_values)}."
            )
        C = [result_values[i * cb:(i + 1) * cb] for i in range(ra)]
        return elapsed, C

    # ------------------------- Threaded actions -------------------------

    def start_job(self, worker, success_callback):
        if self.busy:
            return
        self.busy = True
        self.status_var.set("Running")
        self.live_badge.configure(
            text="●  COMPUTING", text_color=COLORS["yellow"],
            fg_color="#403923"
        )
        self.run_btn.configure(state="disabled")
        self.compare_btn.configure(state="disabled")
        self.top_run_btn.configure(state="disabled")
        self.top_compare_btn.configure(state="disabled")
        self.progress.start()
        self.log_event("Execution request started", "RUN")

        def work():
            try:
                result = worker()
                self.after(0, lambda: self.finish_job(result, success_callback))
            except Exception as exc:
                error_text = str(exc)
                self.after(0, lambda: self.fail_job(error_text))

        threading.Thread(target=work, daemon=True).start()

    def finish_job(self, result, callback):
        self.progress.stop()
        self.progress.set(0)
        self.busy = False
        self.run_btn.configure(state="normal")
        self.compare_btn.configure(state="normal")
        self.top_run_btn.configure(state="normal")
        self.top_compare_btn.configure(state="normal")
        self.live_badge.configure(
            text="●  LIVE", text_color=COLORS["teal"],
            fg_color="#263B38"
        )
        callback(result)

    def fail_job(self, error):
        self.progress.stop()
        self.progress.set(0)
        self.busy = False
        self.run_btn.configure(state="normal")
        self.compare_btn.configure(state="normal")
        self.status_var.set("Error")
        self.live_badge.configure(
            text="●  ATTENTION", text_color=COLORS["coral"],
            fg_color="#432B2A"
        )
        self.log_event(error.replace("\n", " ")[:180], "ERROR")
        messagebox.showerror("Execution error", error)

    # ------------------------- Run selected -------------------------

    def run_selected(self):
        try:
            data = self.get_matrices()
            mode = self.mode.get()
        except Exception as exc:
            messagebox.showerror("Input error", str(exc))
            return

        def worker():
            elapsed, C = self.run_backend(mode, data)
            return mode, elapsed, C, data

        self.start_job(worker, self.selected_done)

    def selected_done(self, result):
        mode, elapsed, C, data = result
        self.status_var.set("Completed")
        self.elapsed_var.set(f"{elapsed:.4f} ms")
        self.mode_var.set(mode)
        self.shape_var.set(f"{data[0]}×{data[1]}  ·  {data[2]}×{data[3]}")
        self.work_note.configure(
            text=f"{mode} completed successfully  ·  result matrix received",
            text_color=COLORS["teal"]
        )
        self.log_event(f"{mode} completed in {elapsed:.6f} ms", "SUCCESS")
        self.show_preview(data[6], data[7], C)
        self.update_engine_bars(mode)
        self.last_results = None

    # ------------------------- Compare all -------------------------

    def compare_all(self):
        try:
            data = self.get_matrices()
        except Exception as exc:
            messagebox.showerror("Input error", str(exc))
            return

        def worker():
            results = {}
            matrices = {}
            for mode in ("Sequential", "OpenMP", "MPI"):
                elapsed, C = self.run_backend(mode, data)
                results[mode] = elapsed
                matrices[mode] = C
            return results, matrices, data

        self.start_job(worker, self.comparison_done)

    def comparison_done(self, result):
        results, matrices, data = result
        fastest = min(results, key=results.get)
        self.last_results = results
        self.last_matrices = matrices

        self.status_var.set("Comparison complete")
        self.elapsed_var.set(f"{results[fastest]:.4f} ms")
        self.mode_var.set(fastest)
        self.shape_var.set(f"{data[0]}×{data[1]}  ·  {data[2]}×{data[3]}")
        self.work_note.configure(
            text=f"Fastest: {fastest}  ·  {results[fastest]:.6f} ms",
            text_color=COLORS["teal"]
        )

        for mode, elapsed in results.items():
            self.log_event(f"{mode}: {elapsed:.6f} ms", "RESULT")
        self.log_event(f"Fastest mode: {fastest}", "SUCCESS")

        self.show_preview(data[6], data[7], matrices[fastest])
        self.draw_comparison(results)
        self.update_engine_bars(fastest)

    # ------------------------- Display -------------------------

    def show_preview(self, A, B, C):
        def matrix_text(M):
            return "\n".join(
                "[ " + "   ".join(f"{v:8.3f}" for v in row[:12]) + " ]"
                for row in M[:12]
            )

        text = (
            "MATRIX A\n" + matrix_text(A)
            + "\n\nMATRIX B\n" + matrix_text(B)
            + "\n\nRESULT C\n" + matrix_text(C)
        )
        if len(A) > 12 or len(B) > 12 or len(C) > 12:
            text += "\n\nPreview limited to first 12 rows."
        self.preview_text.configure(state="normal")
        self.preview_text.delete("1.0", "end")
        self.preview_text.insert("1.0", text)
        self.preview_text.configure(state="disabled")

    def update_engine_bars(self, fastest):
        values = {"Sequential": 0.35, "OpenMP": 0.65, "MPI": 0.5}
        values[fastest] = 1.0
        for mode, bar in self.engine_bars.items():
            bar.set(values[mode])

    # ------------------------- Chart -------------------------

    def draw_comparison(self, results):
        for widget in self.chart_area.winfo_children():
            widget.destroy()

        fig = Figure(figsize=(7.0, 3.5), dpi=100, facecolor="#19191D")
        ax = fig.add_subplot(111)
        ax.set_facecolor("#19191D")

        modes = list(results.keys())
        times = [results[m] for m in modes]
        palette = [COLORS["purple"], COLORS["teal"], COLORS["coral"]]
        bars = ax.bar(modes, times, color=palette, width=0.55)

        ax.set_title("Measured execution time", color=COLORS["text"], pad=13)
        ax.set_ylabel("Milliseconds", color=COLORS["muted"])
        ax.tick_params(axis="x", colors=COLORS["muted"])
        ax.tick_params(axis="y", colors=COLORS["muted"])
        ax.grid(axis="y", color="#3B3B42", linestyle="--", alpha=0.45)
        ax.set_axisbelow(True)
        for spine in ax.spines.values():
            spine.set_color(COLORS["border"])
        ax.bar_label(
            bars, labels=[f"{v:.4f} ms" for v in times],
            padding=4, color=COLORS["text"], fontsize=9
        )
        fig.tight_layout()

        self.chart_canvas = FigureCanvasTkAgg(fig, master=self.chart_area)
        self.chart_canvas.draw()
        self.chart_canvas.get_tk_widget().pack(
            fill="both", expand=True, padx=5, pady=5
        )

    # ------------------------- Clear -------------------------

    def clear_results(self):
        if self.busy:
            return
        self.status_var.set("Ready")
        self.elapsed_var.set("— ms")
        self.mode_var.set("Not run")
        self.work_note.configure(
            text="Awaiting a matrix execution request.",
            text_color=COLORS["teal"]
        )
        self.last_results = None
        for widget in self.chart_area.winfo_children():
            widget.destroy()
        ctk.CTkLabel(
            self.chart_area,
            text="Run “Compare all modes” to plot actual execution times.",
            text_color=COLORS["muted"]
        ).pack(expand=True)
        self.log_event("Result panels cleared", "INFO")


if __name__ == "__main__":
    app = MatrixLab()
    app.mainloop()
