"""生成能在浏览器里直接放大查看的乐句图。两份音频共用时间轴、色标和电平刻度。"""

import base64
import cmath
import math
import os
import subprocess
import tempfile
from collections.abc import Sequence
from html import escape
from pathlib import Path

from tools.bitmap import png
from tools.phrase_audio import SCALE, SR, Syllable

N = 1024
FREQ_LIMIT = 8000
BINS = round(FREQ_LIMIT * N / SR)
WINDOW = [0.5 - 0.5 * math.cos(2 * math.pi * i / N) for i in range(N)]
ROOTS = [cmath.exp(-2j * math.pi * i / N) for i in range(N // 2)]
ORDER = [int(f"{i:0{N.bit_length()-1}b}"[::-1], 2) for i in range(N)]
PALETTE = [(16, 23, 49), (35, 56, 105), (27, 132, 151), (99, 204, 174), (255, 225, 134)]
COLORS = ("#c25034", "#006d76")
LEFT, WIDTH = 150, 1200


def spectrum(samples: Sequence[int], start: int) -> list[float]:
    # 标准库没有 FFT。一次基二 FFT 同时计算两声道，避免左右反相时的频谱抵消。
    x = [complex(samples[2 * j], samples[2 * j + 1]) * WINDOW[i] if 0 <= j < len(samples) // 2 else 0j
         for i in ORDER for j in (start + i,)]
    step = 1
    while step < N:
        for k in range(step):
            root = ROOTS[k * N // (2 * step)]
            for i in range(k, N, step * 2):
                other = root * x[i + step]
                x[i], x[i + step] = x[i] + other, x[i] - other
        step *= 2
    scale = (N * SCALE / 4) ** 2 * 4
    return [(abs(x[k]) ** 2 + abs(x[-k]) ** 2) / scale for k in range(1, BINS + 1)]


def db(power: float) -> float:
    return 10 * math.log10(max(power, 1e-12))


def shade(power: float) -> bytes:
    # 两图均从 -90 到 -10 dBFS，禁止逐图自动增亮。
    loc = min(1, max(0, (db(power) + 90) / 80)) * (len(PALETTE) - 1)
    k = min(int(loc), len(PALETTE) - 2)
    rgb = [round(a + (b - a) * (loc - k)) for a, b in zip(PALETTE[k], PALETTE[k+1])]
    return bytes((*reversed(rgb), 0))


def analyze(samples: Sequence[int]) -> tuple[list[float], list[float | None], str]:
    frames = len(samples) // 2
    size = min(WIDTH, math.ceil(frames / (SR * .006)))
    levels: list[float] = []
    widths: list[float | None] = []
    pixels = bytearray(size * BINS * 4)
    for col in range(size):
        center = round((col + .5) * frames / size)
        start = center - N // 2
        for k, power in enumerate(spectrum(samples, start)):
            pos = 4 * ((BINS - k - 1) * size + col)
            pixels[pos:pos + 4] = shade(power)
        fragment = samples[2 * max(0, start):2 * (start + N)]
        mid = side = 0
        for a, b in zip(fragment[::2], fragment[1::2]):
            mid += (a + b) ** 2
            side += (a - b) ** 2
        rms_db = db((mid + side) / (2 * len(fragment) * SCALE ** 2))
        levels.append(rms_db)
        widths.append(db(side / max(1, mid)) if rms_db > -75 else None)
    return levels, widths, base64.b64encode(png(size, BINS, pixels)).decode("ascii")


PAGE = (1400, 920)


def rasterize(svg: str) -> bytes:
    """只在请求 PNG 时使用本机 Edge 无界面渲染本地 SVG。"""
    edge = Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe"
    if not edge.is_absolute() or not edge.is_file():
        raise OSError("未找到 Windows 自带的 Edge，可改用 .svg 出图")
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "plot.svg"
        dst = src.with_suffix(".png")
        src.write_text(svg, encoding="utf-8")
        cmd = [str(edge), "--headless", "--disable-extensions", "--disable-background-networking",
               "--no-first-run", "--hide-scrollbars", "--force-device-scale-factor=1",
               f"--window-size={PAGE[0]},{PAGE[1]}", f"--user-data-dir={folder}",
               f"--screenshot={dst}", src.as_uri()]
        try:
            subprocess.run(cmd, capture_output=True, timeout=40, check=True)
        except subprocess.SubprocessError as exc:
            raise OSError(f"Edge 未能生成 PNG：{exc}") from exc
        return dst.read_bytes()


def draw(path: Path, name: str, intent: str, start: float, end: float, words: Sequence[Syllable],
         clips: tuple[Sequence[int], Sequence[int]]) -> None:
    suffix = path.suffix.lower()
    if suffix not in (".svg", ".png"):
        raise ValueError("乐句图文件名需要以 .svg 或 .png 结尾")
    panels = [analyze(x) for x in clips]
    w, h = PAGE
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
           '<rect width="100%" height="100%" fill="#f5f7fa"/>',
           '<g font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif" fill="#203449">']
    add = out.append

    def x(sec: float):
        return LEFT + max(0, min(1, (sec - start) / (end - start))) * WIDTH

    def text(at: float, y: float, value: str | int, size: int = 14, ink: str = "#243649", align: str = "start"):
        add(f'<text x="{at:.2f}" y="{y}" font-size="{size}" text-anchor="{align}" fill="{ink}">{escape(str(value))}</text>')

    def line(at: float, y: float, x2: float, y2: float, color: str = "#d5dce3"):
        add(f'<path d="M{at:.2f},{y} L{x2:.2f},{y2}" stroke="{color}" fill="none"/>')

    text(30, 40, f"{name}   /   {start:g} – {end:g} 秒", 24)
    text(30, 71, intent, 17)
    text(1100, 41, "A　改前", 18, COLORS[0])
    text(1240, 41, "B　改后", 18, COLORS[1])
    text(28, 118, "歌词", 16)
    text(28, 156, "音素", 16)
    for i, word in enumerate(words):
        a, b = x(word.start), x(word.end)
        fill = "#d4ede8" if i % 2 else "#e5eff5"
        add(f'<rect x="{a:.2f}" y="91" width="{b-a:.2f}" height="40" fill="{fill}"><title>{escape(word.lyric)} {word.start:g}s</title></rect>')
        if b - a > 13:
            text((a+b)/2, 117, word.lyric, min(19, int((b-a)/max(1, len(word.lyric)))), align="middle")
        for symbol, first, last in word.phones:
            u, v = x(first), x(last)
            line(u, 135, u, 165)
            if v-u >= 8:
                text((u+v)/2, 155, symbol, min(15, int((v-u)/(.7*len(symbol)))), align="middle")
        line(a, 168, a, 490, "#e3e7eb")
    for series, top, title, lo, hi, ticks in [(0, 181, "电平 dBFS", -60, 0, [-60,-40,-20,0]),
                                                (1, 355, "侧 / 中 dB", -36, 12, [-36,-24,-12,0,12])]:
        text(16, top+15, title)
        def y(value: float):
            return top + 128 * (1 - min(1, max(0, (value-lo)/(hi-lo))))
        for tick in ticks:
            line(LEFT, y(tick), LEFT+WIDTH, y(tick))
            text(136, y(tick)+5, tick, 13, align="end")
        for data, color in zip(panels, COLORS):
            values = data[0] if series == 0 else data[1]
            commands: list[str] = []
            move = "M"
            for i, value in enumerate(values):
                if value is None:
                    move = "M"
                    continue
                commands.append(f"{move}{LEFT+(i+.5)*WIDTH/len(values):.2f},{y(value):.2f}")
                move = "L"
            if commands:
                add(f'<path d="{" ".join(commands)}" stroke="{color}" stroke-width="2" stroke-opacity=".86" fill="none"/>')
    for i, (data, color) in enumerate(zip(panels, COLORS)):
        top = 513 + 162*i
        text(22, top+74, "AB"[i]+" 频谱", 17, color)
        for k in (0,4,8):
            text(136, top+145-17.5*k, f"{k}k", 13, align="end")
        add(f'<image x="{LEFT}" y="{top}" width="{WIDTH}" height="140" preserveAspectRatio="none" href="data:image/png;base64,{data[2]}"/>')
    for i in range(11):
        at = start + (end-start)*i/10
        text(x(at), 844, f"{at:.3f}", 13, align="middle")
        line(x(at), 818, x(at), 825)
    text(30, 878, "横轴为工程秒。歌词和音素来自指定的合成时间表。电平为双声道均方根，侧 / 中表示左右差相对左右和的能量。")
    text(30, 902, "频谱共用色标，暗到亮为 −90 至 −10 dBFS。极弱段隐藏侧 / 中曲线。请结合清晰度与演唱意图判断。")
    add("</g></svg>")
    svg = "\n".join(out)
    data = rasterize(svg) if suffix == ".png" else svg.encode("utf-8")
    with path.open("xb") as f:
        f.write(data)
