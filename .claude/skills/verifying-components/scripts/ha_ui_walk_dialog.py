"""Example walk of technique T6: the «Add card» road on a local copy, signed in.

Edit mode, the create-card dialog, the picker's «By card» tab, your card's
tile, and the card editor the tile opens. Read-only: nothing is saved, no
dashboard is changed. What the page reports goes to stdout; pictures to the
folder given with --out. The interface names it walks by belong to one Home
Assistant version; another version can move them — read them from the walk
output instead of copying them.

Parameters:
  --out DIR          folder for the pictures (default: a folder under /tmp)
  --dashboard PATH   dashboard url path of your copy (default: /)
  --card-tag NAME    your card's custom-element tag (default: your-card)
  --card-label TEXT  text your card's picker tile shows (default: derived
                     from the tag)
"""
import argparse
import asyncio
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ha_ui_session import DEEP, Session, open_page  # noqa: E402


async def main(args):
    async with Session() as browser:
        await open_page(browser, args.dashboard, settle=5)
        print("card registration in the page:", await browser.javascript(
            "JSON.stringify((window.customCards || []).map((card) => card.type))"))

        print("edit mode:", await browser.javascript(DEEP + """
            (async () => {
              const panel = deep((el) => el.localName === "ha-panel-lovelace");
              const lovelace = panel.lovelace;
              window.__lovelace = lovelace;
              lovelace.setEditMode(true);
              await new Promise((resolve) => setTimeout(resolve, 2500));
              const buttons = deepAll((el) => /^(button|ha-button|ha-icon-button|ha-md-button|md-fab|ha-fab)$/.test(el.localName));
              window.__buttons = buttons;
              return JSON.stringify({ editMode: lovelace.editMode, labels: buttons.map((el, index) => index + ": " + ((el.textContent || "") + " " + (el.getAttribute("aria-label") || "") + " " + (el.getAttribute("label") || "")).trim().slice(0, 40)).filter((text) => /card|view|section|done|dashboard/i.test(text)) });
            })()
        """))

        print("add card:", await browser.javascript(DEEP + """
            (async () => {
              const button = window.__buttons.find((el) => /add card/i.test((el.textContent || "") + " " + (el.getAttribute("aria-label") || "") + " " + (el.getAttribute("label") || "")));
              if (!button) return "no «add card» button found";
              button.click();
              await new Promise((resolve) => setTimeout(resolve, 4000));
              const dialog = deep((el) => el.localName === "hui-dialog-create-card");
              if (!dialog) return "no create dialog found";
              window.__dialog = dialog;
              const root = dialog.shadowRoot || dialog;
              const tabs = [...root.querySelectorAll("ha-tab-group-tab")].map((tab) => ({ text: tab.textContent.trim(), panel: tab.getAttribute("panel"), active: tab.active }));
              return JSON.stringify({ title: root.querySelector('[slot="title"]')?.textContent.trim(), tabs });
            })()
        """))

        print("the «by card» list:", await browser.javascript(DEEP + """
            (async () => {
              const dialog = window.__dialog;
              const root = dialog.shadowRoot || dialog;
              const tab = [...root.querySelectorAll("ha-tab-group-tab")].find((el) => el.getAttribute("panel") === "card");
              if (!tab) return "no «by card» tab";
              tab.click();
              await new Promise((resolve) => setTimeout(resolve, 7000));
              const picker = deep((el) => el.localName === "hui-card-picker");
              if (!picker) return "no card picker in the page";
              window.__picker = picker;
              const proot = picker.shadowRoot || picker;
              const sections = [...proot.querySelectorAll(".cards-container-header .title")].map((el) => el.textContent.trim());
              const tiles = [...proot.querySelectorAll(".card")].map((card) => ({
                header: card.querySelector(".card-header")?.textContent.trim() || "",
                spinner: Boolean(card.querySelector("ha-spinner")),
                preview: card.querySelector(".preview")?.firstElementChild?.tagName || null,
                text: (card.querySelector(".preview")?.textContent || "").trim().slice(0, 70),
              }));
              return JSON.stringify({ sections, tiles: tiles.length, spinning: tiles.filter((tile) => tile.spinner).map((tile) => tile.header || tile.text) });
            })()
        """))
        await browser.picture(args.out, "walk-dialog-by-card.png")

        print("our tile:", await browser.javascript(DEEP + f"""
            (async () => {{
              const picker = window.__picker;
              const proot = picker.shadowRoot || picker;
              const tile = [...proot.querySelectorAll(".card")].find((card) => {json_re(args.card_label)}.test(card.querySelector(".card-header")?.textContent || ""));
              if (!tile) return "no tile for our card";
              tile.scrollIntoView({{ block: "center" }});
              await new Promise((resolve) => setTimeout(resolve, 2000));
              window.__tile = tile;
              return JSON.stringify({{ spinner: Boolean(tile.querySelector("ha-spinner")), preview: tile.querySelector(".preview")?.firstElementChild?.tagName || null, text: (tile.querySelector(".preview")?.textContent || "").trim().slice(0, 160) }});
            }})()
        """))
        await browser.picture(args.out, "walk-dialog-our-tile.png")

        print("the editor of the new card:", await browser.javascript(DEEP + f"""
            (async () => {{
              const tile = window.__tile;
              if (!tile) return "no tile to press";
              tile.querySelector("button.overlay").click();
              await new Promise((resolve) => setTimeout(resolve, 4000));
              const edit = deep((el) => el.localName === "hui-dialog-edit-card");
              if (!edit) return "no edit dialog after pressing the tile";
              const root = edit.shadowRoot || edit;
              const ourEditor = deep((el) => el.localName === {json_re(args.card_tag + "-editor")});
              return JSON.stringify({{ title: root.querySelector('[slot="title"]')?.textContent.trim().slice(0, 80), editorShown: Boolean(ourEditor) }});
            }})()
        """))
        await browser.picture(args.out, "walk-dialog-editor.png")
        for line in browser.problems()[:20]:
            print(line)


def json_re(text):
    """A JS regex literal matching the given text, escaped for embedding."""
    import re as _re
    return "/" + _re.escape(text).replace("/", "\\/") + "/i"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("--out", default=os.path.join(tempfile.gettempdir(), "ha-ui-walk"), help="folder for the pictures")
    parser.add_argument("--dashboard", default="/", help="dashboard url path to open on the copy")
    parser.add_argument("--card-tag", default="your-card", help="your card's custom-element tag")
    parser.add_argument("--card-label", default="", help="text the card's picker tile shows (default: the tag)")
    args = parser.parse_args()
    if not args.card_label:
        args.card_label = args.card_tag.replace("-", " ")
    os.makedirs(args.out, exist_ok=True)
    return args


if __name__ == "__main__":
    asyncio.run(main(parse_args()))
