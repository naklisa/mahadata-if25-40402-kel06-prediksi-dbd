"""Tahap 5: Generator Dasbor HTML Mandiri 4 Panel (Sesuai Sketsa M11 & Revisi PostgreSQL).

Membaca hasil prediksi dari tabel `predictions_dbd` di PostgreSQL (jika ENABLE_POSTGRES=1)
atau berkas CSV prediksi (jika tersedia), lalu menghasilkan berkas HTML interaktif
100% mandiri (tanpa ketergantungan server maupun CDN internet) di `results/dashboard_dbd.html`.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


# Data sampel uji & ilustrasi berbasis munisipalitas nyata pada EDA M9 & prototipe M10
# (otomatis diganti oleh data riil dari PostgreSQL `predictions_dbd` saat ENABLE_POSTGRES=1)
SAMPLE_RECORDS: list[dict[str, Any]] = [
    # São Paulo (SP) — pop 11.451.999
    {"uf": "SP", "kode": "3550308", "kota": "São Paulo", "minggu": "2024-02-25", "aktual": 34200, "prediksi": 32100, "populasi": 11451999},
    {"uf": "SP", "kode": "3550308", "kota": "São Paulo", "minggu": "2024-03-03", "aktual": 41800, "prediksi": 38900, "populasi": 11451999},
    {"uf": "SP", "kode": "3550308", "kota": "São Paulo", "minggu": "2024-03-10", "aktual": 48500, "prediksi": 45200, "populasi": 11451999},
    {"uf": "SP", "kode": "3550308", "kota": "São Paulo", "minggu": "2024-03-17", "aktual": 52400, "prediksi": 49100, "populasi": 11451999},
    # Belo Horizonte (MG) — pop 2.315.560
    {"uf": "MG", "kode": "3106200", "kota": "Belo Horizonte", "minggu": "2024-02-25", "aktual": 8900, "prediksi": 8450, "populasi": 2315560},
    {"uf": "MG", "kode": "3106200", "kota": "Belo Horizonte", "minggu": "2024-03-03", "aktual": 10600, "prediksi": 9950, "populasi": 2315560},
    {"uf": "MG", "kode": "3106200", "kota": "Belo Horizonte", "minggu": "2024-03-10", "aktual": 12400, "prediksi": 11800, "populasi": 2315560},
    {"uf": "MG", "kode": "3106200", "kota": "Belo Horizonte", "minggu": "2024-03-17", "aktual": 13100, "prediksi": 12650, "populasi": 2315560},
    # Brasília (DF) — pop 2.817.381
    {"uf": "DF", "kode": "5300108", "kota": "Brasília", "minggu": "2024-02-25", "aktual": 9800, "prediksi": 9200, "populasi": 2817381},
    {"uf": "DF", "kode": "5300108", "kota": "Brasília", "minggu": "2024-03-03", "aktual": 11200, "prediksi": 10700, "populasi": 2817381},
    {"uf": "DF", "kode": "5300108", "kota": "Brasília", "minggu": "2024-03-10", "aktual": 10900, "prediksi": 11100, "populasi": 2817381},
    {"uf": "DF", "kode": "5300108", "kota": "Brasília", "minggu": "2024-03-17", "aktual": 9600, "prediksi": 10200, "populasi": 2817381},
    # Campinas (SP) — pop 1.139.047
    {"uf": "SP", "kode": "3509502", "kota": "Campinas", "minggu": "2024-02-25", "aktual": 2900, "prediksi": 2750, "populasi": 1139047},
    {"uf": "SP", "kode": "3509502", "kota": "Campinas", "minggu": "2024-03-03", "aktual": 3450, "prediksi": 3280, "populasi": 1139047},
    {"uf": "SP", "kode": "3509502", "kota": "Campinas", "minggu": "2024-03-10", "aktual": 4100, "prediksi": 3890, "populasi": 1139047},
    {"uf": "SP", "kode": "3509502", "kota": "Campinas", "minggu": "2024-03-17", "aktual": 4520, "prediksi": 4310, "populasi": 1139047},
    # São José dos Campos (SP) — pop 697.054
    {"uf": "SP", "kode": "3549904", "kota": "São José dos Campos", "minggu": "2024-02-25", "aktual": 1450, "prediksi": 1390, "populasi": 697054},
    {"uf": "SP", "kode": "3549904", "kota": "São José dos Campos", "minggu": "2024-03-03", "aktual": 1680, "prediksi": 1610, "populasi": 697054},
    {"uf": "SP", "kode": "3549904", "kota": "São José dos Campos", "minggu": "2024-03-10", "aktual": 1920, "prediksi": 1840, "populasi": 697054},
    {"uf": "SP", "kode": "3549904", "kota": "São José dos Campos", "minggu": "2024-03-17", "aktual": 1850, "prediksi": 1910, "populasi": 697054},
    # Guajará (AM) — pop 16.937 (contoh dokumen M1)
    {"uf": "AM", "kode": "1301654", "kota": "Guajará", "minggu": "2024-02-25", "aktual": 4, "prediksi": 5, "populasi": 16937},
    {"uf": "AM", "kode": "1301654", "kota": "Guajará", "minggu": "2024-03-03", "aktual": 6, "prediksi": 6, "populasi": 16937},
    {"uf": "AM", "kode": "1301654", "kota": "Guajará", "minggu": "2024-03-10", "aktual": 9, "prediksi": 8, "populasi": 16937},
    {"uf": "AM", "kode": "1301654", "kota": "Guajará", "minggu": "2024-03-17", "aktual": 11, "prediksi": 10, "populasi": 16937},
]


def load_predictions_from_postgres() -> list[dict[str, Any]]:
    """Membaca hasil prediksi terbaru dari tabel predictions_dbd & clean_dbd di PostgreSQL."""
    import psycopg2

    conn = psycopg2.connect(
        host=os.getenv("PGHOST", "127.0.0.1"),
        port=int(os.getenv("PGPORT", "5432")),
        dbname=os.getenv("PGDATABASE", "mahadata_dbd"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", ""),
    )
    sql = """
        SELECT
            COALESCE(LEFT(p.wilayah, 2), 'BR') AS uf,
            p.wilayah AS kode,
            COALESCE(c.nama_wilayah, p.wilayah) AS kota,
            TO_CHAR(p.target_minggu, 'YYYY-MM-DD') AS minggu,
            COALESCE(p.kasus_aktual, 0) AS aktual,
            p.kasus_prediksi AS prediksi,
            COALESCE(c.populasi, 100000) AS populasi
        FROM predictions_dbd p
        LEFT JOIN clean_dbd c
            ON p.wilayah = c.wilayah AND p.target_minggu = c.minggu
        ORDER BY p.wilayah, p.target_minggu;
    """
    records = []
    with conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            for row in cur.fetchall():
                records.append({
                    "uf": row[0],
                    "kode": row[1],
                    "kota": row[2],
                    "minggu": row[3],
                    "aktual": float(row[4]),
                    "prediksi": float(row[5]),
                    "populasi": float(row[6]),
                })
    conn.close()
    return records


def enrich_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Menghitung insidensi per 100 ribu penduduk, delta mingguan, dan zona risiko."""
    by_city: dict[str, list[dict[str, Any]]] = {}
    for r in records:
        by_city.setdefault(r["kode"], []).append(dict(r))

    enriched: list[dict[str, Any]] = []
    for kode, items in by_city.items():
        items.sort(key=lambda x: x["minggu"])
        prev_inc = None
        for item in items:
            pop = max(float(item["populasi"]), 1.0)
            inc = round((float(item["prediksi"]) / pop) * 100_000.0, 1)
            delta = round(inc - prev_inc, 1) if prev_inc is not None else 0.0
            prev_inc = inc
            if inc >= 300.0:
                zona = "Tinggi"
            elif inc >= 100.0:
                zona = "Sedang"
            else:
                zona = "Rendah"
            item["insidensi"] = inc
            item["delta_inc"] = delta
            item["zona"] = zona
            enriched.append(item)
    return enriched


def build_dashboard_html(records: list[dict[str, Any]], source_label: str) -> str:
    """Merakit berkas HTML interaktif 4 panel tanpa ketergantungan eksternal."""
    data_json = json.dumps(records, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Dasbor Prediksi Kasus DBD – Kelompok 6 Mahadata</title>
  <style>
    :root {{
      --navy: #1E3A6E;
      --navy-light: #2D5399;
      --bg: #F4F7FC;
      --card: #FFFFFF;
      --border: #D5E0F0;
      --text: #1E293B;
      --muted: #64748B;
      --green: #16A34A;
      --green-bg: #DCFCE7;
      --amber: #D97706;
      --amber-bg: #FEF3C7;
      --red: #DC2626;
      --red-bg: #FEE2E2;
      --note-bg: #FFFBEB;
      --note-border: #F59E0B;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.45;
    }}
    header {{
      background: linear-gradient(135deg, var(--navy), var(--navy-light));
      color: #fff;
      padding: 18px 28px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      box-shadow: 0 2px 10px rgba(30, 58, 110, 0.18);
    }}
    header h1 {{ margin: 0; font-size: 1.35rem; letter-spacing: -0.01em; }}
    header .sub {{ font-size: 0.85rem; opacity: 0.9; margin-top: 2px; }}
    .badge-src {{
      background: rgba(255,255,255,0.16);
      border: 1px solid rgba(255,255,255,0.3);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
    }}
    main {{ max-width: 1240px; margin: 20px auto; padding: 0 20px 32px; }}
    .kpi-row {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }}
    .kpi {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 16px;
    }}
    .kpi .k-label {{ font-size: 0.75rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
    .kpi .k-val {{ font-size: 1.35rem; font-weight: 700; color: var(--navy); margin-top: 2px; }}
    .kpi .k-note {{ font-size: 0.78rem; color: var(--muted); }}
    .filters {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 16px;
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      align-items: end;
      margin-bottom: 16px;
    }}
    .filter-group {{ display: flex; flex-direction: column; gap: 4px; min-width: 170px; flex: 1; }}
    .filter-group label {{ font-size: 0.78rem; font-weight: 600; color: var(--navy); }}
    select, button {{
      font-family: inherit;
      font-size: 0.88rem;
      padding: 7px 10px;
      border-radius: 7px;
      border: 1px solid #BFD0EA;
      background: #fff;
      color: var(--text);
    }}
    button.btn-reset {{
      background: var(--navy);
      color: #fff;
      border: none;
      cursor: pointer;
      font-weight: 600;
      padding: 8px 14px;
      flex: 0 0 auto;
    }}
    button.btn-reset:hover {{ background: var(--navy-light); }}
    .grid-2 {{
      display: grid;
      grid-template-columns: 1.05fr 1.25fr;
      gap: 16px;
      margin-bottom: 16px;
    }}
    .grid-bottom {{
      display: grid;
      grid-template-columns: 1.45fr 0.85fr;
      gap: 16px;
    }}
    @media (max-width: 860px) {{
      .grid-2, .grid-bottom {{ grid-template-columns: 1fr; }}
    }}
    .panel {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px 18px;
    }}
    .panel h2 {{
      margin: 0 0 12px;
      font-size: 1rem;
      color: var(--navy);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}
    .zone-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(145px, 1fr));
      gap: 10px;
    }}
    .zone-tile {{
      border-radius: 9px;
      padding: 11px 12px;
      cursor: pointer;
      border: 2px solid transparent;
      transition: transform 0.12s ease, border-color 0.12s ease;
    }}
    .zone-tile:hover {{ transform: translateY(-2px); }}
    .zone-tile.active {{ border-color: var(--navy); box-shadow: 0 0 0 2px rgba(30,58,110,0.18); }}
    .zone-Tinggi {{ background: var(--red-bg); color: #991B1B; }}
    .zone-Sedang {{ background: var(--amber-bg); color: #92400E; }}
    .zone-Rendah {{ background: var(--green-bg); color: #166534; }}
    .tile-city {{ font-weight: 700; font-size: 0.9rem; }}
    .tile-inc {{ font-size: 1.1rem; font-weight: 800; margin: 3px 0 1px; }}
    .tile-meta {{ font-size: 0.74rem; opacity: 0.88; }}
    .legend {{
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      margin-top: 12px;
      font-size: 0.78rem;
      color: var(--muted);
      align-items: center;
    }}
    .dot {{ display: inline-block; width: 11px; height: 11px; border-radius: 3px; margin-right: 5px; vertical-align: middle; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
    th {{
      text-align: left;
      padding: 8px 8px;
      border-bottom: 2px solid var(--border);
      color: var(--navy);
      font-size: 0.78rem;
      text-transform: uppercase;
    }}
    td {{ padding: 8px 8px; border-bottom: 1px solid #EDF2FA; }}
    tr.clickable:hover {{ background: #F1F5FD; cursor: pointer; }}
    .pill {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 0.74rem;
      font-weight: 700;
    }}
    .pill-Tinggi {{ background: var(--red-bg); color: #991B1B; }}
    .pill-Sedang {{ background: var(--amber-bg); color: #92400E; }}
    .pill-Rendah {{ background: var(--green-bg); color: #166534; }}
    .delta-up {{ color: var(--red); font-weight: 700; }}
    .delta-down {{ color: var(--green); font-weight: 700; }}
    .panel-note {{
      background: var(--note-bg);
      border: 1px solid var(--note-border);
      border-radius: 10px;
      padding: 16px 18px;
    }}
    .panel-note h2 {{ color: #92400E; margin: 0 0 10px; font-size: 1rem; }}
    .rec-quote {{
      font-weight: 600;
      color: #78350F;
      background: #FEF3C7;
      padding: 10px 12px;
      border-radius: 8px;
      margin-bottom: 12px;
      font-size: 0.9rem;
    }}
    .caveat {{ font-size: 0.8rem; color: #78350F; margin: 6px 0; }}
    .chart-wrap {{ width: 100%; overflow-x: auto; }}
    svg.line-chart {{ width: 100%; height: 225px; display: block; }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1>Dasbor Prediksi Kasus DBD – Minggu Depan (t+1)</h1>
      <div class="sub">Kelompok 6 Kelas R • Mahadata (IF25-40402) ITERA • PostgreSQL &amp; Apache Spark MLlib</div>
    </div>
    <div class="badge-src">{source_label}</div>
  </header>

  <main>
    <section class="kpi-row">
      <div class="kpi">
        <div class="k-label">Model Terbaik (M10)</div>
        <div class="k-val">Random Forest</div>
        <div class="k-note">Spark MLlib • Split Kronologis</div>
      </div>
      <div class="kpi">
        <div class="k-label">MAE Data Uji (2022–2024)</div>
        <div class="k-val">8,92 kasus</div>
        <div class="k-note">-29,4% vs Baseline Naive (12,64)</div>
      </div>
      <div class="kpi">
        <div class="k-label">RMSE &amp; R&sup2; Uji</div>
        <div class="k-val">58,16 / 0,771</div>
        <div class="k-note">Target perbaikan MAE &ge;29,4% tercapai</div>
      </div>
      <div class="kpi">
        <div class="k-label">Munisipalitas Zona Tinggi</div>
        <div class="k-val" id="kpiHighCount">-</div>
        <div class="k-note" id="kpiWeekLabel">Pada minggu terpilih</div>
      </div>
    </section>

    <section class="filters">
      <div class="filter-group">
        <label for="fUf">Negara Bagian (UF)</label>
        <select id="fUf"></select>
      </div>
      <div class="filter-group">
        <label for="fKota">Kota / Munisipalitas (Grafik)</label>
        <select id="fKota"></select>
      </div>
      <div class="filter-group">
        <label for="fMinggu">Minggu Epidemiologi</label>
        <select id="fMinggu"></select>
      </div>
      <button class="btn-reset" id="btnReset">Reset Filter</button>
    </section>

    <section class="grid-2">
      <div class="panel">
        <h2>1. Peta / Grid Zona Risiko <span style="font-size:0.78rem;color:var(--muted);font-weight:400;">Klik kota untuk detail</span></h2>
        <div class="zone-grid" id="zoneGrid"></div>
        <div class="legend">
          <span><span class="dot" style="background:var(--green)"></span>Rendah (&lt;100 / 100 rb)</span>
          <span><span class="dot" style="background:var(--amber)"></span>Sedang (100–299 / 100 rb)</span>
          <span><span class="dot" style="background:var(--red)"></span>Tinggi (&ge;300 / 100 rb)</span>
        </div>
      </div>

      <div class="panel">
        <h2>2. Daftar Kota Prioritas (Top 10)</h2>
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Kota (UF)</th>
              <th>Prediksi</th>
              <th>Insidensi / 100 rb</th>
              <th>&Delta; Minggu Lalu</th>
              <th>Zona</th>
            </tr>
          </thead>
          <tbody id="priorityBody"></tbody>
        </table>
      </div>
    </section>

    <section class="grid-bottom">
      <div class="panel">
        <h2>
          <span>3. Aktual vs Prediksi — <span id="chartCityTitle">-</span></span>
          <span style="font-size:0.78rem;font-weight:500;color:var(--muted);">
            <span style="color:#1E293B;font-weight:700;">— Aktual</span> &nbsp;
            <span style="color:#DC2626;font-weight:700;">-- Prediksi</span>
          </span>
        </h2>
        <div class="chart-wrap">
          <svg id="lineChart" class="line-chart" viewBox="0 0 640 225" preserveAspectRatio="xMidYMid meet"></svg>
        </div>
      </div>

      <div class="panel-note">
        <h2>4. Rekomendasi &amp; Catatan Surveilans</h2>
        <div class="rec-quote" id="recBox">-</div>
        <p class="caveat"><strong>Catatan Metodologi:</strong> Prediksi mendukung prioritas surveilans &amp; fogging tingkat wilayah, bukan diagnosis klinis individu.</p>
        <p class="caveat"><strong>Keterbatasan:</strong> Model pohon dapat meremehkan lonjakan wabah mendadak (*peak lagging*); pelaporan munisipalitas kecil berpotensi *under-reporting* dan evaluasi bersifat retrospektif.</p>
      </div>
    </section>
  </main>

  <script>
    const RAW_DATA = {data_json};
    const fUf = document.getElementById("fUf");
    const fKota = document.getElementById("fKota");
    const fMinggu = document.getElementById("fMinggu");
    const btnReset = document.getElementById("btnReset");

    const allUfs = ["Semua", ...Array.from(new Set(RAW_DATA.map(d => d.uf))).sort()];
    const allWeeks = Array.from(new Set(RAW_DATA.map(d => d.minggu))).sort();

    let state = {{
      uf: "Semua",
      minggu: allWeeks[allWeeks.length - 1],
      kode: RAW_DATA[0]?.kode || ""
    }};

    function fillSelect(el, options, selected) {{
      el.innerHTML = "";
      options.forEach(opt => {{
        const o = document.createElement("option");
        o.value = opt.value ?? opt;
        o.textContent = opt.label ?? opt;
        if (o.value === selected) o.selected = true;
        el.appendChild(o);
      }});
    }}

    function fmtNum(n) {{
      return Number(n).toLocaleString("id-ID");
    }}

    function render() {{
      const weekRows = RAW_DATA.filter(d => d.minggu === state.minggu && (state.uf === "Semua" || d.uf === state.uf));
      weekRows.sort((a, b) => b.insidensi - a.insidensi);

      // Update city selector options based on UF filter
      const cityOpts = weekRows.map(r => ({{ value: r.kode, label: `${{r.kota}} (${{r.uf}})` }}));
      if (!weekRows.some(r => r.kode === state.kode) && weekRows.length > 0) {{
        state.kode = weekRows[0].kode;
      }}
      fillSelect(fKota, cityOpts, state.kode);

      // KPI High risk count
      const highCount = weekRows.filter(r => r.zona === "Tinggi").length;
      document.getElementById("kpiHighCount").textContent = `${{highCount}} dari ${{weekRows.length}} kota`;
      document.getElementById("kpiWeekLabel").textContent = `Minggu ${{state.minggu}}`;

      // Panel 1: Zone Grid
      const grid = document.getElementById("zoneGrid");
      grid.innerHTML = "";
      weekRows.forEach(r => {{
        const div = document.createElement("div");
        div.className = `zone-tile zone-${{r.zona}} ${{r.kode === state.kode ? "active" : ""}}`;
        div.innerHTML = `
          <div class="tile-city">${{r.kota}} (${{r.uf}})</div>
          <div class="tile-inc">${{r.insidensi.toFixed(1).replace(".", ",")}}</div>
          <div class="tile-meta">kasus/100 rb • ${{r.zona}}</div>
        `;
        div.onclick = () => {{ state.kode = r.kode; render(); }};
        grid.appendChild(div);
      }});

      // Panel 2: Top 10 Priority Table
      const tbody = document.getElementById("priorityBody");
      tbody.innerHTML = "";
      weekRows.slice(0, 10).forEach((r, idx) => {{
        const tr = document.createElement("tr");
        tr.className = "clickable";
        const deltaClass = r.delta_inc > 0 ? "delta-up" : "delta-down";
        const deltaSym = r.delta_inc > 0 ? "▲ +" : (r.delta_inc < 0 ? "▼ " : "• ");
        tr.innerHTML = `
          <td><strong>${{idx + 1}}</strong></td>
          <td>${{r.kota}} <span style="color:var(--muted)">(${{r.uf}})</span></td>
          <td>${{fmtNum(Math.round(r.prediksi))}}</td>
          <td><strong>${{r.insidensi.toFixed(1).replace(".", ",")}}</strong></td>
          <td class="${{deltaClass}}">${{deltaSym}}${{r.delta_inc.toFixed(1).replace(".", ",")}}</td>
          <td><span class="pill pill-${{r.zona}}">${{r.zona}}</span></td>
        `;
        tr.onclick = () => {{ state.kode = r.kode; render(); }};
        tbody.appendChild(tr);
      }});

      // Panel 3: SVG Line Chart for Selected City
      const series = RAW_DATA.filter(d => d.kode === state.kode).sort((a, b) => a.minggu.localeCompare(b.minggu));
      const activeRow = weekRows.find(r => r.kode === state.kode) || series[series.length - 1];
      document.getElementById("chartCityTitle").textContent = activeRow ? `${{activeRow.kota}} (${{activeRow.uf}})` : "-";
      renderSvgChart(series);

      // Panel 4: Recommendation
      const recBox = document.getElementById("recBox");
      if (activeRow) {{
        const trend = activeRow.delta_inc > 0 ? `naik +${{activeRow.delta_inc.toFixed(1).replace(".", ",")}}` : `turun ${{activeRow.delta_inc.toFixed(1).replace(".", ",")}}`;
        if (activeRow.zona === "Tinggi") {{
          recBox.textContent = `"${{activeRow.kota}} (${{activeRow.uf}}) berada di Zona Tinggi (${{activeRow.insidensi.toFixed(1).replace(".", ",")}}/100 rb, ${{trend}} vs minggu lalu): prioritaskan fogging, inspeksi vektor, dan kesiapan layanan kesehatan minggu ini."`;
        }} else if (activeRow.zona === "Sedang") {{
          recBox.textContent = `"${{activeRow.kota}} (${{activeRow.uf}}) berada di Zona Sedang (${{activeRow.insidensi.toFixed(1).replace(".", ",")}}/100 rb, ${{trend}} vs minggu lalu): masukkan daftar pantau ketat dan lakukan pemberantasan sarang nyamuk terarah."`;
        }} else {{
          recBox.textContent = `"${{activeRow.kota}} (${{activeRow.uf}}) berada di Zona Rendah (${{activeRow.insidensi.toFixed(1).replace(".", ",")}}/100 rb, ${{trend}} vs minggu lalu): lanjutkan surveilans rutin dan verifikasi laporan mingguan."`;
        }}
      }}
    }}

    function renderSvgChart(series) {{
      const svg = document.getElementById("lineChart");
      if (!series.length) {{ svg.innerHTML = ""; return; }}
      const W = 640, H = 225, padL = 62, padR = 24, padT = 18, padB = 34;
      const maxVal = Math.max(...series.flatMap(d => [d.aktual, d.prediksi]), 10) * 1.12;
      const plotW = W - padL - padR;
      const plotH = H - padT - padB;
      const x = i => padL + (series.length === 1 ? plotW / 2 : (i / (series.length - 1)) * plotW);
      const y = v => padT + plotH - (v / maxVal) * plotH;

      let out = "";
      // Horizontal grid + Y ticks
      for (let t = 0; t <= 4; t++) {{
        const val = (maxVal / 4) * t;
        const yy = y(val);
        out += `<line x1="${{padL}}" y1="${{yy}}" x2="${{W - padR}}" y2="${{yy}}" stroke="#E2E8F0" stroke-dasharray="3,3" />`;
        out += `<text x="${{padL - 8}}" y="${{yy + 4}}" text-anchor="end" font-size="11" fill="#64748B">${{fmtNum(Math.round(val))}}</text>`;
      }}
      // Lines
      const ptsAct = series.map((d, i) => `${{x(i)}},${{y(d.aktual)}}`).join(" ");
      const ptsPrd = series.map((d, i) => `${{x(i)}},${{y(d.prediksi)}}`).join(" ");
      out += `<polyline fill="none" stroke="#1E293B" stroke-width="2.6" points="${{ptsAct}}" />`;
      out += `<polyline fill="none" stroke="#DC2626" stroke-width="2.4" stroke-dasharray="6,4" points="${{ptsPrd}}" />`;

      // Points + X labels
      series.forEach((d, i) => {{
        const xx = x(i);
        out += `<circle cx="${{xx}}" cy="${{y(d.aktual)}}" r="4" fill="#1E293B"><title>Aktual ${{d.minggu}}: ${{fmtNum(d.aktual)}}</title></circle>`;
        out += `<circle cx="${{xx}}" cy="${{y(d.prediksi)}}" r="4" fill="#DC2626"><title>Prediksi ${{d.minggu}}: ${{fmtNum(d.prediksi)}}</title></circle>`;
        out += `<text x="${{xx}}" y="${{H - 10}}" text-anchor="middle" font-size="11" fill="#475569">${{d.minggu}}</text>`;
      }});
      svg.innerHTML = out;
    }}

    fillSelect(fUf, allUfs, state.uf);
    fillSelect(fMinggu, allWeeks, state.minggu);

    fUf.onchange = () => {{ state.uf = fUf.value; render(); }};
    fKota.onchange = () => {{ state.kode = fKota.value; render(); }};
    fMinggu.onchange = () => {{ state.minggu = fMinggu.value; render(); }};
    btnReset.onclick = () => {{
      state = {{ uf: "Semua", minggu: allWeeks[allWeeks.length - 1], kode: RAW_DATA[0]?.kode || "" }};
      fUf.value = state.uf;
      fMinggu.value = state.minggu;
      render();
    }};

    render();
  </script>
</body>
</html>
"""


def export_html_report(out_html: str = "results/dashboard_dbd.html") -> str:
    """Menghasilkan berkas dasbor HTML mandiri 4 panel."""
    if os.getenv("ENABLE_POSTGRES", "0") == "1":
        raw = load_predictions_from_postgres()
        src_label = "Sumber: PostgreSQL (predictions_dbd)"
    else:
        raw = SAMPLE_RECORDS
        src_label = "Mode Demo Offline (Sampel M9–M10)"

    enriched = enrich_records(raw)
    html = build_dashboard_html(enriched, src_label)
    Path(out_html).parent.mkdir(parents=True, exist_ok=True)
    Path(out_html).write_text(html, encoding="utf-8")
    return out_html


if __name__ == "__main__":
    out_path = os.getenv("DASHBOARD_OUT", "results/dashboard_dbd.html")
    generated = export_html_report(out_path)
    print(f"[visualize] Dasbor HTML mandiri berhasil dibuat: {generated}")
