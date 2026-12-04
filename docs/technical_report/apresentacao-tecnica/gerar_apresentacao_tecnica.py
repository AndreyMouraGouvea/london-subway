#!/usr/bin/env python3
"""Segunda apresentação: Technical Companion do London Digital Twin.

Reutiliza o sistema visual do deck principal e aprofunda a arquitetura, o modelo
de dados, a API, as fórmulas analíticas e os resultados do relatório.

Uso:
    python gerar_apresentacao_tecnica.py
    python gerar_apresentacao_tecnica.py --skip-verify
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
DADOS = ROOT / "dados"
FIG = ROOT / "figuras"
PRESENTATION_DIR = ROOT / "apresentacao"
sys.path.insert(0, str(PRESENTATION_DIR))

from gerar_apresentacao import (  # noqa: E402
    CSS,
    compact,
    int_text,
    load_fonts_css,
    logo_svg,
    pct,
    slide,
    stat,
)

HTML_PATH = BASE / "apresentacao-tecnica.html"
CSS_PATH = BASE / "estilo.css"
PDF_PATH = BASE / "vidreys-report_london-digital-twin-technical.pdf"

REPORT_DATE = "05 December 2026"
TOTAL = 16

TECH_CSS = r"""
.formula {
  font-family: "Cambria Math", "Latin Modern Math", Georgia, serif;
  font-size: 24px;
  line-height: 1.3;
  color: var(--text);
}
.formula sub, .formula sup { font-size: 0.6em; }
.formula .sum { font-size: 1.35em; line-height: 0; }
.formula-card {
  border: 1px solid var(--line);
  border-left: 3px solid var(--accent);
  border-radius: 0 10px 10px 0;
  background: rgba(57, 208, 255, 0.05);
  padding: 12px 15px;
}
.formula-card .label {
  margin: 0 0 6px;
  font-family: var(--mono);
  font-size: 9.5px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--muted);
}
.footnote {
  margin-top: 12px;
  border-top: 1px solid var(--line);
  padding-top: 7px;
  font-size: 10px;
  line-height: 1.45;
  color: var(--dim);
}
.footnote strong { color: var(--muted); }
.two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.three-col { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }

/* Technical companion: escala tipográfica maior (só este deck). */
.sub { font-size: 17px; }
h2 { font-size: 36px; }
.kicker { font-size: 12.5px; }
.lede { font-size: 15.5px; }
.panel p { font-size: 14.5px; }
ul.tight li { font-size: 14.5px; }
table { font-size: 13.5px; }
th { font-size: 10.5px; }
.footnote { font-size: 11.5px; }
.figure figcaption { font-size: 11.5px; }
.stat .label { font-size: 11px; }
.stat .hint { font-size: 11px; }
.stat .value { font-size: 34px; }
.formula { font-size: 26px; }
.formula-card .label { font-size: 10.5px; }
.callout { font-size: 13.5px; }
.s-foot { font-size: 10.5px; }
.chip { font-size: 10.5px; }
.flow .node h4 { font-size: 11.5px; }
.flow .node strong { font-size: 15px; }
.flow .node p { font-size: 12.5px; }
"""


def cover() -> str:
    return f"""
<section class="slide cover">
  <div class="cover-logo">{logo_svg()}</div>
  <div class="cover-body">
    <p class="cover-kicker">Technical companion · {REPORT_DATE}</p>
    <h1>London Digital Twin</h1>
    <p class="cover-sub">Architecture, data model, API and analytical methods behind the
    operational twin. A technical companion to the main presentation.</p>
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
      <p><strong>16 technical slides</strong></p>
      <p>Companion to the 16-slide overview</p>
      <p class="links">{REPORT_DATE}</p>
    </div>
  </div>
</section>"""


def build(data: dict) -> str:
    summary = data["summary"]
    counts = data["counts"]
    history = data["history"]
    footfall = data["footfall"]
    annual = data["annual"]
    boardings = data["boardings"]
    analytics = data["analytics"]
    health = data["health"]
    meta = data["meta"]
    graph = analytics.get("graph", {})
    access = analytics.get("accessibility", {})
    source_summary = health.get("summary", {})
    sources = health.get("sources", [])
    jobs = health.get("jobs", [])[:5]
    lag = footfall.get("lagDays")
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

    slides: list[str] = [cover()]

    # 2 — Scope and evidence
    slides.append(
        slide(
            2,
            TOTAL,
            "01 · Scope",
            "What this companion adds",
            "The overview deck presents the product. This one follows the evidence chain: architecture, contract, analytical methods and measured results.",
            f"""
      <div class="three-col">
        <div class="panel">
          <h3>Evidence base</h3>
          <ul class="tight">
            <li>Public production API, sampled at {data['generated']}.</li>
            <li>Exact counts from RLS-public tables.</li>
            <li>Generated figures and tables from <span class="mono">resumo.json</span>.</li>
            <li>Production screenshots at the same snapshot.</li>
          </ul>
        </div>
        <div class="panel">
          <h3>Technical scope</h3>
          <ul class="tight">
            <li>System architecture and request path.</li>
            <li>Schema, RLS, partitions and retention.</li>
            <li>API envelope, cache and CORS.</li>
            <li>Analytical definitions and results.</li>
          </ul>
        </div>
        <div class="panel">
          <h3>What is measured</h3>
          <ul class="tight">
            <li>{int_text(summary.get('linesTotal'))} lines · {int_text(summary.get('stationsTotal'))} stations.</li>
            <li>{int_text(counts.get('line_stations'))} line–station links.</li>
            <li>{int_text(dataset_total)} dataset records.</li>
            <li>{int_text(counts.get('status_snapshots'))} status snapshots.</li>
          </ul>
        </div>
      </div>
      <div class="callout" style="margin-top:16px">
        Every number in this deck is traceable to an endpoint, a table count or a generated figure.
        The snapshot timestamp is {data['generated']}.
      </div>""",
        )
    )

    # 3 — Architecture
    slides.append(
        slide(
            3,
            TOTAL,
            "02 · Architecture",
            "One read-only contract from TfL to the interface",
            "Ingestion writes; the Edge API reads; the React frontend consumes only the normalised contract.",
            """
      <div class="flow">
        <div class="node"><h4>Sources</h4><strong>TfL</strong><p>Unified API + open data (OGL)</p></div>
        <div class="arrow">→</div>
        <div class="node"><h4>Ingestion</h4><strong>Jobs + cron</strong><p>Normalise, validate, upsert</p></div>
        <div class="arrow">→</div>
        <div class="node"><h4>Storage</h4><strong>Postgres + PostGIS</strong><p>RLS, partitions, history</p></div>
        <div class="arrow">→</div>
        <div class="node"><h4>Contract</h4><strong>Edge API</strong><p>Hono, cache, CORS, metadata</p></div>
        <div class="arrow">→</div>
        <div class="node"><h4>Surface</h4><strong>React + MapLibre</strong><p>GitHub Pages static build</p></div>
      </div>
      <div class="three-col" style="margin-top:18px">
        <div class="panel"><h3>Request path</h3><p>Browser → Edge Function → cache or Postgres → envelope with <span class="mono">data</span>, <span class="mono">meta</span> and <span class="mono">error</span>.</p></div>
        <div class="panel"><h3>Security boundary</h3><p>Anon key and read-only endpoints in the browser; service role only server-side. No public writes.</p></div>
        <div class="panel"><h3>Independent releases</h3><p>Frontend on Pages; API on Supabase. A push does not redeploy the function.</p></div>
      </div>""",
        )
    )

    # 4 — Ingestion and freshness
    slides.append(
        slide(
            4,
            TOTAL,
            "03 · Ingestion",
            "Freshness is a measured property",
            "The status feed runs every two minutes; the cache TTL is 60 seconds, so stale means cache age, not a broken source.",
            f"""
      <div class="grid g3">
        {stat('Status age', f"{int_text(meta.get('ageSeconds'))} s", 'at generation')}
        {stat('Source state', str(meta.get('dataSourceStatus', '—')), 'isStale: ' + str(meta.get('isStale')).lower())}
        {stat('Last capture', data['meta'].get('captured', '—').split(' ')[-1], data['meta'].get('captured', '—')[:11])}
      </div>
      <div class="two-col" style="margin-top:16px">
        <div class="panel">
          <h3>Scheduled jobs</h3>
          <table>
            <thead><tr><th>Job</th><th>Cadence</th><th>Effect</th></tr></thead>
            <tbody>
              <tr><td>sync-status</td><td>2 min</td><td>Status snapshot</td></tr>
              <tr><td>sync-disruptions</td><td>5 min</td><td>Alerts and stops</td></tr>
              <tr><td>sync-reference</td><td>03:15</td><td>Lines, stations, paths</td></tr>
              <tr><td>sync-cleanup</td><td>03:45</td><td>Retention</td></tr>
            </tbody>
          </table>
        </div>
        <div class="panel">
          <h3>Hourly history</h3>
          <ul class="tight">
            <li>{int_text(history['coverage'].get('buckets'))} buckets · {int_text(history['coverage'].get('samples'))} samples.</li>
            <li>Aggregated server-side; the dashboard never scans raw snapshots.</li>
            <li>Overnight closure is a service pattern, not missing data.</li>
          </ul>
          <div class="callout" style="margin-top:10px">A stale flag is not an error; the UI shows both age and source state.</div>
        </div>
      </div>""",
        )
    )

    # 5 — Data model
    slides.append(
        slide(
            5,
            TOTAL,
            "04 · Data model",
            "Small schema, explicit governance",
            "The inventory is relational; history is partitioned; every public table has RLS and no public write policy.",
            f"""
      <div class="grid g4">
        {stat('Lines', int_text(counts.get('lines')), 'canonical')}
        {stat('Stations', int_text(counts.get('stations')), 'NaPTAN')}
        {stat('Line–station links', int_text(counts.get('line_stations')), 'many-to-many')}
        {stat('Geometries', int_text(counts.get('line_paths')), 'GeoJSON')}
      </div>
      <div class="two-col" style="margin-top:16px">
        <div class="panel">
          <h3>Entities</h3>
          <ul class="tight">
            <li><span class="mono">lines</span>, <span class="mono">stations</span>, <span class="mono">line_stations</span>, <span class="mono">line_paths</span>.</li>
            <li>Status snapshots, disruptions and affected stations.</li>
            <li>Traffic snapshots and crowding profiles.</li>
            <li>Hourly partitions for the dashboard history.</li>
          </ul>
        </div>
        <div class="panel">
          <h3>Governance</h3>
          <ul class="tight">
            <li><span class="mono">SELECT</span> for anon/authenticated; no public writes.</li>
            <li>Favourites and alerts scoped to <span class="mono">auth.uid()</span>.</li>
            <li>Retention: 90 days snapshots · 30 days jobs · 24 h arrivals.</li>
            <li>{int_text(dataset_total)} records across six datasets.</li>
          </ul>
        </div>
      </div>""",
        )
    )

    # 6 — API contract
    slides.append(
        slide(
            6,
            TOTAL,
            "05 · API",
            "The envelope is the audit trail",
            "A consistent response contract makes every figure defensible: source, fetch time, cache age, staleness and quality class.",
            f"""
      <div class="two-col">
        <div class="panel">
          <h3>Response envelope</h3>
          <table>
            <thead><tr><th>Field</th><th>Meaning</th></tr></thead>
            <tbody>
              <tr><td class="mono">data</td><td>Normalised payload</td></tr>
              <tr><td class="mono">meta.fetchedAt</td><td>Upstream collection time</td></tr>
              <tr><td class="mono">meta.cacheTtlSeconds</td><td>Freshness budget</td></tr>
              <tr><td class="mono">meta.ageSeconds</td><td>Age at response</td></tr>
              <tr><td class="mono">meta.isStale</td><td>TTL exceeded</td></tr>
              <tr><td class="mono">meta.dataQuality</td><td>Reported/derived/historical</td></tr>
              <tr><td class="mono">error.code</td><td>Stable failure code</td></tr>
            </tbody>
          </table>
        </div>
        <div class="panel">
          <h3>Surface and policy</h3>
          <ul class="tight">
            <li><span class="mono">/network</span>, <span class="mono">/network/status</span>, <span class="mono">/lines</span>.</li>
            <li><span class="mono">/dashboard/summary</span>, <span class="mono">/dashboard/history</span>.</li>
            <li><span class="mono">/analytics/network</span>, footfall, annual, boardings.</li>
            <li><span class="mono">/data-health</span>, <span class="mono">/sources</span>.</li>
            <li>CORS is an exact allowlist, never a wildcard.</li>
          </ul>
          <div class="callout" style="margin-top:10px">Cache TTLs: 30 s arrivals · 60 s status · 300 s analytics · 24 h historical.</div>
        </div>
      </div>""",
        )
    )

    # 7 — Frontend
    slides.append(
        slide(
            7,
            TOTAL,
            "06 · Frontend",
            "The map is the primary surface",
            "Line and station selection, filters and detail panels share one model; Realtime pushes changes and a 60-second poll is the fallback.",
            """
      <img class="shot" src="../figuras/telas/cco.png" alt="Control room" style="height:368px; object-fit:cover; object-position:top" />
      <p class="lede" style="margin-top:8px">React 18 + Vite + TypeScript + Tailwind + MapLibre · GitHub Pages under <span class="mono">/london-subway/</span> · 18 px root scale · printable <span class="mono">/report</span>.</p>""",
        )
    )

    # 8 — Footfall and annual formulas
    slides.append(
        slide(
            8,
            TOTAL,
            "07 · Analytics I",
            "Footfall and annual counts",
            "Daily entries and exits are summed over a window; annual counts are reported at the annual granularity.",
            f"""
      <div class="two-col">
        <div class="formula-card">
          <p class="label">Window totals</p>
          <p class="formula">E<sub>s</sub> = <span class="sum">Σ</span><sub>d ∈ W</sub> entries<sub>s,d</sub></p>
          <p class="formula">X<sub>s</sub> = <span class="sum">Σ</span><sub>d ∈ W</sub> exits<sub>s,d</sub></p>
        </div>
        <div class="formula-card">
          <p class="label">Annual counts</p>
          <p class="formula">A<sub>s</sub> = annual entries + exits<sub>s</sub></p>
          <p class="formula" style="font-size:22px">Window: {footfall.get('firstDate')} → {footfall.get('latestDate')}</p>
        </div>
      </div>
      <div class="grid g4" style="margin-top:16px">
        {stat('Entries', compact(footfall.get('totalEntries')), 'window total')}
        {stat('Exits', compact(footfall.get('totalExits')), 'window total')}
        {stat('Stations', int_text(footfall.get('stationsWithData')), 'with data')}
        {stat('Annual 2025', compact(annual.get('total'), 2), f"{int_text(annual.get('stationCount'))} stations")}
      </div>
      <div class="callout" style="margin-top:14px">
        Footfall totals are sums over the {int_text(footfall.get('stationsWithData'))}-station window;
        annual counts are a single annual value per station. Neither dataset is live occupancy.
      </div>""",
        )
    )

    # 9 — Boardings
    top_rows = "".join(
        f"<tr><td>{row.get('lineName')}</td><td class='num'>{int_text(row.get('boardings'))}</td></tr>"
        for row in boardings.get("top", [])[:6]
    )
    slides.append(
        slide(
            9,
            TOTAL,
            "08 · Analytics II",
            "Boardings aggregate by line and year",
            f"NUMBAT provides an annualised series; the latest year is {boardings.get('latestYear')}.",
            f"""
      <div class="two-col">
        <div class="formula-card">
          <p class="label">Annualised boardings</p>
          <p class="formula">B<sub>y</sub> = <span class="sum">Σ</span><sub>ℓ</sub> b<sub>ℓ,y</sub></p>
          <p class="formula" style="font-size:22px">{compact(boardings.get('total'), 2)} annualised across the network</p>
        </div>
        <div class="panel">
          <h3>Top lines · {boardings.get('latestYear')}</h3>
          <table><thead><tr><th>Line</th><th class="num">Boardings</th></tr></thead><tbody>{top_rows}</tbody></table>
        </div>
      </div>
      <figure class="figure" style="margin-top:12px; text-align:center">
        <img src="../figuras/fig-boardings-dark.png" alt="Boardings" style="width:auto; height:156px; margin:0 auto; border:0" />
        <figcaption>NUMBAT annualised boardings; not real-time demand.</figcaption>
      </figure>""",
        )
    )

    # 10 — Topology
    slides.append(
        slide(
            10,
            TOTAL,
            "09 · Analytics III",
            "Topology measures structural exposure",
            f"{int_text(graph.get('undirectedLinks'))} undirected links · {int_text(graph.get('transferLinks'))} transfer links · {int_text(graph.get('components'))} components · largest {int_text(graph.get('largestComponent'))}.",
            f"""
      <div class="two-col">
        <div class="formula-card">
          <p class="label">Graph and failure</p>
          <p class="formula">G = (V, E)</p>
          <p class="formula">impact(ℓ) = stations outside the largest component(G − ℓ)</p>
          <p class="formula" style="font-size:21px">Articulation v: G − v increases components</p>
        </div>
        <figure class="figure">
          <img src="../figuras/fig-impacto-dark.png" alt="Line impact" style="height:215px; object-fit:contain" />
          <figcaption>Stations affected if a line fails. Scenario only; not a service forecast.</figcaption>
        </figure>
      </div>
      <div class="grid g3" style="margin-top:14px">
        {stat('Isolated stations', int_text(graph.get('isolatedStations')), 'no link')}
        {stat('Interchanges', int_text(access.get('interchanges')), 'multi-line')}
        {stat('Step-free confirmed', f"{int_text(access.get('stepFreeKnown'))} / {int_text(access.get('totalStations'))}", 'not inferred')}
      </div>
      <p class="footnote"><strong>Note:</strong> lifts are not proof of step-free access; the platform does not infer it.</p>""",
        )
    )

    # 11 — Disruption persistence
    slides.append(
        slide(
            11,
            TOTAL,
            "10 · Analytics IV",
            "Disruption persistence is a rate, not a severity",
            f"{int_text(history['coverage'].get('buckets'))} hourly buckets and {int_text(history['coverage'].get('samples'))} samples in the last 24 hours.",
            f"""
      <div class="formula-card" style="max-width:820px">
        <p class="label">Disruption rate</p>
        <p class="formula">r<sub>ℓ</sub> = |&#123;buckets where ℓ ∉ good service&#125;| / |&#123;observed buckets&#125;|</p>
      </div>
      <figure class="figure" style="margin-top:14px; text-align:center">
        <img src="../figuras/fig-historico-dark.png" alt="History" style="width:auto; height:188px; margin:0 auto; border:0" />
        <figcaption>Hourly status composition. The overnight closure band is the scheduled service pattern.</figcaption>
      </figure>
      <div class="grid g3" style="margin-top:10px">
        {''.join(f"<div class='panel'><h3>{row.get('lineName') or row.get('lineId')}</h3><p><strong>{int_text(row.get('disruptedBuckets'))}/{int_text(row.get('totalBuckets'))}</strong> buckets · {pct(row.get('disruptionRate'))} rate</p></div>" for row in history.get('topDisrupted', [])[:3])}
      </div>""",
        )
    )

    # 12 — Results snapshot
    slides.append(
        slide(
            12,
            TOTAL,
            "11 · Results",
            "Operating snapshot at generation time",
            f"Status age {int_text(meta.get('ageSeconds'))} s · source state {meta.get('dataSourceStatus')} · snapshot {meta.get('captured')}.",
            f"""
      <div class="two-col">
        <figure class="figure" style="text-align:center">
          <img src="../figuras/fig-estado-dark.png" alt="Status" style="width:auto; height:150px; margin:0 auto; border:0" />
          <figcaption>{int_text(summary.get('normal'))} good · {int_text(summary.get('attention'))} attention · {int_text(summary.get('severe'))} severe · {int_text(summary.get('closure'))} closure.</figcaption>
        </figure>
        <div class="grid g2" style="gap:10px">
          {stat('Active alerts', int_text(summary.get('disruptionsActive')), 'current snapshot')}
          {stat('Stations affected', int_text(summary.get('stationsAffected')), 'derived from alerts')}
          {stat('Lines', int_text(summary.get('linesTotal')), 'tracked')}
          {stat('Stations', int_text(summary.get('stationsTotal')), 'canonical')}
        </div>
      </div>
      <p class="footnote"><strong>Caveat:</strong> the snapshot is point-in-time; the cache TTL can flag a current observation as stale.</p>""",
        )
    )

    # 13 — Demand and footfall tables
    foot_rows = "".join(
        f"<tr><td>{row.get('name')}</td><td class='num'>{int_text(row.get('entries'))}</td><td class='num'>{int_text(row.get('exits'))}</td></tr>"
        for row in footfall.get("topStations", [])[:5]
    )
    slides.append(
        slide(
            13,
            TOTAL,
            "12 · Results",
            "Demand and footfall evidence",
            "The two published demand datasets are historical; the table shows the leading stations and the latest window.",
            f"""
      <div class="two-col">
        <div class="panel">
          <h3>Footfall leaders · {footfall.get('firstDate')} → {footfall.get('latestDate')}</h3>
          <table><thead><tr><th>Station</th><th class="num">Entries</th><th class="num">Exits</th></tr></thead><tbody>{foot_rows}</tbody></table>
        </div>
        <div class="panel">
          <h3>Latest-year boardings · {boardings.get('latestYear')}</h3>
          <table><thead><tr><th>Line</th><th class="num">Boardings</th></tr></thead><tbody>{top_rows}</tbody></table>
        </div>
      </div>
      <div class="grid g3" style="margin-top:14px">
        {stat('Footfall records', int_text(counts.get('footfall_rows')), 'daily')}
        {stat('Annual records', int_text(counts.get('annual_rows')), '2025')}
        {stat('Footfall lag', f"{int_text(lag)} days", 'source publication lag')}
      </div>
      <p class="footnote"><strong>Caveats:</strong> footfall ends {footfall.get('latestDate')} ({int_text(lag)} days before this report); link flows, loadings and RODS are 2017 datasets.</p>""",
        )
    )

    # 14 — Data health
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
            14,
            TOTAL,
            "13 · Results",
            "Sources and jobs are observable",
            f"{source_summary.get('ok', 0)} of {len(sources)} sources are ok; {source_summary.get('not_synced', 0)} are not yet synced and {source_summary.get('error', 0)} report an error.",
            f"""
      <div class="two-col">
        <div class="panel">
          <h3>Registered sources</h3>
          <table><thead><tr><th>Source</th><th>Status</th><th class="num">Last success</th></tr></thead><tbody>{source_rows}</tbody></table>
        </div>
        <div class="panel">
          <h3>Recent jobs</h3>
          <table><thead><tr><th>Job</th><th>Status</th><th class="num">Duration</th></tr></thead><tbody>{job_rows}</tbody></table>
          <div class="callout" style="margin-top:10px">Retention: {int_text(health.get('retention', {}).get('statusSnapshotsDays'))} days snapshots · {int_text(health.get('retention', {}).get('syncJobsDays'))} days jobs.</div>
        </div>
      </div>""",
        )
    )

    # 15 — Technical takeaways
    slides.append(
        slide(
            15,
            TOTAL,
            "14 · Takeaways",
            "What the technical review establishes",
            "The platform is a complete, timestamped read model with explicit governance; the remaining gaps are data-source and configuration gaps, not missing API surface.",
            f"""
      <div class="two-col">
        <div class="panel">
          <h3>Established</h3>
          <ul class="tight">
            <li>Complete inventory: {int_text(summary.get('linesTotal'))} lines, {int_text(summary.get('stationsTotal'))} stations, {int_text(counts.get('line_stations'))} links.</li>
            <li>Read-only contract with metadata on every response.</li>
            <li>RLS on every public table; no public writes.</li>
            <li>Automated ingestion with observable jobs.</li>
          </ul>
        </div>
        <div class="panel">
          <h3>Technical implications</h3>
          <ul class="tight">
            <li>The API boundary keeps the browser read-only and the contract auditable.</li>
            <li>Snapshot timestamps make every figure reproducible and comparable.</li>
            <li>Topology and demand metrics are computed from stored edges and published counts.</li>
            <li>Remaining gaps are source and configuration gaps, not missing endpoints.</li>
          </ul>
        </div>
      </div>
      <div class="callout" style="margin-top:16px">
        The architecture, data model and analytics are reproducible from the public API and the
        RLS-public counts; no secret is required to regenerate the report or this deck.
      </div>
      <p class="footnote"><strong>Data caveats:</strong> step-free {int_text(access.get('stepFreeKnown'))}/{int_text(access.get('totalStations'))} confirmed; four datasets are from 2017; footfall lag is {int_text(lag)} days; demo auth has no email confirmation.</p>""",
        )
    )

    # 16 — Thank you
    slides.append(
        slide(
            16,
            TOTAL,
            "Closing",
            "Thank you",
            "Questions and discussion on the architecture, the data model and the analytical methods.",
            f"""
      <div class="two-col" style="margin-top:18px">
        <div class="panel">
          <h3>Authors</h3>
          <p><strong>Andrey Moura Gouvêa</strong> · RA 270072</p>
          <p><strong>Vitor Nogueira de Toledo</strong> · RA 255661</p>
          <p class="links"><a href="https://www.linkedin.com/in/andrey-gouv%C3%AAa-192b65336/">linkedin.com/in/andrey-gouvêa-192b65336</a></p>
          <p class="links"><a href="https://www.linkedin.com/in/vitor-nogueira-df/">linkedin.com/in/vitor-nogueira-df</a></p>
        </div>
        <div class="panel">
          <h3>Companion deck</h3>
          <p><strong>Vidrey's Report — Railway Audits</strong></p>
          <p>London Subway · {REPORT_DATE}</p>
          <p>TfL data under OGL v3.0 · ONS under OGL v3.0 · OSM under ODbL</p>
        </div>
      </div>
      <div class="callout" style="margin-top:18px">
        <strong>Thank you for your attention.</strong> The technical report and both presentations
        are generated from the same data snapshot.
      </div>""",
        )
    )

    fonts = load_fonts_css()
    html = f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Vidrey's Report — London Digital Twin · Technical Companion</title>
<meta name="author" content="Andrey Moura Gouvêa; Vitor Nogueira de Toledo" />
<style>
{fonts}
{CSS}
{TECH_CSS}
</style>
</head>
<body>
{''.join(slides)}
</body>
</html>
"""
    return html


def print_pdf(html_path: Path) -> None:
    import subprocess

    edge = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
    subprocess.run(
        [
            str(edge),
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
    from playwright.sync_api import sync_playwright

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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-verify", action="store_true")
    args = parser.parse_args()

    data = json.loads((DADOS / "resumo.json").read_text(encoding="utf-8"))
    html = build(data)
    HTML_PATH.write_text(html, encoding="utf-8")
    CSS_PATH.write_text(CSS + TECH_CSS, encoding="utf-8")
    print(f"  · HTML: {HTML_PATH} ({len(html) / 1024:.0f} KB)")

    print("  · a imprimir com Edge")
    print_pdf(HTML_PATH)

    import fitz

    document = fitz.open(PDF_PATH)
    print(
        f"OK Technical companion: {PDF_PATH} "
        f"({PDF_PATH.stat().st_size / 1024:.0f} KB, {document.page_count} páginas)"
    )

    if not args.skip_verify:
        print("  · a verificar overflow")
        verify(HTML_PATH)


if __name__ == "__main__":
    main()
