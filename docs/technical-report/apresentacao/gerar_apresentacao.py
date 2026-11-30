#!/usr/bin/env python3
"""Gera a apresentação PDF da Vidrey's Report no layout escuro do site.

Lê dados/resumo.json, as figuras escuras e as capturas de ecrã, escreve um HTML
1280x720 autossuficiente (Inter embutida) e imprime com Edge headless.

Uso:
    python gerar_apresentacao.py
    python gerar_apresentacao.py --skip-verify
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
DADOS = ROOT / "dados"
FIG = ROOT / "figuras"
ASSETS = ROOT / "assets"

HTML_PATH = BASE / "apresentacao.html"
CSS_PATH = BASE / "estilo.css"
PDF_PATH = BASE / "vidreys-report_london-digital-twin.pdf"

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

BRAND = "Vidrey's Report"
TAGLINE = "Railway Audits"

CSS = r"""
@page { size: 1280px 720px; margin: 0; }

* { box-sizing: border-box; }

:root {
  --bg: #070b12;
  --panel: #0b111b;
  --panel2: #111a28;
  --line: rgba(148, 163, 184, 0.18);
  --accent: #39d0ff;
  --brass: #c9a227;
  --brass-soft: #e3c766;
  --text: #e6edf3;
  --muted: #8b9bb4;
  --dim: #5f6e80;
  --ok: #2e7d5b;
  --warn: #b07a12;
  --bad: #b3261e;
  --mono: "Cascadia Mono", "SFMono-Regular", Consolas, monospace;
}

html, body { margin: 0; padding: 0; background: var(--bg); }

body {
  font-family: "Inter", "Segoe UI", system-ui, sans-serif;
  color: var(--text);
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
  font-feature-settings: "cv02" 1, "cv03" 1, "cv04" 1;
}

.slide {
  position: relative;
  width: 1280px;
  height: 720px;
  padding: 38px 58px 54px;
  overflow: hidden;
  background:
    radial-gradient(900px 420px at 10% -12%, rgba(201, 162, 39, 0.08), transparent 62%),
    radial-gradient(820px 400px at 95% -5%, rgba(57, 208, 255, 0.08), transparent 58%),
    var(--bg);
  break-after: page;
  page-break-after: always;
}

.slide:last-child { break-after: auto; page-break-after: auto; }

.s-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(201, 162, 39, 0.55);
}

.brand svg { display: block; width: 168px; height: auto; }

.subject {
  font-family: var(--mono);
  font-size: 10px;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: var(--muted);
}

.kicker {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  margin: 0 0 7px;
  font-family: var(--mono);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: var(--accent);
}

.kicker::before {
  content: "";
  width: 6px;
  height: 6px;
  border-radius: 2px;
  background: var(--accent);
}

h2 {
  margin: 0 0 6px;
  font-size: 30px;
  line-height: 1.12;
  font-weight: 650;
  letter-spacing: -0.02em;
}

.sub {
  margin: 0;
  max-width: 1020px;
  font-size: 13.5px;
  line-height: 1.45;
  color: var(--muted);
}

.s-body { margin-top: 18px; }

.s-foot {
  position: absolute;
  left: 58px;
  right: 58px;
  bottom: 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  font-family: var(--mono);
  font-size: 8.5px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--dim);
}

.page {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 28px;
  height: 21px;
  padding: 0 7px;
  border-radius: 5px;
  background: var(--brass);
  color: #0a1523;
  font-weight: 700;
  font-size: 10px;
}

/* Cover */
.cover { padding: 58px 68px 48px; }
.cover .cover-logo svg { width: 430px; height: auto; }
.cover .cover-body { position: absolute; left: 68px; right: 68px; top: 250px; }
.cover .cover-kicker {
  margin: 0 0 10px;
  font-family: var(--mono);
  font-size: 11px;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  color: var(--brass-soft);
}
.cover h1 {
  margin: 0;
  font-size: 58px;
  line-height: 1.02;
  letter-spacing: -0.03em;
  font-weight: 680;
}
.cover .cover-sub {
  margin: 18px 0 0;
  max-width: 820px;
  font-size: 19px;
  line-height: 1.45;
  color: #b9c5d4;
}
.cover .cover-meta {
  position: absolute;
  left: 68px;
  right: 68px;
  bottom: 48px;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 30px;
  border-top: 1px solid var(--line);
  padding-top: 14px;
}
.cover .cover-meta p { margin: 0; font-size: 11px; line-height: 1.6; color: var(--muted); }
.cover .cover-meta strong { color: var(--text); font-weight: 600; }
.cover .links { font-size: 10px; color: var(--dim); }

/* Layout helpers */
.grid { display: grid; gap: 14px; }
.g2 { grid-template-columns: 1fr 1fr; }
.g3 { grid-template-columns: repeat(3, 1fr); }
.g4 { grid-template-columns: repeat(4, 1fr); }
.g6 { grid-template-columns: repeat(6, 1fr); }
.split { display: grid; grid-template-columns: 1.35fr 1fr; gap: 22px; align-items: start; }

.panel {
  border: 1px solid var(--line);
  border-radius: 12px;
  background: rgba(11, 17, 27, 0.9);
  padding: 14px 16px;
}
.panel h3 {
  margin: 0 0 8px;
  font-size: 11px;
  font-family: var(--mono);
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--muted);
}
.panel p { margin: 0; font-size: 11.5px; line-height: 1.5; color: #c4d0de; }
.panel p + p { margin-top: 7px; }

.stat {
  border: 1px solid var(--line);
  border-top: 2px solid var(--brass);
  border-radius: 10px;
  background: rgba(11, 17, 27, 0.9);
  padding: 12px 13px;
}
.stat .label {
  margin: 0;
  font-family: var(--mono);
  font-size: 8.5px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--muted);
}
.stat .value {
  margin: 6px 0 0;
  font-size: 26px;
  line-height: 1;
  font-weight: 680;
  font-variant-numeric: tabular-nums;
}
.stat .hint { margin: 5px 0 0; font-size: 8.5px; color: var(--dim); }

.lede { margin: 0 0 12px; font-size: 13px; line-height: 1.5; color: var(--muted); }
.mono { font-family: var(--mono); font-size: 0.92em; }

ul.tight { margin: 0; padding-left: 16px; }
ul.tight li { margin: 6px 0; font-size: 11.5px; line-height: 1.45; color: #c4d0de; }
ul.tight li strong { color: var(--text); }

.chip {
  display: inline-block;
  padding: 3px 7px;
  border-radius: 5px;
  font-family: var(--mono);
  font-size: 8.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.chip.ok { color: #9be2c2; background: rgba(46, 125, 91, 0.2); }
.chip.warn { color: #f0c97a; background: rgba(176, 122, 18, 0.2); }
.chip.bad { color: #f2a29c; background: rgba(179, 38, 30, 0.2); }
.chip.neutral { color: #c4d0de; background: rgba(139, 155, 180, 0.16); }

table { width: 100%; border-collapse: collapse; font-size: 10.5px; }
th {
  text-align: left;
  padding: 6px 8px;
  font-family: var(--mono);
  font-size: 8px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--muted);
  background: rgba(17, 26, 40, 0.8);
  border-bottom: 1px solid var(--line);
}
td { padding: 5.5px 8px; border-bottom: 1px solid rgba(148, 163, 184, 0.1); color: #c4d0de; }
.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
tr:last-child td { border-bottom: 0; }

.figure { margin: 0; }
.figure img { display: block; width: 100%; border-radius: 10px; border: 1px solid var(--line); }
.figure figcaption { margin-top: 6px; font-size: 9px; line-height: 1.4; color: var(--dim); }

.shot {
  display: block;
  width: 100%;
  border-radius: 10px;
  border: 1px solid var(--line);
}

.find-col {
  border: 1px solid var(--line);
  border-top: 2px solid var(--line);
  border-radius: 10px;
  background: rgba(11, 17, 27, 0.9);
  padding: 13px 15px;
}
.find-col.strength { border-top-color: var(--ok); }
.find-col.risk { border-top-color: var(--bad); }
.find-col.action { border-top-color: var(--brass); }
.find-col h3 {
  margin: 0 0 8px;
  font-family: var(--mono);
  font-size: 9px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--muted);
}
.find { padding: 8px 0; border-bottom: 1px solid rgba(148, 163, 184, 0.1); }
.find:last-child { border-bottom: 0; }
.find-title { margin: 0; font-size: 11.5px; font-weight: 650; color: var(--text); }
.find-body { margin: 4px 0 0; font-size: 10px; line-height: 1.45; color: #b9c5d4; }
.find-evidence { margin: 5px 0 0; font-family: var(--mono); font-size: 8px; line-height: 1.4; color: var(--dim); }

.callout {
  border-left: 3px solid var(--accent);
  border-radius: 0 8px 8px 0;
  background: rgba(57, 208, 255, 0.06);
  padding: 10px 13px;
  font-size: 10.5px;
  line-height: 1.5;
  color: #c4d0de;
}
.callout.warn { border-left-color: var(--brass); background: rgba(201, 162, 39, 0.07); }
.callout strong { color: var(--text); }

.cover .links a { color: var(--muted); text-decoration: none; }

.flow { display: flex; align-items: stretch; gap: 8px; }
.flow .node {
  flex: 1;
  border: 1px solid var(--line);
  border-top: 2px solid var(--brass);
  border-radius: 10px;
  background: rgba(11, 17, 27, 0.92);
  padding: 12px 13px;
}
.flow .node h4 {
  margin: 0;
  font-family: var(--mono);
  font-size: 9px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--muted);
}
.flow .node strong { display: block; margin: 5px 0 0; font-size: 12px; color: var(--text); }
.flow .node p { margin: 4px 0 0; font-size: 9.5px; line-height: 1.4; color: var(--muted); }
.flow .arrow { display: flex; align-items: center; color: var(--accent); font-size: 20px; }
"""


def load_fonts_css() -> str:
    url = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"
    try:
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                )
            },
        )
        with urllib.request.urlopen(request, timeout=45) as response:
            css = response.read().decode("utf-8")
        faces = re.findall(r"/\*\s*latin\s*\*/\s*@font-face\s*\{([^}]+)\}", css)
        blocks = []
        for body in faces:
            weight = re.search(r"font-weight:\s*(\d+)", body)
            source = re.search(r"url\((https:[^)]+\.woff2)\)", body)
            if not source:
                continue
            with urllib.request.urlopen(source.group(1), timeout=45) as response:
                encoded = base64.b64encode(response.read()).decode("ascii")
            blocks.append(
                "@font-face{font-family:'Inter';font-style:normal;"
                f"font-weight:{weight.group(1) if weight else '400'};font-display:swap;"
                f"src:url(data:font/woff2;base64,{encoded}) format('woff2');}}"
            )
        if blocks:
            return "\n".join(blocks)
    except Exception as error:  # noqa: BLE001 - fallback de fonte
        print(f"  ! Inter não embutida: {error}")
    return ""


def int_text(value: int | float | None) -> str:
    return "—" if value is None else f"{int(value):,}"


def compact(value: int | float | None, digits: int = 1) -> str:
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


def pct(value: float | None) -> str:
    return "—" if value is None else f"{round(value * 100)}%"


def logo_svg() -> str:
    return (ASSETS / "vidrey-logo-dark.svg").read_text(encoding="utf-8")


def head(page: int, total: int) -> str:
    return f"""
  <header class="s-head">
    <div class="brand">{logo_svg()}</div>
    <div class="subject">London Digital Twin</div>
  </header>"""


def foot(page: int, total: int) -> str:
    return f"""
  <footer class="s-foot">
    <span>Vidrey's Report — Railway Audits</span>
    <span>Independent report · not affiliated with TfL</span>
    <span class="page">{page:02d} / {total}</span>
  </footer>"""


def slide(page: int, total: int, kicker: str, title: str, subtitle: str, body: str) -> str:
    return f"""
<section class="slide">
  {head(page, total)}
  <div class="s-body">
    <p class="kicker">{kicker}</p>
    <h2>{title}</h2>
    <p class="sub">{subtitle}</p>
    <div style="margin-top:16px">{body}</div>
  </div>
  {foot(page, total)}
</section>"""


def stat(label: str, value: str, hint: str) -> str:
    return f'<div class="stat"><p class="label">{label}</p><p class="value">{value}</p><p class="hint">{hint}</p></div>'


def build(data: dict) -> str:
    total = 18
    summary = data["summary"]
    counts = data["counts"]
    history = data["history"]
    footfall = data["footfall"]
    annual = data["annual"]
    boardings = data["boardings"]
    analytics = data["analytics"]
    health = data["health"]
    meta = data["meta"]
    bands = data["bands"]
    footfall_lag = footfall.get("lagDays")
    top_boardings = boardings.get("top", [])[:6]
    sources = health.get("sources", [])
    jobs = health.get("jobs", [])[:5]
    graph = analytics.get("graph", {})
    access = analytics.get("accessibility", {})
    source_summary = health.get("summary", {})

    slides: list[str] = []

    # 1 — Cover
    slides.append(f"""
<section class="slide cover">
  <div class="cover-logo">{logo_svg()}</div>
  <div class="cover-body">
    <p class="cover-kicker">Technical report · {data['generated']}</p>
    <h1>London Digital Twin</h1>
    <p class="cover-sub">Architecture, data pipeline and operational assurance for a
    metro and rail digital twin built on Transport for London open data.</p>
  </div>
  <div class="cover-meta">
    <div>
      <p><strong>Andrey Moura Gouvêa</strong> · RA 270072</p>
      <p><strong>Vitor Nogueira de Toledo</strong> · RA 255661</p>
      <p class="links"><a href="https://www.linkedin.com/in/andrey-gouv%C3%AAa-192b65336/">linkedin.com/in/andrey-gouvêa-192b65336</a></p>
      <p class="links"><a href="https://www.linkedin.com/in/vitor-nogueira-df/">linkedin.com/in/vitor-nogueira-df</a></p>
    </div>
    <div>
      <p><strong>London Subway</strong></p>
      <p>Prepared by Vidrey's Report — Railway Audits</p>
      <p class="links">Independent report · not affiliated with TfL</p>
    </div>
    <div style="text-align:right">
      <p><strong>20 lines · 509 stations</strong></p>
      <p>{int_text(counts['footfall_rows'])} footfall records</p>
      <p class="links">November 2026</p>
    </div>
  </div>
</section>""")

    # 2 — Executive summary
    slides.append(
        slide(
            2,
            total,
            "01 · Executive summary",
            "A complete, auditable view of the network",
            "The platform normalises live TfL status, disruptions and six published datasets into one read-only API, with timestamps and quality flags on every response.",
            f"""
      <div class="grid g6">
        {stat('Lines', int_text(summary.get('linesTotal')), 'all with geometry')}
        {stat('Stations', int_text(summary.get('stationsTotal')), 'canonical NaPTAN')}
        {stat('Good service', int_text(summary.get('normal')), 'current snapshot')}
        {stat('Severe', int_text(summary.get('severe')), 'current snapshot')}
        {stat('Active alerts', int_text(summary.get('disruptionsActive')), 'current snapshot')}
        {stat('Stored records', int_text(counts.get('footfall_rows', 0) + counts.get('annual_rows', 0) + counts.get('numbat_rows', 0) + counts.get('link_flow_rows', 0) + counts.get('train_loading_rows', 0) + counts.get('rods_rows', 0)), 'six datasets')}
      </div>
      <div class="grid g2" style="margin-top:16px">
        <div class="panel">
          <h3>What is audited</h3>
          <ul class="tight">
            <li><strong>Coverage:</strong> {int_text(counts.get('line_stations'))} line–station links, {int_text(counts.get('line_paths'))} geometries, {int_text(counts.get('entrances'))} entrances.</li>
            <li><strong>Freshness:</strong> status age {int_text(meta.get('ageSeconds'))} s at generation; the cache is <span class="chip {'warn' if meta.get('isStale') else 'ok'}">{meta.get('dataSourceStatus')}</span>.</li>
            <li><strong>Governance:</strong> public read-only API, RLS on every table, no service role in the browser.</li>
          </ul>
        </div>
        <div class="panel">
          <h3>What is not claimed</h3>
          <ul class="tight">
            <li>No real-time occupancy: the crowding and RODS profiles are from 2017.</li>
            <li>No PTAL and no inferred step-free access; the value is unavailable, not estimated.</li>
            <li>No fares, ticketing or revenue analysis.</li>
          </ul>
        </div>
      </div>""",
        )
    )

    # 3 — Architecture
    slides.append(
        slide(
            3,
            total,
            "02 · Architecture",
            "One read-only contract between TfL and the interface",
            "Ingestion writes to Postgres/PostGIS; the Edge Function exposes a normalised API; the React frontend consumes only that API.",
            f"""
      <div class="flow">
        <div class="node"><h4>Sources</h4><strong>TfL</strong><p>Unified API + open data (OGL)</p></div>
        <div class="arrow">→</div>
        <div class="node"><h4>Ingestion</h4><strong>Jobs + cron</strong><p>Normalise, validate, upsert</p></div>
        <div class="arrow">→</div>
        <div class="node"><h4>Storage</h4><strong>Postgres + PostGIS</strong><p>RLS, partitions, history</p></div>
        <div class="arrow">→</div>
        <div class="node"><h4>Contract</h4><strong>Edge API</strong><p>Hono, cache, CORS, metadata</p></div>
        <div class="arrow">→</div>
        <div class="node"><h4>Surface</h4><strong>React + MapLibre</strong><p>Static build on GitHub Pages</p></div>
      </div>
      <div class="grid g3" style="margin-top:18px">
        <div class="panel"><h3>Public read model</h3><p>The browser receives the anon key and read-only endpoints. The service role stays server-side; there are no public writes.</p></div>
        <div class="panel"><h3>Independent releases</h3><p>Frontend on GitHub Pages, API on the Supabase Edge Function. A push does not redeploy the function, and vice versa.</p></div>
        <div class="panel"><h3>Automation</h3><p><span class="mono">pg_cron</span>: status every 2 min, disruptions every 5 min, reference 03:15, cleanup 03:45.</p></div>
      </div>
      <div class="callout" style="margin-top:14px">
        <strong>Realtime:</strong> Supabase Realtime notifies the frontend of new snapshots; a 60-second
        poll is the fallback if the websocket drops.
      </div>""",
        )
    )

    # 4 — Sources
    slides.append(
        slide(
            4,
            total,
            "03 · Data sources",
            "Live status and six historical datasets",
            "Every source is registered with a publisher and a licence; the API classifies each value as reported, derived or historical.",
            f"""
      <div class="grid g3">
        <div class="panel">
          <h3>Live · TfL Unified API</h3>
          <ul class="tight">
            <li>Line status and severity</li>
            <li>Disruptions and affected stops</li>
            <li>Arrival predictions</li>
            <li>Borough boundaries (ONS)</li>
          </ul>
        </div>
        <div class="panel">
          <h3>Historical · TfL Open Data</h3>
          <ul class="tight">
            <li>Footfall 2025–2026 ({int_text(counts.get('footfall_rows'))})</li>
            <li>Annual counts 2025 ({int_text(counts.get('annual_rows'))})</li>
            <li>NUMBAT boardings ({int_text(counts.get('numbat_rows'))})</li>
            <li>Link flows, loadings, RODS (2017)</li>
          </ul>
        </div>
        <div class="panel">
          <h3>Licences</h3>
          <ul class="tight">
            <li>TfL data: OGL v3.0</li>
            <li>ONS boundaries: OGL v3.0</li>
            <li>OpenStreetMap: ODbL</li>
            <li>Attribution reproduced in the UI and PDF</li>
          </ul>
        </div>
      </div>
      <div class="callout" style="margin-top:16px">
        <strong>Vintage is part of the data.</strong> Four of the six datasets describe 2017;
        they remain useful for capacity and resilience analysis, but they are never presented as
        current occupancy.
      </div>""",
        )
    )

    # 5 — Freshness
    slides.append(
        slide(
            5,
            total,
            "04 · Ingestion",
            "Freshness is measured, not assumed",
            "The status feed is synced every two minutes; the API cache has a 60-second TTL, so a snapshot can be flagged stale while still current.",
            f"""
      <div class="grid g3">
        {stat('Status age', f"{int_text(meta.get('ageSeconds'))} s", 'at generation')}
        {stat('Cache state', str(meta.get('dataSourceStatus', '—')), 'isStale: ' + str(meta.get('isStale')).lower())}
        {stat('Last capture', data['meta'].get('captured', '—').split(' ')[-1], data['meta'].get('captured', '—')[:11])}
      </div>
      <div class="grid g2" style="margin-top:16px">
        <div class="panel">
          <h3>Schedule</h3>
          <table>
            <thead><tr><th>Job</th><th>Cadence</th><th>Purpose</th></tr></thead>
            <tbody>
              <tr><td>sync-status</td><td>2 min</td><td>Line status and snapshot</td></tr>
              <tr><td>sync-disruptions</td><td>5 min</td><td>Alerts and affected stops</td></tr>
              <tr><td>sync-reference</td><td>03:15</td><td>Lines, stations, geometry</td></tr>
              <tr><td>sync-cleanup</td><td>03:45</td><td>Retention and partitions</td></tr>
            </tbody>
          </table>
        </div>
        <div class="panel">
          <h3>Hourly history</h3>
          <ul class="tight">
            <li>{int_text(history['coverage'].get('buckets'))} buckets · {int_text(history['coverage'].get('samples'))} samples in 24 h.</li>
            <li>Aggregated from snapshots, not recomputed from the UI.</li>
            <li>Overnight closure band is a service pattern, not missing data.</li>
          </ul>
          <div class="callout" style="margin-top:10px">A stale cache is an age flag; an unavailable feed is an error. The UI shows both.</div>
        </div>
      </div>""",
        )
    )

    # 6 — Data model
    slides.append(
        slide(
            6,
            total,
            "05 · Data model",
            "Small schema, explicit security model",
            "The inventory is relational; history is partitioned; every public table has RLS and no public write policy.",
            f"""
      <div class="grid g4">
        {stat('Line–station links', int_text(counts.get('line_stations')), 'referential join')}
        {stat('Status snapshots', int_text(counts.get('status_snapshots')), 'line-level history')}
        {stat('Disruption records', int_text(counts.get('disruption_rows')), 'with affected stops')}
        {stat('Dataset records', int_text(counts.get('footfall_rows', 0) + counts.get('annual_rows', 0) + counts.get('numbat_rows', 0) + counts.get('link_flow_rows', 0) + counts.get('train_loading_rows', 0) + counts.get('rods_rows', 0)), 'six datasets')}
      </div>
      <div class="grid g2" style="margin-top:16px">
        <div class="panel">
          <h3>Entities</h3>
          <ul class="tight">
            <li><span class="mono">lines</span>, <span class="mono">stations</span>, <span class="mono">line_stations</span>, <span class="mono">line_paths</span></li>
            <li>Status snapshots and disruptions</li>
            <li>Traffic snapshots and crowding profiles</li>
            <li>Hourly partitions for the dashboard</li>
          </ul>
        </div>
        <div class="panel">
          <h3>Security</h3>
          <ul class="tight">
            <li><span class="mono">SELECT</span> for anon/authenticated on data tables</li>
            <li>No public insert, update or delete</li>
            <li>Favourites and alerts scoped to <span class="mono">auth.uid()</span></li>
            <li>Service role only on the server</li>
          </ul>
        </div>
      </div>""",
        )
    )

    # 7 — API
    slides.append(
        slide(
            7,
            total,
            "06 · API",
            "Every response carries its own audit trail",
            "The envelope is consistent across endpoints; the metadata is what makes a figure defensible.",
            f"""
      <div class="grid g2">
        <div class="panel">
          <h3>Envelope</h3>
          <table>
            <thead><tr><th>Field</th><th>Meaning</th></tr></thead>
            <tbody>
              <tr><td class="mono">data</td><td>Normalised payload</td></tr>
              <tr><td class="mono">meta.fetchedAt</td><td>Upstream collection time</td></tr>
              <tr><td class="mono">meta.ageSeconds</td><td>Age at response time</td></tr>
              <tr><td class="mono">meta.isStale</td><td>Cache TTL exceeded</td></tr>
              <tr><td class="mono">meta.dataQuality</td><td>Reported, derived, historical, scenario</td></tr>
              <tr><td class="mono">error.code</td><td>Stable failure code</td></tr>
            </tbody>
          </table>
        </div>
        <div class="panel">
          <h3>Surface</h3>
          <ul class="tight">
            <li><span class="mono">/network</span> and <span class="mono">/network/status</span></li>
            <li><span class="mono">/dashboard/summary</span> and <span class="mono">/dashboard/history</span></li>
            <li><span class="mono">/analytics/network</span>, footfall, annual, boardings</li>
            <li><span class="mono">/data-health</span> and <span class="mono">/sources</span></li>
          </ul>
          <div class="callout" style="margin-top:10px">
            CORS is an exact allowlist; a disallowed origin gets a structured 403, never a wildcard.
          </div>
        </div>
      </div>""",
        )
    )

    # 8 — CCO screenshot
    slides.append(
        slide(
            8,
            total,
            "07 · Control room",
            "The map is the primary surface",
            "Line, station, disruption and history panels share one selection model; the filter panel and the detail panel never hide the network.",
            f"""
      <img class="shot" src="../figuras/telas/cco.png" alt="Control room" style="height:410px; object-fit:cover; object-position:top" />
      <p class="lede" style="margin-top:8px">Live control room with the operational summary and filter panel; the exact snapshot counts are on the next slide.</p>""",
        )
    )

    # 9 — Status
    slides.append(
        slide(
            9,
            total,
            "08 · Operations",
            "Operating state at generation time",
            "The snapshot is point-in-time; the chart and the line table are generated from the same per-line records.",
            f"""
      <div class="split">
        <figure class="figure">
          <img src="../figuras/fig-estado-dark.png" alt="Status distribution" />
          <figcaption>Good service {int_text(summary.get('normal'))} · attention {int_text(summary.get('attention'))} · severe {int_text(summary.get('severe'))} · closure {int_text(summary.get('closure'))}.</figcaption>
        </figure>
        <div class="grid" style="gap:12px">
          {stat('Normal', int_text(summary.get('normal')), 'of ' + int_text(summary.get('linesTotal')) + ' lines')}
          {stat('With disruption', int_text((summary.get('attention') or 0) + (summary.get('severe') or 0)), 'attention + severe')}
          {stat('Affected stations', int_text(summary.get('stationsAffected')), 'derived from alerts')}
          {stat('Active alerts', int_text(summary.get('disruptionsActive')), 'current snapshot')}
        </div>
      </div>""",
        )
    )

    # 10 — History
    slides.append(
        slide(
            10,
            total,
            "09 · History",
            "The last 24 hours",
            f"{int_text(history['coverage'].get('buckets'))} hourly buckets and {int_text(history['coverage'].get('samples'))} samples; the disruption rate measures persistence, not severity.",
            f"""
      <figure class="figure">
        <img src="../figuras/fig-historico-dark.png" alt="Hourly history" style="height:330px; object-fit:contain" />
        <figcaption>Hourly status composition. The overnight closure band is the scheduled service pattern.</figcaption>
      </figure>
      <div class="grid g3" style="margin-top:12px">
        {''.join(f"<div class='panel'><h3>{row.get('lineName') or row.get('lineId')}</h3><p><strong>{int_text(row.get('disruptedBuckets'))}/{int_text(row.get('totalBuckets'))}</strong> buckets · {pct(row.get('disruptionRate'))} disruption rate</p></div>" for row in history.get('topDisrupted', [])[:3])}
      </div>""",
        )
    )

    # 11 — Boardings
    top_rows = "".join(
        f"<tr><td>{row.get('lineName')}</td><td class='num'>{int_text(row.get('boardings'))}</td></tr>"
        for row in top_boardings
    )
    slides.append(
        slide(
            11,
            total,
            "10 · Demand",
            "Where demand concentrates",
            f"{compact(boardings.get('total'), 2)} annualised boardings across {int_text(boardings.get('lines'))} lines in {boardings.get('latestYear')}.",
            f"""
      <div class="split">
        <figure class="figure">
          <img src="../figuras/fig-boardings-dark.png" alt="Boardings" />
          <figcaption>NUMBAT annualised boardings; not real-time demand.</figcaption>
        </figure>
        <div class="panel">
          <h3>Top lines · {boardings.get('latestYear')}</h3>
          <table><thead><tr><th>Line</th><th class="num">Boardings</th></tr></thead><tbody>{top_rows}</tbody></table>
        </div>
      </div>""",
        )
    )

    # 12 — Footfall
    slides.append(
        slide(
            12,
            total,
            "11 · Mobility",
            "Footfall is historical, and the lag is visible",
            f"Window {footfall.get('firstDate')} to {footfall.get('latestDate')} · {int_text(footfall.get('stationsWithData'))} stations with data.",
            f"""
      <div class="grid g4">
        {stat('Entries', compact(footfall.get('totalEntries')), 'in the window')}
        {stat('Exits', compact(footfall.get('totalExits')), 'in the window')}
        {stat('Latest date', str(footfall.get('latestDate')), f"{int_text(footfall_lag)} days before this report")}
        {stat('Annual 2025', compact(annual.get('total'), 2), f"{int_text(annual.get('stationCount'))} stations")}
      </div>
      <figure class="figure" style="margin-top:14px">
        <img src="../figuras/fig-footfall-dark.png" alt="Footfall" style="height:330px; object-fit:contain" />
        <figcaption>Daily entries and exits. The weekly pattern is visible; this is not live occupancy.</figcaption>
      </figure>""",
        )
    )

    # 13 — Capacity / vintage
    slides.append(
        slide(
            13,
            total,
            "12 · Capacity",
            "Four datasets describe 2017, not today",
            "Link flows, train loadings, RODS and crowding profiles remain useful for capacity analysis, but their vintage must stay visible.",
            f"""
      <div class="split">
        <div class="panel">
          <h3>Dataset inventory</h3>
          <table>
            <thead><tr><th>Dataset</th><th class="num">Records</th><th>Vintage</th></tr></thead>
            <tbody>
              <tr><td>Footfall</td><td class="num">{int_text(counts.get('footfall_rows'))}</td><td>to Oct 2026</td></tr>
              <tr><td>Annual counts</td><td class="num">{int_text(counts.get('annual_rows'))}</td><td>2025</td></tr>
              <tr><td>NUMBAT</td><td class="num">{int_text(counts.get('numbat_rows'))}</td><td>2016–2025</td></tr>
              <tr><td>Link flows</td><td class="num">{int_text(counts.get('link_flow_rows'))}</td><td>2017</td></tr>
              <tr><td>Train loadings</td><td class="num">{int_text(counts.get('train_loading_rows'))}</td><td>2017</td></tr>
              <tr><td>RODS profiles</td><td class="num">{int_text(counts.get('rods_rows'))}</td><td>2017</td></tr>
            </tbody>
          </table>
        </div>
        <div class="grid" style="gap:12px">
          <figure class="figure">
            <img src="../figuras/fig-datasets-dark.png" alt="Dataset volumes" />
            <figcaption>Stored records by dataset, log scale.</figcaption>
          </figure>
          <div class="callout warn"><strong>Rule:</strong> vintage is a first-class field, not a footnote.</div>
        </div>
      </div>""",
        )
    )

    # 14 — Resilience
    slides.append(
        slide(
            14,
            total,
            "13 · Resilience",
            "Topology exposes the single points of failure",
            f"{int_text(graph.get('undirectedLinks'))} undirected links · {int_text(graph.get('transferLinks'))} transfer links · {int_text(graph.get('components'))} components · largest {int_text(graph.get('largestComponent'))}.",
            f"""
      <div class="split">
        <figure class="figure">
          <img src="../figuras/fig-rede-dark.png" alt="Network map" />
          <figcaption>Network geometry from the stored paths; stations are canonical NaPTAN points.</figcaption>
        </figure>
        <div class="grid" style="gap:12px">
          {stat('Isolated stations', int_text(graph.get('isolatedStations')), 'no link')}
          {stat('Interchanges', int_text(access.get('interchanges')), 'multi-line stations')}
          {stat('Step-free confirmed', f"{int_text(access.get('stepFreeKnown'))} / {int_text(access.get('totalStations'))}", 'must not be inferred')}
          <div class="callout">Lifts: {int_text(access.get('withLifts'))} stations · toilets {int_text(access.get('withToilets'))} · WiFi {int_text(access.get('withWifi'))}. Lifts are not proof of step-free access.</div>
        </div>
      </div>""",
        )
    )

    # 15 — Health
    source_rows = "".join(
        f"<tr><td>{source.get('name')}</td><td><span class='chip {'ok' if source.get('status') == 'ok' else 'neutral'}'>{source.get('status')}</span></td><td class='num'>{source.get('lastSuccessAt', '—')[:10] if source.get('lastSuccessAt') else '—'}</td></tr>"
        for source in sources[:6]
    )
    job_rows = "".join(
        f"<tr><td>{job.get('jobName')}</td><td><span class='chip {'ok' if job.get('status') == 'success' else 'warn'}'>{job.get('status')}</span></td><td class='num'>{int_text(job.get('durationMs'))} ms</td></tr>"
        for job in jobs
    )
    slides.append(
        slide(
            15,
            total,
            "14 · Data health",
            "Sources and jobs are observable",
            f"{source_summary.get('ok', 0)} of {len(sources)} sources are ok; {source_summary.get('not_synced', 0)} are not yet synced and {source_summary.get('error', 0)} report an error.",
            f"""
      <div class="grid g2">
        <div class="panel">
          <h3>Registered sources</h3>
          <table><thead><tr><th>Source</th><th>Status</th><th class="num">Last success</th></tr></thead><tbody>{source_rows}</tbody></table>
        </div>
        <div class="panel">
          <h3>Recent jobs</h3>
          <table><thead><tr><th>Job</th><th>Status</th><th class="num">Duration</th></tr></thead><tbody>{job_rows}</tbody></table>
          <div class="callout" style="margin-top:10px">Retention: {int_text(health.get('retention', {}).get('statusSnapshotsDays'))} days of snapshots · {int_text(health.get('retention', {}).get('syncJobsDays'))} days of jobs.</div>
        </div>
      </div>""",
        )
    )

    # 16 — Findings
    slides.append(
        slide(
            16,
            total,
            "15 · Findings",
            "Three strengths and three risks",
            "Each finding is tied to the evidence that produced it; configuration observations are labelled as such.",
            f"""
      <div class="grid g2">
        <div class="find-col strength">
          <h3>Strengths</h3>
          <div class="find"><p class="find-title">Complete network inventory</p><p class="find-body">{int_text(summary.get('linesTotal'))} lines and {int_text(summary.get('stationsTotal'))} stations, with {int_text(counts.get('line_stations'))} links and {int_text(counts.get('line_paths'))} geometries.</p><p class="find-evidence">Counts from the RLS-public tables.</p></div>
          <div class="find"><p class="find-title">Freshness is measurable</p><p class="find-body">Status age {int_text(meta.get('ageSeconds'))} s; {int_text(history['coverage'].get('buckets'))} hourly buckets and {int_text(history['coverage'].get('samples'))} samples in 24 h.</p><p class="find-evidence">api.meta.ageSeconds and /dashboard/history.</p></div>
          <div class="find"><p class="find-title">Clean ingestion health</p><p class="find-body">{source_summary.get('ok', 0)}/{len(sources)} sources ok, {source_summary.get('error', 0)} errors; recent jobs succeeded.</p><p class="find-evidence">/data-health at {data['generated']}.</p></div>
        </div>
        <div class="find-col risk">
          <h3>Risks</h3>
          <div class="find"><p class="find-title">Step-free access is not evidenced</p><p class="find-body">{int_text(access.get('stepFreeKnown'))} of {int_text(access.get('totalStations'))} stations have a confirmed value.</p><p class="find-evidence">/analytics/network accessibility block.</p></div>
          <div class="find"><p class="find-title">Historical data sits next to live status</p><p class="find-body">Four datasets are from 2017; footfall ends {footfall.get('latestDate')}, {int_text(footfall_lag)} days before this report.</p><p class="find-evidence">Dataset inventory and footfall metadata.</p></div>
          <div class="find"><p class="find-title">Registration does not verify email</p><p class="find-body">Email confirmation is disabled (mailer_autoconfirm, no SMTP).</p><p class="find-evidence">Configuration review, not an API response.</p></div>
        </div>
      </div>""",
        )
    )

    # 17 — Recommendations
    slides.append(
        slide(
            17,
            total,
            "16 · Recommendations",
            "Six actions before treating this as a product",
            "The platform is deployable and auditable; these actions remove the remaining demo and data-quality assumptions.",
            """
      <div class="grid g2">
        <div class="panel">
          <h3>Data</h3>
          <ul class="tight">
            <li><strong>Publish dataset vintage as a field</strong> in the API and show it next to every historical chart.</li>
            <li><strong>Source step-free data or exclude it</strong>; never derive it from lifts.</li>
            <li><strong>Add a sync-age alert</strong> when a job fails or the status age exceeds a threshold.</li>
          </ul>
        </div>
        <div class="panel">
          <h3>Product and operations</h3>
          <ul class="tight">
            <li><strong>Configure SMTP</strong> and re-enable email confirmation.</li>
            <li><strong>Register a TfL application key</strong> to leave the anonymous rate limit.</li>
            <li><strong>Rotate the Supabase token and database password</strong> and keep the service role server-side.</li>
          </ul>
        </div>
      </div>
      <div class="callout warn" style="margin-top:16px">
        <strong>Deployment note:</strong> the frontend and the API deploy independently; a frontend
        push does not redeploy the Edge Function, and a function deploy does not publish the frontend.
      </div>""",
        )
    )

    # 18 — Closing
    slides.append(f"""
<section class="slide cover">
  <div class="cover-logo">{logo_svg()}</div>
  <div class="cover-body">
    <p class="cover-kicker">Independent audit · November 2026</p>
    <h1>London Digital Twin</h1>
    <p class="cover-sub">Read-only, timestamped, reproducible. The report and this deck are
    generated from the same data snapshot.</p>
  </div>
  <div class="cover-meta">
    <div>
      <p><strong>Andrey Moura Gouvêa</strong> · RA 270072</p>
      <p><strong>Vitor Nogueira de Toledo</strong> · RA 255661</p>
      <p class="links"><a href="https://www.linkedin.com/in/andrey-gouv%C3%AAa-192b65336/">linkedin.com/in/andrey-gouvêa-192b65336</a></p>
      <p class="links"><a href="https://www.linkedin.com/in/vitor-nogueira-df/">linkedin.com/in/vitor-nogueira-df</a></p>
    </div>
    <div>
      <p><strong>Vidrey's Report — Railway Audits</strong></p>
      <p>Not affiliated with Transport for London</p>
      <p class="links">TfL data under OGL v3.0 · ONS under OGL v3.0 · OSM under ODbL</p>
    </div>
    <div style="text-align:right">
      <p><strong>London Subway</strong></p>
      <p>Technical report and presentation</p>
      <p class="links">30 November 2026</p>
    </div>
  </div>
</section>""")

    fonts = load_fonts_css()
    html = f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Vidrey's Report — London Digital Twin</title>
<meta name="author" content="Andrey Moura Gouvêa; Vitor Nogueira de Toledo" />
<style>
{fonts}
{CSS}
</style>
</head>
<body>
{''.join(slides)}
</body>
</html>
"""
    return html


def print_pdf(html_path: Path) -> None:
    subprocess.run(
        [
            str(EDGE),
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-pdf-header-footer",
            "--run-all-compositor-stages-before-draw",
            "--virtual-time-budget=15000",
            f"--print-to-pdf={PDF_PATH}",
            html_path.resolve().as_uri(),
        ],
        check=False,
    )
    if not PDF_PATH.exists():
        raise RuntimeError("Edge não criou o PDF")


def verify(html_path: Path) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("  ! playwright indisponível; verificação de overflow ignorada")
        return
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge")
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            page.goto(html_path.resolve().as_uri(), wait_until="load")
            page.wait_for_timeout(800)
            audit = page.evaluate(
                """() => [...document.querySelectorAll('.slide')].map((slide, index) => ({
                    index: index + 1,
                    overflow: slide.scrollHeight > slide.clientHeight + 1,
                    scrollHeight: slide.scrollHeight,
                    clientHeight: slide.clientHeight
                }))"""
            )
            browser.close()
        for row in audit:
            print(
                f"    slide {row['index']:02d}: {'OVERFLOW' if row['overflow'] else 'ok'} "
                f"({row['scrollHeight']}/{row['clientHeight']})"
            )
        if any(row["overflow"] for row in audit):
            raise RuntimeError("há slides com overflow")
    except Exception as error:  # noqa: BLE001 - verificação opcional
        print(f"  ! verificação: {error}")
        raise


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-verify", action="store_true")
    args = parser.parse_args()

    data = json.loads((DADOS / "resumo.json").read_text(encoding="utf-8"))
    html = build(data)
    HTML_PATH.write_text(html, encoding="utf-8")
    CSS_PATH.write_text(CSS, encoding="utf-8")
    print(f"  · HTML: {HTML_PATH} ({len(html) / 1024:.0f} KB)")

    print("  · a imprimir com Edge")
    print_pdf(HTML_PATH)

    import fitz

    document = fitz.open(PDF_PATH)
    print(f"✓ Apresentação: {PDF_PATH} ({PDF_PATH.stat().st_size / 1024:.0f} KB, {document.page_count} páginas)")

    if not args.skip_verify:
        print("  · a verificar overflow")
        verify(HTML_PATH)


if __name__ == "__main__":
    main()
