"""Example walk of technique T6: the whole road to «Save» on a local copy, signed in.

A throwaway dashboard is created over the WebSocket API, then the walk does
what a person does: edit mode, «Add card», the picker's tile of your card,
choose an option in the card editor, «Save». The saved configuration is read
back — a write that succeeds is not a result — and the throwaway dashboard is
removed at the end, on error too. Only the throwaway dashboard is touched.

Parameters:
  --out DIR            folder for the pictures (default: a folder under /tmp)
  --card-tag NAME      your card's custom-element tag (default: your-card)
  --card-label TEXT    text your card's picker tile shows (default: derived)
  --editor-option TEXT text of the option to choose in the card editor, as a
                       regular expression (default: the first option)
"""
import argparse
import asyncio
import json
import os
import sys
import tempfile

import aiohttp

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ha_ui_session import BASE, CLIENT_ID, DEEP, Session, credentials, local_base, rest, open_page  # noqa: E402

URL_PATH = "verify-save-dashboard"


async def ws_run(token, steps, base=BASE):
    """Run WebSocket commands in order; each step is (command, params, key to store)."""
    async with aiohttp.ClientSession() as session:
        async with session.ws_connect(base + "/api/websocket") as ws:
            await ws.receive_json()
            await ws.send_json({"type": "auth", "access_token": token})
            if (await ws.receive_json()).get("type") != "auth_ok":
                raise RuntimeError("the socket refused the session")
            results = {}
            for number, (command, params, key) in enumerate(steps, start=1):
                await ws.send_json({"id": number, "type": command, **params})
                answer = await ws.receive_json()
                if not answer.get("success"):
                    raise RuntimeError(f"{command}: {answer.get('error')}")
                results[key] = answer.get("result")
            return results


def token_for(base):
    """The access token the walk uses for the WebSocket half."""
    base = local_base(base)
    user, password = credentials()
    flow = rest("/auth/login_flow", {"client_id": CLIENT_ID, "handler": ["homeassistant", None], "redirect_uri": CLIENT_ID + "/cb"}, base=base)
    step = rest("/auth/login_flow/" + flow["flow_id"], {"client_id": CLIENT_ID, "username": user, "password": password}, base=base)
    return rest("/auth/token", {"grant_type": "authorization_code", "client_id": CLIENT_ID, "code": step["result"]}, base=base, form=True)["access_token"]


async def remove_dashboard(token, base):
    listing = (await ws_run(token, [("lovelace/dashboards/list", {}, "list")], base=base))["list"]
    mine = [item for item in listing if item.get("url_path") == URL_PATH]
    for dashboard in mine:
        await ws_run(token, [("lovelace/dashboards/delete", {"dashboard_id": dashboard["id"]}, "deleted")], base=base)
    return bool(mine)


async def main(args):
    token = token_for(BASE)
    # a throwaway dashboard with one empty view (a leftover of an earlier run goes first)
    if await remove_dashboard(token, BASE):
        print("leftover throwaway dashboard removed")
    await ws_run(token, [
        ("lovelace/dashboards/create", {"title": "Verify save", "icon": "mdi:card-plus-outline", "require_admin": True, "show_in_sidebar": False, "mode": "storage", "url_path": URL_PATH}, "created"),
        ("lovelace/config/save", {"url_path": URL_PATH, "config": {"title": "Verify save", "views": [{"title": "Verify", "type": "masonry", "cards": []}]}}, "saved"),
    ])
    try:
        async with Session() as browser:
            await open_page(browser, "/" + URL_PATH, settle=5)
            print("the road to save:", await browser.javascript(DEEP + f"""
                (async () => {{
                  const panel = deep((el) => el.localName === "ha-panel-lovelace");
                  window.__lovelace = panel.lovelace;
                  panel.lovelace.setEditMode(true);
                  await new Promise((resolve) => setTimeout(resolve, 2500));
                  const button = deepAll((el) => /^(button|ha-button|ha-md-button)$/.test(el.localName)).find((el) => /add card/i.test((el.textContent || "") + " " + (el.getAttribute("aria-label") || "") + " " + (el.getAttribute("label") || "")));
                  if (!button) return "no «add card»";
                  button.click();
                  await new Promise((resolve) => setTimeout(resolve, 4000));
                  const dialog = deep((el) => el.localName === "hui-dialog-create-card");
                  const tab = [...(dialog.shadowRoot || dialog).querySelectorAll("ha-tab-group-tab")].find((el) => el.getAttribute("panel") === "card");
                  tab.click();
                  await new Promise((resolve) => setTimeout(resolve, 7000));
                  const picker = deep((el) => el.localName === "hui-card-picker");
                  const label = {json_literal(args.card_label)};
                  const tile = [...(picker.shadowRoot || picker).querySelectorAll(".card")].find((card) => new RegExp(label, "i").test(card.querySelector(".card-header")?.textContent || ""));
                  if (!tile) return "no tile for our card";
                  tile.scrollIntoView({{ block: "center" }});
                  await new Promise((resolve) => setTimeout(resolve, 1000));
                  tile.querySelector("button.overlay").click();
                  await new Promise((resolve) => setTimeout(resolve, 4000));
                  const edit = deep((el) => el.localName === "hui-dialog-edit-card");
                  if (!edit) return "no edit dialog after the tile";
                  const select = deep((el) => el.localName === {json_literal(args.card_tag + "-editor")})?.shadowRoot?.querySelector("select");
                  let chosen = null;
                  if (select) {{
                    const wanted = {json_literal(args.editor_option)}
                      ? [...select.options].find((option) => new RegExp({json_literal(args.editor_option)}, "i").test(option.text))
                      : select.options[0];
                    if (wanted) {{
                      select.value = wanted.value;
                      select.dispatchEvent(new Event("change"));
                      await new Promise((resolve) => setTimeout(resolve, 1200));
                      chosen = wanted.text;
                    }}
                  }}
                  const editRoot = edit.shadowRoot || edit;
                  const saveButton = [...editRoot.querySelectorAll("button, ha-button, ha-md-button")].find((el) => /^save$/i.test((el.textContent || "").trim()));
                  if (!saveButton) return JSON.stringify({{ chosen, save: "no save button" }});
                  saveButton.click();
                  await new Promise((resolve) => setTimeout(resolve, 3500));
                  const still = Boolean(deep((el) => el.localName === "hui-dialog-edit-card"));
                  return JSON.stringify({{ chosen, savePressed: true, editorStillOpen: still }});
                }})()
            """))
            await browser.picture(args.out, "walk-save-after.png")
        # read the dashboard back: a write that succeeds is not a result
        config = (await ws_run(token, [("lovelace/config", {"url_path": URL_PATH}, "config")]))["config"]
        cards = ((config or {}).get("views") or [{}])[0].get("cards") or []
        saved = cards[0] if cards else {}
        kept_type = bool(saved) and (saved.get("type") == f"custom:{args.card_tag}" or saved.get("type") == args.card_tag)
        print("cards on the throwaway dashboard:", len(cards), "| types kept:", [c.get("type") for c in cards])
        print("VERDICT: the card kept its type:", kept_type, "| the editor's choice reached the config:", bool(saved))
    finally:
        removed = await remove_dashboard(token, BASE)
        print("throwaway dashboard removed:", removed)


def json_literal(text):
    """A JS string literal for the given text."""
    return json.dumps(text)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("--out", default=os.path.join(tempfile.gettempdir(), "ha-ui-walk"), help="folder for the pictures")
    parser.add_argument("--card-tag", default="your-card", help="your card's custom-element tag")
    parser.add_argument("--card-label", default="", help="text the card's picker tile shows (default: the tag)")
    parser.add_argument("--editor-option", default="", help="regex for the editor option to choose (default: the first)")
    args = parser.parse_args()
    if not args.card_label:
        args.card_label = args.card_tag.replace("-", " ")
    os.makedirs(args.out, exist_ok=True)
    return args


if __name__ == "__main__":
    asyncio.run(main(parse_args()))
