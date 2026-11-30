#!/usr/bin/env python3
"""Gera os dados, figuras, tabelas e macros do relatório técnico.

Fonte: API pública de produção + contagens exactas via PostgREST (chave anon,
RLS pública). Não usa service_role nem segredos.

Uso:
    python gerar_relatorio.py
    python gerar_relatorio.py --skip-screens
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = Path(__file__).resolve().parent
DADOS = BASE / "dados"
FIG = BASE / "figuras"
TELAS = FIG / "telas"
TAB = BASE / "tabelas"
APRESENTACAO = BASE / "apresentacao" / "img"

API = "https://lgjwhvzejtcunhzsmalw.supabase.co/functions/v1/api"
SUPABASE = "https://lgjwhvzejtcunhzsmalw.supabase.co"
ANON = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
    "eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImxnandodnplanRjdW5oenNtYWx3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTQzMjI0NjIsImV4cCI6MjEwOTg5ODQ2Mn0."
    "bPKDozOcHQ8DbIBIPbbJvzha45eHw1OytEloyQZn2jk"
)
SITE = "https://andreymouragouvea.github.io/london-subway"

LONDON = ZoneInfo("Europe/London")

INK = "#14202E"
NAVY = "#0A1523"
BRASS = "#B08A1E"
CYAN = "#2CA9C9"
MUTED = "#5A6B7C"
GRID = "#E3E8EE"
PAPER = "#FFFFFF"
DARK_BG = "#0B111B"
DARK_TEXT = "#E6EDF3"
DARK_MUTED = "#8B9BB4"
DARK_GRID = "#1B2530"

BANDS = {
    "normal": ("Good service", "#2E7D5B"),
    "attention": ("Attention", "#B07A12"),
    "severe": ("Severe", "#B3261E"),
    "closure": ("Closure", "#7A1F1F"),
    "unknown": ("No information", "#6B7280"),
}

MODE_LABELS = {
    "tube": "London Underground",
    "overground": "London Overground",
    "dlr": "DLR",
    "elizabeth": "Elizabeth line",
    "elizabeth-line": "Elizabeth line",
    "tram": "London Trams",
    "cable-car": "Cable car",
    "national-rail": "National Rail",
}

COUNTS = {
    "lines": ("lines", ""),
    "stations": ("stations", ""),
    "line_stations": ("line_stations", ""),
    "line_paths": ("line_paths", ""),
    "entrances": ("station_entrances", ""),
    "footfall_rows": ("station_traffic_snapshots", "source_dataset=eq.tfl-station-footfall-2025-2026"),
    "annual_rows": ("station_traffic_snapshots", "source_dataset=eq.tfl-annual-station-counts-2025"),
    "numbat_rows": ("line_annual_boardings", ""),
    "link_flow_rows": ("station_crowding_profiles", "kind=eq.link_flow"),
    "train_loading_rows": ("station_crowding_profiles", "kind=eq.train_loading"),
    "rods_rows": ("station_crowding_profiles", "source_dataset=eq.tfl-rods-2017"),
    "status_snapshots": ("line_status_snapshots", ""),
    "disruption_rows": ("disruptions", ""),
}


def fetch_json(path: str, attempts: int = 3) -> dict:
    url = f"{API}{path}"
    last: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            request = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(request, timeout=120) as response:
                body = json.load(response)
            if body.get("error"):
                raise RuntimeError(f"{body['error'].get('code')}: {body['error'].get('message')}")
            return body
        except (urllib.error.URLError, TimeoutError, RuntimeError) as error:
            last = error
            if attempt < attempts:
                import time

                time.sleep(1.5 * attempt)
    raise RuntimeError(f"{path}: {last}")


def count_rows(table: str, query: str) -> int | None:
    url = f"{SUPABASE}/rest/v1/{table}?{query}&select=*" if query else f"{SUPABASE}/rest/v1/{table}?select=*"
    headers = {
        "apikey": ANON,
        "Authorization": f"Bearer {ANON}",
        "Prefer": "count=exact",
        "Range": "0-0",
        "Accept": "application/json",
    }
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            content_range = response.headers.get("Content-Range", "")
        total = content_range.split("/")[-1]
        return int(total) if total.isdigit() else None
    except Exception as error:  # noqa: BLE001 - contagem opcional
        print(f"  ! count {table}: {error}")
        return None


def london_now(now: datetime) -> str:
    return now.astimezone(LONDON).strftime("%d %B %Y, %H:%M %Z")


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def short_date(value: str | None) -> str:
    parsed = parse_iso(value)
    if not parsed:
        return "—"
    return parsed.astimezone(LONDON).strftime("%d %b %Y")


def short_time(value: str | None) -> str:
    parsed = parse_iso(value)
    if not parsed:
        return "—"
    return parsed.astimezone(LONDON).strftime("%H:%M")


def int_text(value: float | int | None) -> str:
    if value is None:
        return "—"
    return f"{int(value):,}"


def compact(value: float | int | None, digits: int = 1) -> str:
    if value is None:
        return "—"
    value = float(value)
    if abs(value) >= 1e9:
        return f"{value / 1e9:.{digits}f}bn"
    if abs(value) >= 1e6:
        return f"{value / 1e6:.{digits}f}m"
    if abs(value) >= 1e3:
        return f"{value / 1e3:.{digits}f}k"
    return f"{value:.0f}"


def tex_escape(value: object) -> str:
    text = str(value)
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(character, character) for character in text)


def tex_int(value: int | None) -> str:
    if value is None:
        return "—"
    return f"{value:,}"


def apply_style(dark: bool) -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8.6,
            "axes.edgecolor": DARK_GRID if dark else GRID,
            "axes.labelcolor": DARK_MUTED if dark else MUTED,
            "text.color": DARK_TEXT if dark else INK,
            "xtick.color": DARK_MUTED if dark else MUTED,
            "ytick.color": DARK_MUTED if dark else MUTED,
            "axes.grid": True,
            "grid.color": DARK_GRID if dark else GRID,
            "grid.linewidth": 0.6,
            "figure.facecolor": DARK_BG if dark else PAPER,
            "savefig.facecolor": DARK_BG if dark else PAPER,
            "axes.facecolor": DARK_BG if dark else PAPER,
            "legend.frameon": False,
        }
    )


def save(fig: plt.Figure, name: str, dark: bool) -> None:
    if dark:
        fig.savefig(FIG / f"{name}-dark.png", dpi=200, bbox_inches="tight", pad_inches=0.08)
    else:
        fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight", pad_inches=0.08)
        fig.savefig(FIG / f"{name}.png", dpi=200, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)


def mercator(lat: float) -> float:
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def geometry_segments(geometry: dict) -> list[list[list[float]]]:
    if geometry.get("type") == "LineString":
        return [geometry.get("coordinates", [])]
    return geometry.get("coordinates", [])


def draw_network(ax: plt.Axes, network: dict, dark: bool) -> None:
    color_by_id = {
        line["id"]: line.get("colorHex") or "#7A879C" for line in network["data"]["lines"]
    }
    bounds = [math.inf, math.inf, -math.inf, -math.inf]
    for path in network["data"]["paths"]:
        for segment in geometry_segments(path["geometry"]):
            for lon, lat in segment:
                x, y = math.radians(lon), mercator(lat)
                bounds = [min(bounds[0], x), min(bounds[1], y), max(bounds[2], x), max(bounds[3], y)]
    min_x, min_y, max_x, max_y = bounds
    pad_x = (max_x - min_x) * 0.03
    pad_y = (max_y - min_y) * 0.03
    min_x, max_x = min_x - pad_x, max_x + pad_x
    min_y, max_y = min_y - pad_y, max_y + pad_y

    for path in network["data"]["paths"]:
        color = color_by_id.get(path["lineId"], "#7A879C")
        for segment in geometry_segments(path["geometry"]):
            xs = [math.radians(point[0]) for point in segment]
            ys = [mercator(point[1]) for point in segment]
            if dark:
                ax.plot(xs, ys, color=DARK_TEXT, linewidth=4.2, alpha=0.18, solid_capstyle="round")
            ax.plot(xs, ys, color=color, linewidth=2.1 if not dark else 2.3, alpha=0.95, solid_capstyle="round")

    station_x = [math.radians(station["lon"]) for station in network["data"]["stations"]]
    station_y = [mercator(station["lat"]) for station in network["data"]["stations"]]
    ax.scatter(
        station_x,
        station_y,
        s=4 if dark else 3.2,
        facecolor=DARK_BG if dark else PAPER,
        edgecolor=DARK_TEXT if dark else "#8A99AB",
        linewidth=0.5,
        zorder=3,
    )
    ax.set_xlim(min_x, max_x)
    ax.set_ylim(min_y, max_y)
    ax.set_aspect("equal")
    ax.set_axis_off()


def fig_network(network: dict, dark: bool) -> None:
    apply_style(dark)
    fig, ax = plt.subplots(figsize=(7.4, 5.4))
    draw_network(ax, network, dark)
    fig.subplots_adjust(0, 0, 1, 1)
    save(fig, "fig-rede", dark)


def fig_datasets(counts: dict, dark: bool) -> None:
    apply_style(dark)
    rows = [
        ("Footfall\n2025–2026", counts.get("footfall_rows")),
        ("Annual counts\n2025", counts.get("annual_rows")),
        ("NUMBAT\nboardings", counts.get("numbat_rows")),
        ("Link flows\n2017", counts.get("link_flow_rows")),
        ("Train loadings\n2017", counts.get("train_loading_rows")),
        ("RODS profiles\n2017", counts.get("rods_rows")),
    ]
    rows = [(label, value) for label, value in rows if value is not None]
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    labels = [row[0] for row in rows]
    values = [row[1] for row in rows]
    bars = ax.barh(labels, values, color=[CYAN if index % 2 == 0 else BRASS for index in range(len(rows))])
    ax.set_xscale("log")
    ax.set_xlabel("Stored records (log scale)")
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", linewidth=0.5)
    for bar, value in zip(bars, values):
        ax.text(
            value * 1.12,
            bar.get_y() + bar.get_height() / 2,
            int_text(value),
            va="center",
            fontsize=8.2,
            color=DARK_TEXT if dark else INK,
        )
    ax.set_xlim(50, max(values) * 3.2)
    fig.tight_layout()
    save(fig, "fig-datasets", dark)


def fig_status(summary: dict, dark: bool) -> None:
    apply_style(dark)
    order = ["normal", "attention", "severe", "closure", "unknown"]
    values = [summary.get(key, 0) or 0 for key in order]
    fig, ax = plt.subplots(figsize=(7.2, 1.55))
    left = 0
    for key, value in zip(order, values):
        if value <= 0:
            continue
        label, color = BANDS[key]
        ax.barh([0], [value], left=left, color=color, height=0.55, edgecolor="none")
        if value >= 2:
            ax.text(left + value / 2, 0, str(value), ha="center", va="center", color="white", fontsize=9, fontweight="bold")
        left += value
    ax.set_xlim(0, max(1, sum(values)))
    ax.set_yticks([])
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_xlabel("Lines")
    ax.set_axisbelow(True)
    ax.grid(axis="y", visible=False)
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=BANDS[key][1], label=f"{BANDS[key][0]} ({value})")
        for key, value in zip(order, values)
        if value > 0
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 1.45), ncol=5, fontsize=7.6)
    fig.tight_layout()
    save(fig, "fig-estado", dark)


def fig_history(history: dict, dark: bool) -> None:
    apply_style(dark)
    series = history["data"]["series"]
    labels = [short_time(point["bucketStart"]) for point in series]
    x = list(range(len(series)))
    fig, ax = plt.subplots(figsize=(7.6, 3.3))
    bottom = [0] * len(series)
    for key in ["normal", "attention", "severe", "closure"]:
        values = [point.get(key, 0) or 0 for point in series]
        ax.fill_between(x, bottom, [b + v for b, v in zip(bottom, values)], step="mid", color=BANDS[key][1], alpha=0.9, label=BANDS[key][0])
        bottom = [b + v for b, v in zip(bottom, values)]
    ax.set_xticks(x[::4])
    ax.set_xticklabels(labels[::4], rotation=0)
    ax.set_ylabel("Lines")
    ax.set_ylim(0, max(bottom) + 2)
    ax.set_yticks(range(0, 21, 5))
    ax.set_axisbelow(True)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.16), ncol=4, fontsize=7.6)
    fig.tight_layout()
    save(fig, "fig-historico", dark)


def fig_boardings(boardings: dict, dark: bool) -> None:
    apply_style(dark)
    latest = boardings["data"]["latestYear"]
    rows = [
        row
        for row in boardings["data"]["lines"]
        if row.get("latestYear") == latest and row.get("lineId")
    ]
    rows = sorted(rows, key=lambda row: row.get("latestBoardings") or 0, reverse=True)[:6]
    fig, ax = plt.subplots(figsize=(7.2, 3.1))
    names = [row["lineName"] for row in rows]
    values = [(row.get("latestBoardings") or 0) / 1e6 for row in rows]
    bars = ax.barh(names, values, color=CYAN)
    ax.invert_yaxis()
    ax.set_xlabel(f"Boardings in {latest} (millions)")
    ax.grid(axis="y", visible=False)
    for bar, value in zip(bars, values):
        ax.text(value + max(values) * 0.015, bar.get_y() + bar.get_height() / 2, f"{value:.1f}m", va="center", fontsize=8.2)
    ax.set_xlim(0, max(values) * 1.18)
    fig.tight_layout()
    save(fig, "fig-boardings", dark)


def fig_footfall(footfall: dict, dark: bool) -> None:
    apply_style(dark)
    series = footfall["data"]["series"]
    dates = [point["date"] for point in series]
    x = list(range(len(series)))
    fig, ax = plt.subplots(figsize=(7.6, 3.2))
    ax.plot(x, [point.get("entries") or 0 for point in series], color=CYAN, linewidth=2, label="Entries")
    ax.plot(x, [point.get("exits") or 0 for point in series], color=BRASS, linewidth=2, label="Exits")
    step = max(1, len(x) // 6)
    ax.set_xticks(x[::step])
    ax.set_xticklabels([dates[index][5:] for index in x[::step]])
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda value, _: f"{value / 1e6:.1f}m"))
    ax.set_ylim(2.2e6, 5.2e6)
    ax.set_ylabel("Passengers per day")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", ncol=2, fontsize=8)
    fig.tight_layout()
    save(fig, "fig-footfall", dark)


def fig_impact(analytics: dict, dark: bool) -> None:
    apply_style(dark)
    rows = sorted(
        analytics["data"]["lineImpact"],
        key=lambda row: row.get("stationsOutsideLargest") or 0,
        reverse=True,
    )[:6]
    fig, ax = plt.subplots(figsize=(7.2, 3.1))
    names = [row["lineName"] for row in rows]
    outside = [row.get("stationsOutsideLargest") or 0 for row in rows]
    isolated = [row.get("isolatedStations") or 0 for row in rows]
    y = list(range(len(rows)))
    height = 0.36
    ax.barh([value - height / 2 for value in y], outside, height=height, color=CYAN, label="Outside largest component")
    ax.barh([value + height / 2 for value in y], isolated, height=height, color=BRASS, label="Isolated stations")
    ax.set_yticks(y)
    ax.set_yticklabels(names)
    ax.invert_yaxis()
    ax.set_xlabel("Stations affected if the line fails")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", fontsize=7.6)
    fig.tight_layout()
    save(fig, "fig-impacto", dark)


def fig_architecture(dark: bool) -> None:
    apply_style(dark)
    fig, ax = plt.subplots(figsize=(7.8, 4.4))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.set_axis_off()
    face = "#111A28" if dark else "#F5F7FA"
    edge = "#243447" if dark else "#D5DCE5"
    text = DARK_TEXT if dark else INK
    muted = DARK_MUTED if dark else MUTED

    def box(x: float, y: float, width: float, height: float, title: str, subtitle: str, accent: str) -> None:
        patch = FancyBboxPatch(
            (x, y),
            width,
            height,
            boxstyle="round,pad=0.05,rounding_size=0.16",
            linewidth=1,
            edgecolor=edge,
            facecolor=face,
        )
        ax.add_patch(patch)
        ax.plot([x, x + width], [y + height, y + height], color=accent, linewidth=2.4, solid_capstyle="round")
        ax.text(x + 0.16, y + height - 0.32, title, fontsize=8.4, fontweight="bold", color=text, va="top")
        ax.text(x + 0.16, y + height - 0.62, subtitle, fontsize=7.0, color=muted, va="top", linespacing=1.25)

    box(0.2, 4.05, 2.0, 1.35, "TfL sources", "Unified API + open\ndatasets (OGL)", BRASS)
    box(2.7, 4.05, 2.2, 1.35, "Ingestion", "Normalise, validate,\npg_cron jobs", CYAN)
    box(5.4, 4.05, 2.2, 1.35, "Postgres + PostGIS", "RLS, partitions,\nhistory", "#2E7D5B")
    box(5.4, 1.75, 2.2, 1.35, "Edge API", "Hono, cache,\nCORS, metadata", CYAN)
    box(2.7, 1.75, 2.2, 1.35, "Frontend", "React + MapLibre,\nGitHub Pages", BRASS)
    box(8.0, 1.75, 1.8, 1.35, "Realtime", "Supabase\nchannel", "#2E7D5B")

    def arrow(start: tuple[float, float], end: tuple[float, float], color: str) -> None:
        ax.add_patch(
            FancyArrowPatch(
                start,
                end,
                arrowstyle="-|>",
                mutation_scale=10,
                linewidth=1.2,
                color=color,
                shrinkA=2,
                shrinkB=2,
            )
        )

    arrow((2.2, 4.72), (2.7, 4.72), BRASS)
    arrow((4.9, 4.72), (5.4, 4.72), CYAN)
    arrow((6.5, 3.95), (6.5, 3.1), "#2E7D5B")
    arrow((5.4, 2.42), (4.9, 2.42), CYAN)
    arrow((8.0, 2.42), (7.6, 2.42), "#2E7D5B")
    arrow((7.6, 3.9), (8.1, 2.9), "#2E7D5B")
    ax.text(6.12, 3.5, "SQL / REST", fontsize=6.8, color=muted, rotation=90, va="center", ha="center")
    ax.text(1.0, 1.25, "Public read model · no writes from the browser", fontsize=7.0, color=muted)
    fig.tight_layout()
    save(fig, "fig-arquitetura", dark)


def write_table(name: str, caption: str, label: str, header: list[str], rows: list[list[str]], align: str, note: str | None = None) -> None:
    lines = [
        r"\begin{table}[H]",
        r"\centering",
        rf"\caption{{{tex_escape(caption)}}}",
        rf"\label{{{label}}}",
        r"\small",
        rf"\begin{{tabular}}{{@{{}}{align}@{{}}}}",
        r"\toprule",
        " & ".join(tex_escape(cell) for cell in header) + r" \\",
        r"\midrule",
    ]
    for row in rows:
        lines.append(" & ".join(tex_escape(cell) for cell in row) + r" \\")
    lines.append(r"\bottomrule")
    lines.append(r"\end{tabular}")
    if note:
        lines.append(rf"\par\smallskip{{\footnotesize {tex_escape(note)}}}")
    lines.append(r"\end{table}")
    (TAB / f"{name}.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_tables(network: dict, lines: dict, boardings: dict, footfall: dict, health: dict, counts: dict, analytics: dict) -> None:
    dataset_rows = [
        ["Footfall 2025--2026", "Daily", tex_int(counts.get("footfall_rows")), "to Oct 2026"],
        ["Annual station counts", "Annual", tex_int(counts.get("annual_rows")), "2025"],
        ["NUMBAT boardings", "Annual", tex_int(counts.get("numbat_rows")), "2016--2025"],
        ["Station link flows", "Interval", tex_int(counts.get("link_flow_rows")), "2017"],
        ["Train loadings", "Interval", tex_int(counts.get("train_loading_rows")), "2017"],
        ["RODS profiles", "Interval", tex_int(counts.get("rods_rows")), "2017"],
    ]
    write_table(
        "tab-datasets",
        "Stored datasets and record counts at generation time",
        "tab:datasets",
        ["Dataset", "Granularity", "Records", "Vintage"],
        dataset_rows,
        "llrr",
        "Counts are exact row counts read from RLS-public tables.",
    )

    endpoint_rows = [
        ["/network", "Lines, stations and geometry", "60 s"],
        ["/network/status", "Current line status and summary", "60 s"],
        ["/lines, /lines/:id", "Line summaries and detail", "60 s"],
        ["/stations/:id", "Station detail, facilities, entrances", "300 s"],
        ["/stations/:id/arrivals", "Live arrival predictions", "30 s"],
        ["/disruptions", "Active disruptions", "60 s"],
        ["/dashboard/summary", "Aggregated operational summary", "60 s"],
        ["/dashboard/history", "Hourly history", "300 s"],
        ["/analytics/network", "Topology, accessibility, scenarios", "300 s"],
        ["/analytics/footfall/*", "Footfall summary and per station", "24 h"],
        ["/analytics/annual/summary", "Annual entries and exits", "24 h"],
        ["/analytics/boardings", "NUMBAT annual boardings", "24 h"],
        ["/data-health", "Sources, jobs and retention", "300 s"],
    ]
    write_table(
        "tab-endpoints",
        "Public API surface and cache policy",
        "tab:endpoints",
        ["Endpoint", "Purpose", "TTL"],
        endpoint_rows,
        "llr",
        "All responses use the same envelope: data, meta and optional error.",
    )

    line_rows = []
    for line in lines["data"]:
        band = (line.get("status") or {}).get("band") or "unknown"
        line_rows.append(
            [
                line["name"],
                MODE_LABELS.get(line.get("mode"), line.get("mode") or "—"),
                BANDS.get(band, (band, ""))[0],
                str(line.get("disruptionCount") or 0),
                str(line.get("stationCount") or "—"),
                short_time((line.get("status") or {}).get("capturedAt") or line.get("updatedAt")),
            ]
        )
    write_table(
        "tab-linhas",
        "Line status recorded in the current snapshot",
        "tab:lines",
        ["Line", "Mode", "Status", "Alerts", "Stations", "Updated"],
        line_rows,
        "lllrrr",
        "Status bands derive from TfL severity levels; station counts are per line, not unique.",
    )

    latest = boardings["data"]["latestYear"]
    rows = [
        row
        for row in boardings["data"]["lines"]
        if row.get("latestYear") == latest and row.get("lineId")
    ]
    rows = sorted(rows, key=lambda row: row.get("latestBoardings") or 0, reverse=True)[:8]
    total = sum(row.get("latestBoardings") or 0 for row in rows)
    write_table(
        "tab-boardings",
        f"Principal lines by {latest} boardings",
        "tab:boardings",
        ["Line", "Boardings", "Share of top eight"],
        [
            [
                row["lineName"],
                tex_int(row.get("latestBoardings")),
                f"{(row.get('latestBoardings') or 0) / total * 100:.1f}%",
            ]
            for row in rows
        ],
        "lrr",
        "NUMBAT estimates annualised boardings; they are not real-time demand.",
    )

    write_table(
        "tab-footfall",
        "Footfall leaders in the 30-day window",
        "tab:footfall",
        ["Station", "Entries", "Exits", "Total"],
        [
            [
                row["name"],
                tex_int(row.get("entries")),
                tex_int(row.get("exits")),
                tex_int(row.get("total")),
            ]
            for row in footfall["data"]["topStations"][:8]
        ],
        "lrrr",
        f"Window {footfall['data'].get('firstDate')} to {footfall['data'].get('lastDate')}.",
    )

    write_table(
        "tab-fontes",
        "Registered data sources and licence",
        "tab:sources",
        ["Source", "Publisher", "Licence", "Last success"],
        [
            [
                source["name"],
                source.get("publisher") or "—",
                source.get("license") or "—",
                short_date(source.get("lastSuccessAt")),
            ]
            for source in health["data"]["sources"]
        ],
        "p{5.2cm}p{3.4cm}p{4.4cm}r",
        "Licences are reproduced from data_sources; TfL data is published under the OGL v3.0.",
    )

    critical = []
    seen_names = set()
    for station in analytics["data"].get("criticalStations", []):
        if station["name"] in seen_names:
            continue
        seen_names.add(station["name"])
        critical.append(
            [
                station["name"],
                str(station.get("degree") or 0),
                "Yes" if station.get("articulation") else "No",
            ]
        )
        if len(critical) >= 8:
            break
    write_table(
        "tab-criticas",
        "Critical stations by graph degree and articulation",
        "tab:critical",
        ["Station", "Degree", "Articulation"],
        critical,
        "lrr",
        "An articulation point disconnects the graph when removed; degree counts distinct station neighbours.",
    )

    impact_rows = []
    for row in sorted(
        analytics["data"].get("lineImpact", []),
        key=lambda item: item.get("stationsOutsideLargest") or 0,
        reverse=True,
    )[:6]:
        impact_rows.append(
            [
                row["lineName"],
                str(row.get("stationsServed") or 0),
                str(row.get("isolatedStations") or 0),
                str(row.get("stationsOutsideLargest") or 0),
            ]
        )
    write_table(
        "tab-impacto",
        "Topological impact of a single line failure",
        "tab:impact",
        ["Line", "Stations served", "Isolated", "Outside largest"],
        impact_rows,
        "lrrr",
        "Scenario only: removes the line and recomputes connected components.",
    )

    write_table(
        "tab-jobs",
        "Recent scheduled sync jobs",
        "tab:jobs",
        ["Job", "Status", "Duration (ms)", "Records upserted"],
        [
            [
                job["jobName"],
                job["status"],
                str(job.get("durationMs") or "—"),
                str(job.get("recordsUpserted") or "—"),
            ]
            for job in health["data"]["jobs"][:7]
        ],
        "llrr",
        "Every scheduled run writes a job record; the health endpoint exposes the latest ten.",
    )


def macros(values: dict[str, str]) -> None:
    lines = ["% Gerado por gerar_relatorio.py -- não editar à mão.", ""]
    for name, value in values.items():
        lines.append(rf"\newcommand{{\{name}}}{{{tex_escape(value)}}}")
    (DADOS / "macros.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def capture_screens() -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("  ! playwright indisponível; capturas ignoradas")
        return
    pages = [("cco", "/"), ("dashboard", "/dashboard"), ("analytics", "/analytics")]
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge")
            page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            for name, path in pages:
                print(f"  - captura {path}")
                page.goto(f"{SITE}{path}", wait_until="domcontentloaded", timeout=90_000)
                page.wait_for_timeout(15_000 if path == "/" else 10_000)
                page.screenshot(path=str(TELAS / f"{name}.png"))
            browser.close()
    except Exception as error:  # noqa: BLE001 - captura opcional
        print(f"  ! captura falhou: {error}")
        return
    APRESENTACAO.mkdir(parents=True, exist_ok=True)
    for name in ["cco", "dashboard", "analytics"]:
        (APRESENTACAO / f"tela-{name}.png").write_bytes((TELAS / f"{name}.png").read_bytes())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-screens", action="store_true")
    args = parser.parse_args()

    for directory in [DADOS, FIG, TELAS, TAB, APRESENTACAO]:
        directory.mkdir(parents=True, exist_ok=True)

    now = datetime.now(timezone.utc)
    print("-> A recolher API e contagens")
    status = fetch_json("/network/status")
    network = fetch_json("/network")
    dashboard = fetch_json("/dashboard/summary")
    history = fetch_json("/dashboard/history?hours=24")
    lines = {"data": status["data"].get("lines", []), "meta": status["meta"]}
    disruptions = fetch_json("/disruptions")
    analytics = fetch_json("/analytics/network")
    footfall = fetch_json("/analytics/footfall/summary?days=30&limit=8")
    annual = fetch_json("/analytics/annual/summary?limit=8")
    boardings = fetch_json("/analytics/boardings")
    health = fetch_json("/data-health")
    sources = fetch_json("/sources")

    counts: dict[str, int | None] = {}
    for key, (table, query) in COUNTS.items():
        counts[key] = count_rows(table, query)

    bands = {"normal": 0, "attention": 0, "severe": 0, "closure": 0, "unknown": 0}
    for alert in disruptions["data"]:
        bands[alert.get("band", "unknown")] = bands.get(alert.get("band", "unknown"), 0) + 1

    latest = boardings["data"]["latestYear"]
    latest_rows = [
        row
        for row in boardings["data"]["lines"]
        if row.get("latestYear") == latest and row.get("lineId")
    ]
    latest_rows.sort(key=lambda row: row.get("latestBoardings") or 0, reverse=True)
    boardings_total = sum(row.get("latestBoardings") or 0 for row in latest_rows)

    summary = status["data"]["summary"]
    line_band_counts = {"normal": 0, "attention": 0, "severe": 0, "closure": 0, "unknown": 0}
    for line in status["data"].get("lines", []):
        band = (line.get("status") or {}).get("band") or "unknown"
        line_band_counts[band] = line_band_counts.get(band, 0) + 1
    # A summary e a lista de linhas podem divergir por alguns segundos; o relatório
    # usa a contagem recomputada para manter o texto e a tabela coerentes.
    summary.update(line_band_counts)
    footfall_data = footfall["data"]
    annual_data = annual["data"]
    graph = analytics["data"]["graph"]
    accessibility = analytics["data"]["accessibility"]

    source_summary = {
        "ok": sum(1 for source in health["data"]["sources"] if source.get("status") == "ok"),
        "error": sum(1 for source in health["data"]["sources"] if source.get("status") == "error"),
        "not_synced": sum(
            1 for source in health["data"]["sources"] if source.get("status") == "not_synced"
        ),
    }

    generated = london_now(now)
    fetched = london_now(parse_iso(status["meta"].get("fetchedAt")) or now)
    captured = short_date(summary.get("lastCapturedAt")) + " " + short_time(summary.get("lastCapturedAt"))
    footfall_lag = None
    if footfall_data.get("latestDate"):
        footfall_lag = (
            datetime.fromisoformat(f"{now.astimezone(LONDON).date()}T00:00:00+00:00")
            - datetime.fromisoformat(f"{footfall_data['latestDate']}T00:00:00+00:00")
        ).days

    dataset_total = sum(
        counts.get(key) or 0
        for key in [
            "footfall_rows",
            "annual_rows",
            "numbat_rows",
            "link_flow_rows",
            "train_loading_rows",
            "rods_rows",
        ]
    )

    resumo = {
        "generatedAt": now.isoformat(),
        "generated": generated,
        "api": API,
        "site": SITE,
        "summary": summary,
        "counts": counts,
        "bands": bands,
        "disruptions": {
            "active": summary.get("disruptionsActive"),
            "bands": bands,
            "top": sorted(
                disruptions["data"],
                key=lambda alert: (
                    {"closure": 0, "severe": 1, "attention": 2, "unknown": 3}.get(alert.get("band"), 9),
                    alert.get("lastSeenAt") or "",
                ),
            )[:10],
        },
        "history": {
            "coverage": history["data"]["coverage"],
            "series": history["data"]["series"],
            "topDisrupted": history["data"]["topDisruptedLines"][:6],
        },
        "footfall": {
            "latestDate": footfall_data.get("latestDate"),
            "firstDate": footfall_data.get("firstDate"),
            "lastDate": footfall_data.get("lastDate"),
            "stationsWithData": footfall_data.get("stationsWithData"),
            "totalEntries": footfall_data.get("totalEntries"),
            "totalExits": footfall_data.get("totalExits"),
            "topStations": footfall_data.get("topStations")[:8],
            "lagDays": footfall_lag,
        },
        "annual": {
            "year": annual_data.get("year"),
            "stationCount": annual_data.get("stationCount"),
            "total": annual_data.get("totalAnnualEntriesExits"),
            "topStations": annual_data.get("topStations")[:5],
        },
        "boardings": {
            "years": boardings["data"].get("years"),
            "latestYear": latest,
            "total": boardings_total,
            "top": [
                {
                    "lineId": row.get("lineId"),
                    "lineName": row.get("lineName"),
                    "boardings": row.get("latestBoardings"),
                }
                for row in latest_rows[:8]
            ],
        },
        "analytics": {
            "graph": graph,
            "accessibility": accessibility,
            "criticalStations": analytics["data"].get("criticalStations", [])[:8],
            "lineImpact": analytics["data"].get("lineImpact", [])[:8],
        },
        "health": {
            "sources": health["data"]["sources"],
            "jobs": health["data"]["jobs"],
            "retention": health["data"]["retention"],
            "summary": source_summary,
        },
        "sources": sources["data"],
        "meta": {
            "fetched": fetched,
            "captured": captured,
            "ageSeconds": status["meta"].get("ageSeconds"),
            "dataSourceStatus": status["meta"].get("dataSourceStatus"),
            "isStale": status["meta"].get("isStale"),
        },
    }
    (DADOS / "resumo.json").write_text(json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")

    macros(
        {
            "ReportDate": now.astimezone(LONDON).strftime("%B %Y"),
            "GeneratedAt": generated,
            "FetchedAt": fetched,
            "CapturedAt": captured,
            "LinesTotal": int_text(summary.get("linesTotal")),
            "StationsTotal": int_text(summary.get("stationsTotal")),
            "LineStations": int_text(counts.get("line_stations")),
            "LinePaths": int_text(counts.get("line_paths")),
            "Entrances": int_text(counts.get("entrances")),
            "FootfallRows": int_text(counts.get("footfall_rows")),
            "AnnualRows": int_text(counts.get("annual_rows")),
            "NumbatRows": int_text(counts.get("numbat_rows")),
            "LinkFlowRows": int_text(counts.get("link_flow_rows")),
            "TrainLoadingRows": int_text(counts.get("train_loading_rows")),
            "RodsRows": int_text(counts.get("rods_rows")),
            "StatusSnapshots": int_text(counts.get("status_snapshots")),
            "DisruptionRows": int_text(counts.get("disruption_rows")),
            "DatasetRows": int_text(dataset_total),
            "NormalLines": int_text(summary.get("normal")),
            "AttentionLines": int_text(summary.get("attention")),
            "SevereLines": int_text(summary.get("severe")),
            "ClosureLines": int_text(summary.get("closure")),
            "UnknownLines": int_text(summary.get("unknown")),
            "ActiveAlerts": int_text(summary.get("disruptionsActive")),
            "StationsAffected": int_text(summary.get("stationsAffected")),
            "AgeSeconds": int_text(status["meta"].get("ageSeconds")),
            "SourceState": status["meta"].get("dataSourceStatus") or "unknown",
            "HistoryBuckets": int_text(history["data"]["coverage"].get("buckets")),
            "HistorySamples": int_text(history["data"]["coverage"].get("samples")),
            "HistoryFirst": short_date(history["data"]["coverage"].get("firstBucket")),
            "HistoryLast": short_date(history["data"]["coverage"].get("lastBucket")),
            "FootfallLatest": short_date(footfall_data.get("latestDate")),
            "FootfallFirst": short_date(footfall_data.get("firstDate")),
            "FootfallStations": int_text(footfall_data.get("stationsWithData")),
            "FootfallEntries": compact(footfall_data.get("totalEntries")),
            "FootfallExits": compact(footfall_data.get("totalExits")),
            "FootfallLagDays": int_text(footfall_lag),
            "AnnualYear": str(annual_data.get("year") or "—"),
            "AnnualStations": int_text(annual_data.get("stationCount")),
            "AnnualTotal": compact(annual_data.get("totalAnnualEntriesExits"), 2),
            "BoardingsYear": str(latest or "—"),
            "BoardingsTotal": compact(boardings_total, 2),
            "BoardingsLines": int_text(len(latest_rows)),
            "Lifts": int_text(accessibility.get("withLifts")),
            "Toilets": int_text(accessibility.get("withToilets")),
            "Wifi": int_text(accessibility.get("withWifi")),
            "StepFreeKnown": int_text(accessibility.get("stepFreeKnown")),
            "Interchanges": int_text(accessibility.get("interchanges")),
            "MissingZone": int_text(accessibility.get("missingZone")),
            "GraphLinks": int_text(graph.get("undirectedLinks")),
            "TransferLinks": int_text(graph.get("transferLinks")),
            "Components": int_text(graph.get("components")),
            "LargestComponent": int_text(graph.get("largestComponent")),
            "IsolatedStations": int_text(graph.get("isolatedStations")),
            "SourcesTotal": int_text(len(health["data"]["sources"])),
            "SourcesOk": int_text(source_summary["ok"]),
            "SourcesNotSynced": int_text(source_summary["not_synced"]),
            "SourcesError": int_text(source_summary["error"]),
            "TestsTotal": "60",
        }
    )

    print("-> A desenhar figuras")
    fig_architecture(dark=False)
    fig_architecture(dark=True)
    fig_network(network, dark=False)
    fig_network(network, dark=True)
    fig_datasets(counts, dark=False)
    fig_datasets(counts, dark=True)
    fig_status(summary, dark=False)
    fig_status(summary, dark=True)
    fig_history(history, dark=False)
    fig_history(history, dark=True)
    fig_boardings(boardings, dark=False)
    fig_boardings(boardings, dark=True)
    fig_footfall(footfall, dark=False)
    fig_footfall(footfall, dark=True)
    fig_impact(analytics, dark=False)
    fig_impact(analytics, dark=True)

    print("-> A escrever tabelas")
    build_tables(network, lines, boardings, footfall, health, counts, analytics)

    if not args.skip_screens:
        print("-> A capturar a aplicação")
        capture_screens()

    print(f"OK Dados, figuras e tabelas atualizados. Gerado em {generated}.")


if __name__ == "__main__":
    main()
