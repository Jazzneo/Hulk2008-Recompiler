#!/usr/bin/env python3
"""Native Tk window for hulk2008 Recompiler.

The window is drawn with tkinter; it opens no browser and no socket.  The
backend is the same ``Recompiler`` object used by ``--headless``; a small
poller thread reads its status so slow disk checks never freeze the window.
"""

from __future__ import annotations

import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any, Optional

# Never leave a __pycache__ in the tool folder: a clone that opened the window
# must still pass `Check.sh --assembly`.
sys.dont_write_bytecode = True

APP_NAME = "hulk2008 Recompiler"
TITLE_ID = "534507F1"

BG = "#0b1210"
CARD = "#121c17"
BORDER = "#223329"
TEXT = "#e6f2ea"
MUTED = "#8aa196"
ACCENT = "#5ee07a"
ACCENT_DARK = "#173a24"
DANGER = "#ff7a7a"
DANGER_BG = "#3a1717"
AMBER = "#f0c15a"
LOG_BG = "#070d0a"
LOG_TEXT = "#b9d3c6"

SMALL = ("DejaVu Sans", 9)
BOLD = ("DejaVu Sans", 10, "bold")
H1 = ("DejaVu Sans", 22, "bold")
H2 = ("DejaVu Sans", 13, "bold")
STEP = ("DejaVu Sans", 9, "bold")
MONO = ("DejaVu Sans Mono", 9)


class StatusPoller(threading.Thread):
    """Read app.status() off the UI thread and hand snapshots to the window."""

    def __init__(self, app: Any, output: "queue.Queue[tuple[str, Any]]", stop: threading.Event):
        super().__init__(name="hulk-status-poller", daemon=True)
        self.app = app
        self.output = output
        self.stop = stop

    def run(self) -> None:
        while not self.stop.is_set():
            try:
                self.output.put(("status", self.app.status()))
            except Exception as exc:  # a read must never kill the window
                self.output.put(("error", f"Status check failed: {type(exc).__name__}: {exc}"))
            if self.stop.wait(0.5):
                break


class Window:
    def __init__(self, root: tk.Tk, app: Any):
        self.root = root
        self.app = app
        self.snapshots: "queue.Queue[tuple[str, Any]]" = queue.Queue()
        self.stop = threading.Event()
        self.last_log = ""
        self.cancelling = False
        self.closing = False

        self._build()
        root.protocol("WM_DELETE_WINDOW", self._close)
        root.bind("<F5>", lambda _event: self._recompile())
        root.bind("<F6>", lambda _event: self._play())
        root.bind("<Escape>", lambda _event: self._cancel() if self.app.running else None)
        root.bind("<Control-q>", lambda _event: self._close())
        StatusPoller(app, self.snapshots, self.stop).start()
        root.after(100, self._drain)

    # -- construction ---------------------------------------------------------

    def _build(self) -> None:
        root = self.root
        root.title(APP_NAME)
        root.configure(bg=BG)
        root.minsize(900, 640)

        style = ttk.Style(root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Hulk.Horizontal.TProgressbar",
            troughcolor="#1b2a22",
            background=ACCENT,
            bordercolor=BORDER,
            lightcolor=ACCENT,
            darkcolor=ACCENT,
        )
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        width = min(1100, max(900, screen_w - 80))
        height = min(780, max(640, screen_h - 100))
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - height) // 3)
        root.geometry(f"{width}x{height}+{x}+{y}")

        outer = tk.Frame(root, bg=BG)
        outer.pack(fill="both", expand=True, padx=20, pady=16)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(3, weight=1)

        header = tk.Frame(outer, bg=BG)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        header.columnconfigure(1, weight=1)

        mark = tk.Label(
            header,
            text="H",
            bg=ACCENT,
            fg="#07120a",
            font=("DejaVu Sans", 20, "bold"),
            width=2,
            height=1,
        )
        mark.grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 12))

        title = tk.Frame(header, bg=BG)
        title.grid(row=0, column=1, sticky="w")
        tk.Label(title, text="hulk2008", bg=BG, fg=ACCENT, font=H1).pack(side="left")
        tk.Label(title, text="Recompiler", bg=BG, fg=TEXT, font=H1).pack(side="left", padx=(6, 0))
        tk.Label(
            header,
            text="The Incredible Hulk (2008) · Xbox 360 disc to native Linux",
            bg=BG,
            fg=MUTED,
            font=SMALL,
        ).grid(row=1, column=1, sticky="w")

        badge = tk.Label(
            header,
            text=f"ReXGlue 0.13.0  ·  title {TITLE_ID}",
            bg=CARD,
            fg=MUTED,
            font=SMALL,
            padx=12,
            pady=6,
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        badge.grid(row=0, column=2, rowspan=2, sticky="e")

        self.alert = tk.Frame(outer, bg=DANGER_BG, highlightbackground="#5a2626", highlightthickness=1)
        self.alert.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        self.alert.columnconfigure(0, weight=1)
        self.alert_text = tk.Label(
            self.alert,
            text="",
            bg=DANGER_BG,
            fg="#ffd9d4",
            font=SMALL,
            anchor="w",
            justify="left",
            wraplength=1000,
            padx=12,
            pady=8,
        )
        self.alert_text.grid(row=0, column=0, sticky="ew")
        self.alert.grid_remove()

        cards = tk.Frame(outer, bg=BG)
        cards.grid(row=2, column=0, sticky="ew")
        for column in range(3):
            cards.columnconfigure(column, weight=1, uniform="card")
        self._disc_card(cards)
        self._recompile_card(cards)
        self._play_card(cards)

        log_card = tk.Frame(outer, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        log_card.grid(row=3, column=0, sticky="nsew", pady=(14, 0))
        log_card.columnconfigure(0, weight=1)
        log_card.rowconfigure(1, weight=1)

        log_head = tk.Frame(log_card, bg=CARD)
        log_head.grid(row=0, column=0, columnspan=2, sticky="ew", padx=16, pady=(12, 6))
        log_head.columnconfigure(0, weight=1)
        tk.Label(log_head, text="Build log", bg=CARD, fg=TEXT, font=H2).grid(row=0, column=0, sticky="w")
        self.elapsed = tk.Label(log_head, text="", bg=CARD, fg=MUTED, font=SMALL)
        self.elapsed.grid(row=0, column=1, sticky="e")

        text_frame = tk.Frame(log_card, bg=CARD)
        text_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=16, pady=(0, 14))
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)
        self.log = tk.Text(
            text_frame,
            bg=LOG_BG,
            fg=LOG_TEXT,
            insertbackground=ACCENT,
            selectbackground="#21452f",
            relief="flat",
            bd=0,
            highlightbackground=BORDER,
            highlightthickness=1,
            font=MONO,
            wrap="word",
            height=10,
            padx=10,
            pady=8,
            state="disabled",
        )
        self.log.grid(row=0, column=0, sticky="nsew")
        scrollbar = tk.Scrollbar(
            text_frame,
            orient="vertical",
            command=self.log.yview,
            bg="#1b2a22",
            troughcolor=LOG_BG,
            activebackground="#2f4a3a",
            highlightbackground=CARD,
            highlightcolor=CARD,
            highlightthickness=0,
            bd=0,
            elementborderwidth=0,
            relief="flat",
            width=12,
        )
        scrollbar.grid(row=0, column=1, sticky="ns", padx=(6, 0))
        self.log.configure(yscrollcommand=scrollbar.set)
        self._show_log("The build log appears here.")

        self.footer = tk.Label(
            outer,
            text=(
                "No game data and no saves ship in this folder. The ISO stays where you put it; "
                "everything generated goes to work/. Closing this window does not stop a running game."
            ),
            bg=BG,
            fg="#6f8577",
            font=SMALL,
            anchor="w",
            justify="left",
            wraplength=1060,
        )
        self.footer.grid(row=4, column=0, sticky="ew", pady=(10, 0))
        outer.bind("<Configure>", self._on_resize)

    def _card(self, parent: tk.Frame, column: int, number: int, heading: str) -> tk.Frame:
        card = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.grid(
            row=0,
            column=column,
            sticky="nsew",
            padx=(0 if column == 0 else 8, 0 if column == 2 else 8),
        )
        body = tk.Frame(card, bg=CARD)
        body.pack(fill="both", expand=True, padx=16, pady=14)
        card.bind("<Configure>", lambda event, target=body: self._wrap_card(event, target))
        tk.Label(
            body,
            text=str(number),
            bg=ACCENT_DARK,
            fg=ACCENT,
            font=STEP,
            padx=8,
            pady=3,
        ).pack(anchor="w")
        tk.Label(body, text=heading, bg=CARD, fg=TEXT, font=H2).pack(anchor="w", pady=(8, 0))
        return body

    def _wrap_card(self, event: tk.Event, body: tk.Frame) -> None:
        width = max(140, event.width - 36)
        for child in body.winfo_children():
            if isinstance(child, tk.Label):
                child.configure(wraplength=width)

    def _on_resize(self, event: tk.Event) -> None:
        width = max(300, event.width - 40)
        self.alert_text.configure(wraplength=width)
        self.footer.configure(wraplength=width)

    def _button(self, parent: tk.Widget, text: str, command, primary: bool = False) -> tk.Button:
        if primary:
            colors = dict(
                bg=ACCENT,
                fg="#07120a",
                activebackground="#6ff08a",
                activeforeground="#07120a",
                disabledforeground="#325a3c",
            )
        else:
            colors = dict(
                bg="#1a2820",
                fg=TEXT,
                activebackground="#24382c",
                activeforeground=TEXT,
                disabledforeground="#5b7064",
            )
        return tk.Button(
            parent,
            text=text,
            command=command,
            font=BOLD,
            relief="flat",
            bd=0,
            padx=14,
            pady=7,
            cursor="hand2",
            highlightthickness=0,
            **colors,
        )

    def _disc_card(self, cards: tk.Frame) -> None:
        body = self._card(cards, 0, 1, "Put the disc in")
        self.disc_name = tk.Label(
            body,
            text="Looking for the ISO…",
            bg=CARD,
            fg=TEXT,
            font=BOLD,
            anchor="w",
            justify="left",
            wraplength=290,
        )
        self.disc_name.pack(fill="x", pady=(10, 0))
        self.disc_meta = tk.Label(
            body,
            text="",
            bg=CARD,
            fg=MUTED,
            font=SMALL,
            anchor="w",
            justify="left",
            wraplength=290,
        )
        self.disc_meta.pack(fill="x", pady=(4, 0))
        self.disc_badge = tk.Label(
            body,
            text="Waiting for the disc",
            bg="#2b2414",
            fg="#f0c15a",
            font=SMALL,
            padx=8,
            pady=2,
        )
        self.disc_badge.pack(anchor="w", pady=(10, 0))
        self.iso_folder_note = tk.Label(
            body,
            text="",
            bg=CARD,
            fg=MUTED,
            font=SMALL,
            anchor="w",
            justify="left",
            wraplength=290,
        )
        self.iso_folder_note.pack(fill="x", pady=(6, 0))
        tk.Label(
            body,
            text="Pick the folder that holds the ISO, or drop it in iso/ or next to this folder.",
            bg=CARD,
            fg=MUTED,
            font=SMALL,
            anchor="w",
            justify="left",
            wraplength=290,
        ).pack(side="bottom", fill="x", pady=(12, 0))
        buttons = tk.Frame(body, bg=CARD)
        buttons.pack(side="bottom", fill="x", pady=(12, 0))
        self.choose = self._button(buttons, "Choose folder…", self._choose_folder)
        self.choose.pack(side="left")
        self.rescan = self._button(buttons, "Rescan", self._rescan)
        self.rescan.pack(side="left", padx=(8, 0))

    def _recompile_card(self, cards: tk.Frame) -> None:
        body = self._card(cards, 1, 2, "Recompile")
        self.stage = tk.Label(body, text="Ready.", bg=CARD, fg=TEXT, font=BOLD, anchor="w", justify="left", wraplength=290)
        self.stage.pack(fill="x", pady=(10, 0))
        self.stage_detail = tk.Label(
            body,
            text="First run is about 8–10 minutes.",
            bg=CARD,
            fg=MUTED,
            font=SMALL,
            anchor="w",
            justify="left",
            wraplength=290,
        )
        self.stage_detail.pack(fill="x", pady=(4, 0))
        self.progress = ttk.Progressbar(
            body,
            style="Hulk.Horizontal.TProgressbar",
            mode="determinate",
            maximum=100,
            value=0,
        )
        self.progress.pack(fill="x", pady=(12, 0))
        self.progress_label = tk.Label(body, text="", bg=CARD, fg=MUTED, font=SMALL, anchor="w", justify="left", wraplength=290)
        self.progress_label.pack(fill="x", pady=(4, 0))
        tk.Label(
            body,
            text="The extracted disc and build stay in work/.",
            bg=CARD,
            fg=MUTED,
            font=SMALL,
            anchor="w",
            justify="left",
            wraplength=290,
        ).pack(side="bottom", fill="x", pady=(12, 0))
        buttons = tk.Frame(body, bg=CARD)
        buttons.pack(side="bottom", fill="x", pady=(12, 0))
        self.recompile = self._button(buttons, "Recompile game", self._recompile, primary=True)
        self.recompile.pack(side="left")
        self.cancel = self._button(buttons, "Cancel", self._cancel)
        self.cancel.pack(side="left", padx=(8, 0))
        self.cancel.pack_forget()

    def _play_card(self, cards: tk.Frame) -> None:
        body = self._card(cards, 2, 3, "Play")
        self.play_state = tk.Label(body, text="Recompile first", bg=CARD, fg=TEXT, font=BOLD, anchor="w", justify="left", wraplength=290)
        self.play_state.pack(fill="x", pady=(10, 0))
        self.play_detail = tk.Label(
            body,
            text="The disc has not been extracted and built yet.",
            bg=CARD,
            fg=MUTED,
            font=SMALL,
            anchor="w",
            justify="left",
            wraplength=290,
        )
        self.play_detail.pack(fill="x", pady=(4, 0))
        tk.Label(
            body,
            text="Saves and logs go to work/user/. Closing this window leaves a running game alone.",
            bg=CARD,
            fg=MUTED,
            font=SMALL,
            anchor="w",
            justify="left",
            wraplength=290,
        ).pack(side="bottom", fill="x", pady=(12, 0))
        self.play = self._button(body, "Launch game", self._play, primary=True)
        self.play.pack(side="bottom", anchor="w", pady=(12, 0))

    # -- actions --------------------------------------------------------------

    def _recompile(self) -> None:
        try:
            self.app.start_recompile()
        except Exception as exc:  # includes RecompilerError; show it, do not hide it
            print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
            messagebox.showerror(APP_NAME, str(exc), parent=self.root)
        self._refresh_now()

    def _cancel(self) -> None:
        if not self.app.running:
            return
        self.cancelling = True
        self.cancel.configure(state="disabled")
        try:
            self.app.cancel()
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Cannot cancel: {exc}", parent=self.root)
        self._refresh_now()

    def _play(self) -> None:
        try:
            self.app.start_play()
        except Exception as exc:  # includes RecompilerError; show it, do not hide it
            print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
            messagebox.showerror(APP_NAME, str(exc), parent=self.root)
        self._refresh_now()

    def _rescan(self) -> None:
        try:
            self.app.scan_isos(force=True)
        except Exception as exc:
            print(f"warning: cannot rescan: {exc}", file=sys.stderr)
        self._refresh_now()

    def _choose_folder(self) -> None:
        if self.app.running:
            return
        initial = str(Path.home())
        for candidate in (getattr(self.app, "iso_folder", None), self.app.iso_dir):
            if candidate is not None and Path(candidate).is_dir():
                initial = str(candidate)
                break
        folder = filedialog.askdirectory(
            parent=self.root,
            title="Choose the folder that contains the ISO",
            initialdir=initial,
            mustexist=True,
        )
        if not folder:
            return
        try:
            chosen = self.app.set_iso_folder(folder)
        except Exception as exc:
            print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
            messagebox.showerror(APP_NAME, str(exc), parent=self.root)
            return
        status = self._refresh_now()
        if status is not None and status.get("iso_source") != "chosen":
            extra = (
                "Using the ISO found in the default locations instead."
                if status.get("iso")
                else "Pick the folder that contains the ISO."
            )
            messagebox.showinfo(
                APP_NAME,
                f"No .iso file was found directly in:\n{chosen}\n\n{extra}",
                parent=self.root,
            )

    def _refresh_now(self) -> Optional[dict]:
        try:
            status = self.app.status()
            self._apply(status)
            return status
        except Exception as exc:
            self._alert(f"Status check failed: {type(exc).__name__}: {exc}")
            return None

    # -- rendering ------------------------------------------------------------

    def _drain(self) -> None:
        if self.closing:
            return
        latest = None
        while True:
            try:
                kind, payload = self.snapshots.get_nowait()
            except queue.Empty:
                break
            if kind == "status":
                latest = payload
            else:
                self._alert(str(payload))
        if latest is not None:
            self._apply(latest)
        self.root.after(120, self._drain)

    def _alert(self, message: str) -> None:
        self.alert_text.configure(text=message)
        self.alert.grid()

    def _clear_alert(self) -> None:
        if self.alert.winfo_ismapped():
            self.alert.grid_remove()

    def _show_log(self, text: str) -> None:
        at_bottom = self.log.yview()[1] > 0.999
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.insert("1.0", text)
        self.log.configure(state="disabled")
        if at_bottom:
            self.log.see("end")

    def _apply(self, status: dict) -> None:
        iso = status.get("iso")
        folder = status.get("iso_folder")
        if iso:
            self.disc_name.configure(text=iso["name"])
            self.disc_meta.configure(text=f'{iso["size_label"]} · {iso["path"]}')
            good = bool(iso["supported_name"] and iso["expected_bytes"])
            self.disc_badge.configure(
                text="Supported disc" if good else "Check this ISO",
                bg=ACCENT_DARK if good else DANGER_BG,
                fg=ACCENT if good else DANGER,
            )
        else:
            self.disc_name.configure(text="No ISO found")
            if folder and folder["present"]:
                self.disc_meta.configure(
                    text="No .iso file directly in the chosen folder. Choose another folder, or use iso/."
                )
            elif folder:
                self.disc_meta.configure(
                    text="The chosen folder is not available. Choose it again, or use iso/."
                )
            else:
                self.disc_meta.configure(
                    text="Choose the folder that holds the ISO, or put it in iso/ or next to this folder."
                )
            self.disc_badge.configure(text="Waiting for the disc", bg="#2b2414", fg=AMBER)

        source = status.get("iso_source")
        if folder and not folder["present"]:
            fallback = {"iso": " iso/", "nearby": " the ISO next to this tool"}.get(source or "", "")
            suffix = f" — using{fallback}." if fallback else ""
            self.iso_folder_note.configure(
                text=f'Chosen folder is not available: {folder["path"]}{suffix}',
                fg=DANGER,
            )
        elif folder and source == "chosen":
            self.iso_folder_note.configure(text=f'Chosen folder: {folder["path"]}', fg=MUTED)
        elif folder and source == "iso":
            self.iso_folder_note.configure(
                text="Chosen folder has no .iso — using iso/.", fg=AMBER
            )
        elif folder and source == "nearby":
            self.iso_folder_note.configure(
                text="Chosen folder has no .iso — using the ISO next to this tool.", fg=AMBER
            )
        elif folder:
            self.iso_folder_note.configure(
                text=f'Chosen folder: {folder["path"]} (no .iso found)', fg=AMBER
            )
        else:
            self.iso_folder_note.configure(text="", fg=MUTED)

        game = status["game"]
        build = status["build"]
        play = status["play"]
        error = status.get("error")

        if error:
            self._alert(error)
        else:
            self._clear_alert()

        self.stage.configure(text=status["stage"] or "Ready.", fg=DANGER if error else TEXT)
        if error:
            self.stage_detail.configure(text=error, fg=DANGER)
        elif status.get("detail"):
            self.stage_detail.configure(text=status["detail"], fg=MUTED)
        elif build["present"]:
            self.stage_detail.configure(
                text=f'{build["bytes_label"]} · {build["modules"]} modules · built {build["built_utc"]}',
                fg=MUTED,
            )
        elif game["verified"]:
            self.stage_detail.configure(
                text=f'game data ready: {game["files"]} files · {game["bytes_label"]}',
                fg=MUTED,
            )
        else:
            self.stage_detail.configure(text="First run is about 8–10 minutes.", fg=MUTED)

        progress = status.get("progress")
        running = status["running"]
        if running and not progress:
            if str(self.progress["mode"]) != "indeterminate":
                self.progress.stop()
                self.progress.configure(mode="indeterminate")
                self.progress.start(12)
            self.progress_label.configure(text="Working…")
        else:
            if str(self.progress["mode"]) == "indeterminate":
                self.progress.stop()
                self.progress.configure(mode="determinate")
            value = progress["value"] * 100 if progress else (100 if build["present"] else 0)
            self.progress.configure(value=max(0.0, min(100.0, value)))
            if progress:
                self.progress_label.configure(text=progress["label"])
            elif build["present"]:
                self.progress_label.configure(
                    text=f'{build["bytes_label"]} · {build["modules"]} modules'
                )
            else:
                self.progress_label.configure(text="")

        if status["elapsed"] > 0:
            self.elapsed.configure(text=f'{status["elapsed_label"]} elapsed')
        else:
            self.elapsed.configure(text="")

        self.recompile.configure(
            text="Recompiling…" if running else ("Recompile again" if build["present"] else "Recompile game"),
            state="disabled" if running or not status["can_recompile"] else "normal",
        )
        if running and not self.cancel.winfo_ismapped():
            self.cancel.pack(side="left", padx=(8, 0))
            self.cancel.configure(state="normal")
        elif running:
            self.cancel.configure(state="disabled" if self.cancelling else "normal")
        elif self.cancel.winfo_ismapped():
            self.cancel.pack_forget()
            self.cancelling = False
        self.choose.configure(state="disabled" if running else "normal")
        self.rescan.configure(state="disabled" if running else "normal")

        if play["running"]:
            self.play_state.configure(text=f'Game running — pid {play["pid"]}')
            self.play_detail.configure(
                text=f'{play["seconds"]}s · switch to the game window; this window can stay open.',
                fg=MUTED,
            )
            self.play.configure(text="Game running", state="disabled")
        elif status["can_play"]:
            self.play_state.configure(text="Ready to play.")
            self.play_detail.configure(
                text="Keyboard and controller are handled by SDL. Saves go to work/user/.",
                fg=MUTED,
            )
            self.play.configure(text="Launch game", state="normal")
        elif game["verified"]:
            self.play_state.configure(text="Recompile first.")
            self.play_detail.configure(
                text="The disc is extracted, but no game binary has been built yet.",
                fg=MUTED,
            )
            self.play.configure(text="Launch game", state="disabled")
        else:
            self.play_state.configure(text="Recompile first")
            self.play_detail.configure(
                text="The disc has not been extracted and built yet.",
                fg=MUTED,
            )
            self.play.configure(text="Launch game", state="disabled")

        log = status.get("log", "")
        if log != self.last_log:
            self.last_log = log
            self._show_log(log or "The build log appears here.")

    # -- close ----------------------------------------------------------------

    def _close(self) -> None:
        if self.app.running and not messagebox.askyesno(
            APP_NAME,
            "A recompile is running. Cancel it and quit?",
            parent=self.root,
        ):
            return
        self.closing = True
        self.stop.set()
        if self.app.running:
            self.app.cancel()
        self.root.destroy()


def run(app: Any) -> int:
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        print(f"error: cannot open the native window: {exc}", file=sys.stderr)
        print("Start this from a graphical session, or run ./Recompiler.sh --headless.", file=sys.stderr)
        return 2
    Window(root, app)
    root.mainloop()
    return 0
