"""Build the dashboard page docs/index.html from the mart CSVs."""
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px

MARTS = Path("data/marts")
OUT = Path("docs/index.html")


def read(name):
    return pd.read_csv(MARTS / f"{name}.csv")


def chart(fig, first=False):
    """Turn a Plotly figure into an HTML snippet."""
    fig.update_layout(template="simple_white", height=420,
                      margin=dict(l=10, r=10, t=10, b=10), legend_title_text="")
    # Only the first chart loads the Plotly library; the others reuse it.
    return fig.to_html(full_html=False, include_plotlyjs="cdn" if first else False)


def hbar(df, x, y, **kw):
    """Horizontal bar chart, biggest bar at the top."""
    fig = px.bar(df, x=x, y=y, orientation="h", **kw)
    fig.update_yaxes(categoryorder="total ascending", title_text="")
    return fig


def main():
    s = read("mart_summary").iloc[0]
    yearly = read("mart_yearly_phase")
    sponsors = read("mart_sponsors").head(15)
    areas = read("mart_areas").head(15)
    sites = read("mart_sites").head(15)
    hiring = read("mart_hiring")
    registry = read("mart_registry")
    
    hiring = hiring.rename(columns={
        "sponsor": "Sponsor",
        "sponsor_type": "Type",
        "active_trials": "Active trials",
        "started_last_24m": "Started in last 24 months",
        "latest_start": "Latest start",
        "main_area": "Main area",
    })

    fig_year = px.bar(yearly, x="start_year", y="trials", color="phase",
                      labels={"start_year": "Start year", "trials": "Trials"})
    fig_spon = hbar(sponsors, "trials", "sponsor", color="sponsor_type",
                    hover_data=["active_trials", "main_area"])
    fig_area = hbar(areas, "trials", "area", hover_data=["pct_of_trials"])
    fig_site = hbar(sites, "trials", "site", hover_data=["city", "active_trials"])
    fig_reg = hbar(registry, "trials_since_2023", "registry",
                   hover_data=["trials", "active"],
                   labels={"trials_since_2023": "Trials since 2023"})

    tiles = [
        (f"{s.trials:,.0f}", "trials with a site in Ireland"),
        (f"{s.active_trials:,.0f}", "active right now"),
        (f"{s.active_sponsors:,.0f}", "sponsors with an active trial"),
        (f"{s.pct_industry:.0f}%", "industry-sponsored"),
    ]
    tiles_html = "".join(
        f'<div class="tile"><div class="num">{n}</div><div>{label}</div></div>'
        for n, label in tiles
    )

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ireland clinical trials tracker</title>
<style>
  body {{ font-family: system-ui, sans-serif; max-width: 1100px; margin: 0 auto;
         padding: 24px; color: #222; background: #fafaf8; }}
  .tiles {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
           gap: 12px; margin: 20px 0; }}
  .tile, .card {{ background: white; border: 1px solid #e3e3de; border-radius: 10px; padding: 16px; }}
  .num {{ font-size: 32px; font-weight: 700; }}
  .card {{ margin-bottom: 16px; }}
  .note {{ color: #666; font-size: 14px; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
  th, td {{ text-align: left; padding: 6px 8px; border-bottom: 1px solid #eee; }}
  .scroll {{ max-height: 420px; overflow: auto; }}
</style></head>
<body>
<h1>Ireland clinical trials tracker</h1>
<p class="note">Interventional trials with at least one site in the Republic of Ireland,
started 2015 or later. Sources: ClinicalTrials.gov and the EU CTIS register (registry
comparison only). Built {date.today():%d %B %Y}.</p>

<div class="tiles">{tiles_html}</div>

<div class="card"><h2>Who is running trials in Ireland right now?</h2>
<p class="note">Sponsors with at least one active trial. Active trials need CRAs,
coordinators, data managers and safety staff, often hired through a CRO or the site.</p>
<div class="scroll">{hiring.to_html(index=False, border=0)}</div></div>

<div class="card"><h2>Trials started per year, by phase</h2>
<p class="note">The current and next year are incomplete: they include planned starts,
and trials are often registered after they begin.</p>
{chart(fig_year, first=True)}</div>

<div class="card"><h2>Most active sponsors</h2>{chart(fig_spon)}</div>
<div class="card"><h2>Therapeutic areas</h2>
<p class="note">A trial can cover several areas, so the bars add up to more than the total.</p>
{chart(fig_area)}</div>
<div class="card"><h2>Which registry are Irish trials on?</h2>
<p class="note">Trials started (ClinicalTrials.gov) or authorised (CTIS) from 2023 onwards,
since CTIS only began in 2022. Matched by EU CT number. "CTIS only" means the sponsor
did not cite the EU number on ClinicalTrials.gov, so the real overlap is likely larger.</p>
{chart(fig_reg)}</div>

<p class="note">Registry data is self-reported by sponsors. Statuses are often out of date.</p>
</body></html>"""

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print("dashboard written to", OUT)


if __name__ == "__main__":
    main()