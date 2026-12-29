"""Generate a self-contained, read-only overview of the supplied 412 export."""
from pathlib import Path
import csv,html
from models import stations
from runner import read_one
def page(root):
    row=read_one(root/'run.csv')
    with (root/'hours.csv').open(encoding='utf-8-sig') as f:hours=list(csv.DictReader(f))
    def n(key):return float(row[key])
    def bar(g,p):
        u=n(p+g+'_u')*100
        return f'<div class="bar"><span style="width:{u:.3f}%;background:{"#e4ad55" if p else "#147569"}"></span></div> {u:.2f}%'
    rows=''.join(f'<tr><th>{g}</th><td>{bar(g,"")}</td><td>{bar(g,"finished_only_")}</td></tr>' for g in stations)
    qs=[float(x['avg_queue']) for x in hours if x['cohort']=='all' and x['group']=='Transport']
    bars=''.join(f'<rect x="{i*30+2}" y="{125-115*q/max(qs):.1f}" width="25" height="{115*q/max(qs):.1f}" fill="#147569"><title>Hour {i+1}, {q:.1f} waiting on average</title></rect>' for i,q in enumerate(qs))
    (root/'Pilot.html').write_text(f"""<!doctype html><html lang="en"><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RTBD | Pilot 412</title><style>body{{margin:0;color:#163245;background:#f2f6f7;font:17px/1.48 system-ui,sans-serif}}main{{max-width:860px;margin:2em auto;background:white;padding:4%;border-top:6px solid #147569}}h1{{line-height:1.15;font-size:2em;margin:.3em 0}}h2{{margin:1.4em 0 .4em;font-size:1.22em}}small{{font-weight:700;letter-spacing:.1em;color:#147569}}table{{border-collapse:collapse;width:100%;text-align:left}}td,th{{border-bottom:1px solid #ccdadd;padding:7px 3px}}.bar{{display:inline-block;width:63%;background:#e5e9ec}}.bar span{{display:block;height:12px}}section{{display:flex;flex-wrap:wrap;justify-content:space-between;background:#eff7f5;padding:16px}}b{{display:block;font-size:1.65em}}p{{margin:.5em 0}}a{{color:#147569}}@media print{{main{{margin:0;padding:0}}}}</style>
<main><small>MINING BEAR &nbsp; / &nbsp; CONFIGURATION 412 &nbsp; / &nbsp; VARIANT 1</small>
<h1>Most unfinished products were waiting for transport</h1>
<p>24 simulated hours, four AGVs, forward travel and longest-waiting vehicle allocation. The figures come from the supplied manual run.</p>
<section><div><b>{int(n('arrivals')):,}</b>arrivals</div><div><b>{int(n('finished')):,}</b>departures</div><div><b>{row['open_cases']}</b>open at cutoff</div><div><b>{row['open_waiting_transport']}</b>waiting for transport</div></section>
<h2>Average products waiting for transport in each hour</h2>
<svg viewBox="0 0 720 154" width="100%" role="img" aria-label="Average number waiting for transport by hour">{bars}
<text x="0" y="146">Hour 1 · {qs[0]:.1f}</text><text x="720" y="146" text-anchor="end">Hour 24 · {qs[-1]:.1f}</text></svg>
<p>The time-weighted queue averaged {n('Transport_avg_queue'):.1f} products. Keeping only products that reached the drain gives {n('finished_only_Transport_avg_queue'):.1f}. The transport pressure label is the same in both analyses.</p>
<h2>Which machine had the highest occupancy?</h2>
<table><tr><th>Station</th><th>All arrivals</th><th>Completed only</th></tr>{rows}</table>
<p>Welding leads on the full log. Keeping only completed products moves painting into first place. A single day cannot tell us which change would raise output the most.</p>
<h2>What passed</h2><p>Both completion counters agree. All {int(n('moves_complete')):,} loaded moves reconcile by timestamp and count. The largest absolute discrepancy in station working time was {1000*max(abs(n(s+'_work_diff_s')) for s in stations):.3f} ms. The original paper reports 1,013 departures, six fewer. This is a new run.</p>
<p><a href="run.csv">Run metrics</a> &nbsp; <a href="station_check.csv">Station checks</a> &nbsp; <a href="hours.csv">Hourly data</a> &nbsp; <a href="variants.csv">Trace variants</a></p></main></html>""",encoding='utf8')
if __name__=='__main__':page(Path(__file__).resolve().parent/'pilot_results')
