"""Builds a single self-contained HTML dashboard from the steering facts. No external calls."""
import html
from datetime import date

STREAM_COLORS = {"strategic": "#2f5fd0", "support": "#7aa2f7", "tech_debt": "#e0a33a",
                 "training": "#59b38a", "unplanned": "#d65f5f"}
STATUS = {"on track": ("#e5f4e4", "#1f7a3d"), "at risk": ("#f9eeda", "#9a6200"), "off track": ("#fbebeb", "#b3261e")}


def _e(x):
    return html.escape(str(x))


def _tile(label, value, note):
    return f'<div class="tile"><div class="lab">{_e(label)}</div><div class="val">{_e(value)}</div><div class="note">{_e(note)}</div></div>'


def _bar(pct, color="#2f5fd0", maxv=100, mark=None):
    w = max(0, min(100, 100 * pct / maxv))
    m = f'<i class="mark" style="left:{100 * mark / maxv:.1f}%"></i>' if mark else ""
    return f'<div class="bar"><span style="width:{w:.1f}%;background:{color}"></span>{m}</div>'


def render(pack, target_split):
    f, chk = pack["facts"], pack["check"]
    fl, q, pr = f["flow"], f["quality"], f["predictability"]
    tiles = "".join([
        _tile("Planned vs delivered", f"{pr['average_pct']}%", "committed points finished in sprint, last 6 sprints"),
        _tile("Cycle time p85", f"{fl['cycle_time_p85']} days", f"p50 {fl['cycle_time_p50']} days"),
        _tile("Ageing WIP", f"{fl['wip_older_than_14d']} / {fl['wip_items']}", "items in progress for more than 14 days"),
        _tile("Escaped defects", f"{q['escape_rate_pct']}%", f"{q['escaped_defects']} of {q['items_done']} done items reached production with a defect"),
    ])
    fc_rows = ""
    for x in f["forecast"]:
        bg, fg = STATUS[x["status"]]
        fc_rows += (f"<tr><td><b>{_e(x['name'])}</b><div class='sub'>{_e(x['remaining_items'])} items left</div></td>"
                    f"<td>{_e(x['target'])}</td><td>{_e(x['p50'])}</td><td>{_e(x['p85'])}</td>"
                    f"<td>{_bar(x['on_time_probability_pct'], fg)}<div class='sub'>{_e(x['on_time_probability_pct'])}%</div></td>"
                    f"<td><span class='chip' style='background:{bg};color:{fg}'>{_e(x['status'])}</span></td></tr>")
    pred_rows = "".join(
        f"<div class='row'><span class='rl'>Sprint {_e(r['sprint'])}</span>{_bar(r['pct'])}"
        f"<span class='rv'>{_e(r['delivered'])}/{_e(r['planned'])} pts · {_e(r['pct'])}%</span></div>"
        for r in pr["by_sprint"])
    cap_rows = ""
    for team, v in f["capacity"].items():
        segs = "".join(f"<span title='{_e(ws)} {_e(p)}%' style='width:{p}%;background:{STREAM_COLORS[ws]}'></span>"
                       for ws, p in v["split_pct"].items())
        cap_rows += (f"<div class='row'><span class='rl'>{_e(team)}</span><div class='stack'>{segs}</div>"
                     f"<span class='rv'>strategic {_e(v['split_pct']['strategic'])}% vs target "
                     f"{round(100 * target_split['strategic'])}%</span></div>")
    target_segs = "".join(f"<span style='width:{100 * p}%;background:{STREAM_COLORS[ws]}'></span>"
                          for ws, p in target_split.items())
    cap_rows += f"<div class='row'><span class='rl'><i>Agreed target</i></span><div class='stack'>{target_segs}</div><span class='rv'>strategic {round(100 * target_split['strategic'])}%</span></div>"
    legend = "".join(f"<span class='lg'><i style='background:{c}'></i>{_e(k.replace('_', ' '))}</span>"
                     for k, c in STREAM_COLORS.items())
    dvc = "".join(
        f"<div class='row'><span class='rl'>{_e(t)}</span>{_bar(v['load_pct'], '#b3261e' if v['load_pct'] > 110 else '#2f5fd0', 150, 100)}"
        f"<span class='rv'>{_e(v['demand_pts'])} / {_e(v['capacity_pts'])} pts · {_e(v['load_pct'])}%</span></div>"
        for t, v in f["demand_vs_capacity"].items())
    inv = "".join(f"<div class='row'><span class='rl'>{_e(k)}</span>{_bar(v)}<span class='rv'>{_e(v)}%</span></div>"
                  for k, v in f["investment"].items())
    raid_rows = "".join(
        f"<tr><td>{_e(r['id'])}</td><td>{_e(r['kind'])}</td><td>{_e(r['description'])}</td><td>{_e(r['owner'])}</td>"
        f"<td>{_e(r['score'])}</td><td>{_e(r['age_days'])}d</td></tr>" for r in f["raid"])
    ben_rows = "".join(
        f"<tr><td>{_e(b['metric'])}</td><td>{_e(b['baseline'])}</td><td>{_e(b['target'])}</td>"
        f"<td>{_e(b['actual'] if b['actual'] is not None else '–')}</td><td>{_e(b['status'])}</td></tr>"
        for b in f["benefits"])
    verdict = ("<span class='chip' style='background:#e5f4e4;color:#1f7a3d'>grounding check passed</span>" if chk["passed"]
               else f"<span class='chip' style='background:#fbebeb;color:#b3261e'>grounding check failed: {_e(chk)}</span>")
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>PMO data foundation · portfolio dashboard</title>
<style>
body{{margin:0;font:14px/1.5 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#1d2433;background:#f6f7fb}}
.wrap{{max-width:1100px;margin:0 auto;padding:28px 20px 60px}}
h1{{font-size:22px;margin:0}} h2{{font-size:15px;margin:30px 0 10px}}
.meta{{color:#5c667a;font-size:13px;margin-top:4px}}
.banner{{background:#fff7e0;border:1px solid #f0dca8;color:#7a5a00;padding:8px 12px;border-radius:8px;font-size:12.5px;margin:14px 0}}
.tiles{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}
@media(max-width:800px){{.tiles{{grid-template-columns:repeat(2,1fr)}}}}
.tile,.card{{background:#fff;border:1px solid #e3e6ee;border-radius:10px;padding:14px}}
.lab{{font-size:11.5px;color:#5c667a;text-transform:uppercase;letter-spacing:.5px}}
.val{{font-size:24px;font-weight:700;margin:4px 0}} .note,.sub{{font-size:12px;color:#5c667a}}
table{{width:100%;border-collapse:collapse;background:#fff;border:1px solid #e3e6ee;border-radius:10px;overflow:hidden}}
th,td{{text-align:left;padding:9px 10px;border-bottom:1px solid #eef0f5;vertical-align:top;font-size:13px}}
th{{background:#f0f2f8;font-size:11.5px;text-transform:uppercase;letter-spacing:.4px;color:#5c667a}}
.chip{{display:inline-block;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:600}}
.bar{{height:8px;background:#eef0f5;border-radius:6px;overflow:hidden;min-width:90px}} .bar span{{display:block;height:100%}}
.row{{display:grid;grid-template-columns:minmax(80px,120px) 1fr minmax(110px,auto);gap:10px;align-items:center;margin:7px 0}}
.rl{{font-size:13px}} .rv{{font-size:12px;color:#5c667a}}
.bar{{position:relative}} .mark{{position:absolute;top:0;bottom:0;width:2px;background:#1d2433}}
.stack{{display:flex;height:12px;border-radius:6px;overflow:hidden;background:#eef0f5}} .stack span{{display:block;height:100%}}
.lg{{display:inline-flex;align-items:center;gap:5px;margin-right:12px;font-size:12px;color:#5c667a}} .lg i{{width:10px;height:10px;border-radius:2px;display:inline-block}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:14px}} @media(max-width:800px){{.grid2{{grid-template-columns:1fr}}}}
pre{{white-space:pre-wrap;font:13px/1.6 ui-monospace,Menlo,monospace;background:#fff;border:1px solid #e3e6ee;border-radius:10px;padding:14px;margin:0}}
</style></head><body><div class="wrap">
<h1>Portfolio dashboard</h1>
<div class="meta">As of {_e(f['as_of'])} · sprint {_e(f['sprint'])} · built automatically from the portfolio data model</div>
<div class="banner">Synthetic data for a fictional core-insurance-platform vendor. Every number below is computed from the data model; nothing is typed by hand.</div>
<div class="tiles">{tiles}</div>
<h2>Delivery forecast (Monte Carlo, 5,000 runs on each team's own throughput)</h2>
<table><tr><th>Initiative</th><th>Target</th><th>P50</th><th>P85</th><th>Chance of target</th><th>Status</th></tr>{fc_rows}</table>
<div class="grid2">
<div><h2>Predictability: planned vs delivered</h2><div class="card">{pred_rows}</div></div>
<div><h2>Demand vs net capacity, next 6 sprints</h2><div class="card">{dvc}<div class='sub'>Black line = 100% of net capacity.</div></div></div>
</div>
<h2>Capacity by work stream (delivered points, last 6 sprints)</h2>
<div class="card">{cap_rows}<div style="margin-top:8px">{legend}</div></div>
<div class="grid2">
<div><h2>Investment allocation</h2><div class="card">{inv}</div></div>
<div><h2>Value realisation</h2><table><tr><th>Benefit metric</th><th>Baseline</th><th>Target</th><th>Actual</th><th>Status</th></tr>{ben_rows}</table></div>
</div>
<h2>RAID log (open items, ranked by probability × impact)</h2>
<table><tr><th>ID</th><th>Type</th><th>Description</th><th>Owner</th><th>Score</th><th>Age</th></tr>{raid_rows}</table>
<h2>Steering pack draft {verdict}</h2>
<pre>{_e(pack['narrative'])}</pre>
<div class="note" style="margin-top:6px">{_e(pack['review'])}</div>
</div></body></html>"""
