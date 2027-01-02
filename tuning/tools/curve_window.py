"""Local pitch-gesture dialog for the project Pi extension. No host or project writes."""

import argparse
import base64
import ctypes as ct
import json
import math
import os
import sys
import tkinter as tk
from collections.abc import Callable
from ctypes import wintypes as wt
from pathlib import Path
from tkinter import messagebox
from typing import final

from tools.host_window import capture_window
from tools.pitch_sketch import MAX_STROKES, Chart, Point, captured_chart, free_chart

BG, PANEL, GRID = "#101620", "#182230", "#2b3b4e"
TEXT, MUTED, ORIGINAL, INK = "#eef2f8", "#abbbce", "#58ded1", "#ffb765"
FONT = "Microsoft YaHei UI"


def clock(seconds: float) -> str:
    minutes, rest = divmod(round(seconds * 100), 6000)
    return f"{minutes}:{rest / 100:05.2f}"


def key_name(pitch: int) -> str:
    name = ("C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B")[pitch % 12]
    return f"{name}{pitch // 12 - 1}"


@final
class SketchWindow:
    def __init__(self, root: tk.Tk, chart: Chart, question: str):
        self.root = root
        self.chart = chart
        self.left, self.top = 55, 52
        self.right, self.bottom = self.left + 1, self.top + 1
        self.strokes: list[list[Point]] = []
        self.redo_stack: list[list[Point]] = []
        self.drawing = False
        self.result: tuple[str, bytes] | None = None
        root.title("Pitch Sketch  ·  SynthV × Pi")
        _ = root.configure(bg=BG)
        width = min(960, root.winfo_screenwidth() - 60)
        height = min(560, root.winfo_screenheight() - 90)
        root.geometry(f"{width}x{height}+{(root.winfo_screenwidth()-width)//2}+{(root.winfo_screenheight()-height)//2}")
        root.minsize(700, 420)
        root.protocol("WM_DELETE_WINDOW", root.destroy)
        _ = root.bind("<Escape>", lambda _: root.destroy())
        _ = root.bind("<Control-Return>", lambda _: self.submit())

        head = tk.Frame(root, bg=BG)
        head.pack(fill="x", padx=20, pady=(15, 3))
        tk.Label(head, text="━━  My sketch", fg=INK, bg=BG, font=(FONT, -14, "bold")).pack(side="right")
        if chart.runs:
            tk.Label(head, text="━━  Original pitch", fg=ORIGINAL, bg=BG, font=(FONT, -14)).pack(side="right", padx=20)
        tk.Label(head, text=chart.title, fg=TEXT, bg=BG, font=(FONT, -18, "bold"), anchor="w").pack(fill="x")
        hint = "Hold the left button to draw the gesture you want. Draw only the words to change."
        if not chart.runs:
            hint = "Left to right is time, higher is higher pitch. Hold the left button to draw; release to start another stroke."
        tk.Label(root, text=question or hint, fg=MUTED, bg=BG, font=(FONT, -14), anchor="w",
                 wraplength=650, justify="left").pack(fill="x", padx=20, pady=(0, 10))

        self.canvas = tk.Canvas(root, height=120, bg=PANEL, highlightthickness=0, cursor="crosshair")
        self.canvas.pack(fill="both", expand=True, padx=20)
        self.hint = "Left-drag to draw  ·  Ctrl+Z undo  ·  Esc cancel" if chart.runs else "Free sketch  ·  not actual pitch or duration"
        self.status = tk.StringVar(root, self.hint)
        tk.Label(root, textvariable=self.status, anchor="w", fg=MUTED, bg=BG, font=(FONT, -13)).pack(
            fill="x", padx=20, pady=5)
        row = tk.Frame(root, bg=BG)
        row.pack(fill="x", padx=20)
        tk.Label(row, text="Comment (optional)", fg=TEXT, bg=BG, font=(FONT, -14)).pack(side="left")
        self.comment = tk.Entry(row, relief="flat", bg=GRID, fg=TEXT, insertbackground=TEXT, font=(FONT, -15))
        self.comment.pack(side="left", fill="x", expand=True, padx=(6, 0), ipady=4)

        bar = tk.Frame(root, bg=BG)
        bar.pack(fill="x", padx=20, pady=(12, 16))

        def button(label: str, action: Callable[[], None], *, primary: bool = False):
            btn = tk.Button(bar, text=label, command=action, relief="flat", bd=0, padx=13, pady=6,
                            bg=INK if primary else GRID, fg=BG if primary else TEXT, cursor="hand2",
                            activebackground="#ffda99" if primary else "#395068",
                            activeforeground=BG if primary else TEXT, font=(FONT, -14, "bold"))
            btn.pack(side="right" if primary else "left", padx=(0, 7))
            return btn

        self.undo_btn = button("Undo", self.undo)
        self.redo_btn = button("Redo", self.redo)
        self.clear_btn = button("Clear", self.clear)
        self.send_btn = button("Send to Pi", self.submit, primary=True)
        tk.Button(bar, text="Cancel", command=root.destroy, relief="flat", bd=0, bg=BG, fg=MUTED,
                  font=(FONT, -14), cursor="hand2").pack(side="right", padx=10)
        tk.Label(bar, text="Sends only the sketch and comment", bg=BG, fg=MUTED, font=(FONT, -13)).pack(side="right")
        self.buttons()
        _ = root.bind("<Control-z>", lambda _: self.undo())
        _ = root.bind("<Control-y>", lambda _: self.redo())
        _ = self.canvas.bind("<Configure>", lambda _: self.redraw())
        _ = self.canvas.bind("<Motion>", self.hover)
        _ = self.canvas.bind("<Leave>", lambda _: self.hide_cursor())
        _ = self.canvas.bind("<ButtonPress-1>", self.begin)
        _ = self.canvas.bind("<B1-Motion>", self.drag)
        _ = self.canvas.bind("<ButtonRelease-1>", self.finish)

    def buttons(self):
        for btn in (self.send_btn, self.undo_btn, self.clear_btn):
            _ = btn.configure(state="normal" if self.strokes else "disabled")
        _ = self.redo_btn.configure(state="normal" if self.redo_stack else "disabled")

    def undo(self):
        if self.strokes:
            self.drawing = False
            self.redo_stack.append(self.strokes.pop())
            self.redraw()

    def redo(self):
        if self.redo_stack and not self.drawing:
            self.strokes.append(self.redo_stack.pop())
            self.redraw()

    def clear(self):
        self.drawing = False
        self.redo_stack.extend(reversed(self.strokes))
        self.strokes.clear()
        self.redraw()

    def x(self, t: float) -> float:
        c = self.chart
        return self.left + (self.right - self.left) * (t - c.start) / (c.end - c.start)

    def y(self, p: float) -> float:
        c = self.chart
        return self.bottom - (self.bottom - self.top) * (p - c.low) / (c.high - c.low)

    def point(self, x: int, y: int) -> Point:
        c = self.chart
        u = (min(self.right, max(x, self.left)) - self.left) / (self.right - self.left)
        v = (self.bottom - min(self.bottom, max(y, self.top))) / (self.bottom - self.top)
        return c.start + u * (c.end - c.start), c.low + v * (c.high - c.low)

    def line(self, points: list[Point] | tuple[Point, ...], color: str, width: int):
        coords = [(self.x(t), self.y(p)) for t, p in points]
        if len(coords) == 1:
            x, y = coords[0]
            _ = self.canvas.create_oval(x-2, y-2, x+2, y+2, fill=color, outline="")
        else:
            _ = self.canvas.create_line(*coords, fill=color, width=width, capstyle="round", joinstyle="round")

    def redraw(self):
        self.buttons()
        canvas, c = self.canvas, self.chart
        canvas.delete("all")
        self.right = max(self.left + 1, canvas.winfo_width() - 32)
        self.bottom = max(self.top + 1, canvas.winfo_height() - 36)
        spacing = max(1, math.ceil((c.high - c.low) * 17 / (self.bottom - self.top))) if c.runs else 25
        for pitch in range(c.low, c.high + 1, spacing):
            y = self.y(pitch)
            _ = canvas.create_line(self.left, y, self.right, y, fill=GRID)
            name = key_name(pitch) if c.runs else {0: "Low", 50: "Mid", 100: "High"}.get(pitch, "")
            _ = canvas.create_text(self.left-10, y, text=name, fill=MUTED, anchor="e", font=(FONT, -12))
        for i in range(6):
            t = c.start + (c.end - c.start) * i / 5
            _ = canvas.create_text(self.x(t), self.bottom + 18, text=clock(t) if c.runs else f"{t:.0f}%",
                                   fill=MUTED, font=("Consolas", -13))

        for i, word in enumerate(c.words):
            a, b = self.x(max(c.start, word.start)), self.x(min(c.end, word.end))
            _ = canvas.create_line(a, 44, a, self.bottom, fill="#37495e", dash=(3, 4))
            _ = canvas.create_rectangle(a, 9, b - 1, 41, fill=("#273a51", "#324861")[i % 2], outline="")
            size = min(17, int((b - a - 2) / max(len(word.lyric), 1)))
            if b - a >= 10:
                _ = canvas.create_text((a+b)/2, 25, text=word.lyric if size >= 10 else "…",
                                       fill=TEXT, font=(FONT, -max(size, 11), "bold"))
            if word.pitch is not None:
                y = self.y(word.pitch)
                _ = canvas.create_line(a, y, b-1, y, fill="#395271", width=7)
        for run in c.runs:
            self.line(run, ORIGINAL, 2)
        for stroke in self.strokes:
            self.line(stroke, INK, 3)

    def hide_cursor(self):
        self.canvas.delete("cursor")
        self.status.set(self.hint)

    def hover(self, event: tk.Event):
        self.hide_cursor()
        if not self.left <= event.x <= self.right or not self.top <= event.y <= self.bottom:
            return
        t, y = self.point(event.x, event.y)
        _ = self.canvas.create_line(event.x, 42, event.x, self.bottom, fill=MUTED, dash=(2, 5), tags="cursor")
        label = next((w.lyric for w in self.chart.words if w.start <= t < w.end), "")
        ref = self.chart.original(t)
        pos = clock(t) if self.chart.runs else f"{t:.0f}%"
        delta = "" if ref is None else f"   ·   {abs(y-ref):.2f} semitones {'above' if y >= ref else 'below'} original"
        self.status.set(f"{pos}    {label}{delta}")

    def begin(self, event: tk.Event):
        if not self.left <= event.x <= self.right or not self.top <= event.y <= self.bottom:
            return
        if len(self.strokes) >= MAX_STROKES:
            self.status.set(f"At most {MAX_STROKES} strokes. Undo or clear first.")
            return
        self.canvas.focus_set()
        self.drawing = True
        self.redo_stack.clear()
        self.strokes.append([self.point(event.x, event.y)])
        self.line(self.strokes[-1], INK, 3)
        self.buttons()

    def drag(self, event: tk.Event):
        if not self.drawing:
            return
        self.hover(event)
        stroke = self.strokes[-1]
        point = self.point(event.x, event.y)
        if point != stroke[-1]:
            self.line([stroke[-1], point], INK, 3)
            stroke.append(point)

    def finish(self, event: tk.Event):
        self.drag(event)
        self.drawing = False

    def submit(self):
        if not self.strokes or self.drawing:
            return
        comment = self.comment.get().strip()
        if len(comment) > 240:
            _ = messagebox.showwarning("Comment too long", "Shorten the comment to 240 characters or fewer.", parent=self.root)
            return
        self.hide_cursor()
        self.root.update_idletasks()
        # Only the drawing widget of this process, never the desktop or the SynthV window.
        try:
            data = capture_window(ct.WinDLL("user32", use_last_error=True),
                                  wt.HWND(self.canvas.winfo_id()), os.getpid())
        except (OSError, RuntimeError) as exc:
            _ = messagebox.showerror("Canvas export failed", f"{exc}. Your strokes are kept; try again.", parent=self.root)
            return
        summary = self.chart.describe(self.strokes, comment)
        self.result = json.dumps(summary, ensure_ascii=False, separators=(",", ":")), data
        self.root.destroy()


class Options(argparse.Namespace):
    capture: Path | None = None
    lyrics: str = ""
    track: str | None = None
    start: float | None = None
    end: float | None = None
    question: str = ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    _ = source.add_argument("--capture", type=Path)
    _ = source.add_argument("--lyrics")
    _ = parser.add_argument("--track")
    _ = parser.add_argument("--start", type=float)
    _ = parser.add_argument("--end", type=float)
    _ = parser.add_argument("--question")
    args = parser.parse_args(namespace=Options())
    try:
        if args.capture:
            if not args.track or args.start is None or args.end is None:
                parser.error("--capture requires --track, --start and --end")
            chart = captured_chart(args.capture, args.track, args.start, args.end)
        else:
            chart = free_chart(args.lyrics)
        if sys.platform != "win32":
            parser.error("The sketch window requires Windows and Python with Tk")
        root = tk.Tk()
        window = SketchWindow(root, chart, args.question)
        root.mainloop()
    except (OSError, ValueError, tk.TclError) as exc:
        parser.exit(1, f"{exc}\n")
    if window.result is None:
        print("cancelled")
    else:
        summary, data = window.result
        print(summary)
        print(base64.b64encode(data).decode("ascii"))


if __name__ == "__main__":
    main()
