"""HTML for the v5 tabs: operating model, planning and capacity, risk and releases. Same style as dashboard.py."""
import html

from . import operating as op

LEVEL = {"red": ("#fbebeb", "#b3261e"), "amber": ("#f9eeda", "#9a6200"), "watch": ("#eaf0fd", "#2f5fd0"),
         "green": ("#e5f4e4", "#1f7a3d")}
RIGHT = {"D": ("#1d2433", "#fff", "Decides"), "A": ("#2f5fd0", "#fff", "Runs it"), "C": ("#eaf0fd", "#2f5fd0", "Consulted"),
         "I": ("#f0f2f8", "#5c667a", "Informed"), "R": ("#e5f4e4", "#1f7a3d", "Provides input")}


def _e(x):
    return html.escape(str(x))


def _bar(pct, color="#2f5fd0", maxv=150, mark=100):
    w = max(0, min(100, 100 * pct / maxv))
    m = f'<i class="mark" style="left:{100 * mark / maxv:.1f}%"></i>' if mark else ""
    return f'<div class="bar"><span style="width:{w:.1f}%;background:{color}"></span>{m}</div>'


def _chip(text, bg, fg):
    return f"<span class='chip' style='background:{bg};color:{fg}'>{_e(text)}</span>"


def operating_tab(f, ext):
    roles = [r[0] for r in op.ROLES]
    head = "".join(f"<th title='{_e(n)}'>{_e(k)}</th>" for k, n, _ in op.ROLES)
    rows = ""
    for proc, rights in op.DECISION_RIGHTS:
        cells = ""
        for k in roles:
            v = rights.get(k)
            if v:
                bg, fg, _ = RIGHT[v]
                cells += f"<td style='text-align:center'><span class='chip' style='background:{bg};color:{fg}'>{v}</span></td>"
            else:
                cells += "<td></td>"
        rows += f"<tr><td>{_e(proc)}</td>{cells}</tr>"
    legend = " ".join(_chip(f"{k} = {lab}", bg, fg) for k, (bg, fg, lab) in RIGHT.items())
    role_list = "".join(f"<div class='rolei'><b>{_e(k)}</b> {_e(n)}<div class='sub'>{_e(d)}</div></div>" for k, n, d in op.ROLES)
    cad = "".join(
        f"<tr><td><b>{_e(c['rhythm'])}</b></td><td>{_chip('exists today' if c['exists'] else 'PMO adds', '#f0f2f8' if c['exists'] else '#eaf0fd', '#5c667a' if c['exists'] else '#2f5fd0')}</td>"
        f"<td>{_e(c['owner'])}</td><td>{_e(c['pmo_role'])}</td><td>{_e(c['artefact'])}</td></tr>" for c in op.CADENCE)
    views = ext["views"]
    vhtml = "".join(
        f"<div class='card'><div class='lab'>{_e(v['who'])}</div><div class='ph'>{_e(v['question'])}</div><ul>"
        + "".join(f"<li>{_e(x)}</li>" for x in v["lines"]) + "</ul></div>" for v in views)
    src = "".join(f"<tr><td>{_e(a)}</td><td>{_e(b)}</td><td>{_e(c)}</td></tr>" for a, b, c in op.SOURCES)
    dq = "".join(
        f"<tr><td><b>{_e(d['team'])}</b></td><td>{_e(d['items'])}</td><td>{_bar(d['complete_pct'], '#1f7a3d' if d['status']=='ready' else '#9a6200' if d['status']=='watch' else '#b3261e', 100, 90)}"
        f"<div class='sub'>{_e(d['complete_pct'])}% complete</div></td><td>{_e(d['top_gap'])}</td>"
        f"<td>{_chip(d['status'], *(('#e5f4e4','#1f7a3d') if d['status']=='ready' else ('#f9eeda','#9a6200') if d['status']=='watch' else ('#fbebeb','#b3261e')))}</td></tr>"
        for d in ext["data_quality"])
    return f"""
<h2>Built around the playbook that already exists</h2>
<p class="lead">Teams keep their Kanban-inspired playbook, continuous planning and two-week sprints. The PMO adds no ceremony at team level: it reads the data those rhythms already produce, and runs three forums above them. In a matrix, the hard part is not the process, it is who decides what. That is the first thing to agree.</p>
<h2>One view per stakeholder: what each one asks the PMO</h2>
<div class="views">{vhtml}</div>
<h2>Decision rights across the lifecycle</h2>
<div style="overflow-x:auto"><table class="raci"><tr><th>Process</th>{head}</tr>{rows}</table></div>
<div style="margin-top:8px">{legend}</div>
<div class="sub" style="margin-top:6px">The forum decides allocation; Engineering Managers own the assignment of people. The PMO proposes, runs and records.</div>
<div class="roles">{role_list}</div>
<h2>Cadence: what exists and what the PMO adds</h2>
<table><tr><th>Rhythm</th><th></th><th>Owner</th><th>PMO's role</th><th>What it produces</th></tr>{cad}</table>
<h2>Data foundation: where every field comes from</h2>
<table><tr><th>Data</th><th>Source system</th><th>Rule</th></tr>{src}</table>
<h2>Data quality by team (published to the EMs first)</h2>
<table><tr><th>Team</th><th>Items</th><th>Complete source data</th><th>Most common gap</th><th>Status</th></tr>{dq}</table>
<div class="sub" style="margin-top:6px">Black line = 90%, the bar for a team's numbers to reach leadership. Below 85%, fix the source before reporting.</div>
"""


ROUTE_STYLE = {"One-off": ("#f0f2f8", "#5c667a"), "Reusable capability": ("#e5f4e4", "#1f7a3d"),
               "Product feature": ("#eaf0fd", "#2f5fd0"), "Forum decides": ("#f9eeda", "#9a6200")}


def _requests(t):
    if not t or not t["rows"]:
        return ""
    rows = ""
    for r in t["rows"]:
        bg, fg = ROUTE_STYLE[r["route"]]
        others = ", ".join(r["also_asked_by"])
        route = r["route"] + (f" ({r['form']})" if r["form"] else "")
        rows += (f"<tr><td><b>{_e(r['title'])}</b><div class='sub'>{_e(r['from'])}"
                 f"{' · also ' + _e(others) if others else ''}</div></td>"
                 f"<td>{_e(r['insurers'])}</td><td>{'Yes' if r['touches_core'] else 'No'}</td>"
                 f"<td>{'Yes, goes in the AI register' if r['needs_ai'] else 'No'}</td>"
                 f"<td>{_chip(route, bg, fg)}<div class='sub'>{_e(r['what_happens'])}</div></td>"
                 f"<td>{_e(r['weeks_saved']) if r['weeks_saved'] else ''}</td></tr>")
    plural = {"One-off": ("one-off", "one-offs"), "Reusable capability": ("reusable capability", "reusable capabilities"),
              "Product feature": ("product feature", "product features"),
              "Forum decides": ("request for the forum to decide", "requests for the forum to decide")}
    counts = ", ".join(f"{v} {plural[k][v != 1]}" for k, v in t["routes"].items())
    return f"""
<h2>Customer requests: a one-off, a reusable capability or a product feature</h2>
<p class="lead">Every insurer request gets the same three questions at intake: how many insurers want it, whether it changes the core platform, and whether it needs AI. The route is computed from the answers, so the same request gets the same answer whoever asks. This quarter: {_e(counts)}. Building once what several insurers asked for saves about {_e(t['weeks_saved'])} team-weeks of repeated work.</p>
<table><tr><th>Request</th><th>Insurers</th><th>Changes the core</th><th>Needs AI</th><th>Route</th><th>Team-weeks saved</th></tr>{rows}</table>
<div class="sub" style="margin-top:6px">{_e(t['note'])} How intake works: <a href="https://github.com/ferdinandozcc/pmo-data-foundation/blob/main/playbook/01-intake-form.md">playbook/01-intake-form.md</a>.</div>
"""


def planning_tab(f, ext):
    okr = ""
    for o in ext["okr"]:
        conf = {"high": ("#e5f4e4", "#1f7a3d"), "medium": ("#f9eeda", "#9a6200"), "low": ("#fbebeb", "#b3261e")}[o["confidence"]]
        inits = "".join(
            f"<tr><td>{_e(r['initiative'])}</td><td>{_e(r['investment'])}</td><td>{_e(r['target_quarter'])}</td>"
            f"<td>{_e(r['p85_quarter'])}</td><td>{_e(r['on_time_pct'])}%</td></tr>" for r in o["initiatives"])
        okr += (f"<div class='card' style='margin-bottom:10px'><div style='display:flex;justify-content:space-between;gap:10px'>"
                f"<div><div class='ph'>{_e(o['objective'])}</div><div class='sub'>Key result: {_e(o['key_result'])}</div></div>"
                f"<div>{_chip('confidence ' + o['confidence'], *conf)}</div></div>"
                f"<table class='inner'><tr><th>Initiative</th><th>Investment</th><th>Target</th><th>Lands at P85</th><th>Chance</th></tr>{inits}</table></div>")
    sc = ""
    for s in ext["scenarios"]:
        eff = "".join(
            f"<div class='row'><span class='rl'>{_e(e['initiative'])}</span>"
            f"<div class='bar'><span style='width:{e['after']}%;background:{'#1f7a3d' if e['delta']>0 else '#b3261e'}'></span></div>"
            f"<span class='rv'>{_e(e['before'])}% → <b>{_e(e['after'])}%</b></span></div>" for e in s["effects"]) or "<div class='sub'>No initiative moves by 5 points or more.</div>"
        sc += (f"<div class='card'><div class='ph'>{_e(s['name'])}</div><div class='sub'>{_e(s['change'])}</div>"
               f"<div style='margin:8px 0'>{eff}</div><div class='sub'><b>Cost:</b> {_e(s['cost'])}</div></div>")
    sk = "".join(
        f"<div class='row'><span class='rl'>{_e(r['skill'])}</span>{_bar(r['load_pct'], '#b3261e' if r['load_pct'] > 120 else '#9a6200' if r['load_pct'] > 100 else '#2f5fd0')}"
        f"<span class='rv'>{_e(r['demand_pts'])} / {_e(r['capacity_pts'])} pts · {_e(r['load_pct'])}%</span></div>" for r in ext["skills"])
    top = ext["skills"][0]
    req = _requests(ext.get("requests"))
    return f"""
<h2>Quarterly planning: objectives and OKRs into a capacity-aligned roadmap</h2>
<p class="lead">Each objective, the initiatives that serve it, and where they land at 85% confidence. Confidence is set by the weakest initiative: an objective is only as safe as its riskiest delivery.</p>
{okr}
<h2>Trade-off scenarios for the forum</h2>
<p class="lead">Each scenario reruns the same Monte Carlo forecast with the capacity change applied. The PMO proposes; the forum decides; the Engineering Managers assign people.</p>
<div class="phases">{sc}</div>
<div class="sub" style="margin-top:6px">Scenario C shows why dependencies belong in the forecast: lending a data engineer to AI Platform looks like it helps document intake, but document intake waits for the lakehouse, which slows, so both get worse.</div>
<h2>Capacity by skill, next 6 sprints</h2>
<div class="card">{sk}<div class='sub'>Black line = 100% of net capacity. Strategic work uses each initiative's skill profile from discovery; support and tech debt use the team's own mix. The constraint is <b>{_e(top['skill'])}</b> at {_e(top['load_pct'])}%, across teams, which headcount by team hides.</div></div>
{req}"""


def risk_tab(f, ext):
    ew = ""
    for w in ext["warnings"]:
        bg, fg = LEVEL[w["level"]]
        sig = "".join(f"<li>{_e(s)}</li>" for s in w["signals"]) or "<li class='sub'>No signals</li>"
        ew += (f"<tr><td><b>{_e(w['name'])}</b><div class='sub'>Owner: {_e(w['owner'])}</div></td>"
               f"<td>{_chip(w['level'], bg, fg)}</td><td><ul class='tight'>{sig}</ul></td><td>{_e(w['route'])}</td></tr>")
    dr = "".join(
        f"<tr><td>{_e(d['id'])}</td><td>{_chip(d['action'], '#eaf0fd', '#2f5fd0')}</td><td>{_e(d['kind'])}</td><td>{_e(d['initiative'])}</td>"
        f"<td>{_e(d['description'])}</td><td>{_e(d['owner'])}</td><td>{_e(d['status'])}</td></tr>" for d in ext["raid_drafts"])
    rel = ext["releases"]
    freeze = " · ".join(f"{_e(r['name'])} freezes {_e(r['code_freeze'])}" for r in rel["releases"])
    rr = "".join(
        f"<tr><td><b>{_e(r['initiative'])}</b></td><td>{_e(r['planned_release'])}</td>"
        f"<td>{_chip(r['likely_release'], *(('#fbebeb','#b3261e') if r['slips'] else ('#e5f4e4','#1f7a3d')))}</td>"
        f"<td>{_e(r['sequencing']) or '–'}</td><td>{_e(r['tell'])}</td></tr>" for r in rel["rows"])
    return f"""
<h2>Early warning: schedule and dependency risk</h2>
<p class="lead">Rules computed from delivery data every sprint, so every flag can be explained in one line: forecast odds, ageing work, falling throughput, and dependencies that land after they are needed. Alerts go to the owner first; the forum only hears about what the owner hasn't resolved.</p>
<table><tr><th>Initiative</th><th>Level</th><th>Signals</th><th>Routing</th></tr>{ew}</table>
<h2>RAID drafts from the signals (human approval required)</h2>
<table><tr><th>ID</th><th>Action</th><th>Type</th><th>Initiative</th><th>Draft</th><th>Owner</th><th>Status</th></tr>{dr}</table>
<div class="sub" style="margin-top:6px">Drafts update an existing entry when one exists, so the log doesn't fill with duplicates. Ageing work goes to the team's EM, not the RAID log.</div>
<h2>Release plan: sequencing and communication</h2>
<div class="sub" style="margin-bottom:6px">{freeze}</div>
<table><tr><th>Initiative</th><th>Planned release</th><th>Likely release (P85)</th><th>Dependency sequencing</th><th>Who to tell</th></tr>{rr}</table>
<div class="sub" style="margin-top:6px">Release go/no-go criteria (scope frozen, test coverage, open defects by severity, dependencies closed) are agreed with QA and the Director of Engineering before the freeze, not on the day.</div>
{_customers(ext.get("customers"), ext.get("customer_decisions"))}{_premortem(ext.get("premortem"))}"""


def _premortem(pm):
    """The data-driven starter for a pre-mortem on the initiative least likely to make its date."""
    if not pm:
        return ""
    rows = "".join(f"<tr><td>{_e(m['category'])}</td><td><b>{_e(m['failure'])}</b><div class='sub'>{_e(m['evidence'])}</div></td>"
                   f"<td>{_e(m['plan_item'])}</td></tr>" for m in pm["from_the_data"])
    return f"""
<h2>Pre-mortem starter: {_e(pm['name'])}</h2>
<p class="lead">"{_e(pm['question'])}" Before a date is committed, the team imagines it has already failed and lists why, then turns the top reasons into plan items. This is what the data already says, for the initiative least likely to make its date. {_e(pm['for_the_room'])}</p>
<table><tr><th>Category</th><th>Failure mode and evidence</th><th>Suggested plan item</th></tr>{rows}</table>
<div class="sub" style="margin-top:6px">How the meeting runs: <a href="https://github.com/ferdinandozcc/pmo-data-foundation/blob/main/playbook/07-pre-mortem.md">playbook/07-pre-mortem.md</a>.</div>
"""


def _decided(r, dec):
    d = (dec or {}).get(r["insurer"])
    if not d or r["weeks_late"] == 0:
        return ""
    late = "on time" if d["weeks_late"] == 0 else f"{d['weeks_late']} weeks late"
    return (f"<div class='sub' style='color:#1f7a3d'>Decision {_e(d['decision'])} ({_e(d['date'])}): earliest go-live "
            f"{_e(d['earliest_go_live'])}, {late}</div>")


def _customers(c, dec=None):
    """Customer implementations waiting on a release: a slip becomes a list of insurers to call."""
    if not c:
        return ""
    held = [r["insurer"] for r in c["rows"] if r["weeks_late"] and (dec or {}).get(r["insurer"], {}).get("weeks_late") == 0]
    after = (f" The forum's decision keeps {len(held)} of them on time ({', '.join(held)}): the green line under each status "
             "is what the decision commits to, and the forecast catches up once the deferred work leaves the plan in Jira."
             if held else "")
    rows = "".join(
        f"<tr><td><b>{_e(r['insurer'])}</b><div class='sub'>{_e(r['market'])}</div></td>"
        f"<td>{_e(', '.join(r['needs']))}</td><td>{_e(r['go_live'])}</td><td>{_e(r['release_p85'])}</td>"
        f"<td>{_e(r['earliest_go_live'] or 'n/a')}</td>"
        f"<td>{_chip(r['status'], *(('#e5f4e4', '#1f7a3d') if r['weeks_late'] == 0 else ('#fbebeb', '#b3261e')))}{_decided(r, dec)}</td>"
        f"<td>{_e(r['action'])}</td></tr>" for r in c["rows"])
    return f"""
<h2>Customer impact: which insurers' go-lives move</h2>
<p class="lead">A release slip is not an internal date. Each customer implementation needs certain initiatives, and goes live {c['rollout_weeks']} weeks after the code freeze of the release that carries them, for UAT, migration and deployment at the insurer. {c['at_risk']} of {len(c['rows'])} implementations move at the 85% confidence date, so their account owners call the insurer this week, before the insurer finds out from a missed date.{after}</p>
<table><tr><th>Insurer</th><th>Needs</th><th>Planned go-live</th><th>Release (P85)</th><th>Earliest go-live</th><th>Status</th><th>Action</th></tr>{rows}</table>
<div class="sub" style="margin-top:6px">Fictional insurers. The rollout window is an assumption to replace with each implementation's own plan.</div>
"""



STATE = {"overdue": ("#fbebeb", "#b3261e"), "open": ("#eaf0fd", "#2f5fd0"), "done": ("#e5f4e4", "#1f7a3d"),
         "review due": ("#f9eeda", "#9a6200"), "actions overdue": ("#fbebeb", "#b3261e"),
         "in progress": ("#eaf0fd", "#2f5fd0")}


def decisions_tab(ext):
    """The decision log: what was decided, why, by whom, when to look again, and whether its actions closed."""
    lg = ext.get("decisions")
    if not lg or not lg["decisions"]:
        return "<h2>Decision log</h2><p class='lead'>No decisions recorded yet.</p>"
    gh = "https://github.com/ferdinandozcc/pmo-data-foundation/blob/main/"
    def memo_link(d):
        return f"<div class='sub'><a href='{gh}{_e(d['memo'])}'>Decision memo</a></div>" if d.get("memo") else ""

    dec = "".join(
        f"<tr><td>{_e(d['id'])}<div class='sub'>{_e(d['date'])}</div></td><td><b>{_e(d['question'])}</b>"
        f"<div class='sub'>Chosen: {_e(d['chosen'])}. {_e(d['why'])}</div>{memo_link(d)}</td>"
        f"<td>{_e(d['decided_by'])}</td><td>{_e(d['review_date'])}<div class='sub'>{_e(d['review_trigger'] or '')}</div></td>"
        f"<td>{_chip(d['state'], *STATE[d['state']])}</td></tr>" for d in lg["decisions"])
    act = "".join(
        f"<tr><td>{_e(a['id'])}</td><td>{_e(a['action'])}</td><td>{_e(a['owner'])}</td><td>{_e(a['due'])}</td>"
        f"<td>{_chip(a['state'] + (' ' + str(a['days_overdue']) + 'd' if a['days_overdue'] else ''), *STATE[a['state']])}</td></tr>"
        for a in lg["actions"])
    return f"""
<h2>Decision log</h2>
<p class="lead">A decision isn't finished when it's made. It's finished when its actions close. Each entry records the question, the options from the decision memo, what was chosen and why, who decided, and when to look at it again. The log changes only through a reviewed pull request, and the build checks that every choice is one of the memo's options and that the reasons quote no number the memo doesn't contain.</p>
<div class="sub" style="margin-bottom:8px">As of {_e(lg['as_of'])}: {_e(lg['open'])} open actions, {_e(lg['overdue'])} overdue, {_e(lg['reviews_due'])} decisions due for review.</div>
<table><tr><th>ID</th><th>Decision</th><th>Decided by</th><th>Review</th><th>State</th></tr>{dec}</table>
<h2>Actions, overdue first</h2>
<table><tr><th>ID</th><th>Action</th><th>Owner</th><th>Due</th><th>State</th></tr>{act}</table>
<div class="sub" style="margin-top:6px">Owners are roles, not people. The forum opens with overdue actions and decisions due for review, before anything new. How it runs: <a href="{gh}playbook/08-decision-log.md">playbook/08-decision-log.md</a>.</div>
"""


EXT_CSS = """
.chip{white-space:nowrap}
.views{display:grid;grid-template-columns:repeat(3,1fr);gap:12px} @media(max-width:900px){.views{grid-template-columns:1fr}}
.views ul,.tight{margin:4px 0 0;padding-left:18px} .views li,.tight li{font-size:13px;margin-bottom:3px}
.raci td,.raci th{font-size:12px;padding:7px 6px} .roles{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin-top:10px}
@media(max-width:900px){.roles{grid-template-columns:repeat(2,1fr)}} .rolei{font-size:12.5px;background:#fff;border:1px solid #e3e6ee;border-radius:8px;padding:8px}
table.inner{margin-top:8px;border:none} table.inner th,table.inner td{font-size:12.5px;padding:6px 8px}
.phases4{display:grid;grid-template-columns:repeat(4,1fr);gap:12px} @media(max-width:900px){.phases4{grid-template-columns:1fr}}
"""


def engineering_tab(ext):
    """DORA four keys and data provenance: the view an engineering leader checks first."""
    d = ext.get("dora")
    src = ext.get("sources", {})
    prov = "".join(f"<tr><td><b>{_e(k)}</b></td><td>{_e(v)}</td></tr>" for k, v in src.items())
    if not d:
        body = "<div class='card'>DORA metrics appear here when the build can reach the GitHub API (CI does).</div>"
    else:
        lt, ttr = d["lead_time_hours"], d["time_to_restore_hours"]

        def dur(h):
            return "n/a" if h is None else f"{round(h * 60)} min" if h < 1 else f"{h:.1f} h"
        cfr = "n/a" if d["change_failure_rate_pct"] is None else f"{d['change_failure_rate_pct']}%"
        tiles = "".join(
            f"<div class='tile'><div class='lab'>{_e(a)}</div><div class='val'>{_e(b)}</div><div class='note'>{_e(c)}</div></div>"
            for a, b, c in [
                ("Deployment frequency", f"{d['deploys_per_week']} / week", f"{d['deploys']} successful deploys"),
                ("Lead time for changes", dur(lt["p50"]), f"P85 {dur(lt['p85'])} · commit to production"),
                ("Change failure rate", cfr, f"{d['failures']} failures in the window"),
                ("Time to restore", dur(ttr["p50"]), f"{ttr['open']} still open"),
            ])
        body = (f"<div class='tiles'>{tiles}</div><div class='sub' style='margin-top:6px'>Window {_e(d['window']['from'])} "
                f"to {_e(d['window']['to'])} · services: {_e(', '.join(d['services']))} · sources: "
                f"{_e(', '.join(d['sources']))}. These are GitHub Pages deploys of two small demo repos, so lead time is "
                f"minutes; on a product team the same code reads Jenkins and LaunchDarkly.</div>")
    return (f"<h2>Engineering delivery: DORA four keys</h2>{body}"
            "<div class='card' style='margin-top:12px'><b>How these are used.</b> Team and system measures for "
            "conversations about flow, never targets and never broken down by person "
            "(<a href='https://github.com/ferdinandozcc/pmo-data-foundation/blob/main/docs/adr/0004-metrics-never-judge-individuals.md'>ADR 4</a>). "
            "Definitions are in <code>pmo/dora.py</code>; deploys and failures come from GitHub Actions (live), "
            "Jenkins builds and LaunchDarkly kill switches (adapters in <code>connectors/</code>).</div>"
            f"<h2>Where this page's data comes from</h2><table><tr><th>Source</th><th>Status</th></tr>{prov}</table>")


DECISION_STYLE = {"Scale": LEVEL["green"], "Keep": LEVEL["green"], "Keep measuring": LEVEL["watch"],
                  "Extend the pilot": LEVEL["watch"], "Hold": LEVEL["red"], "Stop or redesign": LEVEL["red"],
                  "Not started": ("#f0f2f8", "#5c667a"), "No model needed": ("#f0f2f8", "#5c667a")}
WHERE = [("delivery", "AI in delivery: faster implementation"),
         ("product", "AI in the product: what insurers use"),
         ("pmo", "AI in the PMO's own operations, measured from real runs")]


CASE_STUDY = "https://github.com/ferdinandozcc/pmo-data-foundation/blob/main/docs/case-study.md"


def _effect(e):
    if not e:
        return "<span class='sub'>Nothing measured yet</span>"
    if e["kind"] == "impact":
        sign = "+" if e["cycle_change_pct"] > 0 else ""
        return (f"Cycle time {sign}{_e(e['cycle_change_pct'])}% over {_e(e['sprints_after'])} sprints, "
                f"p = {_e(e['p_value'])}<div class='sub'>{_e(e['verdict'])}</div>")
    if e["kind"] == "pilot":
        return (f"{_e(e['metric'].capitalize())} from {_e(e['before_pct'])}% to {_e(e['after_pct'])}% "
                f"<div class='sub'>{_e(e['sample'])} claims, {_e(e['weeks'])} weeks, {_e(e['insurers'])} insurer</div>")
    if e["kind"] == "runs":
        links = " ".join(f"<a href='{_e(u)}'>run</a>" for u in e["links"])
        return (f"{_e(e['runs'])} runs, ${e['cost_usd']:.2f} in total, ${e['per_output_usd']:.2f} per output"
                f"<div class='sub'>{_e(e['output_evidence'] or str(e['succeeded']) + ' succeeded')}. {links}</div>")
    if e["kind"] == "none":
        return "<span class='sub'>Rules written in code</span>"
    return ""


def ai_ledger_html(led):
    if not led:
        return ""
    names = led["control_names"]
    body = ""
    for key, title in WHERE:
        rows = [r for r in led["rows"] if r["where"] == key]
        if not rows:
            continue
        body += f"<tr><td colspan='6' style='background:#f0f2f8;font-weight:700'>{_e(title)}</td></tr>"
        for r in rows:
            bg, fg = DECISION_STYLE.get(r["decision"], ("#f0f2f8", "#5c667a"))
            ctrl = ("<span class='sub'>None needed</span>" if not r["controls_required"] else
                    f"{len(r['controls_met'])} of {len(r['controls_required'])}"
                    + ("<div class='sub' style='color:#b3261e'>Missing: "
                       + _e("; ".join(names[c][0].lower() + names[c][1:] for c in r["controls_missing"])) + "</div>"
                       if r["controls_missing"] else ""))
            risk = {"none": "No model", "minimal": "Minimal", "limited": "Limited", "high": "High"}[r["risk"]]
            c = r["cost_eur_month"]
            cost = "" if c is None else "€0" if c == 0 else (f"€{c:,.0f}".replace(",", ".") if c >= 10 else f"€{c:.2f}")
            body += (f"<tr><td><b>{_e(r['name'])}</b><div class='sub'>{_e(r['team'])}, owner {_e(r['owner'])}</div></td>"
                     f"<td>{_e(risk)}{'<div class=sub>' + _e(r['risk_reason']) + '</div>' if r.get('risk_reason') else ''}</td>"
                     f"<td>{cost}<div class='sub'>{_e(r['cost_basis'])}</div></td>"
                     f"<td>{_effect(r['effect'])}</td><td>{ctrl}</td>"
                     f"<td>{_chip(r['decision'], bg, fg)}<div class='sub'>{_e(r['why'])}</div></td></tr>")
    phrase = {"Scale": "to scale", "Keep": "to keep", "Keep measuring": "to keep measuring",
              "Extend the pilot": "pilot to extend", "Hold": "on hold", "Stop or redesign": "to stop or redesign",
              "Not started": "not started", "No model needed": "with no model at all"}
    counts = ", ".join(f"{v} {phrase.get(k, k.lower())}" for k, v in led["decisions"].items())
    return (f"<h2>AI value ledger: what each use costs, what it changed, and what to do next</h2>"
            f"<p class='lead'>Every AI use in the portfolio in one place, for the forum and the AI steering group. "
            f"A use scales only with measured evidence and every control its risk class needs. Today: {_e(counts)}. "
            f"About {('€' + format(round(led['spend_eur_month']), ',')).replace(',', '.')} a month in total. "
            f"How this was used in one real week: <a href='{CASE_STUDY}'>the Billing case study</a>.</p>"
            + "<table style='table-layout:fixed'><colgroup><col style='width:19%'><col style='width:13%'><col style='width:13%'>"
              "<col style='width:21%'><col style='width:15%'><col style='width:19%'></colgroup><tr><th>AI use</th><th>Risk class</th><th>Cost a month</th><th>Measured effect</th>"
              f"<th>Controls</th><th>Decision</th></tr>{body}</table>"
            f"<div class='sub' style='margin-top:6px'>{_e(led['note'])} The PMO's run costs come from {_e(led['runs_source'])}, "
            f"refreshed {_e(led['runs_refreshed'])}, at {led['usd_to_eur']} euros per dollar. The decision is computed from "
            f"the evidence and the controls, never typed.</div>")


REPO = "https://github.com/ferdinandozcc/pmo-data-foundation/blob/main/"
VERDICTS = ("refused", "passed", "flagged", "could not be made")
# The kinds of fault, in the order shown, with what a reader is told about each.
GROUPS = (("absent", "A figure that is in no fact", "This is the check's own job."),
          ("misplaced", "A real figure said of the wrong thing",
           "The check does not refuse these. It flags the ones it can read: a chance, a target, a P50 or P85 date said of one initiative."),
          ("words", "A change in words, with no new figure", "The check reads figures. It flags a status that is not the forecast's."))


def replay_counts(replay):
    """Per fault, in how many saved packs it could be made, was refused, was flagged for a person, and passed with
    nothing said. Read from packs/replay.json.
    A verdict or a fault the file should not hold is an error, never a number."""
    packs, names = replay["packs"], list(replay.get("kinds") or {})
    for pack, row in packs.items():
        if row.get("as_saved") not in VERDICTS[:3]:
            raise ValueError(f"{pack}: as saved is {row.get('as_saved')!r}")
        if set(row["faults"]) != set(names):
            raise ValueError(f"{pack}: its faults are not the ones the file names a kind for")
        wrong = sorted({str(v) for v in list(row["faults"].values()) + list(row.get("true_lines", {}).values()) if v not in VERDICTS})
        if wrong:
            raise ValueError(f"{pack}: a verdict reads {', '.join(wrong)}")
    rows = []
    for name in names:
        got = [row["faults"][name] for row in packs.values()]
        rows.append((name, len(got) - got.count("could not be made"), got.count("refused"), got.count("flagged"), got.count("passed")))
    return rows


def replay_groups(replay):
    """The same counts under the kind of each fault: (key, title, note, rows)."""
    rows, kinds = replay_counts(replay), replay.get("kinds") or {}
    unknown = sorted(set(kinds.values()) - {key for key, _, _ in GROUPS})
    if unknown:
        raise ValueError(f"a fault is of a kind the page does not know: {', '.join(unknown)}")
    return [(key, title, note, [r for r in rows if kinds[r[0]] == key]) for key, title, note in GROUPS]


def _link(path, text):
    return f"<a style='color:#1d4a4f' href='{REPO}{path}'>{_e(text)}</a>"


def proof_tab(ext):
    """What the grounding check refuses and what it leaves to a person, measured on the saved packs, and what running this for a team takes."""
    replay = ext.get("replay")
    if not replay or not replay.get("packs"):
        raise ValueError("the tab on the check needs the kept verdicts of packs/replay.json")
    groups = replay_groups(replay)
    rows = [r for _, _, _, rs in groups for r in rs]
    made, refused, flagged, passed = (sum(r[i] for r in rows) for i in (1, 2, 3, 4))
    true = [v for p in replay["packs"].values() for v in p.get("true_lines", {}).values() if v != "could not be made"]
    alarms = len(true) - true.count("passed")
    saved = len(replay["packs"])
    ok = sum(p["as_saved"] != "refused" for p in replay["packs"].values())
    listed = sum(p["as_saved"] == "flagged" for p in replay["packs"].values())
    body = ""
    for _, title, note, rs in groups:
        n, c, g, m = (sum(r[i] for r in rs) for i in (1, 2, 3, 4))
        body += (f"<tr class='kind'><th scope='row' style='text-transform:none;letter-spacing:0;font-size:13px;color:#1a2233'>{_e(title)}"
                 f"<div class='sub' style='font-weight:400'>{_e(note)}</div></th><th>{n}</th><th>{c}</th><th>{g}</th><th>{m}</th></tr>")
        body += "".join(f"<tr><td>{_e(name)}</td><td>{n}</td><td>{c}</td><td>{g}</td><td>{m}</td></tr>" for name, n, c, g, m in rs)
    own = next(rs for key, _, _, rs in groups if key == "absent")
    own_made, own_refused = sum(r[1] for r in own), sum(r[2] for r in own)
    through = [name for name, _, _, g, m in own if g or m]
    holes = (f" In its own job it refused {own_refused} of {own_made}." +
             (f" {len(through)} of its {len(own)} kinds of fault got through there." if through else ""))
    return f"""
<h2>What the grounding check refuses, and what it leaves to a person</h2>
<p class="lead">A model drafts the weekly steering pack. The grounding check is a tripwire on figures. It refuses a pack when a number, a date or
an identifier in it is not in the facts. It does not refuse a real figure said of the wrong thing. Where it can read what a sentence says of one
initiative, it lists what does not agree with the forecast for the person who approves the pack by merging its pull request. That list is a
flag, and it stops nothing. The table shows where those lines fall on the {saved} saved packs,
the newest {_e(max(replay["packs"])[:10])}. Code made {made} faulty copies of them, one fault in each.{holes}</p>
<div class="tiles">
{_tile_x("Saved packs accepted as written", f"{ok} of {saved}", f"each against the facts it was written from, {listed} with something flagged")}
{_tile_x("Refused by the check", str(refused), "the pack could not go to a person as it was")}
{_tile_x("Flagged for a person", str(flagged), "passed, with the sentence listed in the pull request")}
{_tile_x("Passed with nothing said", str(passed), "left to the person who merges")}
</div>
<h2>Fault by fault</h2>
<table><caption class="sub" style="text-align:left;margin-bottom:6px">Faults made by code in the saved packs, by kind, and whether the check refused the pack, flagged a sentence or said nothing.</caption>
<thead><tr><th scope="col">Fault made in a saved pack</th><th scope="col">Packs where it could be made</th><th scope="col">Refused</th><th scope="col">Flagged</th><th scope="col">Passed</th></tr></thead>
<tbody>{body}</tbody></table>
<div class="sub" style="margin-top:6px">A flag that cries wolf is worth little, so {len(true)} true sentences were also added to the saved packs,
one to a copy. {alarms} of them {"was" if alarms == 1 else "were"} refused or flagged. What is not flagged has not been found right. It has only not been read. The review at the merge is the control for what passes, and this replay does not measure how often a reviewer
catches it. The faults were written by the author of the check. They are not a sample of real mistakes, so these counts do not estimate how the
check does on real ones, and a fault nobody has written yet is not in them. The verdicts are kept in {_link("packs/replay.json", "packs/replay.json")} and written by {_link("replay.py", "replay.py")}.
A change to the check that moves a verdict fails the build until the new file is committed, so the before and after can be read.</div>
<div class="grid2" style="margin-top:14px">
<div class="card"><h3 style="margin-top:0">What a person approves, and what code holds</h3>
<ul><li>Merging a pack's pull request is the approval that publishes it, with the facts, the draft and the check's verdict in that pull request. {_link("docs/adr/0005-human-approval-is-a-merge.md", "The decision record")}.</li>
<li>This page is written from committed files by one command, and {_link("tests/test_render.py", "a test")} fails when the committed page is not what that command gives.</li>
<li>The page reports teams and initiatives. {_link("operate/client.py", "The loader")} refuses a client file that holds a field about one person or a secret.</li>
<li>The repository is built with an AI coding tool under {_link("tools/guard.py", "a hook")} that refuses it the data of the live run, the build and any approval. The hook stops what it can recognise. It is a seatbelt, and review of every pull request is the control.</li></ul></div>
<div class="card"><h3 style="margin-top:0">Run it for your own team</h3>
<div class="sub" style="margin-bottom:6px">A live run here means the scheduled jobs that read a Jira project and GitHub, an early warning each working day
and a steering pack each week. This page runs them on a demo project, and the company and its data are invented.</div>
<ul><li>You run it in a private repository of your own. One {_link("clients/example.toml", "client file")} sets the Jira projects to read, the role
that approves, when the working day starts, and the criteria to continue or stop.</li>
<li>Before the first run the {_link("docs/production/ONBOARDING.md", "onboarding list")} is ticked. It holds the data agreement, the model provider's terms,
a read-only service account, and what is read and what never is.</li>
<li>Each run that reaches its job writes one line in a {_link("operate/ledger.py", "ledger")} with when it started, how late the scheduler was and what
the model cost. A paused run writes none.</li>
<li>A {_link("operate/heartbeat.py", "heartbeat")} checks that the early warning succeeded before the working day began. If it did not, it opens one issue
and starts the job, and the alarm can be drilled on any day.</li>
<li>One repository variable pauses every job, and the {_link("docs/production/RUNBOOK.md", "runbook")} says what to do for each status.</li>
<li>The first four weeks are {_link("docs/production/README.md", "shadow mode")}. In week 1 warnings and packs go to the PMO only. From week 2 the approver
merges or rejects each pack and warnings go to the initiative owners. After week 4 the client's sponsor decides to continue, change or stop
against the criteria.</li></ul></div>
</div>"""


def _tile_x(label, value, note):
    return f"<div class='tile'><div class='lab'>{_e(label)}</div><div class='val'>{_e(value)}</div><div class='note'>{_e(note)}</div></div>"
