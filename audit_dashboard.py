import base64
from pathlib import Path

from audit_log import EVENTS, OUTCOMES


def render_dashboard(report, *, integrity_verified=False):
    if type(integrity_verified) is not bool:
        raise ValueError("Invalid integrity status")

    integrity_status = (
        "VERIFIED against supplied manifest"
        if integrity_verified
        else "NOT VERIFIED - no manifest supplied"
    )

    root = Path(__file__).resolve().parent

    css = (root / "audit_dashboard.css").read_text(
        encoding="utf-8"
    )

    emblem = base64.b64encode(
        (root / "assets" / "spot-mad-hatter.png").read_bytes()
    ).decode("ascii")

    accepted = int(report["accepted"])
    invalid = int(report["invalid"])

    totals = {
        outcome: sum(
            int(report["events"][event][outcome])
            for event in EVENTS
        )
        for outcome in OUTCOMES
    }

    rows = []

    for event in sorted(EVENTS):
        label = event.replace("_", " ").title()

        values = "".join(
            f"<td>{int(report['events'][event][outcome])}</td>"
            for outcome in sorted(OUTCOMES)
        )

        rows.append(f"<tr><td>{label}</td>{values}</tr>")

    cards = {
        "Validated records": accepted,
        "Invalid records": invalid,
        "Allowed": totals["allowed"],
        "Denied": totals["denied"],
        "Rejected": totals["rejected"]
    }

    card_html = "".join(
        f'<article><span>{label}</span><h2>{value}</h2></article>'
        for label, value in cards.items()
    )

    return f"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SPOT | Mad Hatter Edition</title>
<style>{css}</style>
</head>
<body>
<header>
<img class="emblem" src="data:image/png;base64,{emblem}" alt="SPOT Mad Hatter emblem">
<div>
<h1>SPOT API Audit Dashboard</h1>
<p class="subtitle">Mad Hatter Edition</p>
<p>Local defensive audit summary</p>
<p class="integrity-status">Snapshot integrity: {integrity_status}</p>
</div>
</header>
<section>{card_html}</section>
{render_outcome_chart(totals)}
<h2>Event breakdown</h2>
<table>
<thead>
<tr>
<th>Event</th><th>Allowed</th><th>Denied</th><th>Rejected</th>
</tr>
</thead>
<tbody>{"".join(rows)}</tbody>
</table>
<footer>
<p>Validated record structure does not establish authenticity.</p>
<p>SPOT &middot; Mad Hatter Edition &middot; Jason Schlagel</p>
</footer>
</body>
</html>
"""


def render_outcome_chart(totals):
    total = sum(totals.values())
    allowed = totals["allowed"]
    denied = totals["denied"]

    first = allowed / total * 100 if total else 0
    second = (allowed + denied) / total * 100 if total else 0

    gradient = (
        f"conic-gradient(#a3ff12 0% {first:.4f}%, "
        f"#ff3864 {first:.4f}% {second:.4f}%, "
        f"#ffbc42 {second:.4f}% 100%)"
        if total else "#272333"
    )

    legend = []

    for outcome in ("allowed", "denied", "rejected"):
        count = totals[outcome]
        percent = count / total * 100 if total else 0

        legend.append(
            f'<div class="outcome {outcome}">'
            f'<p>{outcome.title()}: {count} '
            f'({percent:.1f}%)</p>'
            f'<progress value="{count}" max="{total or 1}">'
            f'{percent:.1f}%</progress></div>'
        )

    return f"""
    <div class="analytics">
        <h2>Audit outcome distribution</h2>
        <div class="analytics-layout">
            <div class="donut" aria-hidden="true"
                 style="background:{gradient}">
                <div class="donut-center">
                    <strong>{total}</strong>
                    <small>Records</small>
                </div>
            </div>
            <div class="outcome-legend">
                {"".join(legend)}
            </div>
        </div>
    </div>
    """
