"""Inspect what the real interface of a local copy holds, signed in (technique T6).

Two read-only modes:
  holdings — what the loaded dashboard holds (the view, the card elements it
             created, the error cards, the custom elements present) and what
             the page logged. This is the first look when a dashboard comes
             out different from what its configuration says.
  measure  — boxes and computed styles of the elements a selector names,
             for layout defects (overlaps, clipped heads) in the real
             interface instead of a screenshot guess.

Parameters are read-only; nothing is clicked, nothing is saved.
"""
import argparse
import asyncio
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ha_ui_session import DEEP, Session, open_page  # noqa: E402


async def holdings(browser, args):
    await open_page(browser, args.dashboard, settle=7)
    report = await browser.javascript(DEEP + f"""
        (() => {{
          const panel = deep((el) => el.localName === "ha-panel-lovelace");
          const lovelace = panel?.lovelace;
          const ours = deepAll((el) => el.localName === {json_literal(args.card_tag)});
          const errors = deepAll((el) => el.localName === "hui-error-card");
          const names = [...new Set(deepAll((el) => /^(hui|ha)-(view|masonry|sections|grid|card|error|stack|button-card)/.test(el.localName)).map((el) => el.localName))];
          const view = lovelace?.config?.views?.[0];
          return JSON.stringify({{
            view: view ? {{ keys: Object.keys(view), type: view.type, sections: view.sections?.length, cards: view.cards?.length, strategy: Boolean(view.strategy) }} : null,
            registered: typeof customElements.get({json_literal(args.card_tag)}),
            ours: ours.map((el) => {{ const box = el.getBoundingClientRect(); return {{ w: Math.round(box.width), h: Math.round(box.height), children: el.shadowRoot?.childElementCount ?? null, text: (el.shadowRoot?.textContent || "").trim().slice(0, 80) }}; }}),
            errorCards: errors.map((el) => el._config),
            elements: names,
          }});
        }})()
    """, wait=0)
    print(json.dumps(json.loads(report), ensure_ascii=False, indent=1)[:3500])
    await browser.picture(args.out, "inspect-holdings.png")
    for line in browser.problems()[:25]:
        print(line)
    print("logged problems:", len(browser.problems()))


async def measure(browser, args):
    await open_page(browser, args.dashboard, settle=6)
    report = await browser.javascript(DEEP + f"""
        (() => {{
          const elements = deepAll((el) => el.localName === {json_literal(args.card_tag)});
          const inner = {json_literal(args.selector)};
          const box = (el) => {{ const r = el.getBoundingClientRect(); return {{ x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }}; }};
          const style = (el, keys) => Object.fromEntries(keys.map((key) => [key, getComputedStyle(el)[key]]));
          return JSON.stringify(elements.map((el) => {{
            const root = el.shadowRoot || el;
            const targets = inner ? [...root.querySelectorAll(inner)] : [el];
            return targets.map((target) => ({{
              outer: box(el), target: target.localName + (target.className ? "." + String(target.className).split(" ")[0] : ""), box: box(target),
              text: (target.textContent || "").trim().slice(0, 60),
              style: style(target, ["fontSize", "lineHeight", "height", "whiteSpace", "overflow", "display", "position", "marginTop"]),
            }}));
          }}));
        }})()
    """, wait=0)
    for item in json.loads(report):
        print(json.dumps(item, ensure_ascii=False))


def json_literal(text):
    """A JS string literal for the given text."""
    return json.dumps(text)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("mode", choices=("holdings", "measure"), help="holdings: what the page holds and logged; measure: boxes and styles")
    parser.add_argument("--dashboard", default="/", help="dashboard url path to open on the copy")
    parser.add_argument("--card-tag", default="your-card", help="your card's custom-element tag")
    parser.add_argument("--selector", default="", help="measure: selector inside the card's shadow root (default: the card element itself)")
    parser.add_argument("--out", default=os.path.join(tempfile.gettempdir(), "ha-ui-walk"), help="folder for the picture (holdings mode)")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    return args


def main():
    args = parse_args()

    async def run():
        async with Session() as browser:
            if args.mode == "holdings":
                await holdings(browser, args)
            else:
                await measure(browser, args)

    asyncio.run(run())


if __name__ == "__main__":
    main()
