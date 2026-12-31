"""Builds a single self-contained HTML dashboard from the steering facts. No external calls."""
import html
from pathlib import Path

from . import dashboard_ext as dx
from . import plan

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


def _decision_flag(ext):
    lg = (ext or {}).get("decisions")
    if not lg or not lg["decisions"]:
        return ""
    tone = "#b3261e" if lg["overdue"] else "#5c667a"
    return (f"<div class='sub' style='margin-top:14px;color:{tone}'>Decision log: {_e(lg['open'])} open actions, "
            f"{_e(lg['overdue'])} overdue, {_e(lg['reviews_due'])} decisions due for review. "
            f"<a href='#decisions'>See the Decisions tab</a>.</div>")


def _ui(part):
    """The shared visual layer (typeface, palette and the start-here guide), kept in pmo/ui so it stays one copy."""
    f = Path(__file__).parent / "ui" / f"{part}.html"
    return f.read_text(encoding="utf-8") if f.exists() else ""


def _pack_source(pack):
    """One line on where the text under it comes from: a saved pack, or the template of the build."""
    named = pack.get("source")
    if named:
        return (f"The text of <a style='color:#1d4a4f' href='{dx.REPO}{_e(named)}'>{_e(named)}</a>, drafted by a model from the facts "
                "and published by the merge of its pull request.")
    return "Written by the template from the facts of this build. No saved pack is on the page."


def render(pack, target_split, ext=None):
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
        f"<td>{_e(r['score'])}</td><td>{_e(r['age_days'])}d</td>"
        f"<td>{_e(r.get('plan') or '–')}{' · by ' + _e(r['due']) if r.get('due') else ''}</td></tr>" for r in f["raid"])
    ben_rows = "".join(
        f"<tr><td>{_e(b['metric'])}</td><td>{_e(b['baseline'])}</td><td>{_e(b['target'])}</td>"
        f"<td>{_e(b['actual'] if b['actual'] is not None else '–')}</td><td>{_e(b['status'])}</td></tr>"
        for b in f["benefits"])
    align = "".join(f"<div class='row'><span class='rl'>{_e(k)}</span>{_bar(v, '#8a93a6' if k.startswith('Not linked') else '#2f5fd0')}<span class='rv'>{_e(v)}%</span></div>"
                    for k, v in f["alignment"].items())
    cz = f["capitalisation"]
    capx = (f"<div class='row'><span class='rl'>Capitalisable</span>{_bar(cz['capex_pct'], '#1f7a3d')}<span class='rv'>{_e(cz['capex_pct'])}%</span></div>"
            f"<div class='row'><span class='rl'>Expensed</span>{_bar(cz['opex_pct'], '#8a93a6')}<span class='rv'>{_e(cz['opex_pct'])}%</span></div>"
            "<div class='sub'>Share of delivered effort. Illustrative policy to agree with Finance: new functionality on grow or transform "
            "initiatives is capitalisable; support, tech debt, training, unplanned and run work is expensed.</div>")
    ai_rows = "".join(
        f"<tr><td><b>{_e(u['name'])}</b><div class='sub'>{_e(u['kind'])}</div></td><td>{_e(u['value'])}</td><td>{_e(u['feasibility'])}</td>"
        f"<td>{_e(u['data'])}</td><td>{_e(u['risk'])}</td><td><b>{_e(u['score'])}</b></td><td>{_e(u['baseline'])}</td>"
        f"<td>{_e(u['threshold'])}</td><td>{_e(u['control'])}</td><td style='white-space:nowrap'><span class='chip' style='background:"
        f"{'#e5f4e4;color:#1f7a3d' if u['stage'].startswith('Built') else '#eaf0fd;color:#2f5fd0' if u['stage']=='Next pilot' else '#f0f2f8;color:#5c667a'}'>{_e(u['stage'])}</span></td></tr>"
        for u in plan.ai_roadmap())
    d90 = "".join(
        f"<div class='card phase'><div class='lab'>{_e(x['window'])}</div><div class='ph'>{_e(x['goal'])}</div><ul>"
        + "".join(f"<li>{_e(d)}</li>" for d in x["deliverables"])
        + f"</ul><div class='sub'><b>Agreed with:</b> {_e(x['with'])}</div><div class='sub'><b>Starting point:</b> {_e(x['starting_point'])}</div></div>" for x in plan.first_120_days(f))
    m12 = "".join(f"<tr><td><b>{_e(x['outcome'])}</b></td><td>{_e(x['measure'])}</td><td>{_e(x['baseline'])}</td><td>{_e(x['target'])}</td></tr>"
                  for x in plan.first_12_months(f))
    def _vchip(v):
        c = '#e5f4e4;color:#1f7a3d' if v.startswith('Gain') else '#fdecea;color:#a51e1f' if v.startswith('Slower') else '#f0f2f8;color:#5c667a'
        return f"<span class='chip' style='background:{c}'>{_e(v)}</span>"
    impact_rows = "".join(
        f"<tr><td><b>{_e(x['team'])}</b><div class='sub'>{_e(x['use_case'])}</div></td><td style='white-space:nowrap'>sprint {_e(x['from_sprint'])}</td>"
        f"<td>{_e(x['cycle_p50_before'])} → {_e(x['cycle_p50_after'])} days</td><td><b>{'+' if x['cycle_change_pct'] > 0 else ''}{_e(x['cycle_change_pct'])}%</b></td>"
        f"<td>{_e(x['throughput_before'])} → {_e(x['throughput_after'])}</td><td>{_e(x['p_value'])}</td>"
        f"<td style='white-space:nowrap'>{_vchip(x['verdict'])}</td><td><b>{_e(x['decision'])}</b></td></tr>"
        for x in f.get("ai_impact", []))
    verdict = ("<span class='chip' style='background:#e5f4e4;color:#1f7a3d'>grounding check passed</span>" if chk["passed"]
               else f"<span class='chip' style='background:#fbebeb;color:#b3261e'>grounding check failed: {_e(chk)}</span>")
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>PMO data foundation · portfolio dashboard</title><meta name="description" content="Status from data, not opinion. Live Jira in, forecasts with odds out, and every decision with an owner and a date."><meta property="og:type" content="website"><meta property="og:title" content="PMO data foundation"><meta property="og:description" content="Status from data, not opinion. Live Jira in, forecasts with odds out, and every decision with an owner and a date."><meta property="og:image" content="https://ferdinandozcc.github.io/pmo-data-foundation/preview.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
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
nav.tabs{{display:flex;gap:6px;margin:16px 0 4px;flex-wrap:wrap}} nav.tabs a{{padding:8px 14px;border-radius:8px;background:#fff;border:1px solid #e3e6ee;color:#1d2433;text-decoration:none;font-weight:600;font-size:13px;cursor:pointer}} nav.tabs a.on{{background:#1d2433;color:#fff;border-color:#1d2433}}
section{{display:none}} section.on{{display:block}}
.lead{{color:#3b4458;max-width:820px}} .phases{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}} @media(max-width:800px){{.phases{{grid-template-columns:1fr}}}} .ph{{font-size:16px;font-weight:700;margin:2px 0 6px}} .phase ul{{margin:0 0 8px;padding-left:18px}} .phase li{{margin-bottom:4px;font-size:13px}}
pre{{white-space:pre-wrap;font:13px/1.6 ui-monospace,Menlo,monospace;background:#fff;border:1px solid #e3e6ee;border-radius:10px;padding:14px;margin:0}}
{dx.EXT_CSS}</style>{_ui("head")}</head><body><div class="wrap">
<h1>Portfolio dashboard</h1>
<div class="meta">As of {_e(f['as_of'])} · sprint {_e(f['sprint'])} · built automatically from the portfolio data model</div>
<div class="banner">Synthetic data for a fictional core-insurance-platform vendor. Every number below is computed from the data model; nothing is typed by hand.</div>
<nav class="tabs"><a data-t="portfolio">Portfolio</a><a data-t="operating">Operating model</a><a data-t="planning">Planning and capacity</a><a data-t="risk">Risk and releases</a><a data-t="decisions">Decisions</a><a data-t="engineering">Engineering (DORA)</a><a data-t="ai">AI in the PMO</a><a data-t="proof">Grounding check, tested</a><a data-t="plan">First 120 days and 12 months</a></nav>
<section id="portfolio">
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
<div class="grid2">
<div><h2>Strategic alignment: where delivered effort goes</h2><div class="card">{align}<div class='sub'>Unlinked effort is mostly support, tech debt and unplanned work. The question for the forum is whether that share matches the agreed split, not whether it should be zero.</div></div></div>
<div><h2>Capitalisation: capex vs opex</h2><div class="card">{capx}</div></div>
</div>
{_decision_flag(ext)}<h2>RAID log (open items, ranked by probability × impact)</h2>
<table><tr><th>ID</th><th>Type</th><th>Description</th><th>Owner</th><th>Score</th><th>Age</th><th>Plan item</th></tr>{raid_rows}</table>
<h2>Steering pack {verdict}</h2>
<div class="sub">{_pack_source(pack)}</div>
<pre>{_e(pack['narrative'])}</pre>
<div class="note" style="margin-top:6px">{_e(pack['review'])}</div>
</section>
<section id="operating">{dx.operating_tab(f, ext)}</section>
<section id="planning">{dx.planning_tab(f, ext)}</section>
<section id="risk">{dx.risk_tab(f, ext)}</section>
<section id="decisions">{dx.decisions_tab(ext)}</section>
<section id="engineering">{dx.engineering_tab(ext)}</section>
<section id="ai">
{dx.ai_ledger_html((ext or {}).get("ai_ledger"))}
<h2>AI in the PMO: identify, pilot, measure, scale</h2>
<p class="lead">Each use case is scored, gets a baseline before anything is built, and runs a two-week pilot with human review. It scales only if it clears a threshold agreed up front. Thresholds below are set in advance; no outcome is recorded until a pilot has run.</p>
<table><tr><th>Use case</th><th>Value</th><th>Feasibility</th><th>Data ready</th><th>Risk</th><th>Score</th><th>Baseline to measure</th><th>Scale only if</th><th>Control</th><th>Stage</th></tr>{ai_rows}</table>
<div class="sub" style="margin-top:6px">Score = 2 × value + 2 × feasibility + data readiness minus risk, each rated 1 to 5. Responsible use: data stays within the company's security, GDPR and AI governance rules; people approve anything that reaches leadership.</div>
<h2>Measuring AI impact: before and after, team by team</h2>
<p class="lead">A productivity claim only counts if it survives the baseline. For each team that adopted an AI practice, cycle time and throughput before and after, and a permutation test: a gain is called a gain only when there is less than a 5% chance it is noise.</p>
<table><tr><th>Team and AI practice</th><th>Since</th><th>Cycle time P50</th><th>Change</th><th>Items per sprint</th><th>p-value</th><th>Verdict</th><th>Decision for the forum</th></tr>{impact_rows}</table>
<div class="sub" style="margin-top:6px">Synthetic data. In a real rollout the adoption date comes from the AI steering forum's decision log and the items from Jira; the same test runs every sprint.</div>

</section>
<section id="proof">{dx.proof_tab(ext)}</section>
<section id="plan">
<h2>First 120 days: 30, 60, 90, 120</h2>
<p class="lead">A lean PMO built in four steps. Listen first, then one source of truth, then AI with control, then the first quarterly planning cycle run on measured capacity. Each step starts from something that already works in this repo.</p>
<div class="phases4">{d90}</div>
<h2>First 12 months: outcomes against the baseline</h2>
<table><tr><th>Outcome</th><th>Measure</th><th>Baseline</th><th>Target</th></tr>{m12}</table>
<div class="sub" style="margin-top:6px">Baselines are computed from the sample data on the Portfolio tab; in a real rollout they come from the first 30 days.</div>
</section>
</div>
<script>
(function(){{var t=document.querySelectorAll('nav.tabs a'),s=document.querySelectorAll('section');
function go(id){{s.forEach(function(x){{x.classList.toggle('on',x.id===id)}});t.forEach(function(a){{a.classList.toggle('on',a.dataset.t===id)}});}}
t.forEach(function(a){{a.onclick=function(){{location.hash=a.dataset.t;go(a.dataset.t)}}}});
window.addEventListener('hashchange',function(){{go(location.hash.slice(1)||'portfolio')}});
go(['portfolio','operating','planning','risk','decisions','engineering','ai','proof','plan'].indexOf(location.hash.slice(1))>=0?location.hash.slice(1):'portfolio');}})();
</script>
{_ui("body")}
</body></html>"""
