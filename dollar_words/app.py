"""FastAPI app: full pages, HTMX fragments, and the JSON leaderboard API."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import daily
from .leaderboard import Leaderboard, SubmitError
from .state import PlayerState, parse_state
from .words import fix_text, hint, judge, price_list, receipt, word_list

HERE = Path(__file__).resolve().parent
TABS = [("play", "/", "Play"), ("daily", "/daily", "Daily"), ("collection", "/collection", "Collection"), ("board", "/board", "Leaderboard")]
SORTS = {"recent", "alpha", "len"}


def create_app(db_path: str | Path | None = None) -> FastAPI:
    app = FastAPI(title="$100 Words", docs_url=None, redoc_url=None)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    templates = Jinja2Templates(directory=HERE / "templates")
    wl = word_list()
    board = Leaderboard(db_path, wl)
    app.state.board = board

    def page(request: Request, name: str, tab: str, **ctx) -> HTMLResponse:
        return templates.TemplateResponse(
            request, name, {"tabs": TABS, "tab": tab, "common_total": len(wl.common), "total": len(wl.words), **ctx}
        )

    def fragment(request: Request, name: str, events: dict | None = None, **ctx) -> HTMLResponse:
        """Render a partial. `events` go to the browser as HX-Trigger events."""
        resp = templates.TemplateResponse(request, f"partials/{name}", {"wl": wl, **ctx})
        if events:
            resp.headers["HX-Trigger"] = json.dumps(events)
        return resp

    def save_events(player: PlayerState, **extra) -> dict:
        events = {"dw-save": player.changes} if player.changes else {}
        events.update({k.replace("_", "-"): v for k, v in extra.items() if v})
        return events

    def sync_board(player: PlayerState) -> None:
        """Keep a named player's leaderboard row current as they bank words."""
        if player.nick and player.pid:
            try:
                board.submit(player.pid, player.nick, player.found_words)
            except SubmitError:
                pass

    # Full pages

    @app.get("/", response_class=HTMLResponse)
    def play_page(request: Request):
        return page(request, "play.html", "play", r=receipt(""), letters=price_list())

    @app.get("/daily", response_class=HTMLResponse)
    def daily_page(request: Request):
        return page(request, "daily.html", "daily")

    @app.get("/collection", response_class=HTMLResponse)
    def collection_page(request: Request):
        return page(request, "collection.html", "collection")

    @app.get("/board", response_class=HTMLResponse)
    def board_page(request: Request):
        return page(request, "board.html", "board")

    @app.get("/healthz")
    def healthz():
        return {"ok": True, "words": len(wl.words)}

    # Play tab

    @app.post("/play/receipt", response_class=HTMLResponse)
    def play_receipt(request: Request, word: str = Form("")):
        return fragment(request, "receipt.html", r=receipt(word), clear_result=True)

    @app.post("/play/check", response_class=HTMLResponse)
    def play_check(request: Request, word: str = Form(""), state: str = Form("")):
        player = parse_state(state, wl)
        verdict = judge(word, player.found_set, wl)
        all_five = False
        if verdict.banked:
            player.bank(verdict.word)
            all_five = player.solve_daily(verdict.word, wl)
            sync_board(player)
        events = save_events(
            player, dw_confetti=verdict.banked, dw_toast="All five solved!" if all_five else None
        )
        return fragment(request, "result.html", events, v=verdict)

    @app.post("/play/fix", response_class=HTMLResponse)
    def play_fix(request: Request, word: str = Form("")):
        return fragment(request, "fix.html", text=fix_text(word))

    @app.post("/play/hint", response_class=HTMLResponse)
    def play_hint(request: Request, state: str = Form("")):
        player = parse_state(state, wl)
        text = hint(player.found_set, wl=wl)
        if text is None:
            return fragment(request, "result.html", {"dw-toast": "You found every common word!"}, v=None)
        return fragment(request, "result.html", v={"kind": "info", "message": text})

    @app.post("/play/stats", response_class=HTMLResponse)
    def play_stats(request: Request, state: str = Form("")):
        player = parse_state(state, wl)
        words = player.found_words
        by_len = sorted(words, key=len, reverse=True)
        return fragment(
            request,
            "stats.html",
            count=len(words),
            common=sum(1 for w in words if wl.is_common(w)),
            longest=by_len[0] if by_len else "–",
            shortest=by_len[-1] if by_len else "–",
            recent=words[:12],
        )

    # Daily tab

    @app.post("/daily/clues", response_class=HTMLResponse)
    def daily_clues(request: Request, state: str = Form("")):
        player = parse_state(state, wl)
        return fragment(
            request,
            "clues.html",
            clues=daily.clues(player.day, player.solved, wl),
            line=daily.streak_line(len(player.solved), player.streak, player.day),
        )

    @app.post("/daily/guess", response_class=HTMLResponse)
    def daily_guess(request: Request, word: str = Form(""), state: str = Form("")):
        player = parse_state(state, wl)
        verdict = judge(word, player.found_set, wl)
        w = verdict.word
        if not w:
            return fragment(request, "result.html", v=None, target="dmsg")
        picks = daily.daily_words(player.day, wl)
        real = verdict.total == 100 and wl.is_real(w)
        if real and w not in player.found_set:
            player.bank(w)
        all_five = player.solve_daily(w, wl)
        if real:
            sync_board(player)
        if w in picks:
            v = {"kind": "ok", "message": f'"{w}" is one of today\'s five.'}
        elif real:
            v = {"kind": "info", "message": "$100, and banked, but not one of today's five."}
        else:
            v = {"kind": "bad", "message": f'"{w}" is worth ${verdict.total}.'}
        events = save_events(player, dw_confetti=w in picks, dw_toast="All five solved!" if all_five else None)
        return fragment(request, "result.html", events, v=v, target="dmsg")

    @app.post("/daily/share", response_class=HTMLResponse)
    def daily_share(request: Request, state: str = Form("")):
        player = parse_state(state, wl)
        text = daily.share_text(player.day, player.solved, len(player.found), str(request.base_url).rstrip("/"), wl)
        return fragment(request, "empty.html", {"dw-copy": text})

    # Collection tab

    @app.post("/collection/list", response_class=HTMLResponse)
    def collection_list(request: Request, state: str = Form(""), sort: str = Form("recent")):
        player = parse_state(state, wl)
        words = player.found_words
        if sort == "alpha":
            words = sorted(words)
        elif sort == "len":
            words = sorted(words, key=len, reverse=True)
        return fragment(request, "collection_list.html", words=words, count=len(words), total=len(wl.words))

    # Leaderboard tab

    @app.post("/board/table", response_class=HTMLResponse)
    def board_table(request: Request, state: str = Form("")):
        player = parse_state(state, wl)
        try:
            data = board.standings(you=player.pid)
        except Exception:
            data = None
        return fragment(request, "board_table.html", data=data)

    @app.post("/board/post", response_class=HTMLResponse)
    def board_post(request: Request, nick: str = Form(""), state: str = Form("")):
        player = parse_state(state, wl)
        name = Leaderboard.clean_name(nick)
        if not name:
            return fragment(request, "board_msg.html", kind="bad", message="Pick a name first.")
        player.nick = name
        player.changes["nick"] = name
        try:
            board.submit(player.pid, name, player.found_words)
            kind, message = "ok", "Posted. Your score updates automatically as you bank words."
        except SubmitError:
            kind, message = "bad", "Could not post. Reload the page and try again. Your words are still saved on this device."
        return fragment(request, "board_msg.html", save_events(player), kind=kind, message=message)

    # JSON API, same shape as the old Netlify functions

    @app.post("/api/submit")
    async def api_submit(request: Request):
        try:
            body = await request.json()
        except ValueError:
            return JSONResponse({"error": "bad json"}, status_code=400)
        if not isinstance(body, dict):
            return JSONResponse({"error": "bad json"}, status_code=400)
        try:
            count = board.submit(body.get("id"), body.get("name"), body.get("words"))
        except SubmitError as e:
            return JSONResponse({"error": str(e)}, status_code=400)
        return {"ok": True, "count": count}

    @app.get("/api/leaderboard")
    def api_leaderboard():
        data = board.standings()
        players = [{k: p[k] for k in ("name", "count", "updated")} for p in data["players"]]
        return JSONResponse({"players": players, "recent": data["recent"]}, headers={"cache-control": "public, max-age=15"})

    @app.exception_handler(404)
    def not_found(request: Request, exc):
        return Response("Not found", status_code=404, media_type="text/plain")

    return app


app = create_app()
