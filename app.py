from __future__ import annotations

from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np

from can_guard.audit import HashChainAuditLog
from can_guard.pipeline import train_synthetic_project
from can_guard.response import SafetyResponseEngine


BACKGROUND = "#111827"
PANEL = "#1f2937"
TEXT = "#f3f4f6"
MUTED = "#9ca3af"
BLUE = "#60a5fa"
GREEN = "#34d399"
AMBER = "#fbbf24"
RED = "#f87171"


class CANGuardApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("CAN-Guard Advanced | Autonomous Vehicle Security Testbed")
        self.root.geometry("1220x790")
        self.root.minsize(1040, 680)
        self.root.configure(bg=BACKGROUND)

        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.stop_event = threading.Event()
        self.bundle: dict[str, object] | None = None
        self.engine = SafetyResponseEngine()
        self.current_delay = 0.05
        self.total = 0
        self.alerts = 0
        self.unknowns = 0

        self._style()
        self._build()
        self.root.after(100, self._poll_events)
        self.root.after(250, self._start_training)

    def _style(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=BACKGROUND)
        style.configure("TNotebook", background=BACKGROUND, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background=PANEL,
            foreground=TEXT,
            padding=(18, 9),
        )
        style.map("TNotebook.Tab", background=[("selected", "#374151")])
        style.configure(
            "Treeview",
            background="#0b1220",
            fieldbackground="#0b1220",
            foreground=TEXT,
            rowheight=27,
            borderwidth=0,
        )
        style.configure("Treeview.Heading", background="#374151", foreground=TEXT)
        style.map("Treeview", background=[("selected", "#334155")])
        style.configure("TCombobox", fieldbackground="#374151", foreground="#111827")

    def _build(self) -> None:
        header = tk.Frame(self.root, bg=BACKGROUND)
        header.pack(fill="x", padx=20, pady=(16, 8))
        tk.Label(
            header,
            text="CAN-GUARD ADVANCED",
            bg=BACKGROUND,
            fg=BLUE,
            font=("Segoe UI", 20, "bold"),
        ).pack(side="left")
        tk.Label(
            header,
            text="Hybrid detection • explainable alerts • simulated safety response",
            bg=BACKGROUND,
            fg=MUTED,
            font=("Segoe UI", 10),
        ).pack(side="left", padx=16, pady=(8, 0))
        self.training_status = tk.Label(
            header,
            text="Preparing research testbed…",
            bg=BACKGROUND,
            fg=AMBER,
            font=("Segoe UI", 10, "bold"),
        )
        self.training_status.pack(side="right")

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=(0, 18))
        self.live_tab = ttk.Frame(self.notebook)
        self.evaluation_tab = ttk.Frame(self.notebook)
        self.research_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.live_tab, text="Live Monitor")
        self.notebook.add(self.evaluation_tab, text="Evaluation")
        self.notebook.add(self.research_tab, text="Research Basis")
        self._build_live()
        self._build_evaluation()
        self._build_research()

    def _build_live(self) -> None:
        controls = tk.Frame(self.live_tab, bg=PANEL)
        controls.pack(fill="x", pady=(10, 8))
        self.start_button = tk.Button(
            controls,
            text="▶ START SIMULATION",
            command=self._start_simulation,
            state="disabled",
            bg=BLUE,
            fg="#111827",
            activebackground="#93c5fd",
            relief="flat",
            padx=18,
            pady=9,
            font=("Segoe UI", 10, "bold"),
        )
        self.start_button.pack(side="left", padx=10, pady=9)
        self.stop_button = tk.Button(
            controls,
            text="■ STOP",
            command=self._stop_simulation,
            state="disabled",
            bg=RED,
            fg="#111827",
            relief="flat",
            padx=14,
            pady=9,
            font=("Segoe UI", 10, "bold"),
        )
        self.stop_button.pack(side="left", pady=9)

        tk.Label(controls, text="Speed:", bg=PANEL, fg=TEXT).pack(side="left", padx=(22, 6))
        self.speed = tk.StringVar(value="Fast (0.05 s)")
        ttk.Combobox(
            controls,
            textvariable=self.speed,
            values=("Fast (0.05 s)", "Medium (0.15 s)", "Slow (0.35 s)"),
            state="readonly",
            width=16,
        ).pack(side="left")
        self.live_status = tk.Label(
            controls,
            text="STATE: INITIALIZING",
            bg=PANEL,
            fg=AMBER,
            font=("Segoe UI", 11, "bold"),
        )
        self.live_status.pack(side="right", padx=16)

        stats = tk.Frame(self.live_tab, bg=BACKGROUND)
        stats.pack(fill="x", pady=4)
        self.total_label = self._stat_card(stats, "MESSAGES", "0", BLUE)
        self.alert_label = self._stat_card(stats, "ALERTS", "0", RED)
        self.unknown_label = self._stat_card(stats, "UNKNOWN", "0", AMBER)
        self.accuracy_label = self._stat_card(stats, "OFFLINE ACCURACY", "—", GREEN)

        self.alert_panel = tk.Label(
            self.live_tab,
            text="No active threat",
            bg="#0b1220",
            fg=MUTED,
            anchor="w",
            justify="left",
            padx=14,
            pady=10,
            font=("Segoe UI", 10, "bold"),
        )
        self.alert_panel.pack(fill="x", pady=7)

        columns = ("index", "can_id", "truth", "prediction", "severity", "state", "action")
        self.tree = ttk.Treeview(self.live_tab, columns=columns, show="headings")
        headings = {
            "index": "#",
            "can_id": "CAN ID",
            "truth": "Ground truth",
            "prediction": "Prediction",
            "severity": "Severity",
            "state": "Safety state",
            "action": "Simulated response",
        }
        widths = {
            "index": 55,
            "can_id": 85,
            "truth": 105,
            "prediction": 105,
            "severity": 75,
            "state": 150,
            "action": 330,
        }
        for column in columns:
            self.tree.heading(column, text=headings[column])
            self.tree.column(column, width=widths[column], anchor="w")
        self.tree.tag_configure("normal", foreground=GREEN)
        self.tree.tag_configure("attack", foreground=RED)
        self.tree.tag_configure("unknown", foreground=AMBER)
        self.tree.pack(fill="both", expand=True, pady=(0, 6))

    def _stat_card(self, parent: tk.Widget, title: str, value: str, color: str) -> tk.Label:
        card = tk.Frame(parent, bg=PANEL, padx=14, pady=8)
        card.pack(side="left", fill="x", expand=True, padx=4)
        tk.Label(card, text=title, bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack()
        label = tk.Label(card, text=value, bg=PANEL, fg=color, font=("Segoe UI", 16, "bold"))
        label.pack()
        return label

    def _build_evaluation(self) -> None:
        self.metrics_text = tk.Text(
            self.evaluation_tab,
            height=7,
            bg="#0b1220",
            fg=TEXT,
            relief="flat",
            font=("Consolas", 10),
            padx=14,
            pady=12,
        )
        self.metrics_text.pack(fill="x", pady=(10, 8))
        self.metrics_text.insert("end", "Training and evaluating on an unseen stream…")
        self.metrics_text.configure(state="disabled")
        self.chart_holder = tk.Frame(self.evaluation_tab, bg=BACKGROUND)
        self.chart_holder.pack(fill="both", expand=True)

    def _build_research(self) -> None:
        text = tk.Text(
            self.research_tab,
            bg="#0b1220",
            fg=TEXT,
            relief="flat",
            wrap="word",
            font=("Segoe UI", 10),
            padx=18,
            pady=14,
        )
        text.pack(fill="both", expand=True, pady=(10, 0))
        text.insert(
            "end",
            """WHY THIS ARCHITECTURE

1. Temporal windows and compact models
2025–2026 research shows that small CAN models can retain strong performance when timing,
identifier and payload structure are represented carefully. This project uses 23 lightweight
streaming features instead of a GPU-heavy image/CNN pipeline.

2. Known + unknown attacks
Random Forest classifies known attacks. Isolation Forest is trained only on NORMAL traffic
and can flag behavior that the classifier does not confidently recognize.

3. Explainable alert
Every alert includes the strongest deviations from the learned normal baseline. It is a
lightweight substitute for SHAP on this laptop.

4. Response, not detection only
The policy maps an alert to rate limiting, quarantine, sensor cross-checking, fallback control,
or a controlled safe-stop request. All actions are SIMULATED.

IMPORTANT LIMITATION
The bundled generator is a reproducible demonstration testbed. High synthetic accuracy is not
proof of real-vehicle safety. Use the CSV adapter with Car-Hacking/CICIoV/SynCAN data and test
on a separate vehicle/capture before making a research claim.

RECENT SOURCES
• TinyCNNCANNet, IEEE Access (2026), DOI 10.1109/ACCESS.2026.3654521
• CANET-33K lightweight CNN (2025), DOI 10.1109/ISC266238.2025.11293305
• Real-time Isolation Forest + vcan0 simulation (2025),
  DOI 10.1109/SENNET64220.2025.11135991
• Autoencoder + statistical CAN features (2025),
  DOI 10.1109/EECSI67060.2025.11290550
• NAVDEF detection and mitigation (2025), DOI 10.1109/SSITCON66133.2025.11342225
""",
        )
        text.configure(state="disabled")

    def _start_training(self) -> None:
        threading.Thread(target=self._training_worker, daemon=True).start()

    def _training_worker(self) -> None:
        try:
            bundle = train_synthetic_project(Path("artifacts"), seed=42)
            self.events.put(("ready", bundle))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def _show_evaluation(self, bundle: dict[str, object]) -> None:
        metrics = bundle["metrics"]
        detector = bundle["detector"]
        report = (
            f"Unseen test samples : {metrics['samples']}\n"
            f"Accuracy            : {metrics['accuracy'] * 100:.2f}%\n"
            f"Macro F1            : {metrics['macro_f1'] * 100:.2f}%\n"
            f"False-positive rate : {metrics['false_positive_rate'] * 100:.2f}%\n"
            f"Unknown recall      : {metrics['unknown_recall'] * 100:.2f}%\n"
            f"Model size (approx.): {detector.approximate_size_kb():.1f} KB"
        )
        self.metrics_text.configure(state="normal")
        self.metrics_text.delete("1.0", "end")
        self.metrics_text.insert("end", report)
        self.metrics_text.configure(state="disabled")

        labels = metrics["labels"]
        matrix = np.asarray(metrics["confusion_matrix"])
        importance = detector.feature_importance().head(10).sort_values()
        figure = Figure(figsize=(10.5, 4.6), dpi=100, facecolor=BACKGROUND)
        left = figure.add_subplot(121)
        right = figure.add_subplot(122)
        left.imshow(matrix, cmap="Blues")
        left.set_title("Confusion matrix", color=TEXT)
        left.set_xlabel("Predicted", color=TEXT)
        left.set_ylabel("Actual", color=TEXT)
        left.set_xticks(range(len(labels)), labels, rotation=35, ha="right")
        left.set_yticks(range(len(labels)), labels)
        for axis in (left, right):
            axis.set_facecolor("#f9fafb")
        for row_index in range(matrix.shape[0]):
            for column_index in range(matrix.shape[1]):
                left.text(column_index, row_index, str(matrix[row_index, column_index]), ha="center")
        right.barh(importance.index, importance.values, color="#2a9d8f")
        right.set_title("Top lightweight features", color=TEXT)
        right.set_xlabel("Importance", color=TEXT)
        figure.tight_layout()
        canvas = FigureCanvasTkAgg(figure, master=self.chart_holder)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _start_simulation(self) -> None:
        if self.bundle is None:
            return
        self.stop_event.clear()
        self.engine.reset()
        delays = {"Fast (0.05 s)": 0.05, "Medium (0.15 s)": 0.15, "Slow (0.35 s)": 0.35}
        self.current_delay = delays[self.speed.get()]
        self.total = self.alerts = self.unknowns = 0
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.live_status.configure(text="STATE: LIVE", fg=GREEN)
        threading.Thread(target=self._simulation_worker, daemon=True).start()

    def _stop_simulation(self) -> None:
        self.stop_event.set()
        self.stop_button.configure(state="disabled")
        self.start_button.configure(state="normal")
        self.live_status.configure(text="STATE: STOPPED", fg=AMBER)

    def _simulation_worker(self) -> None:
        assert self.bundle is not None
        detector = self.bundle["detector"]
        x_test = self.bundle["x_test"]
        y_test = self.bundle["y_test"]
        raw = self.bundle["test_raw"]
        audit = HashChainAuditLog(Path("artifacts") / "live_audit.jsonl")
        limit = min(560, len(x_test))

        for position in range(limit):
            if self.stop_event.is_set():
                break
            result = detector.predict_one(x_test.iloc[position])
            decision = self.engine.decide(result)
            event = {
                "position": position,
                "can_id": int(raw.iloc[position]["can_id"]),
                "truth": str(y_test.iloc[position]),
                "result": result,
                "decision": decision,
            }
            if result.prediction != "NORMAL":
                audit.append(
                    {
                        "message_index": position,
                        "can_id": f"0x{event['can_id']:03X}",
                        "truth": event["truth"],
                        "detection": result.to_dict(),
                        "response": decision.__dict__,
                    }
                )
            self.events.put(("stream", event))
            self.stop_event.wait(self.current_delay)
        self.events.put(("simulation_done", None))

    def _handle_stream(self, event: dict[str, object]) -> None:
        result = event["result"]
        decision = event["decision"]
        self.total += 1
        if result.prediction != "NORMAL":
            self.alerts += 1
        if result.prediction == "UNKNOWN":
            self.unknowns += 1
        self.total_label.configure(text=str(self.total))
        self.alert_label.configure(text=str(self.alerts))
        self.unknown_label.configure(text=str(self.unknowns))
        self.live_status.configure(
            text=f"STATE: {decision.state}",
            fg=RED if decision.state in {"DEGRADED", "SAFE_STOP_REQUESTED"} else GREEN,
        )

        tag = "normal" if result.prediction == "NORMAL" else "unknown" if result.prediction == "UNKNOWN" else "attack"
        self.tree.insert(
            "",
            "end",
            values=(
                event["position"],
                f"0x{event['can_id']:03X}",
                event["truth"],
                result.prediction,
                f"{result.severity:.2f}",
                decision.state,
                decision.action,
            ),
            tags=(tag,),
        )
        children = self.tree.get_children()
        if len(children) > 250:
            self.tree.delete(children[0])
        self.tree.yview_moveto(1.0)

        if result.prediction != "NORMAL":
            why = " • ".join(result.reasons[:2])
            self.alert_panel.configure(
                text=f"⚠ {result.prediction} | {decision.action}\nWhy: {why}",
                fg=RED if result.prediction != "UNKNOWN" else AMBER,
            )

    def _poll_events(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "ready":
                    self.bundle = payload
                    metrics = self.bundle["metrics"]
                    self.training_status.configure(text="Model ready", fg=GREEN)
                    self.live_status.configure(text="STATE: READY", fg=GREEN)
                    self.accuracy_label.configure(text=f"{metrics['accuracy'] * 100:.1f}%")
                    self.start_button.configure(state="normal")
                    self._show_evaluation(self.bundle)
                elif kind == "stream":
                    self._handle_stream(payload)
                elif kind == "simulation_done":
                    self.stop_button.configure(state="disabled")
                    self.start_button.configure(state="normal")
                    if not self.stop_event.is_set():
                        self.live_status.configure(text="STATE: COMPLETE", fg=BLUE)
                elif kind == "error":
                    self.training_status.configure(text="Setup failed", fg=RED)
                    messagebox.showerror("CAN-Guard error", str(payload))
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)


def main() -> None:
    root = tk.Tk()
    CANGuardApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
