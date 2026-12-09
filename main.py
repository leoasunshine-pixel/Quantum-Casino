import json
import math
import os
import random
import sys
import time
import turtle

IS_WEB = (sys.platform == "emscripten")

try:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
except Exception:
    BASE_DIR = "."
SAVE_FILE = os.path.join(BASE_DIR, "quantum_casino_v4.json")


# --- SYNTHESIZER SOUND ENGINE (BROWSER WEB AUDIO + WINDOWS + SILENT FALLBACK) ---
def _web_tone(freqs, dur=0.08, wave="triangle", vol=0.14):
    try:
        import js
        ctx_cls = getattr(js.window, "AudioContext", None) or getattr(js.window, "webkitAudioContext", None)
        if not ctx_cls:
            return
        if not hasattr(js.window, "_qc_audio_ctx"):
            js.window._qc_audio_ctx = ctx_cls.new()
        ctx = js.window._qc_audio_ctx
        if str(ctx.state) == "suspended":
            ctx.resume()
        now = ctx.currentTime
        for idx, f in enumerate(freqs):
            osc = ctx.createOscillator()
            gain = ctx.createGain()
            osc.type = wave
            osc.frequency.setValueAtTime(f, now + idx * (dur * 0.75))
            gain.gain.setValueAtTime(vol, now + idx * (dur * 0.75))
            gain.gain.exponentialRampToValueAtTime(0.001, now + idx * (dur * 0.75) + dur)
            osc.connect(gain)
            gain.connect(ctx.destination)
            osc.start(now + idx * (dur * 0.75))
            osc.stop(now + idx * (dur * 0.75) + dur + 0.01)
    except Exception:
        pass


try:
    import winsound

    def play_sfx(kind):
        if not state.get("sfx_on", True):
            return
        if kind == "win":
            winsound.Beep(784, 55)
            winsound.Beep(1046, 95)
        elif kind == "jackpot":
            for f in (523, 659, 784, 1046, 1318):
                winsound.Beep(f, 65)
        elif kind == "secret":
            winsound.Beep(659, 50)
            winsound.Beep(987, 50)
            winsound.Beep(1318, 100)
        elif kind == "boom":
            winsound.Beep(180, 160)
        elif kind == "click":
            winsound.Beep(540, 15)
except Exception:
    def play_sfx(kind):
        if not state.get("sfx_on", True) or not IS_WEB:
            return
        if kind == "win":
            _web_tone([587.33, 783.99, 1046.50], dur=0.09, wave="triangle", vol=0.16)
        elif kind == "jackpot":
            _web_tone([523.25, 659.25, 783.99, 1046.50, 1318.51, 1567.98], dur=0.10, wave="square", vol=0.13)
        elif kind == "secret":
            _web_tone([659.25, 987.77, 1318.51, 1760.00], dur=0.08, wave="sine", vol=0.16)
        elif kind == "boom":
            _web_tone([160.0, 110.0, 75.0], dur=0.14, wave="sawtooth", vol=0.20)
        elif kind == "click":
            _web_tone([620.0], dur=0.03, wave="sine", vol=0.10)


# --- 65+ ACHIEVEMENTS & VIP TIERS ---
ACHIEVEMENTS = {
    "first_win": ("First Blood", "Win your very first bet"),
    "fever": ("On Fire!", "Trigger 2X Fever Mode (3 streak)"),
    "streak_5": ("Heating Up", "Win 5 rounds in a row"),
    "streak_7": ("Lucky 7 Streak", "Win 7 rounds in a row"),
    "streak_10": ("Untouchable", "Win 10 rounds in a row"),
    "wins_5": ("Getting Started", "Win 5 total rounds"),
    "wins_15": ("Card Sharp", "Win 15 total rounds"),
    "wins_30": ("Table Veteran", "Win 30 total rounds"),
    "wins_50": ("House Nightmare", "Win 50 total rounds"),
    "wins_100": ("Casino Legend", "Win 100 total rounds"),
    "whale_500": ("High Roller", "Reach 500 coins"),
    "bank_1k": ("Comma Club", "Reach 1,000 coins"),
    "whale_2000": ("Casino Mogul", "Reach 2,000 coins"),
    "bank_5k": ("Pit Boss Favorite", "Reach 5,000 coins"),
    "bank_10k": ("Penthouse Suite", "Reach 10,000 coins"),
    "bank_25k": ("Casino Owner", "Reach 25,000 coins"),
    "bank_100k": ("Quantum Overlord", "Reach 100,000 coins"),
    "prestige_1": ("Infinite Prestige", "Ascend past Quantum VIP into Prestige I"),
    "bet_100": ("Big Spender", "Wager 100+ coins at once"),
    "bet_500": ("Heart of Steel", "Wager 500+ coins at once"),
    "allin_1k": ("Nerves of Titanium", "Go All-In with 1,000+ coins and win"),
    "jackpot_777": ("Triple Sevens", "Hit 777 Jackpot on Slots"),
    "slot_gem": ("Diamond Hands", "Hit Triple GEMs on Slots"),
    "slot_pair": ("Double Vision", "Hit a Pair on Slots"),
    "nat_21": ("Natural 21", "Get Blackjack on the deal"),
    "bj_5card": ("5-Card Charlie", "Win Blackjack with 5+ cards"),
    "green_zero": ("Lucky Zero", "Hit Green 0 on Roulette"),
    "dice_7": ("Lucky Number 7", "Hit Exact 7 on Dice"),
    "hilo_same": ("Mind Reader", "Guess Exact Match on Hi-Lo"),
    "crash_5x": ("Rocket Scientist", "Cash out at 5.0x+ in Crash"),
    "crash_10x": ("To The Moon!", "Cash out at 10.0x+ in Crash"),
    "mines_8": ("Bomb Squad", "Clear 8+ safe tiles in Mines"),
    "balloon_10": ("Iron Lungs", "Pump the Money Balloon 10+ times safely"),
    "dealer_friend": ("Dealer's Favorite", "Reach 50+ Dealer Favorability"),
    "dealer_soulmate": ("House Insider", "Reach 100 Dealer Favorability"),
    "tip_generous": ("Big Tipper", "Tip the Dealer 5 times"),
    "social_butterfly": ("Floor Regular", "Chat with 10 Casino Passersby"),
    "quest_done": ("Street Hustler", "Complete 3 Passersby Side-Quests"),
    "rival_beat": ("Table Shark", "Out-earn all Room Players"),
    "world_rank": ("Global Contender", "Inspect the World Leaderboard"),
    "chat_first": ("Table Talker", "Send your first message in Casino Chat"),
    "chat_10": ("Lounge Regular", "Send 10 messages in Casino Chat"),
    "mp_host": ("Room Host", "Switch or host a Multiplayer Table Room"),
    "charm_first": ("Charmed Life", "Buy your first Lucky Relic"),
    "charm_all": ("Relic Collector", "Own all 6 Black Market Relics"),
    "safe_cracked": ("Master Safecracker", "Crack the Daily Vault Safe"),
    "happy_hour": ("Prime Time", "Win a hand during Happy Hour"),
    "lucky_wheel_500": ("Jackpot Spinner", "Hit +500 on the VIP Bonus Wheel"),
    "broke_1": ("Rags to Riches", "Hit 0 coins and keep playing"),
    "reloader": ("Second Wind", "Use Reload +100"),
    "wheel_spin": ("Wheel Spinner", "Spin the VIP Bonus Wheel"),
    "stat_nerd": ("Number Cruncher", "Inspect Career Stats"),
    "secret_hunter": ("???", "Something on the table isn't just for show..."),
    "drink_5": ("???", "The bartender keeps a hidden ledger."),
    "drink_10": ("???", "Regulars get more than just ice."),
    "drink_20": ("???", "Legendary drinks await the relentless."),
    "drink_50": ("???", "Fifty glasses deep, the lounge reveals all."),
    "egg_vault": ("???", "Three lucky digits unlock a hidden safe."),
    "egg_gold": ("???", "Speak the name of a precious metal..."),
    "egg_lucky": ("???", "Whisper a five-letter word for fortune..."),
    "egg_quantum": ("???", "Speak the casino's true name into the air..."),
    "egg_felt": ("???", "Read the fine print on the felt closely."),
    "egg_disco": ("???", "Even the ceiling bulbs want to dance."),
    "egg_crown": ("???", "Touch the royal emblem when wealth is yours."),
    "egg_dev": ("???", "Inspectors know which key opens the matrix."),
    "completionist": ("Grand Master", "Unlock 50+ Trophies"),
}

VIP_TIERS = [
    (100000, "QUANTUM OVERLORD", "#f43f5e"),
    (50000, "QUANTUM VIP", "#ec4899"),
    (10000, "PLATINUM", "#38bdf8"),
    (2000, "GOLD VIP", "#fbbf24"),
    (500, "SILVER", "#cbd5e1"),
    (0, "BRONZE", "#d97706"),
]
# --- DUAL SAVE ENGINE & REAL-PLAYER MULTIPLAYER SYNC (NO AI BOTS) ---
def _web_storage_get(key):
    if not IS_WEB:
        return None
    try:
        import js
        return js.window.localStorage.getItem(key)
    except Exception:
        return None


def _web_storage_set(key, val):
    if not IS_WEB:
        return
    try:
        import js
        js.window.localStorage.setItem(key, val)
    except Exception:
        pass


def load_state():
    default = {
        "player_name": f"Player{random.randint(100, 999)}",
        "coins": 100,
        "best": 100,
        "streak": 0,
        "wins": 0,
        "losses": 0,
        "total_wagered": 0,
        "biggest_win": 0,
        "rounds_played": 0,
        "wheel_ready": True,
        "drinks": 0,
        "drink_name": "Water",
        "dealer_fav": 10,
        "tips_given": 0,
        "passersby_met": 0,
        "quests_completed": 0,
        "charms": [],
        "safe_cracked": False,
        "vault_used": False,
        "gold_claimed": False,
        "gold_theme": False,
        "disco_mode": False,
        "felt_looted": False,
        "sfx_on": True,
        "fx_on": True,
        "room_code": "SCHOOL-1",
        "chat_sent": 0,
        "unlocked": [],
    }
    raw = _web_storage_get("quantum_casino_v4_save")
    if not raw:
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                raw = f.read()
        except Exception:
            raw = None

    if raw:
        try:
            data = json.loads(raw)
            for k, v in default.items():
                if k not in data:
                    data[k] = v
            data["coins"] = max(0, int(data["coins"]))
            data["best"] = max(100, int(data["best"]))
            data["streak"] = max(0, int(data["streak"]))
            data["dealer_fav"] = max(0, min(100, int(data["dealer_fav"])))
            return data
        except Exception:
            pass
    return default


state = load_state()
state["bet"] = min(10, state["coins"]) if state["coins"] > 0 else 10
state["busy"] = False
state["space_fn"] = None
state["s_fn"] = None
state["d_fn"] = None
state["secret_buf"] = ""
state["word_buf"] = ""
state["toast"] = ""
state["toast_frames"] = 0
state["pending_win_fx"] = 0
state["trophy_page"] = 0
state["pit_msg"] = "PIT BOSS: 'Welcome to Quantum Casino 4.0!'"
state["floor_event"] = "NORMAL FLOOR"
state["event_rounds"] = 0
state["active_quest"] = None
state["session_id"] = f"{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
state["current_game"] = "Lobby"

bj = {"p": [], "d": [], "on": False, "bet": 10}
hilo = {"c": (7, "\u2660")}
crash = {"on": False, "mult": 1.0, "target": 2.0, "bet": 10, "crashed": False}
mines = {"on": False, "grid": set(), "revealed": set(), "bet": 10, "bombs": 4}
balloon = {"on": False, "pumps": 0, "limit": 10, "bet": 10, "popped": False}
buttons = []

mp_state = {
    "room": state.get("room_code", "SCHOOL-1"),
    "chat_log": [
        ("SYSTEM", f"Joined Real-Player Room #{state.get('room_code', 'SCHOOL-1')}.", "#6ee7b7"),
        ("SYSTEM", "Share your Room Code with friends to chat live!", "#38bdf8"),
    ],
    "players": {},
}


def _room_storage_key():
    return f"qc_mp_room_{mp_state['room']}"


def _load_room_blob():
    raw = _web_storage_get(_room_storage_key())
    if not raw:
        room_file = os.path.join(BASE_DIR, f"qc_room_{mp_state['room']}.json")
        try:
            with open(room_file, "r", encoding="utf-8") as f:
                raw = f.read()
        except Exception:
            raw = None
    if raw:
        try:
            blob = json.loads(raw)
            if isinstance(blob, dict):
                blob.setdefault("chat", [])
                blob.setdefault("players", {})
                return blob
        except Exception:
            pass
    return {"chat": [], "players": {}}


def _save_room_blob(blob):
    raw = json.dumps(blob)
    _web_storage_set(_room_storage_key(), raw)
    room_file = os.path.join(BASE_DIR, f"qc_room_{mp_state['room']}.json")
    try:
        with open(room_file, "w", encoding="utf-8") as f:
            f.write(raw)
    except Exception:
        pass
    if IS_WEB:
        try:
            import js
            if not hasattr(js.window, "_qc_bc") or getattr(js.window, "_qc_bc_room", "") != mp_state["room"]:
                js.window._qc_bc = js.BroadcastChannel.new(_room_storage_key())
                js.window._qc_bc_room = mp_state["room"]
            js.window._qc_bc.postMessage(raw)
        except Exception:
            pass


def sync_multiplayer(status_txt=None):
    now = time.time()
    blob = _load_room_blob()

    active_players = {}
    for sid, pdata in blob.get("players", {}).items():
        if now - pdata.get("ts", 0) < 600:
            active_players[sid] = pdata

    active_players[state["session_id"]] = {
        "name": state["player_name"],
        "coins": state["coins"],
        "best": state["best"],
        "game": state.get("current_game", "Lobby"),
        "status": status_txt or f"Playing {state.get('current_game', 'Lobby')}",
        "ts": now,
    }
    blob["players"] = active_players
    _save_room_blob(blob)

    mp_state["players"] = active_players
    if blob.get("chat"):
        mp_state["chat_log"] = [tuple(item) for item in blob["chat"][-7:]]

    other_coins = [
        p["coins"] for sid, p in active_players.items()
        if sid != state["session_id"]
    ]
    if other_coins and state["coins"] > max(other_coins):
        unlock_achievement("rival_beat")


def push_chat(sender, msg, col="#fef08a"):
    clean = str(msg).strip()[:44]
    if not clean:
        return
    blob = _load_room_blob()
    chat = blob.get("chat", [])
    chat.append([sender, clean, col])
    blob["chat"] = chat[-14:]
    _save_room_blob(blob)
    mp_state["chat_log"] = [tuple(item) for item in blob["chat"][-7:]]


def save_state():
    persistent_keys = [
        "player_name", "coins", "best", "streak", "wins", "losses", "total_wagered",
        "biggest_win", "rounds_played", "wheel_ready", "drinks",
        "drink_name", "dealer_fav", "tips_given", "passersby_met",
        "quests_completed", "charms", "safe_cracked", "vault_used",
        "gold_claimed", "gold_theme", "disco_mode", "felt_looted",
        "sfx_on", "fx_on", "room_code", "chat_sent", "unlocked",
    ]
    payload = {k: state[k] for k in persistent_keys}
    raw = json.dumps(payload, indent=2)
    _web_storage_set("quantum_casino_v4_save", raw)
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            f.write(raw)
    except Exception:
        pass
# --- GRAND VEGAS TURTLE GRAPHICS ENGINE ---
screen = turtle.Screen()
screen.title("Quantum Casino 4.0 — Multiplayer Edition")
screen.setup(width=460, height=480)
screen.bgcolor("#050811")
screen.tracer(0, 0)

pen = turtle.Turtle(visible=False)
pen.penup()
pen.speed(0)

SHADE_MAP = {
    "#2563eb": ("#60a5fa", "#1d4ed8"),
    "#dc2626": ("#f87171", "#991b1b"),
    "#059669": ("#34d399", "#065f46"),
    "#d97706": ("#fbbf24", "#92400e"),
    "#be185d": ("#f472b6", "#831843"),
    "#0d9488": ("#2dd4bf", "#115e59"),
    "#7c3aed": ("#a78bfa", "#5b21b6"),
    "#16a34a": ("#4ade80", "#166534"),
    "#0284c7": ("#38bdf8", "#075985"),
    "#0369a1": ("#38bdf8", "#0c4a6e"),
    "#78350f": ("#d97706", "#451a03"),
    "#b45309": ("#fbbf24", "#78350f"),
    "#7c2d12": ("#fb923c", "#431407"),
    "#1e3a8a": ("#60a5fa", "#172554"),
    "#1e1b4b": ("#4338ca", "#090d16"),
    "#334155": ("#64748b", "#1e293b"),
    "#475569": ("#94a3b8", "#334155"),
    "#1e293b": ("#475569", "#0f172a"),
    "#0f172a": ("#334155", "#020617"),
}


def run_anim(steps, delay_ms, step_fn, done_fn=None):
    state["busy"] = True

    def _tick(i):
        if i < steps:
            step_fn(i)
            screen.update()
            screen.ontimer(lambda: _tick(i + 1), delay_ms)
        else:
            state["busy"] = False
            if done_fn:
                done_fn()

    _tick(0)


def put(txt, x, y, col="white", sz=12, shadow=True):
    if shadow and col not in ("#0f172a", "#020617", "#78350f"):
        pen.goto(x + 1, y - 1)
        pen.color("#020617")
        pen.write(txt, align="center", font=("Arial", sz, "bold"))
    pen.goto(x, y)
    pen.color(col)
    pen.write(txt, align="center", font=("Arial", sz, "bold"))


def draw_rect(x, y, w, h, fill, border="white", lw=1):
    pen.pensize(lw)
    pen.goto(x - w / 2, y + h / 2)
    pen.color(border, fill)
    pen.begin_fill()
    pen.pendown()
    pen.goto(x + w / 2, y + h / 2)
    pen.goto(x + w / 2, y - h / 2)
    pen.goto(x - w / 2, y - h / 2)
    pen.goto(x - w / 2, y + h / 2)
    pen.end_fill()
    pen.penup()
    pen.pensize(1)


def draw_bevel_panel(x, y, w, h, fill, hi_col, lo_col, border="#fbbf24", lw=2):
    draw_rect(x + 2, y - 3, w, h, "#020617", "#020617", lw=1)
    draw_rect(x, y, w, h, lo_col, border, lw=lw)
    draw_rect(x, y + h * 0.16, w - 4, h * 0.52, fill, fill, lw=1)
    pen.color(hi_col)
    pen.pensize(1)
    pen.goto(x - w / 2 + 4, y + h / 2 - 2)
    pen.pendown()
    pen.goto(x + w / 2 - 4, y + h / 2 - 2)
    pen.penup()


def draw_chip(x, y, main_col, stripe_col):
    draw_rect(x + 2, y - 3, 22, 22, "#020617", "#020617", lw=1)
    draw_rect(x, y, 22, 22, main_col, stripe_col, lw=2)
    draw_rect(x, y, 12, 12, stripe_col, "#fbbf24", lw=1)
    draw_rect(x, y, 6, 6, main_col, main_col, lw=1)


def draw_card(x, y, val, suit, hidden=False):
    draw_rect(x + 4, y - 4, 48, 66, "#020617", "#020617", lw=1)
    if hidden:
        draw_rect(x, y, 48, 66, "#fefce8", "#0f172a", lw=2)
        draw_rect(x, y, 40, 58, "#1e3a8a", "#fbbf24", lw=2)
        draw_rect(x, y, 28, 44, "#172554", "#60a5fa", lw=1)
        put("\u2726", x, y - 9, "#fbbf24", 14, shadow=False)
        return

    draw_rect(x, y, 48, 66, "#fffbeb", "#0f172a", lw=2)
    draw_rect(x, y, 42, 60, "#fffbeb", "#fde68a", lw=1)
    col = "#dc2626" if suit in ("\u2665", "\u2666") else "#0f172a"
    labels = {11: "J", 12: "Q", 13: "K", 14: "A"}
    lbl = labels.get(val, str(val))
    put(lbl, x - 13, y + 14, col, 9, shadow=False)
    put(suit, x - 13, y + 4, col, 8, shadow=False)
    put(suit, x + 2, y - 14, col, 18, shadow=False)


def btn(txt, x, y, w, h, fill, fn, sz=10, border="white", enabled=True):
    if enabled:
        hi, lo = SHADE_MAP.get(fill, ("#cbd5e1", "#0f172a"))
        bd = "#fef08a" if border == "#fbbf24" else border
        draw_bevel_panel(x, y, w, h, fill, hi, lo, bd, lw=2)
        tc = "white"
    else:
        draw_rect(x + 1, y - 2, w, h, "#020617", "#020617", lw=1)
        draw_rect(x, y, w, h, "#0f172a", "#334155", lw=1)
        tc = "#475569"

    put(txt, x, y - sz * 0.62, tc, sz, shadow=enabled)
    if enabled and fn:
        buttons.append((x - w / 2, x + w / 2, y - h / 2, y + h / 2, fn))


def begin_frame():
    buttons.clear()
    pen.clear()
    state["space_fn"] = None
    state["s_fn"] = None
    state["d_fn"] = None

    felt_col = "#78350f" if state.get("gold_theme") else "#064e3b"
    trim_col = "#fef08a" if state.get("gold_theme") else "#fbbf24"
    draw_rect(0, 0, 448, 468, "#050811", trim_col, lw=4)
    draw_rect(0, 0, 432, 452, felt_col, "#022c22", lw=2)

    draw_bevel_panel(0, 198, 412, 34, "#1e1b4b", "#4338ca", "#090d16", trim_col, lw=2)
    bulb_colors = ["#f43f5e", "#38bdf8", "#34d399", "#fbbf24", "#a855f7"]
    for i in range(13):
        bx = -192 + i * 32
        b_col = random.choice(bulb_colors) if state.get("disco_mode") else ("#fef08a" if i % 2 == 0 else "#f59e0b")
        draw_rect(bx, 216, 6, 6, b_col, "#020617", lw=1)
        draw_rect(bx, -216, 6, 6, b_col, "#020617", lw=1)

    draw_rect(-208, 0, 6, 360, "#d97706", "#fef08a", lw=1)
    draw_rect(208, 0, 6, 360, "#d97706", "#fef08a", lw=1)

    draw_rect(186, 134, 30, 38, "#1e293b", "#38bdf8", lw=2)
    put("SHOE", 186, 128, "#38bdf8", 6, shadow=False)
    buttons.append((170, 202, 114, 154, _secret_shoe_click))

    draw_chip(-186, 134, "#dc2626", "#fef08a")
    buttons.append((-200, -172, 120, 148, _secret_chip_click))

    put("QUANTUM CASINO \u2022 ALL BETS FINAL", 0, -202, "#10b981" if not state.get("gold_theme") else "#fbbf24", 6, shadow=False)
    buttons.append((-115, 115, -210, -192, _secret_felt_click))

    rank_name, rank_col = get_vip_rank()
    draw_bevel_panel(0, 162, 392, 26, "#0f172a", "#334155", "#020617", trim_col, lw=1)
    put(f"COINS: {state['coins']:,}", -128, 156, "#fbbf24", 9)
    put(f"\u2605 {rank_name}", 0, 156, rank_col, 8)
    put(f"STREAK: {state['streak']} ({fever_mult()}x)", 128, 156, "#f43f5e" if fever_mult() > 1 else "#6ee7b7", 8)
    buttons.append((-68, 68, 149, 175, _secret_crown_click))


def top_bar(title, show_bets=False, refresh_fn=None):
    begin_frame()
    put(title, 0, 191, "#fef08a", 11)

    if show_bets and refresh_fn:
        put("WAGER:", -162, -162, "#cbd5e1", 8)
        bets = [("10", 10, -106), ("25", 25, -54), ("50", 50, -2), ("100", 100, 52), ("MAX", -1, 112)]
        for lbl, val, bx in bets:
            is_max = (val == -1 and state["bet"] == state["coins"] and state["coins"] > 0)
            active = (state["bet"] == val) or is_max
            col = "#059669" if active else "#1e293b"
            bd = "#fef08a" if active else "#64748b"
            btn(lbl, bx, -156, 46, 26, col, lambda v=val, rf=refresh_fn: set_bet(v, rf), 8, bd)


def end_frame():
    if state.get("toast_frames", 0) > 0 and state.get("toast"):
        draw_bevel_panel(0, 126, 354, 24, "#7c2d12", "#fbbf24", "#431407", "#fef08a", lw=2)
        put(state["toast"], 0, 120, "#fef08a", 8)
        state["toast_frames"] -= 1

    if state.get("pending_win_fx", 0) > 0:
        for _ in range(16):
            cx = random.randint(-165, 165)
            cy = random.randint(-125, 130)
            draw_chip(cx, cy, random.choice(["#fbbf24", "#059669", "#2563eb"]), "#fef08a")
        state["pending_win_fx"] = 0

    screen.update()
# --- SECRET EASTER EGG HANDLERS ---
def _secret_shoe_click():
    unlock_achievement("secret_hunter")
    state["coins"] += 50
    state["best"] = max(state["best"], state["coins"])
    save_state()
    play_sfx("secret")
    home("Found 50 spare coins tucked under the Card Shoe!")


def _secret_chip_click():
    unlock_achievement("secret_hunter")
    state["dealer_fav"] = min(100, state.get("dealer_fav", 10) + 5)
    save_state()
    play_sfx("secret")
    home("Stacked the rail chips neatly! (+5% Dealer Favor)")


def _secret_felt_click():
    if not state.get("felt_looted"):
        state["felt_looted"] = True
        state["coins"] += 100
        state["best"] = max(state["best"], state["coins"])
        unlock_achievement("egg_felt")
        save_state()
        play_sfx("secret")
        home("Inspected the felt stitching and found +100c!")


def _secret_crown_click():
    if state["coins"] >= 1000:
        unlock_achievement("egg_crown")
        state["disco_mode"] = not state.get("disco_mode", False)
        unlock_achievement("egg_disco")
        save_state()
        play_sfx("secret")
        home("Royal Emblem touched! Disco Ceiling Bulbs toggled!")


def on_secret_key(ch):
    if state["busy"]:
        return
    state["secret_buf"] = (state.get("secret_buf", "") + ch)[-3:]
    if state["secret_buf"] == "777" and not state.get("vault_used"):
        state["vault_used"] = True
        state["coins"] += 777
        state["best"] = max(state["best"], state["coins"])
        unlock_achievement("egg_vault")
        save_state()
        play_sfx("jackpot")
        home("SECRET 777 CODE! +777 VIP COINS!")


def on_word_key(ch):
    if state["busy"]:
        return
    buf = (state.get("word_buf", "") + ch.lower())[-10:]
    state["word_buf"] = buf

    if buf.endswith("gold") and not state.get("gold_claimed"):
        state["gold_claimed"] = True
        state["gold_theme"] = True
        state["coins"] += 250
        state["best"] = max(state["best"], state["coins"])
        unlock_achievement("egg_gold")
        save_state()
        play_sfx("jackpot")
        home("24K GOLD THEME UNLOCKED! (+250c)")
    elif buf.endswith("lucky"):
        state["streak"] = max(state["streak"], 3)
        unlock_achievement("egg_lucky")
        save_state()
        play_sfx("secret")
        home("WHISPERED 'LUCKY': Instant 2X Fever Mode!")
    elif buf.endswith("quantum"):
        state["coins"] += 500
        state["best"] = max(state["best"], state["coins"])
        unlock_achievement("egg_quantum")
        save_state()
        play_sfx("jackpot")
        home("SPOKE 'QUANTUM': +500 Quantum Coins!")


def egg_dev_stats():
    if state["busy"]:
        return
    unlock_achievement("egg_dev")
    save_state()
    play_sfx("secret")
    open_achievements()


# --- BLACK MARKET RELICS, FLOOR EVENTS & RANKS ---
RELICS = {
    "clover": ("Four-Leaf Clover", 350, "+10% payout on every win"),
    "velvet": ("Velvet Touch", 500, "2x Dealer Favor when tipping"),
    "magnet": ("Quantum Magnet", 850, "+15% bonus on Crash & Slots"),
    "capacitor": ("Fever Capacitor", 1200, "Fever triggers at 2 wins!"),
    "loaded": ("Loaded Dice", 1600, "+25% payout on Dice & Roulette"),
    "insurance": ("VIP Insurance", 2500, "15% wager cashback on losses"),
}

FLOOR_EVENTS = [
    ("HAPPY HOUR", 1.5, "#34d399", "All payouts boosted 1.5x!"),
    ("FEVER SURGE", 1.25, "#fb7185", "+25% bonus coins on streaks!"),
    ("VIP SPOTLIGHT", 1.35, "#fbbf24", "Pit Boss watching: +35% wins!"),
    ("NORMAL FLOOR", 1.0, "#6ee7b7", "Standard house rules active."),
]

QUEST_TEMPLATES = [
    ("win_2", "Win 2 rounds in a row", 2, 150, 10),
    ("play_4", "Play 4 rounds at any table", 4, 120, 8),
    ("tip_1", "Tip Dealer Eva once", 1, 100, 15),
    ("big_hit", "Win 50+ coins in one hand", 1, 200, 12),
]

PIT_BOSS_WIN = [
    "PIT BOSS: 'Easy now, you're cleaning out the vault!'",
    "PIT BOSS: 'Lady Luck is sitting right at your shoulder!'",
    "PIT BOSS: 'Security, keep an eye on this high roller...'",
    "PIT BOSS: 'Smooth play! The house is sweating.'",
    "PIT BOSS: 'The whole floor is watching your stack grow!'",
]

PIT_BOSS_LOSS = [
    "PIT BOSS: 'The house always gets a turn. Shake it off!'",
    "PIT BOSS: 'So close! Next hand has your name on it.'",
    "PIT BOSS: 'Grab a drink in the VIP Bar and reset your luck!'",
    "PIT BOSS: 'Every legend takes a hit before the comeback.'",
    "PIT BOSS: 'Tip Dealer Eva—she might turn your luck around.'",
]


def to_roman(num):
    vals = [
        (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
        (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
        (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
    ]
    out = []
    for v, sym in vals:
        while num >= v:
            out.append(sym)
            num -= v
    return "".join(out)


def get_vip_rank():
    b = state["best"]
    if b >= 250000:
        tier_num = int(math.log2(b / 125000))
        unlock_achievement("prestige_1")
        palette = ["#f43f5e", "#a855f7", "#38bdf8", "#34d399", "#fbbf24"]
        return f"PRESTIGE {to_roman(max(1, tier_num))}", palette[tier_num % len(palette)]
    for threshold, name, col in VIP_TIERS:
        if b >= threshold:
            return name, col
    return "BRONZE", "#d97706"
# --- ACHIEVEMENT ENGINE, EVENTS & PAYOUT MULTIPLIERS ---
def unlock_achievement(key):
    if key in ACHIEVEMENTS and key not in state["unlocked"]:
        state["unlocked"].append(key)
        save_state()
        title, _ = ACHIEVEMENTS[key]
        disp = "SECRET TROPHY" if title == "???" else title
        state["toast"] = f"TROPHY UNLOCKED: {disp}!"
        state["toast_frames"] = 2
        play_sfx("secret")


def check_all_achievements(wager=0, mult=0):
    c, s, w = state["coins"], state["streak"], state["wins"]
    for req, k in [
        (1, "first_win"), (5, "wins_5"), (15, "wins_15"),
        (30, "wins_30"), (50, "wins_50"), (100, "wins_100"),
    ]:
        if w >= req:
            unlock_achievement(k)
    req_s = 2 if "capacitor" in state.get("charms", []) else 3
    for req, k in [(req_s, "fever"), (5, "streak_5"), (7, "streak_7"), (10, "streak_10")]:
        if s >= req:
            unlock_achievement(k)
    for req, k in [
        (500, "whale_500"), (1000, "bank_1k"), (2000, "whale_2000"),
        (5000, "bank_5k"), (10000, "bank_10k"), (25000, "bank_25k"), (100000, "bank_100k"),
    ]:
        if c >= req:
            unlock_achievement(k)
    if wager >= 100:
        unlock_achievement("bet_100")
    if wager >= 500:
        unlock_achievement("bet_500")
    if state.get("dealer_fav", 0) >= 50:
        unlock_achievement("dealer_friend")
    if state.get("dealer_fav", 0) >= 100:
        unlock_achievement("dealer_soulmate")
    if state.get("tips_given", 0) >= 5:
        unlock_achievement("tip_generous")
    if state.get("passersby_met", 0) >= 10:
        unlock_achievement("social_butterfly")
    if state.get("quests_completed", 0) >= 3:
        unlock_achievement("quest_done")
    if len(state.get("charms", [])) >= 1:
        unlock_achievement("charm_first")
    if len(state.get("charms", [])) >= len(RELICS):
        unlock_achievement("charm_all")
    mult_map = {
        15: "jackpot_777", 8: "slot_gem", 1.5: "slot_pair",
        2.5: "nat_21", 14: "green_zero", 5: "dice_7", 6: "hilo_same",
    }
    if mult in mult_map:
        unlock_achievement(mult_map[mult])
    if len(bj.get("p", [])) >= 5 and not bj.get("on", False):
        unlock_achievement("bj_5card")
    if len(state["unlocked"]) >= 50:
        unlock_achievement("completionist")


def fever_mult():
    req = 2 if "capacitor" in state.get("charms", []) else 3
    return 2 if state["streak"] >= req else 1


def _event_mult():
    for name, mult, _, _ in FLOOR_EVENTS:
        if state.get("floor_event") == name:
            return mult
    return 1.0


def _relic_and_favor_mult(mult):
    bonus = 1.0
    charms = state.get("charms", [])
    if "clover" in charms:
        bonus += 0.10
    if "magnet" in charms and mult >= 5:
        bonus += 0.15
    if "loaded" in charms and mult in (2, 5, 14):
        bonus += 0.25
    fav = state.get("dealer_fav", 0)
    if fav >= 100:
        bonus += 0.15
    elif fav >= 50:
        bonus += 0.05
    return bonus


def _advance_floor_events_and_quests(won=False, payout=0, tipped=False):
    if state["event_rounds"] > 0:
        state["event_rounds"] -= 1
        if state["event_rounds"] == 0:
            state["floor_event"] = "NORMAL FLOOR"
            push_chat("SYSTEM", "Floor Event ended. Back to normal.", "#94a3b8")
    elif random.random() < 0.18:
        ev_name, _, ev_col, ev_desc = random.choice(FLOOR_EVENTS[:3])
        state["floor_event"] = ev_name
        state["event_rounds"] = 4
        state["toast"] = f"EVENT: {ev_name} (4 ROUNDS)!"
        state["toast_frames"] = 2
        push_chat("FLOOR_EVENT", f"{ev_name}: {ev_desc}", ev_col)

    q = state.get("active_quest")
    if q:
        qtype = q["type"]
        if qtype == "win_2":
            q["prog"] = (q["prog"] + 1) if won else 0
        elif qtype == "play_4" and not tipped:
            q["prog"] += 1
        elif qtype == "tip_1" and tipped:
            q["prog"] += 1
        elif qtype == "big_hit" and won and payout >= 50:
            q["prog"] += 1
        if q["prog"] >= q["goal"]:
            state["coins"] += q["reward"]
            state["best"] = max(state["best"], state["coins"])
            state["dealer_fav"] = min(100, state["dealer_fav"] + q["fav"])
            state["quests_completed"] = state.get("quests_completed", 0) + 1
            state["toast"] = f"QUEST COMPLETE! +{q['reward']}c & +{q['fav']} Favor!"
            state["toast_frames"] = 2
            push_chat("QUEST", f"Completed '{q['desc']}' (+{q['reward']}c)!", "#34d399")
            state["active_quest"] = None
            play_sfx("secret")


def record_win(wager, mult):
    old_rank, _ = get_vip_rank()
    state["streak"] += 1
    state["wins"] += 1
    state["rounds_played"] += 1
    state["dealer_fav"] = min(100, state.get("dealer_fav", 10) + 1)
    win = int(round(wager * mult * fever_mult() * _event_mult() * _relic_and_favor_mult(mult)))
    state["coins"] += win
    state["best"] = max(state["best"], state["coins"])
    state["biggest_win"] = max(state["biggest_win"], win)
    state["pending_win_fx"] = win if state.get("fx_on", True) else 0
    if mult >= 8 or win >= 250:
        play_sfx("jackpot")
    else:
        play_sfx("win")
    if state.get("floor_event") == "HAPPY HOUR":
        unlock_achievement("happy_hour")
    if wager >= 1000 and state["coins"] - win == 0:
        unlock_achievement("allin_1k")
    if state["rounds_played"] >= 5 and not state["wheel_ready"]:
        state["wheel_ready"] = True
        state["toast"] = "VIP BONUS WHEEL READY!"
        state["toast_frames"] = 2
    new_rank, _ = get_vip_rank()
    if new_rank != old_rank:
        state["pit_msg"] = f"PIT BOSS: 'PROMOTED TO {new_rank} STATUS!'"
        push_chat("SYSTEM", f"{state['player_name']} reached {new_rank}!", "#fbbf24")
    elif wager >= 50 and state["coins"] - win == 0:
        state["pit_msg"] = "PIT BOSS: 'ALL-IN AND WON?! Unbelievable!'"
    else:
        state["pit_msg"] = random.choice(PIT_BOSS_WIN)
    if win >= 150:
        push_chat(state["player_name"], f"Hit +{win:,}c on {state.get('current_game', 'Casino')}!", "#34d399")
    _advance_floor_events_and_quests(won=True, payout=win)
    sync_multiplayer(f"Won +{win:,}c on {state.get('current_game', 'Casino')}")
    check_all_achievements(wager, mult)
    save_state()
    return win


def record_loss(wager=0):
    state["streak"] = 0
    state["losses"] += 1
    state["rounds_played"] += 1
    if "insurance" in state.get("charms", []) and wager >= 10:
        rebate = max(1, int(round(wager * 0.15)))
        state["coins"] += rebate
        state["toast"] = f"VIP INSURANCE: +{rebate}c Cashback!"
        state["toast_frames"] = 2
    if state["rounds_played"] >= 5 and not state["wheel_ready"]:
        state["wheel_ready"] = True
        state["toast"] = "VIP BONUS WHEEL READY!"
        state["toast_frames"] = 2
    state["pit_msg"] = random.choice(PIT_BOSS_LOSS)
    _advance_floor_events_and_quests(won=False, payout=0)
    sync_multiplayer(f"Playing {state.get('current_game', 'Casino')}")
    check_all_achievements()
    save_state()


def try_wager(amount):
    if state["coins"] < amount or amount <= 0:
        return False
    state["coins"] -= amount
    state["total_wagered"] += amount
    if state["coins"] == 0:
        unlock_achievement("broke_1")
    save_state()
    return True


def set_bet(v, refresh):
    if bj["on"] or crash["on"] or mines["on"] or balloon["on"] or state["busy"]:
        return
    c = state["coins"]
    state["bet"] = 10 if c <= 0 else (c if v == -1 else min(v, c))
    play_sfx("click")
    refresh()
# --- REAL-PLAYER MULTIPLAYER LOBBY, LIVE CHAT & LEADERBOARD ---
def _safe_prompt(title, prompt_txt, default_val=""):
    val = None
    try:
        val = screen.textinput(title, prompt_txt)
    except Exception:
        val = None
    if val is None and IS_WEB:
        try:
            import js
            val = js.window.prompt(f"{title}\n{prompt_txt}", default_val)
        except Exception:
            val = None
    return val


def set_player_name():
    if state["busy"]:
        return
    name = _safe_prompt("CASINO GAMERTAG", "Enter your VIP Gamertag (max 12 chars):", state["player_name"])
    if name:
        clean = "".join(ch for ch in str(name).strip() if ch.isalnum() or ch in "_-")[:12]
        if clean:
            old_name = state["player_name"]
            state["player_name"] = clean
            push_chat("SYSTEM", f"{old_name} is now {clean}!", "#fbbf24")
            sync_multiplayer("Updated Gamertag")
            save_state()
            play_sfx("win")
    open_multiplayer()


def join_custom_room():
    if state["busy"]:
        return
    code = _safe_prompt(
        "JOIN OR CREATE ROOM",
        "Enter a Room Code for you & your friends (e.g. SCHOOL-1):",
        mp_state["room"],
    )
    if code:
        clean = "".join(ch for ch in str(code).strip().upper() if ch.isalnum() or ch in "-_")[:12]
        if clean:
            mp_state["room"] = clean
            state["room_code"] = clean
            mp_state["chat_log"] = [
                ("SYSTEM", f"Joined Real-Player Room #{clean}!", "#6ee7b7"),
            ]
            push_chat("SYSTEM", f"{state['player_name']} joined Room #{clean}!", "#38bdf8")
            sync_multiplayer("In Multiplayer Lobby")
            unlock_achievement("mp_host")
            save_state()
            play_sfx("win")
    open_multiplayer()


def send_chat_message():
    if state["busy"]:
        return
    msg = _safe_prompt("LIVE PLAYER CHAT", f"Send message to #{mp_state['room']}:", "")
    if msg and str(msg).strip():
        clean = str(msg).strip()[:44]
        push_chat(state["player_name"], clean, "#fef08a")
        state["chat_sent"] = state.get("chat_sent", 0) + 1
        unlock_achievement("chat_first")
        if state["chat_sent"] >= 10:
            unlock_achievement("chat_10")
        sync_multiplayer("Chatting in Lobby")
        save_state()
        play_sfx("click")
    open_multiplayer()


def send_quick_emote(emote_txt):
    if state["busy"]:
        return
    push_chat(state["player_name"], emote_txt, "#34d399")
    state["chat_sent"] = state.get("chat_sent", 0) + 1
    unlock_achievement("chat_first")
    if state["chat_sent"] >= 10:
        unlock_achievement("chat_10")
    sync_multiplayer("Chatting in Lobby")
    save_state()
    play_sfx("click")
    open_multiplayer()


def open_multiplayer():
    if state["busy"]:
        return
    state["current_game"] = "Multiplayer"
    sync_multiplayer("In Multiplayer Lobby")
    players_list = list(mp_state["players"].values())
    players_list.sort(key=lambda p: p.get("coins", 0), reverse=True)

    top_bar(f"MULTIPLAYER \u2022 #{mp_state['room']} ({len(players_list)} ONLINE)")

    draw_bevel_panel(0, 92, 388, 86, "#0f172a", "#334155", "#020617", "#38bdf8", lw=2)
    put("REAL PLAYERS IN THIS ROOM (NO BOTS)", 0, 118, "#38bdf8", 8)
    for idx, p in enumerate(players_list[:3]):
        ry = 98 - idx * 20
        is_me = (p.get("name") == state["player_name"])
        pcol = "#fef08a" if is_me else "#e2e8f0"
        tag = " (YOU)" if is_me else ""
        put(f"{p.get('name', 'Player')}{tag}", -94, ry, pcol, 7)
        put(f"{p.get('coins', 0):,}c \u2022 {p.get('status', 'Online')[:22]}", 86, ry, "#34d399", 7)

    draw_bevel_panel(0, -24, 388, 130, "#020617", "#1e293b", "#020617", "#fbbf24", lw=2)
    put(f"LIVE ROOM CHAT (#{mp_state['room']})", 0, 26, "#fbbf24", 8)
    for idx, (sender, text, col) in enumerate(mp_state["chat_log"][-6:]):
        cy = 8 - idx * 17
        put(f"[{sender}]: {text}", 0, cy, col, 7, shadow=False)

    btn("CHAT", -150, -114, 72, 28, "#059669", send_chat_message, 8, "#fef08a")
    btn("GG!", -92, -114, 38, 28, "#2563eb", lambda: send_quick_emote("GG!"), 8)
    btn("777!", -48, -114, 42, 28, "#d97706", lambda: send_quick_emote("777!"), 8)
    btn("ROOM", 6, -114, 56, 28, "#7c3aed", join_custom_room, 8)
    btn("NAME", 68, -114, 58, 28, "#0284c7", set_player_name, 8)
    btn("SYNC", 136, -114, 68, 28, "#0d9488", open_multiplayer, 8)

    btn("BACK TO CASINO FLOOR", 0, -158, 230, 30, "#475569", lambda: home(), 9)
    end_frame()


def open_world_leaderboard():
    if state["busy"]:
        return
    unlock_achievement("world_rank")
    sync_multiplayer("Checking Leaderboard")
    top_bar("ROOM & HOUSE LEADERBOARD")

    entries = []
    seen_names = set()
    for p in mp_state["players"].values():
        pname = p.get("name", "Player")
        seen_names.add(pname)
        is_me = (pname == state["player_name"])
        lbl = f"{pname} (YOU)" if is_me else pname
        entries.append((lbl, p.get("best", p.get("coins", 0)), "LIVE PLAYER", is_me))

    if state["player_name"] not in seen_names:
        entries.append((f"{state['player_name']} (YOU)", state["best"], get_vip_rank()[0], True))

    house_milestones = [
        ("HOUSE LEGEND TIER", 100000, "OVERLORD", False),
        ("QUANTUM VIP TIER", 50000, "QUANTUM VIP", False),
        ("PLATINUM TIER", 10000, "PLATINUM", False),
        ("GOLD VIP TIER", 2000, "GOLD VIP", False),
    ]
    for hname, hscore, htier, is_me in house_milestones:
        entries.append((hname, hscore, htier, is_me))

    entries.sort(key=lambda x: x[1], reverse=True)

    draw_bevel_panel(0, -4, 388, 240, "#0f172a", "#334155", "#020617", "#fbbf24", lw=2)
    put(f"ROOM #{mp_state['room']} PLAYERS & VIP BENCHMARKS", 0, 98, "#fbbf24", 8)

    for idx, (name, score, tier, is_you) in enumerate(entries[:8]):
        ry = 74 - idx * 24
        row_col = "#fef08a" if is_you else "#cbd5e1"
        put(f"#{idx + 1}  {name}", -106, ry, row_col, 8)
        put(f"{score:,}c  [{tier}]", 94, ry, "#34d399" if is_you else "#38bdf8", 8)

    btn("MULTIPLAYER", -96, -158, 150, 30, "#0284c7", open_multiplayer, 9)
    btn("CASINO FLOOR", 96, -158, 150, 30, "#475569", lambda: home(), 9)
    end_frame()
# --- NEON VELVET VIP BAR & VIP BONUS WHEEL ---
DRINK_TIERS = [
    (50, "Quantum Ambrosia"),
    (20, "24K Gold Martini"),
    (10, "Velvet Cosmo"),
    (5, "Neon Old Fashioned"),
    (1, "Sparkling Tonic"),
]

PASSERSBY_QUOTES = [
    ("High-Roller Hank", "Psst! Try typing '777' on the lobby screen..."),
    ("Countess Mira", "Dealer Eva loves tips—50% favor boosts every win!"),
    ("Pit Insider Leo", "Heard a rumor about whispering 'gold' or 'lucky'..."),
    ("Lucky Penny", "The Card Shoe on the top right hides emergency cash!"),
    ("Cyber-Vegas Kid", "Crack the Vault Safe with 7-2-9 for a cool grand!"),
]

def _bar_order_drink():
    if state["busy"]:
        return
    if state["coins"] < 15:
        open_bar("Need 15c for a drink at the VIP Bar!")
        return
    state["coins"] -= 15
    state["drinks"] = state.get("drinks", 0) + 1
    d = state["drinks"]
    for req, dname in DRINK_TIERS:
        if d >= req:
            state["drink_name"] = dname
            break
    for req, k in [(5, "drink_5"), (10, "drink_10"), (20, "drink_20"), (50, "drink_50")]:
        if d >= req:
            unlock_achievement(k)
    state["dealer_fav"] = min(100, state.get("dealer_fav", 10) + 3)
    save_state()
    play_sfx("win")
    open_bar(f"Bartender poured {state['drink_name']} (#{d})! +3% Favor")

def _bar_tip_dealer():
    if state["busy"]:
        return
    if state["coins"] < 25:
        open_bar("Need 25c to tip Dealer Eva!")
        return
    state["coins"] -= 25
    state["tips_given"] = state.get("tips_given", 0) + 1
    gain = 16 if "velvet" in state.get("charms", []) else 8
    state["dealer_fav"] = min(100, state.get("dealer_fav", 10) + gain)
    _advance_floor_events_and_quests(tipped=True)
    check_all_achievements()
    save_state()
    play_sfx("win")
    open_bar(f"Dealer Eva smiles! (+{gain}% Favor -> {state['dealer_fav']}%)")

def _bar_passerby():
    if state["busy"]:
        return
    state["passersby_met"] = state.get("passersby_met", 0) + 1
    who, line = random.choice(PASSERSBY_QUOTES)
    if not state.get("active_quest") and random.random() < 0.65:
        qtype, desc, goal, reward, fav = random.choice(QUEST_TEMPLATES)
        state["active_quest"] = {"type": qtype, "desc": desc, "prog": 0, "goal": goal, "reward": reward, "fav": fav}
        msg = f"{who}: '{line}' [QUEST: {desc}]"
    else:
        msg = f"{who}: '{line}'"
    check_all_achievements()
    save_state()
    play_sfx("click")
    open_bar(msg)

def open_bar(msg="Welcome to the Neon Velvet Bar! Order a drink or tip Dealer Eva."):
    if state["busy"]:
        return
    state["current_game"] = "VIP Bar"
    top_bar("NEON VELVET VIP BAR")

    draw_bevel_panel(0, 56, 386, 118, "#1e1b4b", "#312e81", "#090d16", "#f472b6", lw=2)
    draw_bevel_panel(0, 14, 386, 24, "#78350f", "#d97706", "#451a03", "#fbbf24", lw=2)
    put("BARTENDER & DEALER EVA", 0, 96, "#f472b6", 9)

    fav = state.get("dealer_fav", 10)
    perk = "+15% ALL WINS" if fav >= 100 else ("+5% ALL WINS" if fav >= 50 else "50% Favor = +5% Wins")
    put(f"GLASS: {state.get('drink_name', 'Water')} (#{state.get('drinks', 0)})", -92, 66, "#38bdf8", 8)
    put(f"EVA FAVOR: {fav}% ({perk})", 92, 66, "#34d399", 8)

    drinks_menu = [
        ("TONIC (15c)", -126, "#0284c7"),
        ("COCKTAIL (15c)", 0, "#7c3aed"),
        ("GOLD RESERVE (15c)", 126, "#d97706"),
    ]
    for lbl, dx, dcol in drinks_menu:
        btn(lbl, dx, 38, 116, 24, dcol, _bar_order_drink, 7, "#fef08a")

    draw_bevel_panel(0, -42, 386, 68, "#0f172a", "#334155", "#020617", "#38bdf8", lw=1)
    q = state.get("active_quest")
    q_txt = f"QUEST: {q['desc']} ({q['prog']}/{q['goal']}) -> +{q['reward']}c" if q else "NO ACTIVE QUEST — Talk to a Passerby at the Bar!"
    put(q_txt, 0, -24, "#34d399" if q else "#94a3b8", 7)
    put(msg[:58], 0, -46, "#fef08a", 7)
    if len(msg) > 58:
        put(msg[58:116], 0, -62, "#fef08a", 7)

    btn("TIP EVA (25c)", -126, -106, 116, 30, "#be185d", _bar_tip_dealer, 8, "#fef08a")
    btn("PASSERBY", 0, -106, 116, 30, "#0284c7", _bar_passerby, 8)
    btn("VAULT SAFE", 126, -106, 116, 30, "#d97706", lambda: open_vault_safe(), 8)
    btn("BACK TO CASINO FLOOR", 0, -154, 240, 30, "#475569", lambda: home(), 9)
    end_frame()

WHEEL_PRIZES = [50, 75, 100, 150, 200, 250, 350, 500]
WHEEL_COLS = ["#2563eb", "#059669", "#d97706", "#7c3aed", "#0284c7", "#16a34a", "#be185d", "#dc2626"]

def open_wheel(msg="Spin the VIP Bonus Wheel for free coins!"):
    if state["busy"]:
        return
    top_bar("VIP BONUS WHEEL")
    draw_bevel_panel(0, 6, 376, 198, "#0f172a", "#334155", "#020617", "#fbbf24", lw=2)
    for idx, (prize, col) in enumerate(zip(WHEEL_PRIZES, WHEEL_COLS)):
        ang = math.radians(idx * 45 - 90)
        wx = math.cos(ang) * 116
        wy = math.sin(ang) * 66 + 6
        draw_bevel_panel(wx, wy, 68, 28, col, "#fef08a", "#020617", "#fbbf24", lw=1)
        put(f"+{prize}", wx, wy - 6, "white", 8)
    put("\u25bc", 0, 88, "#fef08a", 14)
    put(msg, 0, -112, "#6ee7b7", 9)
    btn("SPIN FREE", -96, -158, 156, 32, "#16a34a", spin_wheel, 10, enabled=state.get("wheel_ready", False))
    btn("CASINO FLOOR", 96, -158, 156, 32, "#475569", lambda: home(), 10)
    end_frame()

def spin_wheel():
    if state["busy"] or not state.get("wheel_ready", False):
        return
    state["wheel_ready"] = False
    state["rounds_played"] = 0
    unlock_achievement("wheel_spin")
    win_idx = random.randrange(len(WHEEL_PRIZES))
    total_ticks = 16 + win_idx

    def step(i):
        cur = i % len(WHEEL_PRIZES)
        top_bar("VIP BONUS WHEEL")
        draw_bevel_panel(0, 6, 376, 198, "#0f172a", "#334155", "#020617", "#fbbf24", lw=2)
        for idx, (prize, col) in enumerate(zip(WHEEL_PRIZES, WHEEL_COLS)):
            ang = math.radians(idx * 45 - 90)
            wx = math.cos(ang) * 116
            wy = math.sin(ang) * 66 + 6
            hi = (idx == cur)
            draw_bevel_panel(
                wx, wy, 74 if hi else 68, 32 if hi else 28,
                "#fbbf24" if hi else col, "#fef08a", "#020617",
                "white" if hi else "#fbbf24", lw=2 if hi else 1
            )
            put(f"+{prize}", wx, wy - 6, "#020617" if hi else "white", 9 if hi else 8)
        put(f"LANDING ON: +{WHEEL_PRIZES[cur]}...", 0, -112, "#fbbf24", 10)
        if i % 2 == 0:
            play_sfx("click")

    def finish():
        prize = WHEEL_PRIZES[win_idx]
        state["coins"] += prize
        state["best"] = max(state["best"], state["coins"])
        state["pending_win_fx"] = prize if state.get("fx_on", True) else 0
        if prize == 500:
            unlock_achievement("lucky_wheel_500")
            play_sfx("jackpot")
        else:
            play_sfx("win")
        check_all_achievements()
        save_state()
        open_wheel(f"WHEEL JACKPOT! Won +{prize} VIP Coins!")

    run_anim(total_ticks + 1, 55, step, finish)
# --- BLACK MARKET RELIC SHOP, VAULT SAFE, STATS & TROPHY CASE ---
def buy_relic(key):
    if state["busy"] or key not in RELICS:
        return
    name, cost, _ = RELICS[key]
    if key in state.get("charms", []):
        open_relic_shop(f"{name} is already active!")
        return
    if state["coins"] < cost:
        open_relic_shop(f"Need {cost:,}c for {name}!")
        return
    state["coins"] -= cost
    state["charms"].append(key)
    check_all_achievements()
    save_state()
    play_sfx("secret")
    open_relic_shop(f"Equipped {name}!")

def open_relic_shop(msg="Passive relics stack with every win!"):
    if state["busy"]:
        return
    top_bar("BLACK MARKET RELIC SHOP")
    draw_bevel_panel(0, -4, 384, 240, "#0f172a", "#334155", "#020617", "#a855f7", lw=2)
    for idx, k in enumerate(RELICS.keys()):
        name, cost, desc = RELICS[k]
        owned = k in state.get("charms", [])
        ry = 86 - idx * 36
        put(f"{name}: {desc}", -56, ry - 5, "#fef08a" if owned else "#cbd5e1", 7)
        btn(
            "OWNED" if owned else f"{cost}c",
            138, ry, 82, 26,
            "#059669" if owned else "#7c3aed",
            None if owned else (lambda rk=k: buy_relic(rk)),
            8, enabled=not owned
        )
    put(msg, 0, -138, "#6ee7b7", 8)
    btn("CASINO FLOOR", 0, -172, 180, 28, "#475569", lambda: home(), 9)
    end_frame()

safe_dials = [0, 0, 0]
SAFE_CODE = (7, 2, 9)

def _nudge_dial(idx, delta):
    if state["busy"]:
        return
    safe_dials[idx] = (safe_dials[idx] + delta) % 10
    play_sfx("click")
    open_vault_safe()

def _crack_safe():
    if state["busy"] or state.get("safe_cracked"):
        return
    if tuple(safe_dials) == SAFE_CODE:
        state["safe_cracked"] = True
        state["coins"] += 1000
        state["best"] = max(state["best"], state["coins"])
        state["pending_win_fx"] = 1000 if state.get("fx_on", True) else 0
        unlock_achievement("safe_cracked")
        check_all_achievements()
        save_state()
        play_sfx("jackpot")
        open_vault_safe("VAULT OPENED! +1,000 COINS CLAIMED!")
    else:
        hints = [
            f"D{i + 1}:LOCKED" if safe_dials[i] == SAFE_CODE[i]
            else (f"D{i + 1}:HIGHER" if safe_dials[i] < SAFE_CODE[i] else f"D{i + 1}:LOWER")
            for i in range(3)
        ]
        play_sfx("boom")
        open_vault_safe(" | ".join(hints))

def open_vault_safe(msg="Crack the 3-dial combo for +1,000 coins!"):
    if state["busy"]:
        return
    top_bar("QUANTUM VAULT SAFE")
    draw_bevel_panel(0, 6, 376, 196, "#0f172a", "#334155", "#020617", "#fbbf24", lw=2)
    put("CLUE: 1st = Lucky 7 | 2nd = Even Prime | 3rd = Highest Digit", 0, 78, "#94a3b8", 7)
    for i in range(3):
        dx = -96 + i * 96
        btn("\u25b2", dx, 42, 54, 22, "#334155", lambda idx=i: _nudge_dial(idx, 1), 8)
        draw_bevel_panel(dx, 4, 62, 42, "#1e293b", "#60a5fa", "#020617", "#fbbf24", lw=2)
        put(str(safe_dials[i]), dx, -7, "#fef08a", 18)
        btn("\u25bc", dx, -34, 54, 22, "#334155", lambda idx=i: _nudge_dial(idx, -1), 8)
    put(msg, 0, -76, "#34d399" if state.get("safe_cracked") else "#fbbf24", 8)
    cracked = state.get("safe_cracked", False)
    btn("OPENED (+1,000c)" if cracked else "TRY COMBO", -86, -158, 176, 32, "#059669", _crack_safe, 9, enabled=not cracked)
    btn("CASINO FLOOR", 106, -158, 150, 32, "#475569", lambda: home(), 9)
    end_frame()

def _toggle_sfx():
    state["sfx_on"] = not state.get("sfx_on", True)
    save_state()
    if state["sfx_on"]:
        play_sfx("click")
    open_stats()

def _toggle_fx():
    state["fx_on"] = not state.get("fx_on", True)
    save_state()
    play_sfx("click")
    open_stats()

def _reset_save():
    if state["busy"]:
        return
    try:
        if os.path.exists(SAVE_FILE):
            os.remove(SAVE_FILE)
    except Exception:
        pass
    _web_storage_set("quantum_casino_v4_save", "")
    fresh = load_state()
    state.update(fresh)
    state["bet"] = 10
    state["toast"] = "SAVE DATA RESET TO FRESH 100c!"
    state["toast_frames"] = 2
    play_sfx("boom")
    home("Fresh VIP account initialized!")

def open_stats():
    if state["busy"]:
        return
    unlock_achievement("stat_nerd")
    top_bar("CAREER STATS & SETTINGS")
    draw_bevel_panel(0, 8, 384, 214, "#0f172a", "#334155", "#020617", "#38bdf8", lw=2)
    total_games = state["wins"] + state["losses"]
    win_rate = f"{(state['wins'] / total_games * 100):.1f}%" if total_games > 0 else "0.0%"
    fav = state.get("dealer_fav", 10)
    fav_bonus = "+15%" if fav >= 100 else ("+5%" if fav >= 50 else "0%")
    rows = [
        ("GAMERTAG:", state["player_name"], "PEAK BANKROLL:", f"{state['best']:,}c"),
        ("TOTAL WINS:", f"{state['wins']:,}", "WIN RATE:", win_rate),
        ("BIGGEST HIT:", f"{state['biggest_win']:,}c", "TOTAL WAGERED:", f"{state['total_wagered']:,}c"),
        ("DEALER FAVOR:", f"{fav}% ({fav_bonus})", "RELICS OWNED:", f"{len(state.get('charms', []))}/{len(RELICS)}"),
        ("QUESTS DONE:", f"{state.get('quests_completed', 0)}", "TROPHIES:", f"{len(state['unlocked'])}/{len(ACHIEVEMENTS)}"),
    ]
    for idx, (k1, v1, k2, v2) in enumerate(rows):
        ry = 86 - idx * 34
        put(k1, -138, ry, "#94a3b8", 7)
        put(v1, -54, ry, "#fef08a", 8)
        put(k2, 46, ry, "#94a3b8", 7)
        put(v2, 138, ry, "#34d399", 8)

    sfx_lbl = "SFX: ON" if state.get("sfx_on", True) else "SFX: OFF"
    fx_lbl = "FX: ON" if state.get("fx_on", True) else "FX: OFF"
    btn(sfx_lbl, -130, -124, 110, 28, "#059669" if state.get("sfx_on", True) else "#475569", _toggle_sfx, 8)
    btn(fx_lbl, -10, -124, 106, 28, "#2563eb" if state.get("fx_on", True) else "#475569", _toggle_fx, 8)
    btn("RESET SAVE", 118, -124, 126, 28, "#dc2626", _reset_save, 8)
    btn("TROPHIES", -96, -166, 156, 30, "#d97706", open_achievements, 9)
    btn("CASINO FLOOR", 96, -166, 156, 30, "#475569", lambda: home(), 9)
    end_frame()

def _trophy_page_shift(delta):
    keys = list(ACHIEVEMENTS.keys())
    per_page = 6
    max_page = max(0, (len(keys) - 1) // per_page)
    state["trophy_page"] = (state.get("trophy_page", 0) + delta) % (max_page + 1)
    play_sfx("click")
    open_achievements()

def open_achievements():
    if state["busy"]:
        return
    keys = list(ACHIEVEMENTS.keys())
    per_page = 6
    max_page = max(0, (len(keys) - 1) // per_page)
    page = min(state.get("trophy_page", 0), max_page)
    state["trophy_page"] = page
    unlocked_set = set(state.get("unlocked", []))
    top_bar(f"TROPHY CASE ({len(unlocked_set)}/{len(keys)}) \u2022 P.{page + 1}/{max_page + 1}")
    draw_bevel_panel(0, -2, 384, 246, "#0f172a", "#334155", "#020617", "#fbbf24", lw=2)
    for idx, k in enumerate(keys[page * per_page : (page + 1) * per_page]):
        title, desc = ACHIEVEMENTS[k]
        got = k in unlocked_set
        ry = 90 - idx * 36
        put(f"{'\u2605' if got else '\u25cb'} {title}", -114, ry, "#fbbf24" if got else "#64748b", 8)
        put(desc[:42], 62, ry, "#e2e8f0" if got else "#475569", 7, shadow=False)
    btn("\u25c0 PREV", -126, -164, 108, 30, "#2563eb", lambda: _trophy_page_shift(-1), 8)
    btn("CASINO FLOOR", 0, -164, 126, 30, "#475569", lambda: home(), 9)
    btn("NEXT \u25b6", 126, -164, 108, 30, "#2563eb", lambda: _trophy_page_shift(1), 8)
    end_frame()
# --- GRAND VEGAS MAIN CASINO FLOOR ---
def reload_coins():
    if state["busy"] or state["coins"] >= 10:
        return
    state["coins"] = 100
    state["bet"] = 10
    unlock_achievement("reloader")
    save_state()
    play_sfx("win")
    home("House credit approved! +100 Reload Coins!")

def home(msg=None):
    if state["busy"]:
        return
    bj["on"] = crash["on"] = mines["on"] = balloon["on"] = False
    state["current_game"] = "Casino Floor"
    if 0 < state["coins"] < state["bet"]:
        state["bet"] = state["coins"]
    elif state["coins"] >= 10 and state["bet"] <= 0:
        state["bet"] = 10

    sync_multiplayer("On Casino Floor")
    begin_frame()
    put("\u2660 QUANTUM CASINO 4.0 \u2665", 0, 191, "#fef08a", 12)

    ev = state.get("floor_event", "NORMAL FLOOR")
    ev_col = "#34d399" if ev != "NORMAL FLOOR" else "#38bdf8"
    live_cnt = max(1, len(mp_state["players"]))
    put(f"ROOM #{mp_state['room']} ({live_cnt} LIVE)  \u2022  {ev}", 0, 128, ev_col, 7)

    # 8 Games (2 Clean Rows)
    btn("SLOTS", -142, 92, 86, 32, "#dc2626", lambda: open_slots(), 8, "#fbbf24")
    btn("ROULETTE", -48, 92, 86, 32, "#059669", lambda: open_roulette(), 8, "#fbbf24")
    btn("BLACKJACK", 48, 92, 86, 32, "#2563eb", lambda: open_bj(), 8, "#fbbf24")
    btn("CRASH", 142, 92, 86, 32, "#d97706", lambda: open_crash(), 8, "#fbbf24")

    btn("MINES", -142, 52, 86, 32, "#7c3aed", lambda: open_mines(), 8, "#fbbf24")
    btn("DICE 7", -48, 52, 86, 32, "#0d9488", lambda: open_dice(), 8, "#fbbf24")
    btn("HI-LO", 48, 52, 86, 32, "#be185d", lambda: open_hilo(), 8, "#fbbf24")
    btn("BALLOON", 142, 52, 86, 32, "#0284c7", lambda: open_balloon(), 8, "#fbbf24")

    # VIP Bar, Multiplayer Lobby, Wheel & Relics Row
    btn("VIP BAR", -142, 8, 86, 34, "#be185d", lambda: open_bar(), 8, "#fef08a")
    btn("MP LOBBY", -48, 8, 86, 34, "#0369a1", open_multiplayer, 8, "#fef08a")
    btn("VIP WHEEL", 48, 8, 86, 34, "#16a34a" if state.get("wheel_ready") else "#334155", lambda: open_wheel(), 8, "#fef08a")
    btn("RELICS", 142, 8, 86, 34, "#7c3aed", lambda: open_relic_shop(), 8, "#fef08a")

    # Real-Player Ticker & Pit Boss Panel
    draw_bevel_panel(0, -56, 390, 74, "#0f172a", "#334155", "#020617", "#38bdf8", lw=1)
    players_list = sorted(mp_state["players"].values(), key=lambda p: p.get("coins", 0), reverse=True)
    top_p = players_list[0] if players_list else {"name": state["player_name"], "coins": state["coins"], "status": "Online"}
    last_sender, last_chat, last_col = mp_state["chat_log"][-1]
    put(f"ROOM LEADER: {top_p['name']} ({top_p['coins']:,}c \u2022 {top_p['status'][:20]})", 0, -36, "#fbbf24", 7)
    put(f"[{last_sender}]: {last_chat}", 0, -56, last_col, 7, shadow=False)
    banner = msg if msg else state.get("pit_msg", "PIT BOSS: 'Place your bets!'")
    put(banner[:56], 0, -76, "#fef08a", 7)

    # Bottom Utility & Reload Bar
    btn("TOP 10", -142, -116, 86, 28, "#b45309", open_world_leaderboard, 8)
    btn("TROPHIES", -48, -116, 86, 28, "#d97706", open_achievements, 8)
    btn("VAULT", 48, -116, 86, 28, "#78350f", lambda: open_vault_safe(), 8)
    btn("STATS", 142, -116, 86, 28, "#334155", open_stats, 8)

    if state["coins"] < 10:
        btn("LOW COINS? RELOAD +100", 0, -158, 250, 30, "#16a34a", reload_coins, 9, "#fef08a")
    else:
        put("[SPACE] Action  \u2022  [S] Cash/Stand  \u2022  [D] Double/Pump", 0, -162, "#94a3b8", 7)

    end_frame()

# --- GAME 1: QUANTUM 777 SLOTS ---
SLOT_SYMS = ["777", "GEM", "BAR", "BELL", "STAR", "CHERRY"]
SLOT_WEIGHTS = [1, 2, 3, 4, 5, 6]
SLOT_COLS = {
    "777": "#f43f5e", "GEM": "#38bdf8", "BAR": "#fbbf24",
    "BELL": "#facc15", "STAR": "#a855f7", "CHERRY": "#ef4444",
}
slot_reels = ["777", "GEM", "777"]

def _draw_slot_cabinet(reels, msg, msg_col="#fef08a"):
    top_bar("QUANTUM 777 SLOTS", show_bets=True, refresh_fn=open_slots)
    draw_bevel_panel(0, 26, 366, 152, "#0f172a", "#334155", "#020617", "#fbbf24", lw=2)
    put("777=15x  |  GEM=8x  |  3-OF-A-KIND=4x  |  PAIR=1.5x", 0, 82, "#94a3b8", 7)
    for idx, sym in enumerate(reels):
        rx = -104 + idx * 104
        scol = SLOT_COLS.get(sym, "#fef08a")
        draw_bevel_panel(rx, 24, 88, 72, "#1e293b", "#64748b", "#020617", scol, lw=2)
        put(sym, rx, 14, scol, 14 if len(sym) <= 3 else 11)
    put(msg, 0, -34, msg_col, 9)
    can_spin = state["coins"] >= state["bet"] and state["bet"] > 0
    btn(f"SPIN ({state['bet']}c)", -86, -112, 176, 34, "#dc2626", spin_slots, 10, "#fef08a", enabled=can_spin)
    btn("CASINO FLOOR", 106, -112, 146, 34, "#475569", lambda: home(), 9)
    state["space_fn"] = spin_slots if can_spin else None
    end_frame()

def open_slots(msg="Pull the lever or press [SPACE] to spin!"):
    if state["busy"]:
        return
    state["current_game"] = "Slots"
    _draw_slot_cabinet(slot_reels, msg)

def spin_slots():
    if state["busy"]:
        return
    wager = state["bet"]
    if not try_wager(wager):
        open_slots("Not enough coins for that wager!")
        return
    final = random.choices(SLOT_SYMS, weights=SLOT_WEIGHTS, k=3)

    def step(i):
        cur = [
            final[0] if i >= 6 else random.choice(SLOT_SYMS),
            final[1] if i >= 10 else random.choice(SLOT_SYMS),
            final[2] if i >= 14 else random.choice(SLOT_SYMS),
        ]
        _draw_slot_cabinet(cur, "SPINNING REELS...", "#38bdf8")
        if i % 2 == 0:
            play_sfx("click")

    def finish():
        global slot_reels
        slot_reels = final
        a, b, c = final
        if a == b == c:
            mult = 15 if a == "777" else (8 if a == "GEM" else 4)
            won = record_win(wager, mult)
            _draw_slot_cabinet(final, f"TRIPLE {a}! WON +{won:,} COINS ({mult}x)!", "#34d399")
        elif a == b or b == c or a == c:
            won = record_win(wager, 1.5)
            _draw_slot_cabinet(final, f"NICE PAIR! WON +{won:,} COINS (1.5x)!", "#6ee7b7")
        else:
            record_loss(wager)
            _draw_slot_cabinet(final, "No match this spin. Try again!", "#f87171")

    run_anim(15, 45, step, finish)

# --- GAME 2: EUROPEAN NEON ROULETTE ---
RED_NUMS = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
roul_last = (0, "GREEN")

def _roul_color(num):
    if num == 0:
        return "GREEN", "#059669"
    if num in RED_NUMS:
        return "RED", "#dc2626"
    return "BLACK", "#1e293b"

def _draw_roulette_table(num, cname, hex_col, msg, msg_col="#fef08a"):
    top_bar("EUROPEAN NEON ROULETTE", show_bets=True, refresh_fn=open_roulette)
    draw_bevel_panel(0, 30, 366, 148, "#0f172a", "#334155", "#020617", "#fbbf24", lw=2)
    put("RED / BLACK = 2x   |   GREEN 0 = 14x JACKPOT", 0, 84, "#94a3b8", 7)
    draw_bevel_panel(0, 34, 114, 58, hex_col, "#fef08a", "#020617", "#fbbf24", lw=2)
    put(f"{num} \u2022 {cname}", 0, 26, "white", 13)
    put(msg, 0, -28, msg_col, 9)
    can_bet = state["coins"] >= state["bet"] and state["bet"] > 0
    btn("RED (2x)", -126, -112, 108, 34, "#dc2626", lambda: spin_roulette("RED"), 9, enabled=can_bet)
    btn("GREEN 0 (14x)", 0, -112, 118, 34, "#059669", lambda: spin_roulette("GREEN"), 8, "#fef08a", enabled=can_bet)
    btn("BLACK (2x)", 126, -112, 108, 34, "#1e293b", lambda: spin_roulette("BLACK"), 9, enabled=can_bet)
    btn("FLOOR", 156, 191, 68, 22, "#475569", lambda: home(), 7)
    end_frame()

def open_roulette(msg="Pick Red, Black, or Green 0!"):
    if state["busy"]:
        return
    state["current_game"] = "Roulette"
    num, cname = roul_last
    _, hex_col = _roul_color(num)
    _draw_roulette_table(num, cname, hex_col, msg)

def spin_roulette(choice):
    if state["busy"]:
        return
    wager = state["bet"]
    if not try_wager(wager):
        open_roulette("Not enough coins for that wager!")
        return
    final_num = random.randint(0, 36)

    def step(i):
        n = random.randint(0, 36)
        cn, hc = _roul_color(n)
        _draw_roulette_table(n, cn, hc, f"BALL SPINNING... BET: {choice}", "#38bdf8")
        if i % 2 == 0:
            play_sfx("click")

    def finish():
        global roul_last
        cn, hc = _roul_color(final_num)
        roul_last = (final_num, cn)
        if cn == choice:
            mult = 14 if choice == "GREEN" else 2
            won = record_win(wager, mult)
            _draw_roulette_table(final_num, cn, hc, f"LANDED {final_num} {cn}! WON +{won:,}c!", "#34d399")
        else:
            record_loss(wager)
            _draw_roulette_table(final_num, cn, hc, f"Landed {final_num} {cn}. House wins!", "#f87171")

    run_anim(14, 48, step, finish)
# --- GAME 3: VIP VEGAS BLACKJACK ---
SUITS = ["\u2660", "\u2665", "\u2666", "\u2663"]

def _bj_draw_card():
    return (random.randint(2, 14), random.choice(SUITS))

def _bj_score(hand):
    total = 0
    aces = 0
    for val, _ in hand:
        if 11 <= val <= 13:
            total += 10
        elif val == 14:
            total += 11
            aces += 1
        else:
            total += val
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    return total

def open_bj(msg="Deal a hand! [SPACE]=Deal/Hit  [S]=Stand  [D]=Double"):
    if state["busy"]:
        return
    state["current_game"] = "Blackjack"
    top_bar("VIP VEGAS BLACKJACK", show_bets=not bj["on"], refresh_fn=open_bj)

    d_score = "?" if bj["on"] else (_bj_score(bj["d"]) if bj["d"] else 0)
    put(f"DEALER HAND: {d_score}", 0, 114, "#94a3b8", 8)
    for idx, (val, suit) in enumerate(bj["d"]):
        draw_card(-60 + idx * 54, 72, val, suit, hidden=(bj["on"] and idx == 1))

    p_score = _bj_score(bj["p"]) if bj["p"] else 0
    put(f"YOUR HAND: {p_score}", 0, 16, "#38bdf8", 8)
    for idx, (val, suit) in enumerate(bj["p"]):
        draw_card(-80 + idx * 50, -26, val, suit, hidden=False)

    put(msg, 0, -78, "#fef08a", 8)

    if bj["on"]:
        can_dbl = len(bj["p"]) == 2 and state["coins"] >= bj["bet"]
        btn("HIT [SPACE]", -118, -118, 106, 32, "#059669", bj_hit, 8)
        btn("STAND [S]", 0, -118, 106, 32, "#dc2626", bj_stand, 8)
        btn("DOUBLE [D]", 118, -118, 106, 32, "#d97706", bj_double, 8, enabled=can_dbl)
        state["space_fn"] = bj_hit
        state["s_fn"] = bj_stand
        state["d_fn"] = bj_double if can_dbl else None
    else:
        can_deal = state["coins"] >= state["bet"] and state["bet"] > 0
        btn(f"DEAL ({state['bet']}c)", -86, -118, 176, 32, "#2563eb", bj_deal, 9, "#fef08a", enabled=can_deal)
        btn("CASINO FLOOR", 106, -118, 146, 32, "#475569", lambda: home(), 9)
        state["space_fn"] = bj_deal if can_deal else None

    end_frame()

def bj_deal():
    if state["busy"] or bj["on"]:
        return
    wager = state["bet"]
    if not try_wager(wager):
        open_bj("Not enough coins to deal!")
        return
    bj["bet"] = wager
    bj["p"] = [_bj_draw_card(), _bj_draw_card()]
    bj["d"] = [_bj_draw_card(), _bj_draw_card()]
    bj["on"] = True
    play_sfx("click")
    if _bj_score(bj["p"]) == 21:
        bj["on"] = False
        won = record_win(wager, 2.5)
        open_bj(f"NATURAL BLACKJACK 21! WON +{won:,}c (2.5x)!")
    else:
        open_bj("Hit, Stand, or Double Down!")

def bj_hit():
    if state["busy"] or not bj["on"]:
        return
    bj["p"].append(_bj_draw_card())
    play_sfx("click")
    ps = _bj_score(bj["p"])
    if ps > 21:
        bj["on"] = False
        record_loss(bj["bet"])
        open_bj(f"BUSTED WITH {ps}! Dealer wins.")
    elif len(bj["p"]) >= 5:
        bj["on"] = False
        won = record_win(bj["bet"], 2.5)
        open_bj(f"5-CARD CHARLIE! AUTOMATIC WIN +{won:,}c!")
    elif ps == 21:
        bj_stand()
    else:
        open_bj(f"Drew a card -> {ps}. Hit or Stand?")

def bj_double():
    if state["busy"] or not bj["on"] or len(bj["p"]) != 2:
        return
    extra = bj["bet"]
    if not try_wager(extra):
        open_bj("Not enough coins to Double Down!")
        return
    bj["bet"] += extra
    bj["p"].append(_bj_draw_card())
    play_sfx("click")
    ps = _bj_score(bj["p"])
    if ps > 21:
        bj["on"] = False
        record_loss(bj["bet"])
        open_bj(f"DOUBLED & BUSTED ({ps})! Dealer wins.")
    else:
        bj_stand()

def bj_stand():
    if state["busy"] or not bj["on"]:
        return
    bj["on"] = False
    while _bj_score(bj["d"]) < 17:
        bj["d"].append(_bj_draw_card())
    ps = _bj_score(bj["p"])
    ds = _bj_score(bj["d"])
    wager = bj["bet"]
    if ds > 21 or ps > ds:
        won = record_win(wager, 2)
        open_bj(f"YOU {ps} vs DEALER {ds} \u2014 WON +{won:,}c!")
    elif ps == ds:
        state["coins"] += wager
        save_state()
        play_sfx("click")
        open_bj(f"PUSH ({ps} vs {ds}) \u2014 Wager refunded!")
    else:
        record_loss(wager)
        open_bj(f"DEALER WINS ({ds} vs {ps}).")

# --- GAME 4: QUANTUM ROCKET CRASH ---
def open_crash(msg="Launch the rocket and Cash Out before it explodes!"):
    if state["busy"]:
        return
    state["current_game"] = "Crash"
    top_bar("QUANTUM ROCKET CRASH", show_bets=not crash["on"], refresh_fn=open_crash)
    draw_bevel_panel(0, 26, 366, 152, "#0f172a", "#334155", "#020617", "#f59e0b", lw=2)
    m = crash["mult"]
    m_col = "#ef4444" if crash["crashed"] else ("#34d399" if crash["on"] else "#fbbf24")
    put(f"{m:.2f}x", 0, 34, m_col, 24)
    prog = min(1.0, (m - 1.0) / 9.0)
    put("\U0001f4a5 BOOM!" if crash["crashed"] else "\U0001f680", -130 + prog * 260, -12 + prog * 58, "#fef08a", 14)
    put(msg, 0, -36, "#fef08a", 8)

    if crash["on"]:
        payout_preview = int(round(crash["bet"] * m))
        btn(f"CASH OUT ({payout_preview:,}c)", 0, -112, 240, 36, "#16a34a", cashout_crash, 10, "#fef08a")
        state["space_fn"] = cashout_crash
        state["s_fn"] = cashout_crash
    else:
        can_launch = state["coins"] >= state["bet"] and state["bet"] > 0
        btn(f"LAUNCH ({state['bet']}c)", -86, -112, 176, 34, "#d97706", start_crash, 10, "#fef08a", enabled=can_launch)
        btn("CASINO FLOOR", 106, -112, 146, 34, "#475569", lambda: home(), 9)
        state["space_fn"] = start_crash if can_launch else None
    end_frame()

def start_crash():
    if state["busy"] or crash["on"]:
        return
    wager = state["bet"]
    if not try_wager(wager):
        open_crash("Not enough coins to launch!")
        return
    r = random.random()
    if r < 0.12:
        target = round(random.uniform(1.02, 1.25), 2)
    elif r < 0.65:
        target = round(random.uniform(1.30, 3.20), 2)
    elif r < 0.90:
        target = round(random.uniform(3.25, 7.50), 2)
    else:
        target = round(random.uniform(7.55, 15.00), 2)

    crash["on"] = True
    crash["crashed"] = False
    crash["mult"] = 1.00
    crash["target"] = target
    crash["bet"] = wager
    play_sfx("click")
    open_crash("ROCKET ASCENDING! Press [SPACE] or [S] to Cash Out!")
    screen.ontimer(_tick_crash, 120)

def _tick_crash():
    if not crash["on"]:
        return
    crash["mult"] = round(crash["mult"] + 0.08 + (crash["mult"] - 1.0) * 0.04, 2)
    if crash["mult"] >= crash["target"]:
        crash["mult"] = crash["target"]
        crash["on"] = False
        crash["crashed"] = True
        record_loss(crash["bet"])
        play_sfx("boom")
        open_crash(f"ROCKET CRASHED AT {crash['target']:.2f}x! Lost {crash['bet']}c.")
    else:
        open_crash("CLIMBING FAST! Cash out before explosion!")
        screen.ontimer(_tick_crash, 110)

def cashout_crash():
    if not crash["on"]:
        return
    crash["on"] = False
    m = crash["mult"]
    if m >= 5.0:
        unlock_achievement("crash_5x")
    if m >= 10.0:
        unlock_achievement("crash_10x")
    won = record_win(crash["bet"], m)
    open_crash(f"CASHED OUT AT {m:.2f}x! WON +{won:,} COINS!")
# --- GAME 5: QUANTUM MINES (4x4 GRID) ---
def _mines_mult(safe_count):
    if safe_count <= 0:
        return 1.0
    mult = 1.0
    for k in range(safe_count):
        mult *= (16 - k) / (12 - k)
    return round(mult * 0.96, 2)

def open_mines(msg="Uncover safe Gems and Cash Out before hitting a Bomb!"):
    if state["busy"]:
        return
    state["current_game"] = "Mines"
    top_bar("QUANTUM MINES (4x4)", show_bets=not mines["on"], refresh_fn=open_mines)
    safe_found = len(mines["revealed"])
    cur_m = _mines_mult(safe_found)
    put(f"GEMS FOUND: {safe_found}/12   |   CURRENT MULTIPLIER: {cur_m:.2f}x", 0, 118, "#38bdf8", 8)

    for idx in range(16):
        r, c = divmod(idx, 4)
        gx = -108 + c * 72
        gy = 82 - r * 38
        revealed = idx in mines["revealed"]
        is_bomb = (idx in mines["grid"])
        if revealed:
            btn("\u2666 GEM", gx, gy, 64, 32, "#059669", None, 8, "#fef08a", enabled=False)
        elif not mines["on"] and mines["grid"] and is_bomb:
            btn("\U0001f4a3", gx, gy, 64, 32, "#dc2626", None, 9, "#fef08a", enabled=False)
        else:
            btn("?", gx, gy, 64, 32, "#1e293b", lambda i=idx: pick_mine(i), 9, "#475569", enabled=mines["on"])

    put(msg, 0, -76, "#fef08a", 8)
    if mines["on"]:
        can_cash = safe_found > 0
        cash_val = int(round(mines["bet"] * cur_m))
        btn(f"CASH OUT ({cash_val:,}c)", 0, -118, 236, 34, "#16a34a", cashout_mines, 9, "#fef08a", enabled=can_cash)
        state["space_fn"] = cashout_mines if can_cash else None
        state["s_fn"] = cashout_mines if can_cash else None
    else:
        can_start = state["coins"] >= state["bet"] and state["bet"] > 0
        btn(f"START ({state['bet']}c)", -86, -118, 176, 34, "#7c3aed", start_mines, 9, "#fef08a", enabled=can_start)
        btn("CASINO FLOOR", 106, -118, 146, 34, "#475569", lambda: home(), 9)
        state["space_fn"] = start_mines if can_start else None
    end_frame()

def start_mines():
    if state["busy"] or mines["on"]:
        return
    wager = state["bet"]
    if not try_wager(wager):
        open_mines("Not enough coins to start Mines!")
        return
    mines["on"] = True
    mines["bet"] = wager
    mines["revealed"] = set()
    mines["grid"] = set(random.sample(range(16), mines["bombs"]))
    play_sfx("click")
    open_mines("Pick any '?' tile! 4 Bombs hidden on the board.")

def pick_mine(idx):
    if state["busy"] or not mines["on"] or idx in mines["revealed"]:
        return
    if idx in mines["grid"]:
        mines["on"] = False
        record_loss(mines["bet"])
        play_sfx("boom")
        open_mines(f"BOOM! Hit a hidden Bomb! Lost {mines['bet']}c.")
        return
    mines["revealed"].add(idx)
    safe_found = len(mines["revealed"])
    if safe_found >= 8:
        unlock_achievement("mines_8")
    if safe_found >= 12:
        cashout_mines()
    else:
        play_sfx("win")
        open_mines(f"SAFE GEM #{safe_found}! Multiplier now {_mines_mult(safe_found):.2f}x!")

def cashout_mines():
    if not mines["on"] or len(mines["revealed"]) == 0:
        return
    mines["on"] = False
    m = _mines_mult(len(mines["revealed"]))
    won = record_win(mines["bet"], m)
    open_mines(f"ESCAPED WITH {len(mines['revealed'])} GEMS ({m:.2f}x)! +{won:,}c!")

# --- GAME 6: LUCKY DICE 7 ---
dice_last = (3, 4)

def _draw_die(x, y, val):
    draw_bevel_panel(x, y, 56, 56, "#fffbeb", "#ffffff", "#cbd5e1", "#0f172a", lw=2)
    pips = {
        1: [(0, 0)],
        2: [(-14, 14), (14, -14)],
        3: [(-14, 14), (0, 0), (14, -14)],
        4: [(-14, 14), (14, 14), (-14, -14), (14, -14)],
        5: [(-14, 14), (14, 14), (0, 0), (-14, -14), (14, -14)],
        6: [(-14, 14), (14, 14), (-14, 0), (14, 0), (-14, -14), (14, -14)],
    }
    for px, py in pips.get(val, []):
        draw_rect(x + px, y + py, 8, 8, "#dc2626" if val in (1, 4) else "#0f172a", "#020617", lw=1)

def _draw_dice_table(d1, d2, msg, msg_col="#fef08a"):
    top_bar("LUCKY DICE 7", show_bets=True, refresh_fn=open_dice)
    draw_bevel_panel(0, 30, 366, 148, "#0f172a", "#334155", "#020617", "#2dd4bf", lw=2)
    put("UNDER 7 = 2x   |   EXACT 7 = 5x   |   OVER 7 = 2x", 0, 84, "#94a3b8", 7)
    _draw_die(-48, 34, d1)
    _draw_die(48, 34, d2)
    put(f"TOTAL: {d1 + d2}", 0, -14, "#38bdf8", 10)
    put(msg, 0, -34, msg_col, 8)
    can_bet = state["coins"] >= state["bet"] and state["bet"] > 0
    btn("UNDER 7 (2x)", -126, -112, 108, 34, "#2563eb", lambda: roll_dice("UNDER"), 8, enabled=can_bet)
    btn("EXACT 7 (5x)", 0, -112, 118, 34, "#0d9488", lambda: roll_dice("EXACT"), 8, "#fef08a", enabled=can_bet)
    btn("OVER 7 (2x)", 126, -112, 108, 34, "#7c3aed", lambda: roll_dice("OVER"), 8, enabled=can_bet)
    btn("FLOOR", 156, 191, 68, 22, "#475569", lambda: home(), 7)
    end_frame()

def open_dice(msg="Predict the 2-Dice Sum: Under 7, Exact 7, or Over 7!"):
    if state["busy"]:
        return
    state["current_game"] = "Dice 7"
    _draw_dice_table(dice_last[0], dice_last[1], msg)

def roll_dice(pick):
    if state["busy"]:
        return
    wager = state["bet"]
    if not try_wager(wager):
        open_dice("Not enough coins to roll!")
        return
    final_d1, final_d2 = random.randint(1, 6), random.randint(1, 6)

    def step(i):
        _draw_dice_table(random.randint(1, 6), random.randint(1, 6), f"ROLLING DICE... PICK: {pick}", "#38bdf8")
        if i % 2 == 0:
            play_sfx("click")

    def finish():
        global dice_last
        dice_last = (final_d1, final_d2)
        total = final_d1 + final_d2
        won_pick = (
            (pick == "UNDER" and total < 7)
            or (pick == "EXACT" and total == 7)
            or (pick == "OVER" and total > 7)
        )
        if won_pick:
            mult = 5 if pick == "EXACT" else 2
            won = record_win(wager, mult)
            _draw_dice_table(final_d1, final_d2, f"ROLLED {total}! WON +{won:,} COINS ({mult}x)!", "#34d399")
        else:
            record_loss(wager)
            _draw_dice_table(final_d1, final_d2, f"Rolled {total}. Better luck next roll!", "#f87171")

    run_anim(10, 45, step, finish)
# --- GAME 7: HIGH-LOW CARD PREDICTOR ---
def _card_label(val):
    return {11: "J", 12: "Q", 13: "K", 14: "A"}.get(val, str(val))

def _draw_hilo_table(prev_card, next_card, msg, msg_col="#fef08a"):
    top_bar("HIGH-LOW CARD PREDICTOR", show_bets=True, refresh_fn=open_hilo)
    draw_bevel_panel(0, 30, 366, 148, "#0f172a", "#334155", "#020617", "#f472b6", lw=2)
    put("LOWER = 2x   |   EXACT SAME = 6x   |   HIGHER = 2x", 0, 84, "#94a3b8", 7)

    put("CURRENT", -56, 68, "#cbd5e1", 7)
    draw_card(-56, 26, prev_card[0], prev_card[1], hidden=False)

    put("NEXT CARD", 56, 68, "#cbd5e1", 7)
    if next_card:
        draw_card(56, 26, next_card[0], next_card[1], hidden=False)
    else:
        draw_card(56, 26, 0, "", hidden=True)

    put(msg, 0, -34, msg_col, 8)

    can_bet = state["coins"] >= state["bet"] and state["bet"] > 0
    btn("LOWER (2x)", -126, -112, 108, 34, "#dc2626", lambda: play_hilo("LOW"), 8, enabled=can_bet)
    btn("SAME (6x)", 0, -112, 118, 34, "#be185d", lambda: play_hilo("SAME"), 8, "#fef08a", enabled=can_bet)
    btn("HIGHER (2x)", 126, -112, 108, 34, "#059669", lambda: play_hilo("HIGH"), 8, enabled=can_bet)
    btn("FLOOR", 156, 191, 68, 22, "#475569", lambda: home(), 7)
    end_frame()

def open_hilo(msg="Will the next card be Lower, Same, or Higher? (Ace=High)"):
    if state["busy"]:
        return
    state["current_game"] = "Hi-Lo"
    _draw_hilo_table(hilo["c"], None, msg)

def play_hilo(guess):
    if state["busy"]:
        return
    wager = state["bet"]
    if not try_wager(wager):
        open_hilo("Not enough coins to play Hi-Lo!")
        return

    cur_card = hilo["c"]
    nxt_card = (random.randint(2, 14), random.choice(SUITS))

    def step(i):
        fake = (random.randint(2, 14), random.choice(SUITS))
        _draw_hilo_table(cur_card, fake, f"DRAWING NEXT CARD... ({guess})", "#38bdf8")
        if i % 2 == 0:
            play_sfx("click")

    def finish():
        hilo["c"] = nxt_card
        v1, v2 = cur_card[0], nxt_card[0]
        won_guess = (
            (guess == "LOW" and v2 < v1)
            or (guess == "SAME" and v2 == v1)
            or (guess == "HIGH" and v2 > v1)
        )
        lbl_str = f"{_card_label(v1)} -> {_card_label(v2)}"
        if won_guess:
            mult = 6 if guess == "SAME" else 2
            won = record_win(wager, mult)
            _draw_hilo_table(cur_card, nxt_card, f"{lbl_str}: CORRECT! WON +{won:,}c ({mult}x)!", "#34d399")
        else:
            record_loss(wager)
            _draw_hilo_table(cur_card, nxt_card, f"{lbl_str}: Missed! New base card set.", "#f87171")

    run_anim(8, 45, step, finish)

# --- GAME 8: ARCADE MONEY BALLOON ---
def _balloon_mult(pumps):
    return round(1.0 + pumps * 0.25 + (pumps ** 2) * 0.03, 2)

def open_balloon(msg="Pump the Money Balloon to boost the multiplier\u2014Collect before it POPS!"):
    if state["busy"]:
        return
    state["current_game"] = "Balloon"
    top_bar("ARCADE MONEY BALLOON", show_bets=not balloon["on"], refresh_fn=open_balloon)
    draw_bevel_panel(0, 28, 366, 150, "#0f172a", "#334155", "#020617", "#38bdf8", lw=2)

    pumps = balloon["pumps"]
    mult = _balloon_mult(pumps)
    size = min(92, 36 + pumps * 5)

    if balloon["popped"]:
        put("\U0001f4a5 POP!!", 0, 34, "#ef4444", 18)
    else:
        b_col = "#f43f5e" if pumps >= 9 else ("#f59e0b" if pumps >= 5 else "#0284c7")
        draw_bevel_panel(0, 42, size, size, b_col, "#fef08a", "#020617", "#fef08a", lw=2)
        put(f"{mult:.2f}x", 0, 34, "white", 11 if pumps < 6 else 13)

    put(f"PUMPS: {pumps}   |   MULTIPLIER: {mult:.2f}x", 0, -16, "#38bdf8", 8)
    put(msg, 0, -36, "#fef08a", 8)

    if balloon["on"]:
        cash_val = int(round(balloon["bet"] * mult))
        btn("PUMP [SPACE / D]", -92, -112, 166, 34, "#0284c7", pump_balloon, 8, "#fef08a")
        btn(f"COLLECT ({cash_val:,}c) [S]", 92, -112, 166, 34, "#16a34a", cashout_balloon, 8, "#fef08a", enabled=(pumps > 0))
        state["space_fn"] = pump_balloon
        state["d_fn"] = pump_balloon
        state["s_fn"] = cashout_balloon if pumps > 0 else None
    else:
        can_start = state["coins"] >= state["bet"] and state["bet"] > 0
        btn(f"INFLATE ({state['bet']}c)", -86, -112, 176, 34, "#0284c7", start_balloon, 9, "#fef08a", enabled=can_start)
        btn("CASINO FLOOR", 106, -112, 146, 34, "#475569", lambda: home(), 9)
        state["space_fn"] = start_balloon if can_start else None

    end_frame()

def start_balloon():
    if state["busy"] or balloon["on"]:
        return
    wager = state["bet"]
    if not try_wager(wager):
        open_balloon("Not enough coins to inflate!")
        return

    balloon["on"] = True
    balloon["popped"] = False
    balloon["pumps"] = 0
    balloon["bet"] = wager
    balloon["limit"] = random.randint(3, 14)
    play_sfx("click")
    open_balloon("Balloon ready! Press [SPACE] or [D] to pump, [S] to Collect!")

def pump_balloon():
    if state["busy"] or not balloon["on"]:
        return
    balloon["pumps"] += 1
    if balloon["pumps"] >= balloon["limit"]:
        balloon["on"] = False
        balloon["popped"] = True
        record_loss(balloon["bet"])
        play_sfx("boom")
        open_balloon(f"POPPED ON PUMP #{balloon['pumps']}! Lost {balloon['bet']}c.")
        return

    if balloon["pumps"] >= 10:
        unlock_achievement("balloon_10")
    play_sfx("click")
    open_balloon(f"Pumped to {balloon['pumps']}! Now {_balloon_mult(balloon['pumps']):.2f}x \u2014 Pump or Collect?")

def cashout_balloon():
    if state["busy"] or not balloon["on"] or balloon["pumps"] <= 0:
        return
    balloon["on"] = False
    m = _balloon_mult(balloon["pumps"])
    won = record_win(balloon["bet"], m)
    open_balloon(f"COLLECTED AT {balloon['pumps']} PUMPS ({m:.2f}x)! +{won:,}c!")

# --- TOP-FIRST CLICK HANDLER, EXPANDED EASTER EGGS & AUTO SYNC LOOP ---
def on_click(x, y):
    if state["busy"]:
        return
    for x1, x2, y1, y2, fn in reversed(buttons):
        if x1 <= x <= x2 and y1 <= y <= y2:
            if fn:
                fn()
            return

def on_word_key(ch):
    if state["busy"]:
        return
    buf = (state.get("word_buf", "") + ch.lower())[-12:]
    state["word_buf"] = buf

    if buf.endswith("gold") and not state.get("gold_claimed"):
        state["gold_claimed"] = True
        state["gold_theme"] = True
        state["coins"] += 250
        state["best"] = max(state["best"], state["coins"])
        unlock_achievement("egg_gold")
        save_state()
        play_sfx("jackpot")
        home("24K GOLD THEME UNLOCKED! (+250c)")
    elif buf.endswith("lucky"):
        state["streak"] = max(state["streak"], 3)
        unlock_achievement("egg_lucky")
        save_state()
        play_sfx("secret")
        home("WHISPERED 'LUCKY': Instant 2X Fever Mode!")
    elif buf.endswith("quantum"):
        state["coins"] += 500
        state["best"] = max(state["best"], state["coins"])
        unlock_achievement("egg_quantum")
        save_state()
        play_sfx("jackpot")
        home("SPOKE 'QUANTUM': +500 Quantum Coins!")
    elif buf.endswith("disco"):
        state["disco_mode"] = not state.get("disco_mode", False)
        unlock_achievement("egg_disco")
        save_state()
        play_sfx("secret")
        home("SECRET 'DISCO': Ceiling Bulbs toggled!")
    elif buf.endswith("jackpot") and not state.get("egg_jp_used"):
        state["egg_jp_used"] = True
        state["coins"] += 333
        state["best"] = max(state["best"], state["coins"])
        unlock_achievement("secret_hunter")
        save_state()
        play_sfx("jackpot")
        home("SECRET 'JACKPOT': +333 Bonus Coins!")
    elif buf.endswith("diamond") and not state.get("egg_dia_used"):
        state["egg_dia_used"] = True
        state["coins"] += 250
        state["best"] = max(state["best"], state["coins"])
        unlock_achievement("secret_hunter")
        save_state()
        play_sfx("secret")
        home("SECRET 'DIAMOND': +250 VIP Coins!")
    elif buf.endswith("eva") and not state.get("egg_eva_used"):
        state["egg_eva_used"] = True
        state["dealer_fav"] = min(100, state.get("dealer_fav", 10) + 15)
        unlock_achievement("secret_hunter")
        save_state()
        play_sfx("secret")
        home("SECRET 'EVA': +15% Dealer Favorability!")

def _auto_mp_sync():
    try:
        if not state["busy"] and state.get("current_game") in ("Casino Floor", "Multiplayer"):
            old_last = mp_state["chat_log"][-1] if mp_state["chat_log"] else None
            old_cnt = len(mp_state["players"])
            sync_multiplayer()
            new_last = mp_state["chat_log"][-1] if mp_state["chat_log"] else None
            new_cnt = len(mp_state["players"])
            if new_last != old_last or new_cnt != old_cnt:
                if state.get("current_game") == "Multiplayer":
                    open_multiplayer()
                elif state.get("current_game") == "Casino Floor":
                    home()
    except Exception:
        pass
    screen.ontimer(_auto_mp_sync, 2500)

def _bind_controls():
    screen.onclick(on_click)
    screen.listen()

    in_active_game = lambda: (bj["on"] or crash["on"] or mines["on"] or balloon["on"])

    def _on_s():
        on_word_key("s")
        if in_active_game() and state.get("s_fn") and not state["busy"]:
            state["s_fn"]()

    def _on_d():
        on_word_key("d")
        if in_active_game() and state.get("d_fn") and not state["busy"]:
            state["d_fn"]()

    def _on_i():
        on_word_key("i")
        if not state["busy"] and not in_active_game():
            if state.get("word_buf", "").endswith("ii"):
                egg_dev_stats()

    def _on_I_upper():
        on_word_key("i")
        if not state["busy"] and not in_active_game():
            egg_dev_stats()

    screen.onkey(lambda: state["space_fn"]() if state.get("space_fn") and not state["busy"] else None, "space")
    screen.onkey(_on_s, "s")
    screen.onkey(_on_s, "S")
    screen.onkey(_on_d, "d")
    screen.onkey(_on_d, "D")
    screen.onkey(_on_i, "i")
    screen.onkey(_on_I_upper, "I")

    for digit in "0123456789":
        screen.onkey(lambda d=digit: on_secret_key(d), digit)

    for ch in "abcdefghijklmnopqrstuvwxyz":
        if ch not in ("s", "d", "i"):
            screen.onkey(lambda c=ch: on_word_key(c), ch)
            screen.onkey(lambda c=ch: on_word_key(c), ch.upper())

_bind_controls()
home()
screen.ontimer(_auto_mp_sync, 2500)
# ==============================================================================
# QUANTUM CASINO 4.0 — AUTO-FIT CRISP HD GRAPHICS & RAZOR-SHARP TEXT ADDON
# ==============================================================================
screen.setup(width=460, height=480)
_SCALE = 1.0
screen.bgcolor("#050811")



def put(txt, x, y, col="white", sz=12, shadow=True):
    px, py = x * _SCALE, y * _SCALE
    fsz = max(11, int(round(sz * _SCALE * 0.92)))
    if shadow and sz >= 10 and col not in ("#0f172a", "#020617", "#78350f"):
        pen.goto(px + 2, py - 2)
        pen.color("#020617")
        pen.write(txt, align="center", font=("Segoe UI", fsz, "bold"))
    pen.goto(px, py)
    pen.color(col)
    pen.write(txt, align="center", font=("Segoe UI", fsz, "bold"))

def draw_rect(x, y, w, h, fill, border="white", lw=1):
    cx, cy = x * _SCALE, y * _SCALE
    hw, hh = (w * _SCALE) / 2.0, (h * _SCALE) / 2.0
    pen.pensize(max(1, int(round(lw * _SCALE))))
    pen.goto(cx - hw, cy + hh)
    if fill:
        pen.color(border, fill)
        pen.begin_fill()
    else:
        pen.color(border)
    pen.pendown()
    pen.goto(cx + hw, cy + hh)
    pen.goto(cx + hw, cy - hh)
    pen.goto(cx - hw, cy - hh)
    pen.goto(cx - hw, cy + hh)
    if fill:
        pen.end_fill()
    pen.penup()
    pen.pensize(1)

def draw_bevel_panel(x, y, w, h, fill, hi_col, lo_col, border="#fbbf24", lw=2):
    draw_rect(x + 2, y - 3, w, h, "#020617", "#020617", lw=1)
    draw_rect(x, y, w, h, lo_col, border, lw=lw)
    draw_rect(x, y + h * 0.16, w - 4, h * 0.52, fill, fill, lw=1)
    cx, cy = x * _SCALE, y * _SCALE
    hw, hh = (w * _SCALE) / 2.0, (h * _SCALE) / 2.0
    pen.color(hi_col)
    pen.pensize(2)
    pen.goto(cx - hw + 6, cy + hh - 3)
    pen.pendown()
    pen.goto(cx + hw - 6, cy + hh - 3)
    pen.penup()
    pen.pensize(1)

def begin_frame():
    buttons.clear()
    pen.clear()
    state["space_fn"] = None
    state["s_fn"] = None
    state["d_fn"] = None

    gold_mode = state.get("gold_theme", False)
    felt_col = "#78350f" if gold_mode else "#064e3b"
    trim_col = "#fef08a" if gold_mode else "#fbbf24"

    # Crisp Obsidian Outer Frame + Double Gold Border + Plush Emerald/Gold Felt
    draw_rect(0, 0, 460, 480, "#050811", trim_col, lw=3)
    draw_rect(0, 0, 444, 464, "#030712", "#d97706", lw=2)
    draw_rect(0, 0, 430, 450, felt_col, trim_col, lw=2)

    # Top Royal Header Banner & Crisp Marquee Bulbs
    draw_bevel_panel(0, 196, 412, 34, "#1e1b4b", "#6366f1", "#090d16", trim_col, lw=2)
    bulb_colors = ["#f43f5e", "#38bdf8", "#34d399", "#fbbf24", "#a855f7"]
    for i in range(13):
        bx = -192 + i * 32
        b_col = random.choice(bulb_colors) if state.get("disco_mode") else ("#fef08a" if i % 2 == 0 else "#f59e0b")
        draw_rect(bx, 216, 7, 7, b_col, "#78350f", lw=1)
        draw_rect(bx, -216, 7, 7, b_col, "#78350f", lw=1)

    # Interactive Corner Card Shoe & Stacked Chips
    draw_bevel_panel(184, 132, 34, 38, "#0f172a", "#38bdf8", "#020617", "#38bdf8", lw=2)
    put("SHOE", 184, 126, "#e0f2fe", 7, shadow=False)
    buttons.append((167, 201, 113, 151, _secret_shoe_click))

    draw_chip(-184, 136, "#dc2626", "#fef08a")
    draw_chip(-184, 129, "#2563eb", "#fef08a")
    buttons.append((-198, -170, 116, 148, _secret_chip_click))

    # Crisp Felt Footer Easter Egg
    put("QUANTUM CASINO \u2022 EDITION 4.0", 0, -198, "#6ee7b7" if not gold_mode else "#fef08a", 7, shadow=False)
    buttons.append((-125, 125, -206, -188, _secret_felt_click))

    # Crisp Glass Crown HUD Bar
    rank_name, rank_col = get_vip_rank()
    draw_bevel_panel(0, 162, 396, 28, "#090d16", "#334155", "#020617", trim_col, lw=2)
    put(f"COINS: {state['coins']:,}", -128, 155, "#fbbf24", 9, shadow=False)
    put(f"\u2605 {rank_name}", 0, 155, rank_col, 8, shadow=False)
    put(f"STREAK: {state['streak']} ({fever_mult()}x)", 128, 155, "#f43f5e" if fever_mult() > 1 else "#6ee7b7", 8, shadow=False)
    buttons.append((-68, 68, 148, 176, _secret_crown_click))

def on_click(x, y):
    if state["busy"]:
        return
    lx, ly = x / _SCALE, y / _SCALE
    for x1, x2, y1, y2, fn in reversed(buttons):
        if x1 <= lx <= x2 and y1 <= ly <= y2:
            if fn:
                fn()
            return

screen.onclick(on_click)
home()

# ==============================================================================
# QUANTUM CASINO 4.0 — MIDNIGHT LUXE THEME, LAYERED AVATARS & 3 DEDICATED ROOMS
# ==============================================================================

# 1. SELF-HEALING WATCHDOG & HOVER STATE
state.setdefault("hover_xy", (9999, 9999))
state.setdefault("last_guest", "Baron Sterling")
state.setdefault("comp_claimed_round", -10)

def _auto_heal_state():
    try:
        state["coins"] = max(0, int(state.get("coins", 100)))
        state["best"] = max(state["coins"], max(100, int(state.get("best", 100))))
        state["streak"] = max(0, int(state.get("streak", 0)))
        state["wins"] = max(0, int(state.get("wins", 0)))
        state["losses"] = max(0, int(state.get("losses", 0)))
        state["dealer_fav"] = max(0, min(100, int(state.get("dealer_fav", 10))))
        if not isinstance(state.get("unlocked"), list):
            state["unlocked"] = []
        if not isinstance(state.get("charms"), list):
            state["charms"] = []
        if state["coins"] > 0 and (state.get("bet", 10) <= 0 or state.get("bet") > state["coins"]):
            state["bet"] = min(10, state["coins"])
        elif state["coins"] == 0:
            state["bet"] = 10
        for g in (bj, crash, mines, balloon):
            if not isinstance(g.get("on"), bool):
                g["on"] = False
    except Exception:
        state["busy"] = False
        state["coins"] = max(0, state.get("coins", 100))
        state["bet"] = 10

def _safe_call(fn, *args, **kwargs):
    try:
        _auto_heal_state()
        return fn(*args, **kwargs)
    except Exception:
        state["busy"] = False
        bj["on"] = crash["on"] = mines["on"] = balloon["on"] = False
        _auto_heal_state()
        home()

# 2. HIGH-CONTRAST MIDNIGHT LUXE RENDERER & HOVER BUTTONS
def put(txt, x, y, col="white", sz=12, shadow=True):
    px, py = x * _SCALE, y * _SCALE
    fsz = max(9, int(round(sz * _SCALE * 1.05)))
    if shadow and col not in ("#0f172a", "#020617", "#78350f"):
        pen.goto(px + 1.5, py - 1.5)
        pen.color("#020617")
        pen.write(txt, align="center", font=("Segoe UI", fsz, "bold"))
    pen.goto(px, py)
    pen.color(col)
    pen.write(txt, align="center", font=("Segoe UI", fsz, "bold"))

def draw_bevel_panel(x, y, w, h, fill, hi_col, lo_col, border="#eab308", lw=2):
    cx, cy = x * _SCALE, y * _SCALE
    hw, hh = (w * _SCALE) / 2.0, (h * _SCALE) / 2.0
    draw_rect(x + 2, y - 3, w, h, "#020617", "#020617", lw=1)
    draw_rect(x, y, w, h, lo_col, border, lw=lw)
    draw_rect(x, y + h * 0.17, w - 3, h * 0.50, fill, fill, lw=1)
    pen.color(hi_col)
    pen.pensize(1.5)
    pen.goto(cx - hw + 4, cy + hh - 2)
    pen.pendown()
    pen.goto(cx + hw - 4, cy + hh - 2)
    pen.penup()
    pen.pensize(1)

def btn(txt, x, y, w, h, fill, fn, sz=10, border="white", enabled=True):
    hx, hy = state.get("hover_xy", (9999, 9999))
    is_hover = enabled and fn and (x - w / 2 <= hx <= x + w / 2) and (y - h / 2 <= hy <= y + h / 2)

    if enabled:
        hi, lo = SHADE_MAP.get(fill, ("#38bdf8", "#0f172a"))
        if is_hover:
            draw_rect(x, y + 1, w + 5, h + 5, "#fde047", "#eab308", lw=1)
            draw_bevel_panel(x, y + 1, w, h, hi, "#ffffff", fill, "#ffffff", lw=2)
            tc = "#ffffff"
        else:
            bd = "#fde047" if border in ("#fbbf24", "#fef08a") else border
            draw_bevel_panel(x, y, w, h, fill, hi, lo, bd, lw=2)
            tc = "white"
    else:
        draw_rect(x + 1, y - 2, w, h, "#020617", "#020617", lw=1)
        draw_rect(x, y, w, h, "#0f172a", "#1e293b", lw=1)
        tc = "#475569"

    put(txt, x, (y + (1 if is_hover else 0)) - sz * 0.58, tc, sz, shadow=enabled)
    if enabled and fn:
        buttons.append((x - w / 2, x + w / 2, y - h / 2, y + h / 2, fn))

def begin_frame():
    """Midnight Obsidian, Sapphire & Champagne Gold luxury stage."""
    _auto_heal_state()
    buttons.clear()
    pen.clear()
    state["space_fn"] = None
    state["s_fn"] = None
    state["d_fn"] = None

    gold_mode = state.get("gold_theme", False)
    outer_bg = "#1c1408" if gold_mode else "#050814"
    floor_bg = "#3b230a" if gold_mode else "#0b132b"
    inner_card = "#4a2c0d" if gold_mode else "#111c3a"
    trim_col = "#fde047" if gold_mode else "#eab308"
    neon_trim = "#f59e0b" if gold_mode else "#38bdf8"

    draw_rect(0, 0, 460, 480, outer_bg, trim_col, lw=3)
    draw_rect(0, 0, 446, 466, "#030712", neon_trim, lw=1.5)
    draw_rect(0, 0, 434, 454, floor_bg, trim_col, lw=2)
    draw_rect(0, -14, 408, 376, inner_card, "#1e293b", lw=1)

    draw_bevel_panel(0, 196, 412, 34, "#172554", "#60a5fa", "#090d16", trim_col, lw=2)
    disco_cols = ["#f43f5e", "#38bdf8", "#34d399", "#fde047", "#c084fc"]
    for i in range(13):
        bx = -192 + i * 32
        b_col = random.choice(disco_cols) if state.get("disco_mode") else ("#fde047" if i % 2 == 0 else "#38bdf8")
        draw_rect(bx, 216, 6, 6, b_col, "#020617", lw=1)
        draw_rect(bx, -216, 6, 6, b_col, "#020617", lw=1)

    draw_bevel_panel(184, 132, 34, 38, "#0f172a", "#38bdf8", "#020617", "#38bdf8", lw=2)
    put("SHOE", 184, 126, "#e0f2fe", 7, shadow=False)
    buttons.append((167, 201, 113, 151, _secret_shoe_click))

    draw_chip(-184, 138, "#e11d48", "#fde047")
    draw_chip(-184, 131, "#0284c7", "#fde047")
    buttons.append((-198, -170, 116, 150, _secret_chip_click))

    put("QUANTUM CASINO \u2022 MIDNIGHT VIP EDITION", 0, -198, "#93c5fd" if not gold_mode else "#fde047", 7, shadow=False)
    buttons.append((-130, 130, -206, -188, _secret_felt_click))

    rank_name, rank_col = get_vip_rank()
    draw_bevel_panel(0, 162, 398, 28, "#060913", "#334155", "#020617", trim_col, lw=2)
    put(f"COINS: {state['coins']:,}", -128, 155, "#fde047", 9, shadow=False)
    put(f"\u2605 {rank_name}", 0, 155, rank_col, 8, shadow=False)
    put(f"STREAK: {state['streak']} ({fever_mult()}x)", 128, 155, "#fb7185" if fever_mult() > 1 else "#38bdf8", 8, shadow=False)
    buttons.append((-68, 68, 148, 176, _secret_crown_click))
# 3. APPEALING LAYERED CHARACTER PORTRAITS (SHADED SUITS, HAIR, EYES & PROPS)
def draw_avatar(x, y, role="passerby", seed_name="Guest", anim_frame=0):
    """Renders an expressive, layered portrait avatar with shading and accessories."""
    h = sum(ord(c) for c in seed_name)
    skin_tones = [("#ffedd5", "#fdba74"), ("#fde68a", "#f59e0b"), ("#e0ac69", "#b45309"), ("#a16207", "#713f12")]
    suit_tones = [("#1e3a8a", "#3b82f6"), ("#581c87", "#a855f7"), ("#881337", "#f43f5e"), ("#065f46", "#10b981")]
    hair_tones = ["#1e1b4b", "#451a03", "#fef08a", "#cbd5e1", "#7f1d1d"]

    skin, skin_shade = skin_tones[h % len(skin_tones)]
    suit, suit_hi = suit_tones[(h >> 2) % len(suit_tones)]
    hair = hair_tones[(h >> 4) % len(hair_tones)]
    has_shades = (h % 3 == 0)
    has_hat = (h % 4 == 0)

    if role == "bartender":
        skin, skin_shade = "#ffedd5", "#fdba74"
        suit, suit_hi = "#0f172a", "#334155"
        hair = "#451a03"
        has_shades, has_hat = False, False
    elif role == "dealer":
        skin, skin_shade = "#ffedd5", "#fda4af"
        suit, suit_hi = "#9d174d", "#f472b6"
        hair = "#fef08a"
        has_shades, has_hat = False, False
    elif role == "pitboss":
        skin, skin_shade = "#fed7aa", "#d97706"
        suit, suit_hi = "#1e1b4b", "#6366f1"
        hair = "#e2e8f0"
        has_shades, has_hat = True, True

    # Portrait Frame Backdrop
    draw_bevel_panel(x, y - 4, 58, 62, "#0f172a", suit_hi, "#020617", suit_hi, lw=1.5)

    # Tailored Shoulders & Lapels
    draw_bevel_panel(x, y - 22, 44, 20, suit, suit_hi, "#020617", "#020617", lw=1)
    if role == "bartender":
        draw_rect(x, y - 20, 14, 15, "#f8fafc", "#cbd5e1", lw=1)
        draw_rect(x, y - 15, 8, 4, "#e11d48", "#020617", lw=1)
        draw_rect(x - 10, y - 21, 5, 14, "#1e293b", "#475569", lw=1)
        draw_rect(x + 10, y - 21, 5, 14, "#1e293b", "#475569", lw=1)
    elif role == "dealer":
        draw_rect(x, y - 20, 14, 14, "#fdf2f8", "#f9a8d4", lw=1)
        draw_rect(x, y - 16, 4, 4, "#fde047", "#b45309", lw=1)
    elif role == "pitboss":
        draw_rect(x, y - 20, 12, 15, "#f8fafc", "#cbd5e1", lw=1)
        draw_rect(x, y - 20, 5, 14, "#eab308", "#713f12", lw=1)
        draw_rect(x - 12, y - 18, 6, 3, "#fde047", "#713f12", lw=1)

    # Neck & Head with Chin Shading
    bob = 2 if (anim_frame % 2 == 1) else 0
    hy = y + 2 + bob
    draw_rect(x, hy - 11, 10, 6, skin_shade, "#020617", lw=1)
    draw_bevel_panel(x, hy, 26, 25, skin, "#ffffff", skin_shade, "#020617", lw=1)

    # Hair / Visor / Fedora
    if role == "pitboss" or has_hat:
        draw_rect(x, hy + 13, 34, 5, "#0f172a", "#fde047", lw=1)
        draw_rect(x, hy + 18, 24, 8, "#1e293b", "#eab308", lw=1)
        draw_rect(x, hy + 15, 24, 2, "#fde047", "#fde047", lw=1)
    elif role == "dealer":
        draw_rect(x, hy + 12, 28, 7, hair, "#ca8a04", lw=1)
        draw_rect(x - 13, hy + 1, 5, 18, hair, "#ca8a04", lw=1)
        draw_rect(x + 13, hy + 1, 5, 18, hair, "#ca8a04", lw=1)
        draw_rect(x, hy + 10, 26, 3, "#f43f5e", "#fde047", lw=1)
    else:
        draw_rect(x, hy + 12, 26, 6, hair, "#020617", lw=1)
        draw_rect(x - 12, hy + 6, 3, 8, hair, "#020617", lw=1)
        draw_rect(x + 12, hy + 6, 3, 8, hair, "#020617", lw=1)

    # Expressive Eyes with Catchlights + Warm Smile
    if has_shades:
        draw_rect(x - 6, hy + 2, 9, 5, "#020617", "#38bdf8", lw=1)
        draw_rect(x + 6, hy + 2, 9, 5, "#020617", "#38bdf8", lw=1)
        draw_rect(x, hy + 3, 3, 1, "#38bdf8", "#38bdf8", lw=1)
    else:
        draw_rect(x - 6, hy + 2, 4, 4, "#0f172a", "#0f172a", lw=1)
        draw_rect(x + 6, hy + 2, 4, 4, "#0f172a", "#0f172a", lw=1)
        draw_rect(x - 7, hy + 3, 1.5, 1.5, "#ffffff", "#ffffff", lw=1)
        draw_rect(x + 5, hy + 3, 1.5, 1.5, "#ffffff", "#ffffff", lw=1)
        draw_rect(x, hy - 5, 8, 2, "#be123c" if role == "dealer" else "#9a3412", "#9a3412", lw=1)

    # Bartender Cocktail Shaker Prop
    if role == "bartender":
        shake_y = (7 if anim_frame % 2 == 0 else -5) if anim_frame > 0 else 0
        shake_x = x + 22 + (3 if anim_frame % 2 == 1 else 0)
        draw_bevel_panel(shake_x, hy - 4 + shake_y, 10, 17, "#e2e8f0", "#ffffff", "#64748b", "#020617", lw=1)
        draw_rect(shake_x, hy + 6 + shake_y, 6, 4, "#94a3b8", "#020617", lw=1)

# 4. INFINITE DRINKS, WANDERERS & MILESTONE ACHIEVEMENTS
INFINITE_DRINK_BASES = [
    "Starlight", "Nebula", "Diamond", "Emerald", "Crimson", "Midnight",
    "Solar", "Cyber-Vegas", "Platinum", "Obsidian", "Velvet", "Mirage",
    "Royal", "Neon", "Phantom", "Aurora", "Liquid Gold", "Jackpot"
]
INFINITE_DRINK_STYLES = [
    "Elixir", "Martini", "Fizz", "Nectar", "Reserve", "Mule",
    "Spritz", "Old Fashioned", "Sour", "Tonic", "Infusion", "Punch"
]
WANDERER_TITLES = ["Baron", "Duchess", "High-Roller", "Captain", "Countess", "Maverick", "Agent", "Sultan", "Lady", "Duke"]
WANDERER_NAMES = ["Sterling", "Vesper", "Cassian", "Nova", "Dante", "Sienna", "Orion", "Zara", "Knox", "Celeste", "Remy", "Lux"]
WANDERER_LINES = [
    "Tipping Eva in her suite boosts every table payout across the floor.",
    "Jax's special cocktails past #50 award bonus house chips every 5 glasses.",
    "Vance keeps VIP chip comps ready in his office every few hands.",
    "Floor Events stack on top of Fever Mode—watch the top banner!",
]

def _generate_infinite_drink(drink_num):
    for req, dname in DRINK_TIERS:
        if drink_num == req:
            return dname
    tier_idx = max(1, (drink_num - 50) // 10 + 1)
    return f"{random.choice(INFINITE_DRINK_BASES)} {random.choice(INFINITE_DRINK_STYLES)} {to_roman(tier_idx)}"

def _sync_infinite_achievements():
    b = state.get("best", 100)
    if b >= 250000:
        for p in range(1, max(1, int(math.log2(b / 125000))) + 1):
            k = f"inf_prestige_{p}"
            if k not in ACHIEVEMENTS:
                ACHIEVEMENTS[k] = (f"Prestige {to_roman(p)} Legend", f"Reach Prestige {to_roman(p)} Bankroll")
            unlock_achievement(k)
    for m in range(75, state.get("drinks", 0) + 1, 25):
        k = f"inf_drink_{m}"
        if k not in ACHIEVEMENTS:
            ACHIEVEMENTS[k] = (f"Mixology Tier {m}", f"Order {m} signature drinks at Jax's Bar")
        unlock_achievement(k)
    for m in range(150, state.get("wins", 0) + 1, 50):
        k = f"inf_wins_{m}"
        if k not in ACHIEVEMENTS:
            ACHIEVEMENTS[k] = (f"Table Boss {m}", f"Win {m} total casino rounds")
        unlock_achievement(k)

_orig_check_achievements = check_all_achievements
def check_all_achievements(wager=0, mult=0):
    _auto_heal_state()
    _orig_check_achievements(wager, mult)
    _sync_infinite_achievements()
# 5. DEDICATED ROOM 1: BARTENDER JAX'S MIXOLOGY LOUNGE
def _bar_order_drink():
    if state["busy"]:
        return
    if state["coins"] < 15:
        open_bar("JAX: 'Need 15c for a signature pour!'")
        return
    state["coins"] -= 15
    state["drinks"] = state.get("drinks", 0) + 1
    d = state["drinks"]
    new_drink = _generate_infinite_drink(d)
    state["drink_name"] = new_drink
    for req, k in [(5, "drink_5"), (10, "drink_10"), (20, "drink_20"), (50, "drink_50")]:
        if d >= req:
            unlock_achievement(k)
    bonus_msg = "+3% Eva Favor"
    gain = 3
    if d > 50 and d % 5 == 0:
        state["coins"] += 25
        state["best"] = max(state["best"], state["coins"])
        gain = 5
        bonus_msg = "+5% Favor & +25c House Chip!"
    state["dealer_fav"] = min(100, state.get("dealer_fav", 10) + gain)
    check_all_achievements()
    save_state()

    def step(i):
        open_bar(f"Jax is shaking Drink #{d}...", anim_frame=i + 1, _in_anim=True)
        if i % 2 == 0:
            play_sfx("click")

    def finish():
        play_sfx("win")
        open_bar(f"JAX: 'Enjoy your {new_drink} (#{d})! {bonus_msg}'")

    run_anim(8, 65, step, finish)

def open_bar(msg="JAX: 'Welcome to the Midnight Lounge! What are we shaking?'", anim_frame=0, _in_anim=False):
    if state["busy"] and not _in_anim:
        return
    state["current_game"] = "VIP Bar"
    top_bar("JAX'S MIDNIGHT MIXOLOGY BAR")

    draw_bevel_panel(0, 68, 386, 112, "#0f172a", "#38bdf8", "#020617", "#38bdf8", lw=2)
    draw_avatar(-116, 76, role="bartender", anim_frame=anim_frame)
    put("BARTENDER JAX", 42, 96, "#38bdf8", 10)
    put(f"CURRENT GLASS: {state.get('drink_name', 'Water')}", 42, 74, "#fde047", 8)
    put(f"DRINKS POURED: #{state.get('drinks', 0)}", 42, 54, "#93c5fd", 8)

    btn("SHAKEN TONIC (15c)", -126, -6, 118, 26, "#0284c7", _bar_order_drink, 7, "#fde047")
    btn("NEON SPECIAL (15c)", 0, -6, 118, 26, "#7c3aed", _bar_order_drink, 7, "#fde047")
    btn("GOLD RESERVE (15c)", 126, -6, 118, 26, "#d97706", _bar_order_drink, 7, "#fde047")

    draw_bevel_panel(0, -54, 386, 48, "#060913", "#334155", "#020617", "#eab308", lw=1)
    put(msg[:58], 0, -48, "#fde047", 7)
    if len(msg) > 58:
        put(msg[58:116], 0, -64, "#fde047", 7)

    btn("EVA'S SUITE", -126, -106, 116, 28, "#be185d", lambda: open_eva_room(), 8, "#fde047")
    btn("PIT BOSS", 0, -106, 116, 28, "#b45309", lambda: open_pit_boss(), 8, "#fde047")
    btn("VAULT SAFE", 126, -106, 116, 28, "#0d9488", lambda: open_vault_safe(), 8)
    btn("BACK TO CASINO FLOOR", 0, -152, 240, 28, "#334155", lambda: home(), 9)
    end_frame()

# 6. DEDICATED ROOM 2: DEALER EVA'S HIGH-ROLLER SUITE & LOUNGE WANDERERS
def _eva_tip_action():
    if state["busy"]:
        return
    if state["coins"] < 25:
        open_eva_room("EVA: 'You need 25c to place a tip on my table.'")
        return
    state["coins"] -= 25
    state["tips_given"] = state.get("tips_given", 0) + 1
    gain = 16 if "velvet" in state.get("charms", []) else 8
    state["dealer_fav"] = min(100, state.get("dealer_fav", 10) + gain)
    _advance_floor_events_and_quests(tipped=True)
    check_all_achievements()
    save_state()
    play_sfx("win")
    open_eva_room(f"EVA: 'Thank you darling! (+{gain}% Favor -> {state['dealer_fav']}%)'")

def _eva_meet_wanderer():
    if state["busy"]:
        return
    state["passersby_met"] = state.get("passersby_met", 0) + 1
    who = f"{random.choice(WANDERER_TITLES)} {random.choice(WANDERER_NAMES)}"
    line = random.choice(WANDERER_LINES)
    state["last_guest"] = who
    if not state.get("active_quest"):
        rank_name, _ = get_vip_rank()
        scale = 2 if rank_name in ("PLATINUM", "QUANTUM VIP", "QUANTUM OVERLORD") else 1
        qtype, desc, goal, reward, fav = random.choice([
            ("win_2", f"Win {2 * scale} rounds in a row", 2 * scale, 180 * scale, 10),
            ("play_4", f"Play {4 * scale} rounds at any table", 4 * scale, 150 * scale, 8),
            ("tip_1", "Tip Dealer Eva in her Suite", 1, 120 * scale, 15),
            ("big_hit", f"Win {60 * scale}+ coins in one hand", 1, 240 * scale, 12),
        ])
        state["active_quest"] = {"type": qtype, "desc": desc, "prog": 0, "goal": goal, "reward": reward, "fav": fav}
        msg = f"{who}: '{line}' [NEW QUEST]"
    else:
        msg = f"{who}: '{line}'"
    check_all_achievements()
    save_state()
    play_sfx("click")
    open_eva_room(msg)

def open_eva_room(msg="EVA: 'Welcome to my private salon. Tip for permanent payout boosts!'"):
    if state["busy"]:
        return
    state["current_game"] = "Eva Suite"
    top_bar("DEALER EVA'S PRIVATE SALON")

    draw_bevel_panel(0, 68, 386, 112, "#1f091d", "#f472b6", "#090d16", "#f472b6", lw=2)
    draw_avatar(-116, 76, role="dealer")
    draw_avatar(116, 76, role="passerby", seed_name=state.get("last_guest", "Baron Sterling"))

    fav = state.get("dealer_fav", 10)
    perk = "+15% ALL WINS" if fav >= 100 else ("+5% ALL WINS" if fav >= 50 else "50% = +5% Wins")
    put("DEALER EVA", 0, 96, "#f472b6", 9)
    put(f"FAVOR: {fav}%", 0, 76, "#34d399", 9)
    put(perk, 0, 56, "#fde047", 7)

    draw_bevel_panel(0, -34, 386, 56, "#060913", "#334155", "#020617", "#f472b6", lw=1)
    q = state.get("active_quest")
    q_txt = f"QUEST: {q['desc']} ({q['prog']}/{q['goal']}) -> +{q['reward']}c" if q else f"GUEST: {state.get('last_guest', 'Baron Sterling')} — Click Meet Guest for a Quest!"
    put(q_txt[:60], 0, -24, "#38bdf8" if q else "#94a3b8", 7)
    put(msg[:58], 0, -44, "#fde047", 7)

    btn("TIP EVA (25c)", -96, -98, 174, 30, "#be185d", _eva_tip_action, 8, "#fde047")
    btn("MEET VIP GUEST", 96, -98, 174, 30, "#0284c7", _eva_meet_wanderer, 8, "#fde047")
    btn("BACK TO CASINO FLOOR", 0, -152, 240, 28, "#334155", lambda: home(), 9)
    end_frame()

# 7. DEDICATED ROOM 3: PIT BOSS VANCE'S EXECUTIVE OFFICE
def _claim_pit_comp():
    if state["busy"]:
        return
    if state["rounds_played"] - state.get("comp_claimed_round", -10) < 3:
        open_pit_boss("VANCE: 'Play 3 more hands before requesting another house comp.'")
        return
    rank_name, _ = get_vip_rank()
    comp_map = {"BRONZE": 25, "SILVER": 60, "GOLD VIP": 150, "PLATINUM": 400, "QUANTUM VIP": 1000, "QUANTUM OVERLORD": 2500}
    amt = comp_map.get(rank_name, 500)
    state["coins"] += amt
    state["best"] = max(state["best"], state["coins"])
    state["comp_claimed_round"] = state["rounds_played"]
    save_state()
    play_sfx("win")
    open_pit_boss(f"VANCE: 'Approved a +{amt:,}c {rank_name} chip comp. Good luck.'")

def _pit_high_limit_boost():
    if state["busy"]:
        return
    if state["coins"] < 100:
        open_pit_boss("VANCE: 'You need 100c to activate a VIP Floor Spotlight.'")
        return
    state["coins"] -= 100
    state["floor_event"] = "VIP SPOTLIGHT"
    state["event_rounds"] = 5
    save_state()
    play_sfx("secret")
    open_pit_boss("VANCE: 'VIP Spotlight active! +35% payouts for 5 rounds.'")

def open_pit_boss(msg="VANCE: 'Welcome to my office. Ready for a comp or a floor boost?'"):
    if state["busy"]:
        return
    state["current_game"] = "Pit Boss"
    top_bar("PIT BOSS VANCE — EXECUTIVE OFFICE")

    draw_bevel_panel(0, 68, 386, 112, "#0f172a", "#eab308", "#020617", "#eab308", lw=2)
    draw_avatar(-116, 76, role="pitboss")
    put("PIT BOSS VANCE", 42, 96, "#fde047", 10)
    heat = min(100, int((state["wins"] * 4) + (state["streak"] * 12)))
    put(f"HOUSE HEAT: {heat}%", 42, 74, "#fb7185" if heat >= 60 else "#34d399", 8)
    put(f"VIP STATUS: {get_vip_rank()[0]}", 42, 54, "#38bdf8", 8)

    draw_bevel_panel(0, -34, 386, 56, "#060913", "#334155", "#020617", "#eab308", lw=1)
    put(msg[:58], 0, -28, "#fde047", 7)
    if len(msg) > 58:
        put(msg[58:116], 0, -46, "#fde047", 7)

    btn("CLAIM VIP COMP", -96, -98, 174, 30, "#059669", _claim_pit_comp, 8, "#fde047")
    btn("SPOTLIGHT (100c)", 96, -98, 174, 30, "#d97706", _pit_high_limit_boost, 8, "#fde047")
    btn("BACK TO CASINO FLOOR", 0, -152, 240, 28, "#334155", lambda: home(), 9)
    end_frame()

# 8. UPDATED CASINO FLOOR WITH DIRECT ACCESS TO ALL 3 STAFF ROOMS
def home(msg=None):
    if state["busy"]:
        return
    bj["on"] = crash["on"] = mines["on"] = balloon["on"] = False
    state["current_game"] = "Casino Floor"
    if 0 < state["coins"] < state["bet"]:
        state["bet"] = state["coins"]
    elif state["coins"] >= 10 and state["bet"] <= 0:
        state["bet"] = 10

    sync_multiplayer("On Casino Floor")
    begin_frame()
    put("\u2660 QUANTUM CASINO 4.0 \u2665", 0, 191, "#fde047", 12)

    ev = state.get("floor_event", "NORMAL FLOOR")
    ev_col = "#34d399" if ev != "NORMAL FLOOR" else "#38bdf8"
    live_cnt = max(1, len(mp_state["players"]))
    put(f"TABLE #{mp_state['room']} ({live_cnt} SEATED)  \u2022  {ev}", 0, 128, ev_col, 7)

    # 8 Games (2 Clean Rows)
    btn("SLOTS", -142, 92, 86, 32, "#dc2626", lambda: open_slots(), 8, "#fde047")
    btn("ROULETTE", -48, 92, 86, 32, "#059669", lambda: open_roulette(), 8, "#fde047")
    btn("BLACKJACK", 48, 92, 86, 32, "#2563eb", lambda: open_bj(), 8, "#fde047")
    btn("CRASH", 142, 92, 86, 32, "#d97706", lambda: open_crash(), 8, "#fde047")

    btn("MINES", -142, 52, 86, 32, "#7c3aed", lambda: open_mines(), 8, "#fde047")
    btn("DICE 7", -48, 52, 86, 32, "#0d9488", lambda: open_dice(), 8, "#fde047")
    btn("HI-LO", 48, 52, 86, 32, "#be185d", lambda: open_hilo(), 8, "#fde047")
    btn("BALLOON", 142, 52, 86, 32, "#0284c7", lambda: open_balloon(), 8, "#fde047")

    # 3 Dedicated Staff Rooms + Relics Row
    btn("JAX'S BAR", -142, 8, 86, 34, "#0284c7", lambda: open_bar(), 8, "#fde047")
    btn("EVA SUITE", -48, 8, 86, 34, "#be185d", lambda: open_eva_room(), 8, "#fde047")
    btn("PIT BOSS", 48, 8, 86, 34, "#b45309", lambda: open_pit_boss(), 8, "#fde047")
    btn("RELICS", 142, 8, 86, 34, "#7c3aed", lambda: open_relic_shop(), 8, "#fde047")

    # Live Ticker & Clickable Pit Boss Feed
    draw_bevel_panel(0, -56, 390, 74, "#060913", "#38bdf8", "#020617", "#38bdf8", lw=1)
    players_list = sorted(mp_state["players"].values(), key=lambda p: p.get("coins", 0), reverse=True)
    top_p = players_list[0] if players_list else {"name": state["player_name"], "coins": state["coins"], "status": "Seated"}
    last_sender, last_chat, last_col = mp_state["chat_log"][-1]
    put(f"HIGH ROLLER: {top_p['name']} ({top_p['coins']:,}c \u2022 {top_p['status'][:20]})", 0, -36, "#fde047", 7)
    put(f"[{last_sender}]: {last_chat}", 0, -56, last_col, 7, shadow=False)
    banner = msg if msg else state.get("pit_msg", "VANCE: 'Place your bets!'")
    put(banner[:56], 0, -76, "#e0f2fe", 7)
    buttons.append((-195, 195, -93, -19, lambda: open_pit_boss()))

    # Bottom Utility Bar (Tables, Wheel, Trophies, Stats)
    btn("TABLES", -142, -116, 86, 28, "#0369a1", open_multiplayer, 8)
    btn("VIP WHEEL", -48, -116, 86, 28, "#16a34a" if state.get("wheel_ready") else "#334155", lambda: open_wheel(), 8)
    btn("TROPHIES", 48, -116, 86, 28, "#d97706", open_achievements, 8)
    btn("STATS", 142, -116, 86, 28, "#334155", open_stats, 8)

    if state["coins"] < 10:
        btn("LOW COINS? RELOAD +100", 0, -158, 250, 30, "#16a34a", reload_coins, 9, "#fde047")
    else:
        put("[SPACE] Action  \u2022  [S] Cash/Stand  \u2022  [D] Double/Pump", 0, -162, "#94a3b8", 7)

    end_frame()

def _on_hover(x, y):
    if state.get("busy"):
        return
    lx, ly = x / _SCALE, y / _SCALE
    prev_hover = state.get("_hover_idx", -1)
    cur_hover = -1
    for idx, (x1, x2, y1, y2, fn) in enumerate(buttons):
        if x1 <= lx <= x2 and y1 <= ly <= y2 and fn:
            cur_hover = idx
    state["hover_xy"] = (lx, ly)
    if cur_hover != prev_hover:
        state["_hover_idx"] = cur_hover
        if IS_WEB:
            try:
                import js
                js.document.getElementById("casino-canvas").style.cursor = "pointer" if cur_hover != -1 else "default"
            except Exception:
                pass
        g = state.get("current_game")
        screen_map = {
            "Casino Floor": home, "VIP Bar": open_bar, "Eva Suite": open_eva_room,
            "Pit Boss": open_pit_boss, "Multiplayer": open_multiplayer, "Slots": open_slots,
            "Roulette": open_roulette, "Blackjack": open_bj, "Crash": open_crash,
            "Mines": open_mines, "Dice 7": open_dice, "Hi-Lo": open_hilo, "Balloon": open_balloon,
        }
        if g in screen_map and not (bj["on"] or crash["on"] or mines["on"] or balloon["on"]):
            screen_map[g]()

def on_click(x, y):
    if state.get("busy"):
        return
    lx, ly = x / _SCALE, y / _SCALE
    for x1, x2, y1, y2, fn in reversed(buttons):
        if x1 <= lx <= x2 and y1 <= ly <= y2:
            if fn:
                _safe_call(fn)
            return

screen.onclick(on_click)
if IS_WEB:
    try:
        import js
        from pyodide.ffi import create_proxy
        js.turtleBridge.moveHandler = create_proxy(_on_hover)
    except Exception:
        pass

_sync_infinite_achievements()
home()
# ==============================================================================
# PART 5: DAILY LOGIN BONUS, DYNAMIC RAIL CHIPS, WIN FLASHES & HOTKEY UPGRADES
# ==============================================================================
import datetime

# 1. DYNAMIC DENOMINATION RAIL CHIPS (SCALES WITH YOUR BANKROLL)
def draw_chip(x, y, main_col, stripe_col):
    """Renders a layered casino chip whose denomination scales with player wealth."""
    coins = state.get("coins", 100)
    if coins >= 10000:
        c_main, c_rim = "#eab308", "#ffffff"     # Royal Gold $10k+ Chip
    elif coins >= 2000:
        c_main, c_rim = "#7c3aed", "#fde047"     # VIP Purple $2k+ Chip
    elif coins >= 500:
        c_main, c_rim = "#059669", "#fde047"     # Emerald $500+ Chip
    else:
        c_main, c_rim = main_col, stripe_col

    draw_rect(x + 2, y - 3, 24, 24, "#020617", "#020617", lw=1)
    draw_rect(x, y, 24, 24, c_main, c_rim, lw=2)
    draw_rect(x, y, 15, 15, c_rim, "#020617", lw=1)
    draw_rect(x, y, 8, 8, c_main, c_rim, lw=1)

# 2. DAILY LOGIN STREAK REWARD ENGINE
def _check_daily_login_bonus():
    """Awards a scaling daily check-in chip bonus once per calendar day."""
    today = datetime.date.today().isoformat()
    last_day = state.get("last_login_day", "")
    if last_day == today:
        return

    yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    if last_day == yesterday:
        state["daily_streak"] = state.get("daily_streak", 0) + 1
    else:
        state["daily_streak"] = 1

    state["last_login_day"] = today
    bonus = min(500, 50 + (state["daily_streak"] - 1) * 25)
    state["coins"] += bonus
    state["best"] = max(state["best"], state["coins"])
    state["toast"] = f"DAY {state['daily_streak']} CHECK-IN: +{bonus}c BONUS!"
    state["toast_frames"] = 3
    save_state()

# 3. ENHANCED END_FRAME WITH WIN CELEBRATION BURST & TOAST POLISH
def end_frame():
    """Renders crisp win coin-fountains, floating banners, and smooth screen flush."""
    if state.get("toast_frames", 0) > 0 and state.get("toast"):
        draw_bevel_panel(0, 126, 368, 26, "#172554", "#38bdf8", "#020617", "#fde047", lw=2)
        put(state["toast"], 0, 120, "#fde047", 8, shadow=False)
        state["toast_frames"] -= 1

    win_amt = state.get("pending_win_fx", 0)
    if win_amt > 0:
        burst_count = min(28, 12 + int(win_amt // 40))
        for _ in range(burst_count):
            cx = random.randint(-175, 175)
            cy = random.randint(-130, 135)
            draw_chip(cx, cy, random.choice(["#e11d48", "#0284c7", "#059669"]), "#fde047")
        state["pending_win_fx"] = 0

    screen.update()

# 4. INSTANT NUMBER HOTKEYS [1-5] FOR BETTING + FULL KEYBOARD BINDINGS
_GAME_REFRESH_MAP = {
    "Slots": open_slots,
    "Roulette": open_roulette,
    "Blackjack": open_bj,
    "Crash": open_crash,
    "Mines": open_mines,
    "Dice 7": open_dice,
    "Hi-Lo": open_hilo,
    "Balloon": open_balloon,
}

def _on_number_key(digit):
    on_secret_key(digit)
    if state.get("busy"):
        return
    if bj["on"] or crash["on"] or mines["on"] or balloon["on"]:
        return
    g = state.get("current_game")
    if g in _GAME_REFRESH_MAP:
        bet_presets = {"1": 10, "2": 25, "3": 50, "4": 100, "5": -1}
        if digit in bet_presets:
            set_bet(bet_presets[digit], _GAME_REFRESH_MAP[g])

for _d in "0123456789":
    screen.onkey(lambda d=_d: _on_number_key(d), _d)

# Run daily check-in & refresh the polished Midnight VIP floor
_check_daily_login_bonus()
home()

if not IS_WEB:
    turtle.mainloop()

