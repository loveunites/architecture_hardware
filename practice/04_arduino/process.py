"""Обработка CSV и воспроизводимый запуск стенда для Arduino Uno R3."""

import argparse
import csv
import io
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
from typing import NamedTuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parent
SCREENS = ROOT / "screens"
LOG = ROOT / "telemetry.csv"
INK, BLUE, GREEN, RED = "#182d4b", "#2161b5", "#007669", "#ba422d"


class Sample(NamedTuple):
    time_ms: int
    raw: int
    voltage: float
    sensor_ok: int
    alarm: int


def run_sketch():
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / ("stand.exe" if os.name == "nt" else "stand")
        subprocess.run([os.environ.get("CXX", "g++"), "-std=c++17", "-Wall", "-Wextra",
                        str(ROOT / "simulate.cpp"), "-o", str(exe)], check=True)
        return subprocess.check_output([str(exe)], text=True, encoding="ascii")


def parse(text):
    rows = csv.reader(io.StringIO(text))
    if next(rows, []) != list(Sample._fields):
        raise ValueError("Ожидается заголовок time_ms,raw,voltage,sensor_ok,alarm")
    samples = []
    for line, row in enumerate(rows, start=2):
        t, value, v, valid, alarm = row
        s = Sample(int(t), int(value), float(v), int(valid), int(alarm))
        if not (0 <= s.raw <= 1023 and 0 <= s.time_ms < 2**32):
            raise ValueError(f"Строка {line}. Значение вне диапазона")
        if samples and s.time_ms <= samples[-1].time_ms:
            raise ValueError(f"Строка {line}. Ожидается возрастающее время без переполнения")
        if not abs(s.voltage - 5*s.raw/1023) <= .00051:
            raise ValueError(f"Строка {line}. Проверьте напряжение")
        if s.sensor_ok != int(6 <= s.raw <= 1017) or s.alarm != int(s.sensor_ok and s.raw >= 614):
            raise ValueError(f"Строка {line}. Проверьте флаги")
        samples.append(s)
    if not samples:
        raise ValueError("В журнале нет строк данных")
    return samples


def summary(samples):
    valid = [s for s in samples if s.sensor_ok]
    print(f"Всего строк {len(samples)}, принято {len(valid)}, исключено {len(samples)-len(valid)}")
    print(f"Строк с сигнализацией {sum(s.alarm for s in samples)}")
    if not valid:
        print("Нет достоверных показаний")
        return
    print("По принятым строкам       min        max    среднее    медиана       s")
    for key in ("time_ms", "raw", "voltage", "alarm"):
        values = [getattr(s, key) for s in valid]
        sd = statistics.stdev(values) if len(values) > 1 else float("nan")
        print(f"{key:<16}{min(values):12.4f}{max(values):11.4f}{statistics.mean(values):11.4f}"
              f"{statistics.median(values):11.4f}{sd:10.4f}")


def save(fig, target):
    fig.savefig(target, dpi=155, bbox_inches="tight")
    plt.close(fig)


def plot(samples, target, title):
    fig, (volts, alarm) = plt.subplots(2, 1, figsize=(10, 5), height_ratios=(4, 1),
                                     sharex=True, layout="constrained")
    t = [s.time_ms / 1000 for s in samples]
    vs = [s.voltage if s.sensor_ok else float("nan") for s in samples]
    bad = [s for s in samples if not s.sensor_ok]
    volts.set_title(title, loc="left", fontsize=14, color=INK, weight="bold", pad=12)
    volts.plot(t, vs, "o-", color=BLUE, ms=4, label="Принято")
    if bad:
        volts.scatter([s.time_ms/1000 for s in bad], [s.voltage for s in bad],
                      color=RED, marker="x", s=45, label="Исключено из статистики")
    volts.axhline(3, color=RED, ls="--", lw=1.2, label="Порог 3 В")
    volts.set(ylabel="Напряжение A0, В", ylim=(-.3, 5.3))
    volts.legend(ncols=3, loc="upper center", bbox_to_anchor=(.5, 0), frameon=False)
    state = [s.alarm for s in samples]
    alarm.step(t, state, where="post", color=GREEN)
    alarm.fill_between(t, state, step="post", alpha=.13, color=GREEN)
    alarm.set(xlabel="Время, с", ylabel="D9, D8", yticks=[0, 1], ylim=(-.15, 1.15))
    alarm.set_yticklabels(["Выкл.", "Вкл."])
    for ax in (volts, alarm):
        ax.grid(alpha=.22)
        ax.spines[["top", "right"]].set_visible(False)
    save(fig, target)


def serial_output(text):
    """Два последовательных фрагмента stdout без изменения CSV-строк."""
    lines = text.splitlines()
    cut = (len(lines) + 1)//2
    fig = plt.figure(figsize=(9, .23*cut+1), facecolor="#122038")
    fig.text(.035, .91, "Программный стенд   /   вывод Serial", color="white",
             fontsize=15, weight="bold")
    for col, group in enumerate([lines[:cut], lines[cut:]]):
        for i, line in enumerate(group):
            fig.text(.035+.48*col, .83 - .76*i/cut, line, family="DejaVu Sans Mono",
                     color="#75e8cc" if line == lines[0] else "#ebf1fa", fontsize=10.6)
    save(fig, SCREENS/"serial_monitor.png")


def schema():
    """Функциональная схема подключений, координаты заданы в условных единицах."""
    fig, ax = plt.subplots(figsize=(11, 5.6))
    ax.set(xlim=(0, 16), ylim=(0, 8))
    ax.axis("off")

    def label(x, y, text, size=11, color=INK, bold=False):
        ax.text(x, y, text, ha="center", va="center", color=color, size=size,
                weight="bold" if bold else "normal")

    def wire(points, color=INK):
        x, y = zip(*points)
        ax.plot(x, y, color=color, lw=2, solid_capstyle="round", zorder=1)

    def box(x, y, w, h, face="#f4f7fc"):
        ax.add_patch(Rectangle((x, y), w, h, linewidth=1.5, ec=INK, fc=face))

    def terminal(x, y, color):
        ax.plot(x, y, "o", ms=5, color=color)

    label(8, 7.55, "Arduino Uno R3   /   схема подключений", 16, bold=True)
    box(4.4, 1.65, 3.35, 4.9, "#e6f4f1")
    label(6.08, 4.75, "Uno R3", 14, GREEN, True)
    for x, y, pin, color, shift in [(4.4, 5.95, "5V", RED, .43),
                                    (4.4, 3.9, "A0", BLUE, .43),
                                    (7.75, 5.45, "D9", BLUE, -.46),
                                    (7.75, 3.15, "D8", GREEN, -.46)]:
        terminal(x, y, color)
        label(x + shift, y, pin, 11, color, True)

    # Между крайними выводами потенциометра включена вся резистивная дорожка.
    wire([(4.4, 5.95), (1.1, 5.95), (1.1, 5.17)], RED)
    box(.82, 2.63, .56, 2.54)
    label(2.45, 5.04, "RV1", bold=True)
    label(2.45, 4.63, "10 кОм")
    ax.annotate("", (1.38, 3.9), (4.4, 3.9),
                arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=2, mutation_scale=16))
    label(2.9, 3.45, "Движок", 10, BLUE)
    wire([(1.1, 2.63), (1.1, .87), (15.25, .87)])
    wire([(6.1, 1.65), (6.1, .87)])
    label(6.1, 2.04, "GND", bold=True)
    terminal(6.1, 1.65, INK)
    terminal(6.1, .87, INK)
    label(8.15, .37, "Общий провод  ·  GND", 10)

    # Отдельные выходы и общий возврат сигнала.
    for y, resistor, load, left, right, color in [
        (5.45, "R1   220 Ом", "Светодиод", "A", "K", BLUE),
        (3.15, "R2   330 Ом", "Пьезоизлучатель", "+", "−", GREEN),
    ]:
        wire([(7.75, y), (8.65, y)], color)
        box(8.65, y-.21, 1.55, .42)
        label(9.43, y+.6, resistor, 10)
        wire([(10.2, y), (11.25, y)], color)
        box(11.25, y-.56, 3.25, 1.12)
        label(12.88, y, load, 9.5, color, True)
        label(10.96, y+.31, left, 10)
        label(14.78, y+.31, right, 10)
        wire([(14.5, y), (15.25, y)])
    wire([(15.25, .87), (15.25, 5.45)])
    terminal(15.25, 3.15, INK)
    label(12.88, 2.09, "Пассивный, 1 кГц", 10)
    save(fig, SCREENS/"schema.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", type=Path)
    parser.add_argument("--simulate", action="store_true", help="Собрать и запустить стенд C++")
    args = parser.parse_args()
    if args.simulate and args.csv:
        parser.error("Для стенда не нужен входной CSV")
    text = run_sketch() if args.simulate else (args.csv or LOG).read_text(encoding="utf-8-sig")
    samples = parse(text)
    SCREENS.mkdir(exist_ok=True)
    if args.simulate:
        LOG.write_bytes(text.encode("ascii"))
        serial_output(text)
        schema()
    summary(samples)
    if args.csv:
        plot(samples, args.csv.with_suffix(".png"), f"Вход A0   /   {args.csv.name}")
    else:
        plot(samples, SCREENS/"plot.png", "Вход A0   /   программное моделирование")


if __name__ == "__main__":
    main()
