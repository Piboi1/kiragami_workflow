"""Builds the Kirigami Research Log page from review/timeline_data.py.

    python review/build_timeline.py <out_fragment.html> <out_standalone.html>

fragment    = <title>, <meta>, <style>, content, <script> with no html/head/body tags (what the Artifact tool publishes)
standalone  = the same wrapped in a full HTML document (saved in exports/)

Design follows the apple-design skill (.claude/skills/apple-design): system type at 17 px body, text contrast of at least
4.5:1 in light and dark, 44 px controls, status never carried by colour alone (icon plus word), no app-specific theme toggle,
reduced motion respected. Boldness is spent in one place: the "working window" figure.
"""
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from timeline_data import PERIODS, STANDING  # noqa: E402

STATUS = {
    "confirmed": ("Confirmed", "Measured or verified with data"),
    "hypothesis": ("Hypothesis", "An explanation or idea that is not settled"),
    "corrected": ("Corrected", "Something we believed or reported that later data changed"),
    "open": ("Open", "A planned test or an unanswered question"),
}
E = html.escape


def counts():
    c = {k: 0 for k in STATUS}
    for p in PERIODS:
        for e in p["entries"]:
            c[e[0]] += 1
    return c


def icon(name):
    return f'<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-{name}"/></svg>'


# ---------------------------------------------------------------- the working window figure
def window_figure():
    W, X0, X1 = 720, 28, 692

    def sx(deg, lo, hi):
        return X0 + (deg - lo) / (hi - lo) * (X1 - X0)

    out = [f'<svg class="win" viewBox="0 0 {W} 292" role="img" aria-labelledby="win-t win-d">',
           '<title id="win-t">The working window for overlap</title>',
           '<desc id="win-d">Two scales drawn to scale. Innermost-ring overlap from 0 to 10 degrees: a chute at 1.0 degrees did not open; chutes at 2.5, 4.0 and 7.8 degrees fall in about 1.16 to 1.19 seconds. '
           'Outer-ring overlap from 0 to 30 degrees: 7.8 degrees about 1.18 seconds, 12 degrees 1.12, 18 degrees 0.98, 26 degrees 0.93; paper-like near 28 degrees; below 7.8 degrees untested.</desc>',
           '<defs><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="7" class="hatch-line"/></pattern></defs>']

    def track(ty, label, lo, hi, step, zones, dots):
        y, h = ty + 40, 44
        out.append(f'<text x="{X0}" y="{ty}" class="tl">{E(label)}</text>')
        for (a, b, kind) in zones:
            xa, xb = sx(a, lo, hi), sx(b, lo, hi)
            out.append(f'<rect x="{xa:.1f}" y="{y}" width="{xb-xa:.1f}" height="{h}" class="z-{kind}"/>')
            if kind in ("none", "untested"):
                out.append(f'<rect x="{xa:.1f}" y="{y}" width="{xb-xa:.1f}" height="{h}" fill="url(#hatch)"/>')
        out.append(f'<line x1="{X0}" y1="{y+h}" x2="{X1}" y2="{y+h}" class="axis"/>')
        v = lo
        while v <= hi + 1e-9:
            x = sx(v, lo, hi)
            out.append(f'<line x1="{x:.1f}" y1="{y+h}" x2="{x:.1f}" y2="{y+h+5}" class="axis"/>')
            out.append(f'<text x="{x:.1f}" y="{y+h+22}" text-anchor="middle" class="tk">{v:g}°</text>')
            v += step
        for d, t, bad in dots:
            x = sx(d, lo, hi)
            out.append(f'<circle cx="{x:.1f}" cy="{y+h/2}" r="6.5" class="{"dot bad" if bad else "dot"}"/>')
            out.append(f'<text x="{x:.1f}" y="{y-7}" text-anchor="middle" class="dt">{E(t)}</text>')

    track(18, "Innermost ring overlap (outer rings held at 7.8°)", 0, 10, 1,
          [(0, 1.0, "none"), (1.0, 2.5, "edge"), (2.5, 7.8, "good"), (7.8, 10, "untested")],
          [(1.0, "0.88 s", True), (2.5, "1.16 s", False), (4.0, "1.18 s", False), (7.8, "1.19 s", False)])
    track(160, "Outer rings overlap (centre ring at 2 to 4°)", 0, 30, 5,
          [(0, 7.8, "untested"), (7.8, 9.2, "good"), (9.2, 14, "edge"), (14, 28, "slide"), (28, 30, "none")],
          [(7.8, "1.18 s", False), (12, "1.12 s", False), (18, "0.98 s", False), (26, "0.93 s", False)])
    out.append('</svg>')
    return "".join(out)


FIG_NOTES = [
    ("Innermost ring", "0 to 1.0°: did not open (the red dot, 0.88 s). 1.0 to 2.5°: the opening threshold lies somewhere here. 2.5 to 7.8°: plateau. Above 7.8° only uniform chutes exist."),
    ("Outer rings", "Below 7.8°: not tested. 7.8 to 9.2°: plateau. 9.2 to 14°: the knee. 14 to 28°: the slide. About 28° and up: paper-like, 0.88 s."),
    ("Dots", "Fall time in seconds, measured indoors over 13 ft; longer is better. The zones are estimates drawn from those points."),
]


# ---------------------------------------------------------------- entries and periods
def entry_html(e):
    status, head, detail, was, now, src = e
    label = STATUS[status][0]
    parts = [f'<li class="entry" data-status="{status}">',
             f'<span class="chip s-{status}">{icon(status)}{E(label)}</span>',
             f'<h3>{E(head)}</h3>']
    if was is not None:
        parts.append(f'<div class="change"><div class="was"><span class="lab">Was</span><p>{E(was)}</p></div>'
                     f'<div class="now"><span class="lab">Now</span><p>{E(now)}</p></div></div>')
    if detail:
        parts.append(f'<p class="detail">{E(detail)}</p>')
    parts.append(f'<p class="src">Source: {E(src)}</p></li>')
    return "".join(parts)


def period_html(p):
    n = len(p["entries"])
    return (f'<section class="period" id="p-{p["id"]}" aria-labelledby="h-{p["id"]}">'
            f'<header><p class="dates">{E(p["dates"])}</p><h2 id="h-{p["id"]}">{E(p["title"])}</h2>'
            f'<p class="psum">{E(p["summary"])}</p></header>'
            f'<ul class="entries">{"".join(entry_html(e) for e in p["entries"])}</ul></section>')


CSS = """
:root{
  /* Layout concept: a log read top to bottom, a quiet gray page with white cards, one figure (the working window) that carries the colour. */
  --bg:#F5F5F7; --surface:#FFFFFF; --fg:#1D1D1F; --fg2:#5B5B61; --line:#D2D2D7; --accent:#0066CC;
  --s-confirmed-fg:#1B7A3E; --s-confirmed-bg:#E6F4EA;
  --s-hypothesis-fg:#4B41B0; --s-hypothesis-bg:#ECEAFB;
  --s-corrected-fg:#9A4500; --s-corrected-bg:#FDEBD8;
  --s-open-fg:#0A6670; --s-open-bg:#E0F2F3;
  --z-good:#CFEBD8; --z-edge:#FBE3C4; --z-slide:#EFD9D2; --z-none:#E3E3E8; --hatch:#9A9AA2; --axis:#6E6E73;
  --dot:#1B7A3E; --dot-bad:#B3261E;
  --font:-apple-system,BlinkMacSystemFont,"SF Pro Text","SF Pro Display","Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --bg:#000000; --surface:#1C1C1E; --fg:#F5F5F7; --fg2:#A8A8AD; --line:#3A3A3C; --accent:#4DA3FF;
    --s-confirmed-fg:#6BE08A; --s-confirmed-bg:#14331F; --s-hypothesis-fg:#B4AEFF; --s-hypothesis-bg:#2A2750;
    --s-corrected-fg:#FFB46B; --s-corrected-bg:#40260F; --s-open-fg:#66DCE6; --s-open-bg:#0F3439;
    --z-good:#1D4A2B; --z-edge:#5A3A12; --z-slide:#4D2C27; --z-none:#2C2C30; --hatch:#6A6A72; --axis:#A8A8AD;
    --dot:#6BE08A; --dot-bad:#FF8A80; color-scheme:dark;
  }
}
:root[data-theme="dark"]{
  --bg:#000000; --surface:#1C1C1E; --fg:#F5F5F7; --fg2:#A8A8AD; --line:#3A3A3C; --accent:#4DA3FF;
  --s-confirmed-fg:#6BE08A; --s-confirmed-bg:#14331F; --s-hypothesis-fg:#B4AEFF; --s-hypothesis-bg:#2A2750;
  --s-corrected-fg:#FFB46B; --s-corrected-bg:#40260F; --s-open-fg:#66DCE6; --s-open-bg:#0F3439;
  --z-good:#1D4A2B; --z-edge:#5A3A12; --z-slide:#4D2C27; --z-none:#2C2C30; --hatch:#6A6A72; --axis:#A8A8AD;
  --dot:#6BE08A; --dot-bad:#FF8A80; color-scheme:dark;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{background:var(--bg);color:var(--fg);font:400 1.0625rem/1.47 var(--font);margin:0;font-variant-numeric:tabular-nums}
body::before{content:"";position:fixed;inset:0 0 auto;height:env(safe-area-inset-top,0px);z-index:30;background:var(--bg)}
.wrap{max-width:1120px;margin:0 auto;padding-block:0;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
a{color:var(--accent)}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px;border-radius:6px}
h1,h2,h3,p{margin:0}
h1,h2{text-wrap:balance;letter-spacing:-.022em}
.masthead{padding-block:clamp(28px,6vw,56px) 24px}
.eyebrow{font-size:.9375rem;font-weight:600;color:var(--fg2);letter-spacing:.02em}
h1{font-size:clamp(2.125rem,6vw,3.25rem);line-height:1.08;font-weight:700;margin-top:6px}
.lede{max-width:46rem;margin-top:14px;font-size:1.25rem;line-height:1.4;color:var(--fg)}
.facts{max-width:46rem;margin-top:10px;color:var(--fg2);font-size:1rem}
main{padding-bottom:64px}
.card{background:var(--surface);border-radius:18px;padding:clamp(18px,3.4vw,32px)}
h2.sec{font-size:clamp(1.5rem,3.4vw,1.875rem);font-weight:700;line-height:1.15}
.sec-sub{color:var(--fg2);margin-top:6px;max-width:44rem}
.figwrap{overflow-x:auto;margin-top:18px}
.win{display:block;min-width:700px;width:100%;height:auto;font-family:var(--font)}
.win .tl{font-size:15px;font-weight:600;fill:var(--fg)}
.win .tk{font-size:13px;fill:var(--fg2)}
.win .dt{font-size:13px;font-weight:600;fill:var(--fg)}
.win .zn{font-size:13px;fill:var(--fg2)}
.win .axis{stroke:var(--axis);stroke-width:1.2}
.win .hatch-line{stroke:var(--hatch);stroke-width:1.4}
.win .z-good{fill:var(--z-good)} .win .z-edge{fill:var(--z-edge)} .win .z-slide{fill:var(--z-slide)} .win .z-none{fill:var(--z-none)} .win .z-untested{fill:var(--z-none)}
.win .dot{fill:var(--dot);stroke:var(--surface);stroke-width:2.5} .win .dot.bad{fill:var(--dot-bad)}
.hint{display:none;margin-top:6px;font-size:.875rem;color:var(--fg2)}
@media (max-width:760px){.hint{display:block}}
.figcap{display:grid;gap:6px 16px;margin:16px 0 0;grid-template-columns:max-content minmax(0,1fr);max-width:52rem;font-size:.9375rem}
.figcap dt{font-weight:600;color:var(--fg)} .figcap dd{margin:0;color:var(--fg2)}
@media (max-width:560px){.figcap{grid-template-columns:minmax(0,1fr)} .figcap dd{margin-bottom:6px}}
.legend{display:flex;flex-wrap:wrap;gap:8px 18px;margin-top:10px;font-size:.9375rem;color:var(--fg2)}
.legend span{display:inline-flex;align-items:center;gap:7px}
.sw{width:16px;height:16px;border-radius:4px;display:inline-block;border:1px solid var(--line)}
.concl{list-style:none;margin:26px 0 0;padding:0;display:grid;gap:18px 32px;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr))}
.concl li{min-width:0}
.concl strong{display:block;font-size:1.0625rem;font-weight:600;line-height:1.3}
.concl p{color:var(--fg2);margin-top:4px;font-size:1rem}
.bar{position:sticky;top:env(safe-area-inset-top,0px);z-index:20;background:var(--bg);border-bottom:1px solid var(--line);margin-top:40px}
.bar .wrap{display:flex;align-items:center;gap:12px;padding-block:10px}
.filters{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none;flex:1;min-width:0}
.filters::-webkit-scrollbar{display:none}
.fbtn{min-height:44px;padding:0 16px;border-radius:22px;border:1px solid var(--line);background:var(--surface);color:var(--fg);font:600 .9375rem/1 var(--font);cursor:pointer;white-space:nowrap;display:inline-flex;align-items:center;gap:8px}
.fbtn[aria-pressed="true"]{background:var(--fg);color:var(--bg);border-color:var(--fg)}
.fbtn .n{font-weight:500;opacity:.85}
.cnt{font-size:.9375rem;color:var(--fg2);white-space:nowrap}
.logwrap{display:grid;grid-template-columns:minmax(0,1fr);gap:28px;padding-top:28px}
.nav{display:none}
@media (min-width:980px){
  .logwrap{grid-template-columns:220px minmax(0,1fr);gap:40px}
  .nav{display:block;position:sticky;top:calc(env(safe-area-inset-top,0px) + 76px);align-self:start}
}
.nav ol{list-style:none;margin:0;padding:0;display:grid;gap:2px}
.nav a{display:block;min-height:44px;padding:6px 12px;border-radius:10px;text-decoration:none;color:var(--fg)}
.nav a:hover{background:var(--surface)}
.nav .nd{display:block;font-size:.8125rem;color:var(--fg2);font-weight:500}
.nav .nt{display:block;font-size:.9375rem;font-weight:600;line-height:1.25}
.period{scroll-margin-top:calc(env(safe-area-inset-top,0px) + 76px);margin-bottom:44px}
.period header{margin-bottom:14px}
.dates{font-size:.9375rem;font-weight:600;color:var(--fg2);letter-spacing:.02em}
.period h2{font-size:1.75rem;font-weight:700;line-height:1.15;margin-top:2px}
.psum{margin-top:6px;color:var(--fg2);max-width:42rem}
.entries{list-style:none;margin:0;padding:0;display:grid;gap:12px}
.entry{background:var(--surface);border-radius:16px;padding:16px 18px 14px}
.entry[hidden],.period[hidden]{display:none}
.chip{display:inline-flex;align-items:center;gap:6px;min-height:28px;padding:2px 11px 2px 8px;border-radius:14px;font-size:.875rem;font-weight:600;line-height:1}
.ic{width:17px;height:17px;flex:none;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.s-confirmed{color:var(--s-confirmed-fg);background:var(--s-confirmed-bg)}
.s-hypothesis{color:var(--s-hypothesis-fg);background:var(--s-hypothesis-bg)}
.s-corrected{color:var(--s-corrected-fg);background:var(--s-corrected-bg)}
.s-open{color:var(--s-open-fg);background:var(--s-open-bg)}
.entry h3{font-size:1.0625rem;font-weight:600;line-height:1.3;margin-top:10px}
.detail{margin-top:6px;color:var(--fg);max-width:46rem}
.change{display:grid;gap:10px;margin-top:10px;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr))}
.change>div{min-width:0;border-radius:12px;padding:10px 12px;background:var(--bg)}
.change .lab{display:block;font-size:.8125rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--fg2);margin-bottom:2px}
.change .was p{color:var(--fg2);text-decoration:line-through;text-decoration-thickness:1px;text-decoration-color:var(--fg2)}
.change .now{border-left:3px solid var(--s-corrected-fg)}
.src{margin-top:10px;font-size:.8125rem;color:var(--fg2)}
details.leg{margin-top:0;max-width:46rem}
details.leg summary{cursor:pointer;min-height:44px;display:flex;align-items:center;font-weight:600;color:var(--accent)}
details.leg dl{display:grid;gap:8px;margin:4px 0 0}
details.leg dt{display:inline-flex}
details.leg dd{margin:2px 0 0;color:var(--fg2);font-size:.9375rem}
.foot{color:var(--fg2);font-size:.9375rem;padding-top:8px;max-width:46rem}
@media (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
@media (max-width:520px){.cnt{display:none}}
"""

SYMBOLS = """
<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">
 <symbol id="i-confirmed" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M7.8 12.4l2.9 2.9 5.6-6"/></symbol>
 <symbol id="i-hypothesis" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M9.6 9.4a2.5 2.5 0 1 1 3.6 2.2c-.8.5-1.2 1-1.2 1.9"/><circle cx="12" cy="16.9" r=".6" fill="currentColor"/></symbol>
 <symbol id="i-corrected" viewBox="0 0 24 24"><path d="M9 7L5 11l4 4"/><path d="M5 11h9a5 5 0 0 1 0 10h-3"/></symbol>
 <symbol id="i-open" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7.5V12l3 2"/></symbol>
</svg>"""

JS = """
(function(){
  var chips=[].slice.call(document.querySelectorAll('[data-filter]'));
  var entries=[].slice.call(document.querySelectorAll('.entry'));
  var periods=[].slice.call(document.querySelectorAll('.period'));
  var cnt=document.getElementById('cnt');
  function apply(f){
    var shown=0;
    entries.forEach(function(e){var ok=(f==='all'||e.getAttribute('data-status')===f); e.hidden=!ok; if(ok) shown++;});
    periods.forEach(function(p){p.hidden=!p.querySelector('.entry:not([hidden])');});
    chips.forEach(function(c){c.setAttribute('aria-pressed',c.getAttribute('data-filter')===f?'true':'false');});
    cnt.textContent=shown+' of '+entries.length+' entries';
  }
  chips.forEach(function(c){c.addEventListener('click',function(){apply(c.getAttribute('data-filter'));});});
  apply('all');
})();
"""


def build():
    c = counts()
    total = sum(c.values())
    chips = [f'<button class="fbtn" type="button" data-filter="all" id="f-all" aria-pressed="true">All <span class="n">{total}</span></button>']
    for k, (lab, _) in STATUS.items():
        plural = {"confirmed": "Confirmed", "hypothesis": "Hypotheses", "corrected": "Corrected", "open": "Open"}[k]
        chips.append(f'<button class="fbtn" type="button" data-filter="{k}" id="f-{k}" aria-pressed="false">{plural} <span class="n">{c[k]}</span></button>')
    nav = "".join(f'<li><a href="#p-{p["id"]}"><span class="nd">{E(p["dates"])}</span><span class="nt">{E(p["title"])}</span></a></li>' for p in PERIODS)
    concl = "".join(f'<li><strong>{E(h)}</strong><p>{E(t)}</p></li>' for h, t in STANDING["conclusions"])
    legend_swatches = ('<div class="legend" aria-label="Zone colours">'
                       '<span><i class="sw" style="background:var(--z-good)"></i>Best times</span>'
                       '<span><i class="sw" style="background:var(--z-edge)"></i>Transition</span>'
                       '<span><i class="sw" style="background:var(--z-slide)"></i>Sliding toward paper</span>'
                       '<span><i class="sw" style="background:var(--z-none)"></i>Paper-like or untested (hatched)</span>'
                       '</div>')
    fig_notes = "".join(f'<dt>{E(a)}</dt><dd>{E(b)}</dd>' for a, b in FIG_NOTES)
    leg_items = "".join(f'<dt><span class="chip s-{k}">{icon(k)}{E(v[0])}</span></dt><dd>{E(v[1])}.</dd>' for k, v in STATUS.items())
    head = ('<title>Kirigami Research Log</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n<style>' + CSS + '</style>')
    body = f"""{SYMBOLS}
<header class="masthead"><div class="wrap">
  <p class="eyebrow">Kirigami parachute project · 25 Sep to 28 Nov 2026</p>
  <h1>Kirigami Research Log</h1>
  <p class="lede">What we measured, what we guessed, and what turned out to be wrong, in the order it happened.</p>
  <p class="facts">76 CFD runs (32 with a valid Cd), about 257 of 800 CPU hours, and drop tests outdoors and indoors. Source files: REVIEW.md, HANDOFF.md, the run ledger and the drop-test sheet.</p>
</div></header>
<main>
<section class="wrap" id="standing" aria-labelledby="h-standing">
  <div class="card">
    <h2 class="sec" id="h-standing">Where we stand</h2>
    <p class="sec-sub">The working window: how much overlap lets the chute open and fall slowly. Both scales are drawn to scale.</p>
    <div class="figwrap" tabindex="0" role="group" aria-label="Working window figure, scrolls sideways on narrow screens">{window_figure()}</div>
    <p class="hint">On a narrow screen, scroll the figure sideways.</p>
    {legend_swatches}
    <dl class="figcap">{fig_notes}</dl>
    <ul class="concl">{concl}</ul>
  </div>
</section>
<div class="bar"><div class="wrap">
  <div class="filters" role="group" aria-label="Filter entries by status">{"".join(chips)}</div>
  <p class="cnt" id="cnt" aria-live="polite"></p>
</div></div>
<div class="wrap">
  <div class="logwrap">
    <nav class="nav" aria-label="Time periods"><ol>{nav}</ol></nav>
    <div>
      <details class="leg"><summary>What the labels mean</summary><dl>{leg_items}</dl></details>
      {"".join(period_html(p) for p in PERIODS)}
      <p class="foot">Every entry names its source. REVIEW.md sections are numbered in the order they were written, so a later section can correct an earlier one. Updated 28 Nov 2026.</p>
    </div>
  </div>
</div>
</main>
<script>{JS}</script>
"""
    return head, body


if __name__ == "__main__":
    head, body = build()
    frag, standalone = Path(sys.argv[1]), Path(sys.argv[2])
    frag.write_text(head + "\n" + body, encoding="utf-8")
    standalone.write_text('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
                          + head + "\n</head>\n<body>\n" + body + "\n</body>\n</html>\n", encoding="utf-8")
    c = counts()
    print("periods", len(PERIODS), "entries", sum(c.values()), c, "fragment bytes", frag.stat().st_size)
