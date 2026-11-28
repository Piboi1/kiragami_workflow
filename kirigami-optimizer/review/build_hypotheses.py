"""Builds the Kirigami Hypothesis Register page from review/hypotheses_data.py.

    python review/build_hypotheses.py <out_fragment.html> <out_standalone.html>

Light appearance only (the user does not want a dark page). Design follows the apple-design skill: system type at 17 px body,
text contrast of at least 4.5:1, 44 px controls, segmented controls of five segments or fewer with noun labels,
status never carried by colour alone (icon plus word), reduced motion respected.
Boldness is spent in one place: the scorecard bar that shows how the 55 ended, drawn to scale.
"""
import html
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hypotheses_data import H, OWNERS, STATUS, THEMES  # noqa: E402

E = html.escape


def icon(name):
    return f'<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-{name}"/></svg>'


def card(h):
    n, owner, theme, status, claim, outcome = h
    return (f'<li class="item" data-status="{status}" data-owner="{owner}" id="h{n}">'
            f'<div class="top"><span class="chip s-{status}">{icon(status)}{E(STATUS[status][0])}</span>'
            f'<span class="meta">#{n} · Raised by {E(OWNERS[owner].lower() if owner != "earlier" else "earlier work")}</span></div>'
            f'<h3>{E(claim)}</h3><p class="out">{E(outcome)}</p></li>')


CSS = """
:root{
  /* Layout concept: a quiet gray page, one scorecard bar that carries the colour, then themed lists of cards, one idea per card. Light appearance only, by request. */
  color-scheme:light;
  --bg:#F5F5F7; --surface:#FFFFFF; --fg:#1D1D1F; --fg2:#5B5B61; --line:#D2D2D7; --accent:#0066CC;
  --held:#1B7A3E; --held-bg:#E6F4EA;
  --partly:#7A4F00; --partly-bg:#FBEFD0;
  --overturned:#A82A1E; --overturned-bg:#FCE7E3;
  --untested:#4B41B0; --untested-bg:#ECEAFB;
  --font:-apple-system,BlinkMacSystemFont,"SF Pro Text","SF Pro Display","Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{background:var(--bg);color:var(--fg);font:400 1.0625rem/1.47 var(--font);margin:0;font-variant-numeric:tabular-nums}
body::before{content:"";position:fixed;inset:0 0 auto;height:env(safe-area-inset-top,0px);z-index:30;background:var(--bg)}
.wrap{max-width:1120px;margin:0 auto;padding-block:0;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px;border-radius:6px}
h1,h2,h3,p,dl,dd,ul,ol{margin:0}
h1,h2{text-wrap:balance;letter-spacing:-.022em}
.masthead{padding-block:clamp(28px,6vw,56px) 24px}
.eyebrow{font-size:.9375rem;font-weight:600;color:var(--fg2);letter-spacing:.02em}
h1{font-size:clamp(2.125rem,6vw,3.25rem);line-height:1.08;font-weight:700;margin-top:6px}
.lede{max-width:44rem;margin-top:14px;font-size:1.25rem;line-height:1.4}
.facts{max-width:44rem;margin-top:10px;color:var(--fg2)}
main{padding-bottom:64px}
.card{background:var(--surface);border-radius:18px;padding:clamp(18px,3.4vw,32px)}
h2.sec{font-size:clamp(1.5rem,3.4vw,1.875rem);font-weight:700;line-height:1.15}
.sec-sub{color:var(--fg2);margin-top:6px;max-width:44rem}
.score{display:flex;gap:3px;margin-top:20px;border-radius:12px;overflow:hidden}
.seg{min-width:0;color:#fff;padding:12px 12px 10px;display:flex;flex-direction:column;gap:2px}
.seg b{font-size:1.75rem;line-height:1.05;font-weight:700}
.seg span{font-size:.875rem;font-weight:600;line-height:1.2;overflow-wrap:normal}
@media (max-width:520px){.seg{padding:10px 8px 8px}.seg b{font-size:1.5rem}.seg span{font-size:.75rem}}
.seg.held{background:var(--held)} .seg.partly{background:var(--partly)} .seg.overturned{background:var(--overturned)} .seg.untested{background:var(--untested)}
.legend{display:grid;gap:14px 28px;margin-top:20px;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr))}
.legend div{min-width:0}
.legend dd{margin:6px 0 0;color:var(--fg2);font-size:.9375rem}
.read{margin-top:22px;max-width:46rem;font-size:1.0625rem}
.bar{position:relative;z-index:20;background:var(--bg);border-bottom:1px solid var(--line);margin-top:40px}
@media (min-width:760px){.bar{position:sticky;top:env(safe-area-inset-top,0px)}}
.bar .wrap{display:flex;flex-wrap:wrap;align-items:flex-end;gap:12px 24px;padding-block:12px}
.ctl{min-width:0}
.ctl .lab{display:block;font-size:.8125rem;font-weight:600;color:var(--fg2);letter-spacing:.02em;margin-bottom:4px}
.segm{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;border:1px solid var(--line);border-radius:12px;background:var(--surface);overflow:hidden}
.sbtn{min-height:44px;padding:0 14px;border:0;background:transparent;color:var(--fg);font:600 .9375rem/1.1 var(--font);cursor:pointer;white-space:nowrap}
.sbtn+.sbtn{border-left:1px solid var(--line)}
.sbtn[aria-pressed="true"]{background:var(--fg);color:#fff}
.sbtn:focus-visible{outline-offset:-3px}
.cnt{font-size:.9375rem;color:var(--fg2);margin-left:auto;padding-bottom:12px}
@media (max-width:759px){.ctl{flex:1 1 100%}.cnt{margin-left:0;padding-bottom:0}.sbtn{padding:0 6px;font-size:.875rem}}
.logwrap{display:grid;grid-template-columns:minmax(0,1fr);gap:28px;padding-top:28px}
.nav{display:none}
@media (min-width:980px){
  .logwrap{grid-template-columns:230px minmax(0,1fr);gap:40px}
  .nav{display:block;position:sticky;top:calc(env(safe-area-inset-top,0px) + 100px);align-self:start}
}
.nav ol{list-style:none;padding:0;display:grid;gap:2px}
.nav a{display:flex;justify-content:space-between;gap:10px;min-height:44px;align-items:center;padding:6px 12px;border-radius:10px;text-decoration:none;color:var(--fg);font-size:.9375rem;font-weight:600;line-height:1.25}
.nav a:hover{background:var(--surface)}
.nav .c{color:var(--fg2);font-weight:500}
.theme{scroll-margin-top:calc(env(safe-area-inset-top,0px) + 100px);margin-bottom:44px}
.theme[hidden],.item[hidden]{display:none}
.theme header{margin-bottom:14px}
.theme h2{font-size:1.75rem;font-weight:700;line-height:1.15}
.tsub{margin-top:4px;color:var(--fg2);max-width:42rem}
.items{list-style:none;padding:0;display:grid;gap:12px}
.item{background:var(--surface);border-radius:16px;padding:16px 18px 16px;scroll-margin-top:120px}
.top{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px}
.meta{font-size:.875rem;color:var(--fg2);font-weight:500}
.chip{display:inline-flex;align-items:center;gap:6px;min-height:28px;padding:2px 11px 2px 8px;border-radius:14px;font-size:.875rem;font-weight:600;line-height:1}
.ic{width:17px;height:17px;flex:none;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.s-held{color:var(--held);background:var(--held-bg)} .s-partly{color:var(--partly);background:var(--partly-bg)}
.s-overturned{color:var(--overturned);background:var(--overturned-bg)} .s-untested{color:var(--untested);background:var(--untested-bg)}
.item h3{font-size:1.0625rem;font-weight:600;line-height:1.32;margin-top:10px;max-width:46rem}
.out{margin-top:4px;color:var(--fg2);max-width:46rem}
.foot{color:var(--fg2);font-size:.9375rem;padding-top:8px;max-width:46rem}
@media (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
@media print{
  @page{size:Letter;margin:0.6in 0.6in 0.7in}
  html{font-size:14px;-webkit-print-color-adjust:exact;print-color-adjust:exact}
  body::before{display:none}
  .bar,.nav,.cnt{display:none !important}
  .masthead{padding-block:0 12px}
  main{padding-bottom:0}
  .wrap{padding-left:0;padding-right:0;max-width:none}
  .logwrap{padding-top:18px;gap:0}
  .theme{margin-bottom:22px}
  .theme header,.item{break-inside:avoid}
  .theme header{break-after:avoid}
  body{background:#fff}
  .card{padding:18px;border:1px solid var(--line);background:#fff}
  .item{padding:10px 14px;border:1px solid var(--line);background:#fff;border-radius:12px}
  .items{gap:7px}
  .item h3{margin-top:7px}
  .theme header{margin-bottom:10px}
  .foot{margin-top:6px}
}
"""

SYMBOLS = """
<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">
 <symbol id="i-held" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M7.8 12.4l2.9 2.9 5.6-6"/></symbol>
 <symbol id="i-partly" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/></symbol>
 <symbol id="i-overturned" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M8.8 8.8l6.4 6.4M15.2 8.8l-6.4 6.4"/></symbol>
 <symbol id="i-untested" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M9.6 9.4a2.5 2.5 0 1 1 3.6 2.2c-.8.5-1.2 1-1.2 1.9"/><circle cx="12" cy="16.9" r=".6" fill="currentColor"/></symbol>
</svg>"""

JS = """
(function(){
  var items=[].slice.call(document.querySelectorAll('.item'));
  var themes=[].slice.call(document.querySelectorAll('.theme'));
  var navc=[].slice.call(document.querySelectorAll('[data-navcount]'));
  var cnt=document.getElementById('cnt');
  var f={status:'all',owner:'all'};
  function apply(){
    var shown=0;
    items.forEach(function(e){
      var ok=(f.status==='all'||e.getAttribute('data-status')===f.status)&&(f.owner==='all'||e.getAttribute('data-owner')===f.owner);
      e.hidden=!ok; if(ok) shown++;
    });
    themes.forEach(function(t){t.hidden=!t.querySelector('.item:not([hidden])');});
    navc.forEach(function(n){var t=document.getElementById(n.getAttribute('data-navcount'));n.textContent=t?t.querySelectorAll('.item:not([hidden])').length:0;});
    [].slice.call(document.querySelectorAll('[data-group]')).forEach(function(b){
      b.setAttribute('aria-pressed',(f[b.getAttribute('data-group')]===b.getAttribute('data-value'))?'true':'false');
    });
    cnt.textContent=shown+' of '+items.length+' ideas';
  }
  [].slice.call(document.querySelectorAll('[data-group]')).forEach(function(b){
    b.addEventListener('click',function(){f[b.getAttribute('data-group')]=b.getAttribute('data-value');apply();});
  });
  apply();
})();
"""


def build():
    c = Counter(h[3] for h in H)
    total = len(H)
    owners = Counter(h[1] for h in H)
    seg = "".join(f'<div class="seg {k}" style="flex:{c[k]} 1 0"><b>{c[k]}</b><span>{E(v[0])}</span></div>' for k, v in STATUS.items())
    legend = "".join(f'<div><dt><span class="chip s-{k}">{icon(k)}{E(v[0])} · {c[k]}</span></dt><dd>{E(v[1])}.</dd></div>' for k, v in STATUS.items())
    pct = lambda k: round(100 * c[k] / total)
    read = (f"{c['overturned']} of the {total} ideas ({pct('overturned')}%) were overturned by data, and {c['untested']} ({pct('untested')}%) still have nothing that can settle them. "
            f"Only {c['held']} held up as stated, and {c['partly']} held up with a limit.")
    status_btns = ['<button class="sbtn" type="button" data-group="status" data-value="all" aria-pressed="true">All</button>'] + [
        f'<button class="sbtn" type="button" data-group="status" data-value="{k}" aria-pressed="false">{E(v[0])}</button>' for k, v in STATUS.items()]
    owner_btns = ['<button class="sbtn" type="button" data-group="owner" data-value="all" aria-pressed="true">All</button>'] + [
        f'<button class="sbtn" type="button" data-group="owner" data-value="{k}" aria-pressed="false">{E(v)}</button>' for k, v in OWNERS.items()]
    nav = "".join(f'<li><a href="#t-{tid}"><span>{E(title)}</span><span class="c" data-navcount="t-{tid}"></span></a></li>' for tid, title, _ in THEMES)
    sections = []
    for tid, title, sub in THEMES:
        rows = sorted((h for h in H if h[2] == tid), key=lambda h: h[0])
        sections.append(f'<section class="theme" id="t-{tid}" aria-labelledby="h-{tid}"><header><h2 id="h-{tid}">{E(title)}</h2><p class="tsub">{E(sub)}</p></header>'
                        f'<ul class="items">{"".join(card(h) for h in rows)}</ul></section>')
    head = '<title>Kirigami Hypothesis Register</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n<style>' + CSS + '</style>'
    body = f"""{SYMBOLS}
<header class="masthead"><div class="wrap">
  <p class="eyebrow">Kirigami parachute project · as of 28 Nov 2026</p>
  <h1>Kirigami Hypothesis Register</h1>
  <p class="lede">The {total} ideas we raised, yours and mine, and how each one ended up.</p>
  <p class="facts">{owners['you']} came from you, {owners['me']} from me, and {owners['earlier']} from the earlier technical work. The numbers (#1 to #{total}) match the list in the chat.</p>
</div></header>
<main>
<section class="wrap" aria-labelledby="h-score"><div class="card">
  <h2 class="sec" id="h-score">How the {total} ended</h2>
  <p class="sec-sub">Each block is drawn in proportion to its count.</p>
  <div class="score" role="img" aria-label="Held Up {c['held']}, Partly {c['partly']}, Overturned {c['overturned']}, Untested {c['untested']}">{seg}</div>
  <dl class="legend">{legend}</dl>
  <p class="read">{E(read)}</p>
</div></section>
<div class="bar"><div class="wrap">
  <div class="ctl"><span class="lab" id="lab-status">Status</span><div class="segm" role="group" aria-labelledby="lab-status">{"".join(status_btns)}</div></div>
  <div class="ctl"><span class="lab" id="lab-owner">Raised By</span><div class="segm" role="group" aria-labelledby="lab-owner">{"".join(owner_btns)}</div></div>
  <p class="cnt" id="cnt" aria-live="polite"></p>
</div></div>
<div class="wrap"><div class="logwrap">
  <nav class="nav" aria-label="Themes"><ol>{nav}</ol></nav>
  <div>
    {"".join(sections)}
    <p class="foot">Statuses reflect the data we had on 28 Nov 2026. The uniform 9 to 13° drops and the 45° chute can still change several of the Untested ideas.</p>
  </div>
</div></div>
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
    print("built", len(H), "ideas;", dict(Counter(h[3] for h in H)), "fragment bytes", frag.stat().st_size)
