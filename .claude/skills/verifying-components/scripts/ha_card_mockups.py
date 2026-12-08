"""Show a design choice before building (technique T8).

`mock` writes HTML pages with two proposals of a card — rings and meters — in
light and dark, from INVENTED data; the per-variant pages (the hash picks the
variant: #p1-light, #p2-dark, …) are for headless Chromium screenshots, the
chat page has a light/dark switch. Nothing here is project code: it is a
proposal for the owner to choose from, and it never needs real data.

`page` assembles a light/dark toggle page from given pictures — the shape
used to show real shots (with the delete-after-use rule of the skill).

Usage:
  ha_card_mockups.py mock --out DIR
  ha_card_mockups.py page --out DIR --light LIGHT.png --dark DARK.png --caption TEXT
"""
import argparse
import math
import os
import sys
import uuid

CSS = """
*,*::before,*::after{box-sizing:border-box}
body{margin:0;font-family:Roboto,"Noto Sans",system-ui,-apple-system,"Segoe UI",sans-serif}
.ha{padding:16px;border-radius:var(--radius,16px);font-size:14px;line-height:20px}
.ha.light{background:#fafafa;color:#212121;--card:#ffffff;--text:#212121;--text2:#616161;--divider:#eeeeee;
 --good:#0aac23;--warn:#fbb315;--crit:#dc3c3d;--good-t:#d3f0da;--warn-t:#fdecbc;--crit-t:#f7d1d1;--chip:#f2f2f2}
.ha.dark{background:#111111;color:#e1e1e1;--card:#1c1c1c;--text:#e1e1e1;--text2:#9b9b9b;--divider:#3b3b3b;
 --good:#0aac23;--warn:#fbb315;--crit:#dc3c3d;--good-t:#16381d;--warn-t:#3f330b;--crit-t:#441a1b;--chip:#2b2b2b}
.cards{display:flex;flex-wrap:wrap;gap:16px}
.card{width:380px;max-width:100%;background:var(--card);border-radius:12px;padding:16px;color:var(--text)}
.head{display:flex;align-items:center;gap:12px;margin-bottom:14px}
.glyph{width:36px;height:36px;border-radius:50%;display:grid;place-items:center;font-weight:700;font-size:14px;color:#fff;flex:none}
.glyph.a{background:#3b5bdb}.glyph.b{background:#596273}
.who{flex:1;min-width:0}
.name{font-size:16px;font-weight:500;line-height:20px}
.sub{font-size:12px;line-height:16px;color:var(--text2)}
.state{display:flex;align-items:center;gap:6px;font-size:12px;line-height:16px;color:var(--text2);white-space:nowrap}
.dot{width:8px;height:8px;border-radius:50%;flex:none}
.c-good{background:var(--good)}.c-warn{background:var(--warn)}.c-crit{background:var(--crit)}
.divider{height:1px;background:var(--divider);margin:14px -16px}
.rbody{display:flex;align-items:center;gap:14px}
.rings{flex:none}
.legend{flex:1;min-width:0;display:flex;flex-direction:column;gap:12px}
.lrow{display:flex;gap:10px}
.sw{width:4px;border-radius:2px;flex:none;align-self:stretch}
.lbl{font-size:12px;line-height:16px;color:var(--text2);display:flex;align-items:center;gap:6px}
.val{font-size:16px;line-height:20px;font-weight:500}
.hint{font-size:11px;line-height:14px;color:var(--text2)}
.mrow{margin-bottom:12px}.mrow:last-of-type{margin-bottom:0}
.mline{display:flex;align-items:baseline;justify-content:space-between;margin-bottom:6px}
.mlbl{font-size:14px;line-height:20px}
.mval{font-size:14px;line-height:20px;font-weight:500}
.meter{height:8px;border-radius:4px;background:var(--chip);overflow:hidden}
.fill{height:100%;border-radius:4px}
.f-good{background:var(--good)}.f-warn{background:var(--warn)}.f-crit{background:var(--crit)}
"""

THEME_TOGGLE_JS = """
(function(){
  function set(t){
    document.querySelectorAll('.ha').forEach(function(el){el.classList.toggle('light',t==='light');el.classList.toggle('dark',t==='dark');});
    document.querySelectorAll('[data-theme-btn]').forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-theme-btn')===t?'true':'false');});
  }
  document.querySelectorAll('[data-theme-btn]').forEach(function(b){b.addEventListener('click',function(){set(b.getAttribute('data-theme-btn'));});});
  set('light');
})();
"""

SHOT_JS = """
(function(){
  var h=(location.hash||'#p1-light').slice(1).split('-');
  var p=h[0]||'p1', t=h[1]||'light';
  ['p1','p2'].forEach(function(k){
    var el=document.getElementById(k);
    if(el){ el.style.display=(k===p)?'block':'none'; el.querySelectorAll('.ha').forEach(function(e){e.classList.toggle('light',t==='light');e.classList.toggle('dark',t==='dark');}); }
  });
  document.body.style.background = t==='dark' ? '#111111' : '#fafafa';
})();
"""

# invented data, shaped like the real thing (never real values)
ACCOUNTS = [
    dict(glyph="A", gclass="a", name="Service A", sub="plan", state=("crit", "Exhausted"),
         five=(0, "intact: not used yet"), week=(100, "resets Wed 09 Dec, 02:47")),
    dict(glyph="B", gclass="b", name="Service B", sub="credit", state=("good", "Active"),
         credit=(37, "12.55 of 20.00"), free=(24, "12 of 50 free requests today")),
]


def arc(cx, cy, r, sweep):
    """Path of a clockwise arc that starts bottom-left and spans `sweep` degrees."""
    if sweep <= 0:
        return ""
    a0, a1 = math.radians(135), math.radians(135 + sweep)
    x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
    x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
    large = 1 if sweep > 180 else 0
    return f"M {x0:.2f} {y0:.2f} A {r} {r} 0 {large} 1 {x1:.2f} {y1:.2f}"


def severity(used):
    return "good" if used < 70 else ("warn" if used < 90 else "crit")


def rings(inner_used, outer_used, big, small):
    inner, outer = severity(inner_used), severity(outer_used)
    sweep = lambda used: min(270, max(6, 270 * used / 100)) if used > 0 else 0
    track = "var(--%s-t)"
    return f"""<svg class="rings" width="140" height="140" viewBox="0 0 140 140" role="img" aria-label="{big} {small}">
<path d="{arc(70,70,57,270)}" fill="none" stroke="{track % outer}" stroke-width="12" stroke-linecap="round"/>
<path d="{arc(70,70,57,sweep(outer_used))}" fill="none" stroke="var(--{outer})" stroke-width="12" stroke-linecap="round"/>
<path d="{arc(70,70,40,270)}" fill="none" stroke="{track % inner}" stroke-width="12" stroke-linecap="round"/>
<path d="{arc(70,70,40,sweep(inner_used))}" fill="none" stroke="var(--{inner})" stroke-width="12" stroke-linecap="round"/>
<text x="70" y="70" text-anchor="middle" font-size="22" font-weight="600" fill="var(--text)">{big}</text>
<text x="70" y="88" text-anchor="middle" font-size="11" fill="var(--text2)">{small}</text>
</svg>"""


def head(a):
    st, label = a["state"]
    return (f'<div class="head"><div class="glyph {a["gclass"]}">{a["glyph"]}</div>'
            f'<div class="who"><div class="name">{a["name"]}</div><div class="sub">{a["sub"]}</div></div>'
            f'<div class="state"><span class="dot c-{st}"></span>{label}</div></div>')


def legend_row(cls, label, value, hint):
    return (f'<div class="lrow"><span class="sw c-{cls}"></span><div>'
            f'<div class="lbl">{label}</div><div class="val">{value}</div><div class="hint">{hint}</div></div></div>')


def meter_row(label, used, value, hint):
    s = severity(used)
    bar = (f'<div class="meter" style="background:var(--{s}-t)"><div class="fill f-{s}" style="width:{min(100, max(0, used))}%"></div></div>')
    return (f'<div class="mrow"><div class="mline"><span class="mlbl">{label}</span><span class="mval">{value}</span></div>'
            f'{bar}<div class="hint">{hint}</div></div>')


def card_rings(a):
    if "five" in a:  # a plan: the week outside, the five-hour window inside
        body = (f'<div class="rbody">{rings(a["five"][0], a["week"][0], f"{a['week'][0]}%", "week")}<div class="legend">'
                f'{legend_row(severity(a["week"][0]), "Week", f"{a['week'][0]}%", a["week"][1])}'
                f'{legend_row(severity(a["five"][0]), "5 hours", f"{a['five'][0]}%", a["five"][1])}</div></div>')
    else:  # a credit account: the credit outside, the free requests inside
        body = (f'<div class="rbody">{rings(a["free"][0], a["credit"][0], "12.55", "left")}<div class="legend">'
                f'{legend_row(severity(a["credit"][0]), "Credit used", "37%", a["credit"][1])}'
                f'{legend_row(severity(a["free"][0]), "Free requests today", "24%", a["free"][1])}</div></div>')
    return f'<div class="card">{head(a)}{body}</div>'


def card_bars(a):
    if "five" in a:
        rows = (meter_row("5 hours", a["five"][0], f"{a['five'][0]}%", a["five"][1])
                + meter_row("Week", a["week"][0], f"{a['week'][0]}%", a["week"][1]))
    else:
        rows = (meter_row("Credit", a["credit"][0], "37%", a["credit"][1])
                + meter_row("Free requests today", a["free"][0], "12 of 50", a["free"][1]))
    return f'<div class="card">{head(a)}{rows}</div>'


PROSE = {
    "p1": ("Proposal 1 · Rings", "Two rings, one inside the other: the week outside, the short window inside."),
    "p2": ("Proposal 2 · Meters", "One meter per window, with how much is used and when it resets."),
}


def block(key, builder):
    title, lead = PROSE[key]
    cards = "".join(builder(a) for a in ACCOUNTS)
    return (f'<section id="{key}"><h2>{title}</h2><p class="lead">{lead}</p>'
            f'<div class="ha light"><div class="cards">{cards}</div></div></section>')


def build_chat():
    parts = [block("p1", card_rings), block("p2", card_bars)]
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Two card proposals</title>
<style>{CSS}body{{background:var(--background,#fff);color:var(--foreground,#171717)}}
h2{{font-size:15px;margin:20px 0 4px}}p.lead{{color:var(--muted-foreground,#6b6b6b);margin:0 0 12px}}
.toggle{{display:inline-flex;gap:4px;margin:4px 0 8px;padding:3px;border-radius:10px;border:1px solid var(--border,#e3e3e3)}}
.toggle button{{font:inherit;font-size:13px;padding:5px 12px;border:0;border-radius:8px;cursor:pointer;background:transparent;color:inherit}}
.toggle button[aria-pressed="true"]{{background:var(--secondary,#efefef)}}
.ha.dark{{color-scheme:dark}}</style></head>
<body><h2>Two proposals of the card</h2>
<div class="toggle" role="group" aria-label="Theme">
<button type="button" data-theme-btn="light" aria-pressed="true">Light</button>
<button type="button" data-theme-btn="dark" aria-pressed="false">Dark</button></div>
<p class="lead">Invented data, both themes. Choose a look; the behavior comes after.</p>
{''.join(parts)}
<script>{THEME_TOGGLE_JS}</script>
</body></html>"""


def build_shot_page(key, theme):
    b = card_rings if key == "p1" else card_bars
    cls = "light" if theme == "light" else "dark"
    cards = "".join(b(a) for a in ACCOUNTS)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><style>{CSS}</style></head>
<body style="margin:0;background:{'#111111' if theme == 'dark' else '#fafafa'}">
<div class="ha {cls}"><div class="cards">{cards}</div></div>
</body></html>"""


def cmd_mock(args):
    tag = uuid.uuid4().hex[:8]
    chat = os.path.join(args.out, f"card-proposals-{tag}.html")
    with open(chat, "w", encoding="utf-8") as handle:
        handle.write(build_chat())
    print(chat)
    for key in ("p1", "p2"):
        for theme in ("light", "dark"):
            path = os.path.join(args.out, f"card-{key}-{theme}-{tag}.html")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(build_shot_page(key, theme))
            print(path)
    print("screenshot a variant page with headless chromium, e.g.:")
    print('  chromium --headless --no-sandbox --window-size=1032,820 --screenshot=p1.png "file://<path>#p1-light"')


def cmd_page(args):
    light = os.path.basename(args.light)
    dark = os.path.basename(args.dark)
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{args.caption}</title>
<style>
body{{background:var(--background,#fff);color:var(--foreground,#171717);font-size:14px;line-height:22px}}
h2{{font-size:15px;margin:0 0 8px}}.toggle{{display:inline-flex;gap:4px;margin:0 0 12px;padding:3px;border-radius:10px;border:1px solid var(--border,#e3e3e3)}}
.toggle button{{font:inherit;font-size:13px;padding:5px 12px;border:0;border-radius:8px;cursor:pointer;background:transparent;color:inherit}}
.toggle button[aria-pressed="true"]{{background:var(--secondary,#efefef)}}
.shot{{padding:16px;border-radius:16px;margin:0}}.shot.light{{background:#fafafa}}.shot.dark{{background:#111111}}
.shot img{{display:block;width:100%;height:auto;border-radius:8px}}.hidden{{display:none}}
</style></head><body>
<h2>{args.caption}</h2>
<div class="toggle" role="group" aria-label="Theme">
<button type="button" data-theme-btn="light" aria-pressed="true">Light</button>
<button type="button" data-theme-btn="dark" aria-pressed="false">Dark</button></div>
<div class="shot light" data-shot="light"><img alt="{args.caption}, light" src="{light}"></div>
<div class="shot dark hidden" data-shot="dark"><img alt="{args.caption}, dark" src="{dark}"></div>
<script>
var buttons=document.querySelectorAll('[data-theme-btn]');
function set(t){{document.querySelectorAll('[data-shot]').forEach(function(el){{el.classList.toggle('hidden',el.getAttribute('data-shot')!==t);}});buttons.forEach(function(b){{b.setAttribute('aria-pressed',b.getAttribute('data-theme-btn')===t?'true':'false');}});}}
buttons.forEach(function(b){{b.addEventListener('click',function(){{set(b.getAttribute('data-theme-btn'));}});}});
</script></body></html>"""
    target = os.path.join(args.out, "card-page.html")
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(page)
    print(target, os.path.getsize(target), "bytes")
    if os.path.dirname(os.path.abspath(args.light)) != os.path.abspath(args.out):
        print(f"note: the page references {light!r} beside itself — copy {args.light!r} and {args.dark!r} into {args.out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    mock = sub.add_parser("mock", help="build the two-proposal pages from invented data")
    mock.add_argument("--out", default=".", help="output folder")
    page = sub.add_parser("page", help="assemble a light/dark toggle page from two pictures")
    page.add_argument("--out", default=".", help="output folder")
    page.add_argument("--light", required=True, help="the light-theme picture")
    page.add_argument("--dark", required=True, help="the dark-theme picture")
    page.add_argument("--caption", default="The card", help="heading of the page")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    {"mock": cmd_mock, "page": cmd_page}[args.command](args)


if __name__ == "__main__":
    main()
