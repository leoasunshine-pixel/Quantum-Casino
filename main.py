import json
import math
import os
import random
import sys
import time
import turtle

IS_WEB = (sys.platform == "emscripten")

# --- BROWSER (PYODIDE) & DESKTOP SAFE FILE PATHS ---
try:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
except Exception:
    BASE_DIR = "."
SAVE_FILE = os.path.join(BASE_DIR, "quantum_casino_v4.json")

# --- SOUND ENGINE (WINDOWS + BROWSER WEB AUDIO + SILENT FALLBACK) ---
try:
    import winsound

    def play_sfx(kind):
        if not state.get("sfx_on", True):
            return
        if kind == "win":
            winsound.Beep(784, 55)
            winsound.Beep(1046, 95)
        elif kind == "secret":
            winsound.Beep(659, 50)
            winsound.Beep(987, 50)
            winsound.Beep(1318, 100)
        elif kind == "boom":
            winsound.Beep(220, 140)
        elif kind == "click":
            winsound.Beep(520, 15)
except Exception:
    def play_sfx(kind):
        pass


# --- 60+ UNLOCKABLE ACHIEVEMENTS (SECRETS HIDDEN FOR FANDOM WIKI) ---
ACHIEVEMENTS = {
    # Core & Streaks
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
    # Bankroll & Prestige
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
    # Game Mastery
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
    # Social, Dealer, Multiplayer & Chat
    "dealer_friend": ("Dealer's Favorite", "Reach 50+ Dealer Favorability"),
    "dealer_soulmate": ("House Insider", "Reach 100 Dealer Favorability"),
    "tip_generous": ("Big Tipper", "Tip the Dealer 5 times"),
    "social_butterfly": ("Floor Regular", "Chat with 10 Casino Passersby"),
    "quest_done": ("Street Hustler", "Complete 3 Passersby Side-Quests"),
    "rival_beat": ("Table Shark", "Out-earn all AI Table Rivals"),
    "world_rank": ("Global Contender", "Inspect the World Leaderboard"),
    "chat_first": ("Table Talker", "Send your first message in Casino Chat"),
    "chat_10": ("Lounge Regular", "Send 10 messages in Casino Chat"),
    "mp_host": ("Room Host", "Switch or host a Multiplayer Table Room"),
    # Charms, Events & Safe
    "charm_first": ("Charmed Life", "Buy your first Lucky Relic"),
    "charm_all": ("Relic Collector", "Own all 6 Black Market Relics"),
    "safe_cracked": ("Master Safecracker", "Crack the Daily Vault Safe"),
    "happy_hour": ("Prime Time", "Win a hand during Happy Hour"),
    # Comebacks & Loyalty
    "broke_1": ("Rags to Riches", "Hit 0 coins and keep playing"),
    "reloader": ("Second Wind", "Use Reload +100"),
    "wheel_spin": ("Wheel Spinner", "Spin the VIP Bonus Wheel"),
    "stat_nerd": ("Number Cruncher", "Inspect Career Stats"),
    # Cryptic Secrets (No Spoilers!)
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

# Bronze -> Silver -> Gold VIP -> Platinum -> Quantum VIP -> Quantum Overlord -> Prestige I, II, III...
VIP_TIERS = [
    (100000, "QUANTUM OVERLORD", "#f43f5e"),
    (50000, "QUANTUM VIP", "#ec4899"),
    (10000, "PLATINUM", "#38bdf8"),
    (2000, "GOLD VIP", "#fbbf24"),
    (500, "SILVER", "#cbd5e1"),
    (0, "BRONZE", "#d97706"),
]


def load_state():
    default = {
        "player_name": "YOU",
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
        "room_code": "VEGAS-1",
        "chat_sent": 0,
        "unlocked": [],
    }
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            for k, v in default.items():
                if k not in data:
                    data[k] = v
            data["coins"] = max(0, int(data["coins"]))
            data["best"] = max(100, int(data["best"]))
            data["streak"] = max(0, int(data["streak"]))
            data["dealer_fav"] = max(0, min(100, int(data["dealer_fav"])))
            return data
    except Exception:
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

# --- LIVE MULTIPLAYER ROOM & REAL-TIME CASINO CHAT ---
mp_state = {
    "room": state.get("room_code", "VEGAS-1"),
    "online_count": random.randint(14, 38),
    "chat_log": [
        ("SYSTEM", "Connected to Global Floor #VEGAS-1!", "#6ee7b7"),
        ("VegasVixen", "Just hit 15x Triple 777 on Slots!!", "#fbbf24"),
        ("CardShark99", "Anyone beating the Pit Boss today?", "#38bdf8"),
        ("Dealer_Eva", "Welcome to the table! Tip for good luck.", "#f472b6"),
    ],
    "rivals": [
        {"name": "VegasVixen", "coins": 1450, "best": 3200, "game": "Slots", "status": "Hot Streak!"},
        {"name": "CardShark99", "coins": 890, "best": 2100, "game": "Blackjack", "status": "Betting 50"},
        {"name": "LuckyLuke", "coins": 2400, "best": 6800, "game": "Crash", "status": "Cashed 4.2x"},
        {"name": "NeonNora", "coins": 520, "best": 1500, "game": "Mines", "status": "Hunting Gems"},
    ],
}

CHAT_BOT_LINES = [
    ("VegasVixen", "Whoa, nice hit! Keep pressing that streak!", "#fbbf24"),
    ("CardShark99", "Dealer Eva is in a great mood today.", "#38bdf8"),
    ("LuckyLuke", "Crash rocket almost made it to 10x!", "#34d399"),
    ("NeonNora", "Watch out for the 4th bomb in Mines...", "#a78bfa"),
    ("HighRollerX", "Just bought the Quantum Magnet relic!", "#fb7185"),
    ("Pit_Boss", "Keep your eyes on the cards, high rollers.", "#fde047"),
]


def push_chat(sender, msg, col="white"):
    mp_state["chat_log"].append((sender, msg[:44], col))
    if len(mp_state["chat_log"]) > 7:
        mp_state["chat_log"].pop(0)


def simulate_multiplayer_tick():
    """Updates live AI rivals and injects organic table chat after each round."""
    for r in mp_state["rivals"]:
        delta = random.choice([-50, -25, -10, 15, 25, 40, 75, 120])
        r["coins"] = max(50, r["coins"] + delta)
        r["best"] = max(r["best"], r["coins"])
        r["game"] = random.choice(["Slots", "Roulette", "Blackjack", "Crash", "Mines", "Dice"])
        r["status"] = f"+{delta}c on {r['game']}" if delta > 0 else f"Betting on {r['game']}"

    if random.random() < 0.55:
        sender, line, col = random.choice(CHAT_BOT_LINES)
        push_chat(sender, line, col)

    if state["coins"] > max(r["coins"] for r in mp_state["rivals"]):
        unlock_achievement("rival_beat")


bj = {"p": [], "d": [], "on": False, "bet": 10}
hilo = {"c": (7, "\u2660")}
crash = {"on": False, "mult": 1.0, "target": 2.0, "bet": 10, "crashed": False}
mines = {"on": False, "grid": [], "revealed": set(), "bet": 10, "bombs": 4}
balloon = {"on": False, "pumps": 0, "limit": 10, "bet": 10, "end_time": 0.0, "popped": False, "pump_down": False}
buttons = []


def save_state():
    persistent_keys = [
        "player_name", "coins", "best", "streak", "wins", "losses", "total_wagered",
        "biggest_win", "rounds_played", "wheel_ready", "drinks",
        "drink_name", "dealer_fav", "tips_given", "passersby_met",
        "quests_completed", "charms", "safe_cracked", "vault_used",
        "gold_claimed", "gold_theme", "disco_mode", "felt_looted",
        "sfx_on", "fx_on", "room_code", "chat_sent", "unlocked"
    ]
    payload = {k: state[k] for k in persistent_keys}
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    except Exception:
        pass


# --- VEGAS-GRADE TURTLE GRAPHICS ENGINE ---
screen = turtle.Screen()
screen.title("Quantum Casino 4.0 — Multiplayer Edition")
screen.setup(width=460, height=480)
screen.bgcolor("#090d16")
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
    "#334155": ("#64748b", "#1e293b"),
    "#475569": ("#94a3b8", "#334155"),
    "#1e293b": ("#475569", "#0f172a"),
    "#0f172a": ("#334155", "#020617"),
}


def run_anim(steps, delay_ms, step_fn, done_fn=None):
    """Smooth, non-blocking animation runner for both Browser & Desktop."""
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

# --- BLACK MARKET RELICS, FLOOR EVENTS & DEALER FAVORABILITY ---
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
    "PIT BOSS: 'Grab a drink in the Lounge and reset your luck!'",
    "PIT BOSS: 'Every legend takes a hit before the comeback.'",
    "PIT BOSS: 'Tip Dealer Eva—she might turn your luck around.'",
]

def to_roman(num):
    vals = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
            (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
            (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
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
    for req, k in [(1, "first_win"), (5, "wins_5"), (15, "wins_15"), (30, "wins_30"), (50, "wins_50"), (100, "wins_100")]:
        if w >= req: unlock_achievement(k)
    req_s = 2 if "capacitor" in state.get("charms", []) else 3
    for req, k in [(req_s, "fever"), (5, "streak_5"), (7, "streak_7"), (10, "streak_10")]:
        if s >= req: unlock_achievement(k)
    for req, k in [(500, "whale_500"), (1000, "bank_1k"), (2000, "whale_2000"), (5000, "bank_5k"), (10000, "bank_10k"), (25000, "bank_25k"), (100000, "bank_100k")]:
        if c >= req: unlock_achievement(k)
    if wager >= 100: unlock_achievement("bet_100")
    if wager >= 500: unlock_achievement("bet_500")
    if state.get("dealer_fav", 0) >= 50: unlock_achievement("dealer_friend")
    if state.get("dealer_fav", 0) >= 100: unlock_achievement("dealer_soulmate")
    if state.get("tips_given", 0) >= 5: unlock_achievement("tip_generous")
    if state.get("passersby_met", 0) >= 10: unlock_achievement("social_butterfly")
    if state.get("quests_completed", 0) >= 3: unlock_achievement("quest_done")
    if len(state.get("charms", [])) >= 1: unlock_achievement("charm_first")
    if len(state.get("charms", [])) >= len(RELICS): unlock_achievement("charm_all")
    mult_map = {15: "jackpot_777", 8: "slot_gem", 1.5: "slot_pair", 2.5: "nat_21", 14: "green_zero", 5: "dice_7", 6: "hilo_same"}
    if mult in mult_map: unlock_achievement(mult_map[mult])
    if len(bj.get("p", [])) >= 5 and not bj.get("on", False): unlock_achievement("bj_5card")
    if len(state["unlocked"]) >= 50: unlock_achievement("completionist")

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
    if "clover" in charms: bonus += 0.10
    if "magnet" in charms and mult >= 5: bonus += 0.15
    if "loaded" in charms and mult in (2, 5, 14): bonus += 0.25
    fav = state.get("dealer_fav", 0)
    if fav >= 100: bonus += 0.15
    elif fav >= 50: bonus += 0.05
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
        if qtype == "win_2": q["prog"] = (q["prog"] + 1) if won else 0
        elif qtype == "play_4" and not tipped: q["prog"] += 1
        elif qtype == "tip_1" and tipped: q["prog"] += 1
        elif qtype == "big_hit" and won and payout >= 50: q["prog"] += 1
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
    if state.get("floor_event") == "HAPPY HOUR": unlock_achievement("happy_hour")
    if wager >= 1000 and state["coins"] - win == 0: unlock_achievement("allin_1k")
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
    if win >= 150: push_chat(state["player_name"], f"Just hit a +{win} coin win!!", "#34d399")
    _advance_floor_events_and_quests(won=True, payout=win)
    simulate_multiplayer_tick()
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
    simulate_multiplayer_tick()
    check_all_achievements()
    save_state()

def try_wager(amount):
    if state["coins"] < amount or amount <= 0: return False
    state["coins"] -= amount
    state["total_wagered"] += amount
    if state["coins"] == 0: unlock_achievement("broke_1")
    save_state()
    return True

def set_bet(v, refresh):
    if bj["on"] or crash["on"] or mines["on"] or balloon["on"] or state["busy"]: return
    c = state["coins"]
    state["bet"] = 10 if c <= 0 else (c if v == -1 else min(v, c))
    play_sfx("click")
    refresh()
# --- MULTIPLAYER ROOM, LIVE CHAT & WORLD LEADERBOARD ---
def _ask_text(title, prompt_msg):
    """Cross-platform text input (Browser prompt on Web, Turtle dialog on Desktop)."""
    if IS_WEB:
        try:
            import js
            res = js.window.prompt(f"{title}\n{prompt_msg}", "")
            return str(res).strip() if res else ""
        except Exception:
            return ""
    try:
        res = screen.textinput(title, prompt_msg)
        screen.listen()
        return str(res).strip() if res else ""
    except Exception:
        return ""


def set_player_name():
    name = _ask_text("VIP PLAYER TAG", "Enter your display name (max 12 chars):")
    if name:
        clean = "".join(ch for ch in name if ch.isalnum() or ch in "_-")[:12]
        if clean:
            state["player_name"] = clean.upper()
            save_state()
            push_chat("SYSTEM", f"Player registered as {state['player_name']}!", "#fbbf24")
            play_sfx("secret")
    open_multiplayer()


def switch_mp_room():
    rooms = ["VEGAS-1", "VIP-LOUNGE", "HIGH-ROLL", "SCHOOL-CLUB", "QUANTUM-X"]
    cur = mp_state["room"]
    nxt = rooms[(rooms.index(cur) + 1) % len(rooms)] if cur in rooms else "VEGAS-1"
    mp_state["room"] = nxt
    mp_state["online_count"] = random.randint(18, 54)
    state["room_code"] = nxt
    unlock_achievement("mp_host")
    save_state()
    push_chat("SYSTEM", f"Joined Room #{nxt} ({mp_state['online_count']} online)", "#38bdf8")
    play_sfx("click")
    open_multiplayer()


def send_chat_msg(preset=""):
    msg = preset if preset else _ask_text("CASINO FLOOR CHAT", "Say something to the room:")
    if not msg:
        return
    clean = msg[:40]
    state["chat_sent"] = state.get("chat_sent", 0) + 1
    unlock_achievement("chat_first")
    if state["chat_sent"] >= 10:
        unlock_achievement("chat_10")
    push_chat(state["player_name"], clean, "#fef08a")
    play_sfx("click")

    # Instant AI Rival / Dealer reaction to your message!
    low = clean.lower()
    if "tip" in low or "eva" in low or "dealer" in low:
        push_chat("Dealer_Eva", f"Thanks {state['player_name']}! Luck is on your side.", "#f472b6")
    elif "gg" in low or "win" in low or "777" in low or "flex" in low:
        rival = random.choice(mp_state["rivals"])
        push_chat(rival["name"], f"GG {state['player_name']}! Watch me catch up!", "#38bdf8")
    elif "luck" in low or "rigged" in low:
        push_chat("Pit_Boss", "100% pure Quantum RNG—step up and prove it!", "#fbbf24")
    else:
        rival = random.choice(mp_state["rivals"])
        replies = [
            f"Yo {state['player_name']}! What game are you grinding?",
            "I'm going all-in on Crash Rocket next!",
            "Save up for the Fever Capacitor relic, it's OP!",
            "Meet me at the Blackjack table!",
        ]
        push_chat(rival["name"], random.choice(replies), "#6ee7b7")

    save_state()
    open_casino_chat()


def open_multiplayer():
    begin_frame()
    put(f"MULTIPLAYER FLOOR  •  #{mp_state['room']}", 0, 186, "#38bdf8", 11)
    put(f"LIVE PLAYERS: {mp_state['online_count']}  |  YOU: {state['player_name']}", 0, 166, "#6ee7b7", 8)

    # Live Table Rivals Feed
    y = 126
    for r in mp_state["rivals"]:
        ahead = r["coins"] > state["coins"]
        col = "#fb7185" if ahead else "#34d399"
        draw_bevel_panel(0, y, 344, 28, "#0f172a", "#334155", "#020617", "#38bdf8" if not ahead else "#475569", lw=1)
        put(f"{r['name']} ({r['game']})", -82, y - 6, "white", 8)
        put(f"{r['coins']}c • {r['status']}", 84, y - 6, col, 8)
        y -= 34

    # Action Dock for Multiplayer, Chat & Global Ranks
    btn("LIVE CHAT", -114, -26, 104, 30, "#059669", open_casino_chat, 8, "#fef08a")
    btn("WORLD RANKS", 0, -26, 108, 30, "#d97706", open_world_leaderboard, 8, "#fef08a")
    btn("SWITCH ROOM", 114, -26, 104, 30, "#2563eb", switch_mp_room, 8, "white")

    btn("SET YOUR GAMERTAG", -72, -66, 156, 28, "#7c3aed", set_player_name, 8, "#fbbf24")
    btn("REFRESH TABLE", 72, -66, 128, 28, "#0d9488", lambda: (simulate_multiplayer_tick(), open_multiplayer()), 8, "white")
    btn("BACK TO LOBBY [ESC]", 0, -112, 160, 26, "#334155", home, 8)
    end_frame()


def open_casino_chat():
    begin_frame()
    put(f"LIVE CASINO CHAT  [#{mp_state['room']}]", 0, 186, "#34d399", 11)
    put("Chat with the floor or send a quick flex!", 0, 166, "#a7f3d0", 8)

    draw_rect(0, 56, 356, 188, "#020617", "#38bdf8", lw=2)
    y = 132
    for sender, msg, col in mp_state["chat_log"][-7:]:
        put(f"[{sender}]: {msg}", 0, y, col, 8)
        y -= 25

    # Quick-Chat Buttons + Custom Type Button
    btn("GG!", -126, -58, 72, 26, "#1e3a8a", lambda: send_chat_msg("GGs everyone!!"), 8, "white")
    btn("777 LUCK!", -42, -58, 84, 26, "#b45309", lambda: send_chat_msg("Sending 777 luck to the table!"), 8, "#fef08a")
    btn("FLEX COINS", 48, -58, 88, 26, "#059669", lambda: send_chat_msg(f"Sitting on {state['coins']} coins!"), 8, "white")
    btn("TYPE...", 132, -58, 72, 26, "#7c3aed", lambda: send_chat_msg(""), 8, "#fef08a")

    btn("TABLE RIVALS", -82, -104, 144, 28, "#0284c7", open_multiplayer, 8, "white")
    btn("LOBBY [ESC]", 82, -104, 144, 28, "#334155", home, 8, "white")
    end_frame()


# --- WORKING GLOBAL WORLD LEADERBOARD ---
WORLD_LEGENDS = [
    ("QuantumKing", 185000, "QUANTUM OVERLORD"),
    ("LadyVegas", 72400, "QUANTUM VIP"),
    ("ShadowAce", 31500, "PLATINUM"),
    ("CyberShark", 14200, "PLATINUM"),
    ("LuckyNova", 5800, "GOLD VIP"),
    ("ChipMagnet", 2200, "GOLD VIP"),
    ("RookieAce", 650, "SILVER"),
]


def open_world_leaderboard():
    begin_frame()
    unlock_achievement("world_rank")
    rank_name, _ = get_vip_rank()

    # Merge World Legends + Live Rivals + Player's All-Time Best, sorted live!
    board = list(WORLD_LEGENDS)
    for r in mp_state["rivals"]:
        board.append((r["name"], r["best"], "RIVAL"))
    board.append((f"{state['player_name']} (YOU)", state["best"], rank_name))
    board.sort(key=lambda item: item[1], reverse=True)

    player_pos = next((i + 1 for i, x in enumerate(board) if "(YOU)" in x[0]), 1)

    put("GLOBAL WORLD LEADERBOARD", 0, 186, "#fbbf24", 11)
    put(f"YOUR WORLD RANK: #{player_pos} of {len(board)}  •  BEST: {state['best']}c", 0, 166, "#38bdf8", 8)

    y = 130
    for idx, (name, score_val, tier) in enumerate(board[:6], start=1):
        is_you = "(YOU)" in name
        bg = "#065f46" if is_you else "#0f172a"
        bd = "#fef08a" if is_you else "#334155"
        col = "#fef08a" if is_you else ("#fbbf24" if idx <= 3 else "#e2e8f0")
        draw_bevel_panel(0, y, 352, 26, bg, "#34d399" if is_you else "#334155", "#020617", bd, lw=1)
        put(f"#{idx}  {name}", -88, y - 6, col, 8)
        put(f"{score_val:,}c [{tier[:10]}]", 88, y - 6, "#34d399" if is_you else "#94a3b8", 8)
        y -= 31

    btn("MULTIPLAYER", -82, -104, 144, 28, "#1e3a8a", open_multiplayer, 8, "#38bdf8")
    btn("LOBBY [ESC]", 82, -104, 144, 28, "#334155", home, 8, "white")
    end_frame()

# --- SOCIAL FLOOR: DEALER EVA, PASSERSBY, RELIC SHOP & VAULT SAFE ---
PASSERSBY_POOL = [
    ("Mysterious Tourist", "Heard a rumor: typing a precious metal turns the felt 24K..."),
    ("Retired Pit Boss", "Keep tipping Dealer Eva—at 50% and 100% favor, she boosts your payouts!"),
    ("Crypto Whale", "I lost 5,000 coins on Crash, then won 20,000 back on Mines!"),
    ("Nervous Freshman", "Three wins in a row lights up 2X Fever Mode—unless you buy the Capacitor!"),
    ("Vegas Magician", "Watch the ceiling bulbs... or try whispering 'LUCKY' under your breath."),
    ("High Roller Duchess", "Only Quantum Overlords ever ascend into Infinite Prestige tiers."),
    ("Bartender Lou", "Order enough drinks at my bar and I'll mix you a secret milestone elixir."),
    ("Card Counter", "Click the acrylic card shoe in the corner if you dare..."),
]

DEALER_LINES = [
    "DEALER EVA: 'Welcome back! Ready to beat the house?'",
    "DEALER EVA: 'I shuffled a fresh deck just for you.'",
    "DEALER EVA: 'You're one of my favorite players on the floor!'",
    "DEALER EVA: 'Keep that streak alive—I'm rooting for you!'",
]

safe_dial = [0, 0, 0]


def open_social_floor():
    begin_frame()
    q = state.get("active_quest")
    q_txt = f"ACTIVE QUEST: {q['desc']} ({q['prog']}/{q['goal']})" if q else "NO ACTIVE QUEST — Talk to a Passerby!"

    put("QUANTUM CASINO FLOOR", 0, 186, "#fbbf24", 11)
    put(f"DEALER FAVOR: {state['dealer_fav']}%  |  PASSERSBY MET: {state['passersby_met']}", 0, 166, "#f472b6", 8)

    # 2x2 RPG Floor Hub
    btn("DEALER EVA (FAVOR)", -82, 108, 152, 42, "#be185d", open_dealer_eva, 8, "#fef08a")
    btn("CHAT PASSERSBY", 82, 108, 152, 42, "#0284c7", open_passerby, 8, "#38bdf8")
    btn("RELIC SHOP (PERKS)", -82, 54, 152, 42, "#7c3aed", open_relic_shop, 8, "#fbbf24")
    btn("DAILY VAULT SAFE", 82, 54, 152, 42, "#d97706", open_daily_safe, 8, "#fef08a")

    # Lounge & Pit Boss Quick Access
    btn("QUANTUM BAR [B]", -82, 2, 152, 34, "#7c2d12", open_bar_lounge, 8, "#fbbf24")
    btn("PIT BOSS OFFICE [P]", 82, 2, 152, 34, "#78350f", open_pit_boss, 8, "#fbbf24")

    # Active Quest Tracker Banner
    draw_bevel_panel(0, -48, 348, 34, "#0f172a", "#334155", "#020617", "#34d399" if q else "#475569", lw=1)
    put(q_txt, 0, -54, "#34d399" if q else "#94a3b8", 8)

    btn("BACK TO LOBBY [ESC]", 0, -104, 160, 28, "#334155", home, 9)
    end_frame()


def open_dealer_eva(msg=""):
    begin_frame()
    fav = state.get("dealer_fav", 10)
    perk = "NONE (Reach 50%)" if fav < 50 else ("+5% PAYOUTS" if fav < 100 else "+15% INSIDER BOOST!")

    put("DEALER EVA  •  TABLE HOST", 0, 186, "#f472b6", 11)
    put(f"FAVORABILITY: {fav}%  |  PERK: {perk}", 0, 166, "#fef08a", 8)

    # Stylized Dealer Portrait
    draw_bevel_panel(0, 86, 74, 78, "#1e293b", "#f472b6", "#0f172a", "#fbbf24", lw=2)
    draw_rect(0, 72, 26, 46, "#be185d", "#fbcfe8", lw=1)
    draw_rect(0, 108, 38, 36, "#fde68a", "#b45309", lw=2)
    draw_rect(-7, 112, 5, 5, "#0f172a", "#0f172a", lw=1)
    draw_rect(7, 112, 5, 5, "#0f172a", "#0f172a", lw=1)

    # Favorability Progress Bar
    draw_rect(0, 32, 260, 14, "#0f172a", "#f472b6", lw=1)
    if fav > 0:
        fill_w = max(6, int(254 * (fav / 100.0)))
        draw_rect(-127 + fill_w / 2, 32, fill_w, 10, "#ec4899", "#ec4899", lw=1)

    banner = msg if msg else random.choice(DEALER_LINES)
    draw_bevel_panel(0, -8, 354, 38, "#022c22", "#10b981", "#011c16", "#f472b6", lw=1)
    put(banner, 0, -14, "#fef08a", 8)

    btn("TIP 25c (+FAVOR)", -82, -56, 150, 32, "#059669", lambda: tip_dealer(25), 8, "#fef08a", enabled=state["coins"] >= 25)
    btn("TIP 100c (BIG FAVOR)", 82, -56, 150, 32, "#d97706", lambda: tip_dealer(100), 8, "#fef08a", enabled=state["coins"] >= 100)
    btn("FLOOR HUB", -82, -104, 144, 28, "#7c2d12", open_social_floor, 8, "white")
    btn("LOBBY [ESC]", 82, -104, 144, 28, "#334155", home, 8, "white")
    end_frame()


def tip_dealer(amt):
    if not try_wager(amt):
        open_dealer_eva("DEALER EVA: 'Save your coins until you reload!'")
        return
    mult = 2 if "velvet" in state.get("charms", []) else 1
    gain = (6 if amt == 25 else 25) * mult
    state["dealer_fav"] = min(100, state.get("dealer_fav", 10) + gain)
    state["tips_given"] = state.get("tips_given", 0) + 1
    _advance_floor_events_and_quests(tipped=True)
    check_all_achievements()
    save_state()
    play_sfx("secret")
    push_chat("Dealer_Eva", f"Thank you for the {amt}c tip, {state['player_name']}!", "#f472b6")
    open_dealer_eva(f"DEALER EVA: 'So sweet! (+{gain}% Favor -> {state['dealer_fav']}%)'")


def open_passerby(person=None, line=None):
    begin_frame()
    state["passersby_met"] = state.get("passersby_met", 0) + 1
    check_all_achievements()
    save_state()

    if not person:
        person, line = random.choice(PASSERSBY_POOL)

    put("CASINO FLOOR ENCOUNTER", 0, 186, "#38bdf8", 11)
    put(f"TALKING TO: {person.upper()}", 0, 166, "#fbbf24", 9)

    draw_bevel_panel(0, 74, 348, 86, "#0f172a", "#38bdf8", "#020617", "#38bdf8", lw=2)
    # Split long dialogue cleanly across 2 lines
    words = line.split()
    mid = len(words) // 2
    put(" ".join(words[:mid]), 0, 82, "#fef08a", 8)
    put(" ".join(words[mid:]), 0, 62, "#fef08a", 8)

    q = state.get("active_quest")
    if q:
        put(f"CURRENT QUEST: {q['desc']} ({q['prog']}/{q['goal']})", 0, 4, "#34d399", 8)
        btn("MEET SOMEONE ELSE", 0, -48, 210, 32, "#0284c7", open_passerby, 9, "white")
    else:
        btn("ACCEPT SIDE-QUEST", -82, -48, 152, 32, "#059669", accept_passerby_quest, 8, "#fef08a")
        btn("NEXT PASSERBY", 82, -48, 152, 32, "#0284c7", open_passerby, 8, "white")

    btn("FLOOR HUB", -82, -104, 144, 28, "#7c2d12", open_social_floor, 8, "white")
    btn("LOBBY [ESC]", 82, -104, 144, 28, "#334155", home, 8, "white")
    end_frame()


def accept_passerby_quest():
    qtype, desc, goal, reward, fav = random.choice(QUEST_TEMPLATES)
    state["active_quest"] = {"type": qtype, "desc": desc, "goal": goal, "prog": 0, "reward": reward, "fav": fav}
    save_state()
    play_sfx("secret")
    open_social_floor()


def open_relic_shop(msg="Buy permanent passive Lucky Relics!"):
    begin_frame()
    owned = state.get("charms", [])
    put("BLACK MARKET RELIC SHOP", 0, 186, "#a78bfa", 11)
    put(f"COINS: {state['coins']}  |  OWNED: {len(owned)}/{len(RELICS)}", 0, 166, "#fbbf24", 8)

    y = 132
    for key, (name, cost, desc) in RELICS.items():
        has = key in owned
        bg = "#065f46" if has else "#0f172a"
        bd = "#34d399" if has else "#7c3aed"
        draw_bevel_panel(-38, y, 256, 25, bg, "#334155", "#020617", bd, lw=1)
        put(f"{name}: {desc}", -38, y - 5, "#fef08a" if has else "white", 7)
        btn("OWNED" if has else f"{cost}c", 132, y, 70, 24, "#059669" if has else "#7c3aed",
            None if has else (lambda k=key: buy_relic(k)), 7, "#fef08a", enabled=(not has and state["coins"] >= cost))
        y -= 29

    put(msg, 0, -56, "#6ee7b7", 8)
    btn("FLOOR HUB", -82, -104, 144, 28, "#7c2d12", open_social_floor, 8, "white")
    btn("LOBBY [ESC]", 82, -104, 144, 28, "#334155", home, 8, "white")
    end_frame()


def buy_relic(key):
    name, cost, _ = RELICS[key]
    if key in state.get("charms", []) or not try_wager(cost):
        return
    state.setdefault("charms", []).append(key)
    check_all_achievements()
    save_state()
    play_sfx("secret")
    open_relic_shop(f"EQUIPPED: {name}!")


# --- DAILY 3-DIAL VAULT HEIST ---
def open_daily_safe(msg="Crack the 3-digit code (0-9) for +500c!"):
    begin_frame()
    cracked = state.get("safe_cracked", False)
    put("DAILY VIP VAULT SAFE", 0, 186, "#fbbf24", 11)
    put("STATUS: CRACKED!" if cracked else "3-DIGIT COMBINATION LOCK", 0, 166, "#34d399" if cracked else "#38bdf8", 8)

    for idx in range(3):
        dx = -76 + idx * 76
        draw_bevel_panel(dx, 74, 58, 72, "#0f172a", "#fbbf24", "#020617", "#fbbf24", lw=2)
        put(str(safe_dial[idx]), dx, 58, "#fef08a", 22)
        if not cracked:
            btn("▲", dx, 122, 46, 20, "#1e3a8a", lambda i=idx: _spin_dial(i, 1), 8, "#38bdf8")
            btn("▼", dx, 26, 46, 20, "#1e3a8a", lambda i=idx: _spin_dial(i, -1), 8, "#38bdf8")

    put(msg, 0, -14, "#fde047", 8)
    btn("CRACK SAFE (+500c)", 0, -56, 210, 34, "#d97706", try_crack_safe, 9, "#fef08a", enabled=not cracked)
    btn("FLOOR HUB", -82, -104, 144, 28, "#7c2d12", open_social_floor, 8, "white")
    btn("LOBBY [ESC]", 82, -104, 144, 28, "#334155", home, 8, "white")
    end_frame()


def _spin_dial(idx, delta):
    safe_dial[idx] = (safe_dial[idx] + delta) % 10
    play_sfx("click")
    open_daily_safe()


def try_crack_safe():
    if state.get("safe_cracked"):
        return
    # Dynamic daily code seeded by total wins + 7
    target = [(state["wins"] + 3) % 10, 7, (state["losses"] + 5) % 10]
    if safe_dial == target:
        state["safe_cracked"] = True
        state["coins"] += 500
        state["best"] = max(state["best"], state["coins"])
        unlock_achievement("safe_cracked")
        check_all_achievements()
        save_state()
        play_sfx("secret")
        open_daily_safe("VAULT OPENED!! +500 VIP COINS!")
    else:
        hints = ["HOT!" if abs(safe_dial[i] - target[i]) <= 1 else "COLD" for i in range(3)]
        play_sfx("boom")
        open_daily_safe(f"LOCKED! Tumblers: {hints[0]} | {hints[1]} | {hints[2]}")


# --- CAREER STATS, TROPHY ROOM & SPOILER-FREE README ---
def open_stats():
    begin_frame()
    unlock_achievement("stat_nerd")
    total_games = state["wins"] + state["losses"]
    win_rate = round((state["wins"] / total_games) * 100, 1) if total_games > 0 else 0.0
    rank_name, rank_col = get_vip_rank()

    put("CAREER CASINO STATISTICS", 0, 186, "#fbbf24", 12)
    put(f"VIP STATUS: {rank_name}", 0, 165, rank_col, 9)

    rows = [
        ("Current Bankroll", f"{state['coins']} Coins", "#fbbf24"),
        ("All-Time Best", f"{state['best']} Coins", "#34d399"),
        ("Biggest Single Win", f"+{state['biggest_win']} Coins", "#38bdf8"),
        ("Record (W - L)", f"{state['wins']}W - {state['losses']}L ({win_rate}%)", "#6ee7b7"),
        ("Dealer Favor & Relics", f"{state['dealer_fav']}%  |  {len(state.get('charms', []))}/{len(RELICS)} Relics", "#f472b6"),
        ("Social & Quests", f"{state['passersby_met']} Met  |  {state['quests_completed']} Quests", "#a78bfa"),
        ("Trophies Unlocked", f"{len(state['unlocked'])} / {len(ACHIEVEMENTS)}", "#fde047"),
    ]

    y = 126
    for label, val, col in rows:
        draw_bevel_panel(0, y, 326, 26, "#0f172a", "#334155", "#020617", "#334155", lw=1)
        put(f"{label}:", -78, y - 6, "#94a3b8", 8)
        put(val, 80, y - 6, col, 8)
        y -= 32

    btn("LOBBY [ESC]", 0, -134, 150, 28, "#334155", home, 9)
    end_frame()


def change_trophy_page(delta):
    per_page = 8
    total_pages = max(1, (len(ACHIEVEMENTS) + per_page - 1) // per_page)
    state["trophy_page"] = (state["trophy_page"] + delta) % total_pages
    play_sfx("click")
    open_achievements()


def open_achievements():
    begin_frame()
    items = list(ACHIEVEMENTS.items())
    per_page = 8
    total_pages = max(1, (len(items) + per_page - 1) // per_page)
    page = state["trophy_page"] % total_pages
    chunk = items[page * per_page : (page + 1) * per_page]

    put(f"TROPHY ROOM (PAGE {page + 1}/{total_pages})", 0, 186, "#fbbf24", 12)
    put(f"Unlocked: {len(state['unlocked'])}/{len(ACHIEVEMENTS)}  |  [R] Print README.md", 0, 166, "#6ee7b7", 8)

    y = 132
    for key, (title, desc) in chunk:
        done = key in state["unlocked"]
        bg = "#065f46" if done else "#0f172a"
        bd = "#fbbf24" if done else "#334155"
        icon = "\u2605" if done else "\u2610"
        draw_bevel_panel(0, y, 342, 25, bg, "#34d399" if done else "#1e293b", "#020617", bd, lw=1)
        put(f"{icon} {title.strip()}:", -98, y - 6, "#fef08a" if done else "#64748b", 8)
        put(desc, 56, y - 6, "#e2e8f0" if done else "#475569", 7)
        y -= 30

    btn("< PREV", -115, -138, 86, 26, "#1e293b", lambda: change_trophy_page(-1), 9, "#fbbf24")
    btn("LOBBY [ESC]", 0, -138, 118, 26, "#334155", home, 9)
    btn("NEXT >", 115, -138, 86, 26, "#1e293b", lambda: change_trophy_page(1), 9, "#fbbf24")
    end_frame()


def export_github_readme():
    lines = [
        "# Quantum Casino 4.0 (Python Turtle Multiplayer Edition)",
        "",
        "Zero-dependency RPG arcade casino built with Python's standard `turtle` library.",
        "",
        "## 8 Animated Games",
        "- **3-Reel Slots:** Mechanical lever pull & staggered reel locks (up to `15x`).",
        "- **European Roulette:** Spinning color wheel & orbiting ball (`2x` / `14x`).",
        "- **Lucky 7 Dice:** Tumbling pip dice (`2x` Under/Over, `5x` Exact 7).",
        "- **Blackjack:** Sliding cards, `2.5x` Natural 21, Hit, Stand, and Double Down.",
        "- **Hi-Lo Cards:** Face-down card flips (`2x` Higher/Lower, `6x` Exact Match).",
        "- **Crash Rocket:** Live multiplier climb—cash out before explosion!",
        "- **Mines (5x5):** Uncover hidden gems and avoid the bombs.",
        "- **Money Balloon:** Pump against a 10-second timer before it pops.",
        "",
        "## Living Casino Floor & Multiplayer",
        "- **Multiplayer Rivals & Live Chat:** Compete against floor rivals, chat in rooms, and climb the Global World Leaderboard.",
        "- **Dealer Favorability & Passersby Quests:** Tip Dealer Eva for permanent payout boosts and complete floor side-quests.",
        "- **Black Market Relics & Infinite Prestige:** Equip 6 passive charms and ascend past Quantum Overlord into Infinite Prestige tiers.",
        "- **60+ Achievements & Secrets:** Cryptic clues in the Trophy Room—no spoilers here!",
    ]
    readme_str = "\n".join(lines) + "\n"
    print("\n--- COPY BELOW FOR YOUR GITHUB README.md ---\n")
    print(readme_str)
    try:
        with open(os.path.join(BASE_DIR, "README.md"), "w", encoding="utf-8") as f:
            f.write(readme_str)
    except Exception:
        pass
    play_sfx("secret")
    home("Spoiler-free README.md printed to console!")
# --- VIP BONUS WHEEL & SPOILER-FREE BARTENDER AI ---
WHEEL_PRIZES = [
    ("+50", 50, "#2563eb"),
    ("FEVER!", 0, "#f43f5e"),
    ("+100", 100, "#059669"),
    ("+25", 25, "#475569"),
    ("+500", 500, "#d97706"),
    ("+150", 150, "#7c3aed"),
]

def draw_wheel_ui(angle=0, status="Spin the VIP Bonus Wheel!", interactive=True):
    begin_frame()
    state["space_fn"] = spin_bonus_wheel if (interactive and state["wheel_ready"]) else None
    put("VIP BONUS PRIZE WHEEL", 0, 186, "#fbbf24", 12)
    put(status, 0, 166, "#6ee7b7", 9)

    wx, wy, rad = 0, 38, 76
    draw_bevel_panel(wx, wy, 174, 174, "#3b180b", "#d97706", "#1c0a04", "#fbbf24", lw=3)

    for i, (label, _, seg_col) in enumerate(WHEEL_PRIZES):
        a1 = math.radians(angle + i * 60)
        a2 = math.radians(angle + (i + 1) * 60)
        amid = math.radians(angle + i * 60 + 30)

        pen.color("#fbbf24", seg_col)
        pen.goto(wx, wy)
        pen.begin_fill()
        pen.pendown()
        pen.goto(wx + rad * math.cos(a1), wy + rad * math.sin(a1))
        pen.goto(wx + rad * math.cos(a2), wy + rad * math.sin(a2))
        pen.goto(wx, wy)
        pen.end_fill()
        pen.penup()

        tx = wx + (rad * 0.62) * math.cos(amid)
        ty = wy + (rad * 0.62) * math.sin(amid) - 5
        put(label, tx, ty, "white", 8)

    draw_rect(wx, wy, 24, 24, "#fbbf24", "#78350f", lw=2)
    draw_rect(wx, wy + rad + 6, 12, 14, "#fef08a", "#dc2626", lw=2)

    can_spin = interactive and state["wheel_ready"]
    btn("SPIN WHEEL! [SPACE]" if can_spin else "PLAY 5 ROUNDS TO UNLOCK", 0, -82, 210, 34, "#059669", spin_bonus_wheel, 10, enabled=can_spin)
    btn("LOBBY [ESC]", 0, -130, 140, 28, "#334155", home, 10, enabled=interactive)

def open_bonus_wheel(angle=0, status="Spin the VIP Bonus Wheel!"):
    draw_wheel_ui(angle, status, interactive=True)
    end_frame()

def spin_bonus_wheel():
    if not state["wheel_ready"] or state["busy"]:
        return
    state["wheel_ready"] = False
    state["rounds_played"] = 0
    unlock_achievement("wheel_spin")

    win_idx = random.randint(0, len(WHEEL_PRIZES) - 1)
    target_angle = 90 - (win_idx * 60 + 30) + 720
    steps = 16

    def _step(i):
        prog = 1 - ((1 - (i + 1) / steps) ** 2)
        draw_wheel_ui(target_angle * prog, "Spinning...", interactive=False)
        if i % 3 == 0:
            play_sfx("click")

    def _done():
        _, coins_won, _ = WHEEL_PRIZES[win_idx]
        if coins_won > 0:
            state["coins"] += coins_won
            state["best"] = max(state["best"], state["coins"])
            if coins_won >= 500:
                unlock_achievement("lucky_wheel_500")
            msg = f"WHEEL PRIZE: Won +{coins_won} VIP Coins!"
        else:
            state["streak"] = max(state["streak"], 3)
            msg = "WHEEL PRIZE: Instant 2X Fever Mode!"

        check_all_achievements()
        save_state()
        play_sfx("secret")
        open_bonus_wheel(target_angle, msg)

    run_anim(steps, 40, _step, _done)
# --- ANIMATED BARTENDER LOUNGE & INFINITE AI DRINKS ---
DRINKS = ["Martini", "Old Fashioned", "Espresso", "Champagne", "Ginger Ale"]
DRINK_PREFIXES = [
    "Quantum", "Nebula", "Celestial", "Crimson", "Golden", "Astral",
    "Chronos", "Velvet", "Supernova", "Emerald", "Obsidian", "Solar",
    "Phantom", "Royal", "Diamond", "Midnight", "Cyber", "Inferno"
]
DRINK_CORES = [
    "Dragon", "Phoenix", "Stardust", "Lotus", "Vortex", "Ambrosia",
    "Eclipse", "Mirage", "Comet", "Aether", "Saffron", "Nectar",
    "Thunder", "Tempest", "Crown", "Spark", "Horizon", "Oracle"
]
DRINK_STYLES = [
    "Elixir", "Martini", "Fizz", "Reserve", "Tonic", "Infusion",
    "Old Fashioned", "Spritz", "Draft", "Nectar", "Shot", "Sangria"
]
DRINK_COLORS = ["#f43f5e", "#38bdf8", "#a855f7", "#34d399", "#fbbf24", "#fb923c"]
MILESTONES = [5, 10, 20, 50, 100, 250, 500, 1000, 2500, 5000]

def is_secret_drink_milestone(count):
    return count in MILESTONES or (count > 5000 and count % 1000 == 0)

def generate_ai_secret_drink(count):
    rng = random.Random(count * 7919)
    name = f"{rng.choice(DRINK_PREFIXES)} {rng.choice(DRINK_CORES)} {rng.choice(DRINK_STYLES)}"
    color = rng.choice(DRINK_COLORS)
    bonus = min(5000, max(50, int(count * 3)))
    return name, color, bonus

def draw_bartender_scene(shake_dx=0, shake_dy=0, glass_fill=0.0, liquid_col="#38bdf8", msg="", interactive=True):
    begin_frame()
    state["space_fn"] = serve_animated_drink if interactive else None
    put("THE QUANTUM LOUNGE", 0, 186, "#fbbf24", 12)
    put(f"Drink: {state['drink_name']}  |  Served: {state['drinks']}", 0, 166, "#6ee7b7", 9)

    draw_bevel_panel(0, -18, 326, 16, "#78350f", "#fbbf24", "#451a03", "#fbbf24", lw=2)
    draw_rect(0, -52, 304, 52, "#451a03", "#78350f", lw=1)

    bx = -55
    draw_rect(bx, 32, 54, 62, "#1e293b", "#94a3b8", lw=2)
    draw_rect(bx, 34, 18, 56, "#f8fafc", "#cbd5e1", lw=1)
    draw_rect(bx, 54, 16, 8, "#dc2626", "#991b1b", lw=1)
    draw_rect(bx, 82, 36, 36, "#fde68a", "#b45309", lw=2)
    draw_rect(bx - 7, 86, 5, 5, "#0f172a", "#0f172a", lw=1)
    draw_rect(bx + 7, 86, 5, 5, "#0f172a", "#0f172a", lw=1)

    sx = bx + 44 + shake_dx
    sy = 46 + shake_dy
    draw_rect(sx, sy, 22, 38, "#cbd5e1", "#475569", lw=2)
    draw_rect(sx, sy + 22, 14, 8, "#94a3b8", "#475569", lw=1)

    gx, gy = 65, 16
    draw_rect(gx, gy - 24, 24, 4, "#e2e8f0", "#94a3b8", lw=1)
    draw_rect(gx, gy - 12, 4, 20, "#e2e8f0", "#94a3b8", lw=1)
    draw_rect(gx, gy + 12, 34, 30, "#0f172a", "#e2e8f0", lw=2)

    if glass_fill > 0:
        lh = max(4, int(24 * glass_fill))
        draw_rect(gx, gy + 12 - (24 - lh) / 2, 28, lh, liquid_col, liquid_col, lw=1)
        for b_idx in range(3):
            bub_x = gx - 8 + b_idx * 8
            bub_y = gy + 4 + ((b_idx * 7 + int(glass_fill * 20)) % 18)
            draw_rect(bub_x, bub_y, 3, 3, "white", "white", lw=1)

    put(msg, 0, -96, "#fde047", 9)
    btn("ORDER DRINK [SPACE]", 0, -134, 230, 34, "#d97706", serve_animated_drink, 10, "#fef08a", enabled=interactive)

def open_bar_lounge():
    draw_bartender_scene(msg="Click ORDER DRINK [SPACE] to mix a cocktail!")
    end_frame()

def serve_animated_drink():
    if state["busy"]:
        return
    state["drinks"] += 1
    d = state["drinks"]

    if is_secret_drink_milestone(d):
        name, liq_col, bonus = generate_ai_secret_drink(d)
        is_secret = True
    else:
        choices = [x for x in DRINKS if x != state["drink_name"]]
        name = random.choice(choices)
        liq_col = random.choice(DRINK_COLORS)
        bonus = 0
        is_secret = False

    def _step(i):
        if i < 6:
            dx = 8 if i % 2 == 0 else -8
            dy = 10 if i % 2 == 0 else -6
            draw_bartender_scene(dx, dy, 0.0, liq_col, "Bartender is shaking...", interactive=False)
        else:
            fill = (i - 5) / 3.0
            draw_bartender_scene(0, 0, fill, liq_col, "Pouring...", interactive=False)

    def _done():
        state["drink_name"] = name
        if is_secret:
            state["coins"] += bonus
            state["best"] = max(state["best"], state["coins"])
            unlock_achievement("secret_hunter")
            if d >= 5:
                unlock_achievement("drink_5")
            if d >= 10:
                unlock_achievement("drink_10")
            if d >= 20:
                unlock_achievement("drink_20")
            if d >= 50:
                unlock_achievement("drink_50")
            check_all_achievements()
            save_state()
            play_sfx("secret")
            msg = f"SECRET MIX: {name} (+{bonus} Coins)!"
        else:
            save_state()
            play_sfx("click")
            msg = f"Served {name}! ({d} total drinks)"

        draw_bartender_scene(0, 0, 1.0, liq_col, msg, interactive=True)
        end_frame()

    run_anim(9, 45, _step, _done)
# --- ANIMATED 3-REEL SLOTS (GRAPHICAL ICONS) & EUROPEAN ROULETTE ---
SLOT_SYMBOLS = [
    ("777", 15, 2),
    ("GEM", 8, 3),
    ("BELL", 5, 4),
    ("CHERRY", 3, 6),
]

def draw_slot_icon(x, y, sym):
    """Draws custom multi-layered vector casino icons inside each slot reel."""
    if sym == "777":
        # Triple layered neon-gold 777 jackpot emblem
        for dx, dy, col in [(-14, -4, "#b45309"), (14, -4, "#b45309"), (0, 2, "#fbbf24")]:
            pen.color(col)
            pen.pensize(4)
            pen.goto(x + dx - 9, y + dy + 11)
            pen.pendown()
            pen.goto(x + dx + 9, y + dy + 11)
            pen.goto(x + dx - 3, y + dy - 12)
            pen.penup()
        pen.pensize(1)
        put("777", x, y - 16, "#fef08a", 8)

    elif sym == "GEM":
        # Faceted cyan/sapphire diamond polygon
        pts = [(x, y + 18), (x + 17, y + 5), (x, y - 16), (x - 17, y + 5)]
        pen.color("#bae6fd", "#0284c7")
        pen.pensize(2)
        pen.goto(pts[0][0], pts[0][1])
        pen.begin_fill()
        pen.pendown()
        for px, py in pts[1:] + [pts[0]]:
            pen.goto(px, py)
        pen.end_fill()
        pen.penup()
        # Inner bright facet highlight
        draw_rect(x, y + 4, 14, 7, "#7dd3fc", "#e0f2fe", lw=1)
        pen.pensize(1)

    elif sym == "BELL":
        # Golden liberty casino bell + clapper
        draw_rect(x, y - 13, 8, 7, "#b45309", "#fef08a", lw=1)
        pts = [(x - 8, y + 14), (x + 8, y + 14), (x + 17, y - 9), (x - 17, y - 9)]
        pen.color("#fef08a", "#f59e0b")
        pen.pensize(2)
        pen.goto(pts[0][0], pts[0][1])
        pen.begin_fill()
        pen.pendown()
        for px, py in pts[1:] + [pts[0]]:
            pen.goto(px, py)
        pen.end_fill()
        pen.penup()
        draw_rect(x, y + 16, 8, 5, "#fbbf24", "#fef08a", lw=1)
        pen.pensize(1)

    elif sym == "CHERRY":
        # Twin ruby cherries with green stems & leaf
        pen.color("#22c55e")
        pen.pensize(2)
        pen.goto(x - 10, y - 4)
        pen.pendown()
        pen.goto(x + 2, y + 15)
        pen.goto(x + 11, y - 6)
        pen.penup()
        draw_rect(x + 7, y + 14, 10, 5, "#16a34a", "#86efac", lw=1)
        # Left & right glossy cherries
        draw_rect(x - 10, y - 7, 14, 14, "#dc2626", "#fca5a5", lw=1)
        draw_rect(x - 12, y - 5, 4, 4, "#fee2e2", "#fee2e2", lw=1)
        draw_rect(x + 11, y - 9, 14, 14, "#b91c1c", "#fca5a5", lw=1)
        draw_rect(x + 9, y - 7, 4, 4, "#fee2e2", "#fee2e2", lw=1)
        pen.pensize(1)

    else:
        put(sym, x, y - 11, "#fbbf24", 15)

def draw_slot_frame(reels, msg, col="#fbbf24", lever_down=False, interactive=True):
    b = state["bet"]
    top_bar(f"SLOTS (BET: {b})", True, open_slots)
    state["space_fn"] = spin_slots if interactive else None

    draw_bevel_panel(0, 52, 298, 80, "#1e293b", "#fbbf24", "#020617", "#fbbf24", lw=2)
    pen.color("#cbd5e1")
    pen.pensize(4)
    pen.goto(154, 52)
    pen.pendown()
    pen.goto(170, 26 if lever_down else 80)
    pen.penup()
    pen.pensize(1)
    draw_rect(170, 26 if lever_down else 80, 15, 15, "#dc2626", "#fef08a", lw=2)

    for idx, sym in enumerate(reels):
        rx = (idx - 1) * 90
        draw_bevel_panel(rx, 52, 80, 60, "#0f172a", "#38bdf8", "#020617", "#fbbf24", lw=2)
        draw_slot_icon(rx, 52, sym)

    put(msg, 0, -4, "white", 10)
    btn(f"SPIN ({b}) [SPACE]", 0, -56, 236, 40, "#2563eb", spin_slots, 11, enabled=(interactive and state["coins"] >= b))
    btn("LOBBY [ESC]", 0, -112, 150, 28, "#334155", home, 9, enabled=interactive)

def open_slots(reels=("?", "?", "?"), msg="Triple: 3x-15x | Pair: 1.5x", col="#fbbf24"):
    draw_slot_frame(reels, msg, col, lever_down=False, interactive=True)
    end_frame()

def spin_slots():
    if state["busy"]:
        return
    w = state["bet"]
    if not try_wager(w):
        open_slots(("!", "!", "!"), "Not enough coins! Reload in Lobby.", "#f87171")
        return

    pool = [sym for sym, _, weight in SLOT_SYMBOLS for _ in range(weight)]
    payouts = {sym: mult for sym, mult, _ in SLOT_SYMBOLS}
    final = [random.choice(pool), random.choice(pool), random.choice(pool)]

    def _step(i):
        r1 = final[0] if i >= 4 else random.choice(pool)
        r2 = final[1] if i >= 7 else random.choice(pool)
        r3 = final[2] if i >= 9 else random.choice(pool)
        draw_slot_frame((r1, r2, r3), "Spinning reels...", "#94a3b8", lever_down=(i < 3), interactive=False)
        if i in (0, 4, 7):
            play_sfx("click")

    def _done():
        r1, r2, r3 = final
        if r1 == r2 == r3:
            win = record_win(w, payouts[r1])
            open_slots((r1, r2, r3), f"TRIPLE {r1}! +{win} coins!", "#34d399")
        elif r1 == r2 or r2 == r3 or r1 == r3:
            win = record_win(w, 1.5)
            open_slots((r1, r2, r3), f"PAIR! +{win} coins!", "#38bdf8")
        else:
            record_loss(w)
            open_slots((r1, r2, r3), "No match. Spin again!", "#f87171")

    run_anim(10, 42, _step, _done)

# --- EUROPEAN ROULETTE ---
REDS = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
WHEEL_ORDER = [
    0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10,
    5, 24, 16, 33, 1, 20, 14, 31, 9, 22, 18, 29, 7, 28, 12, 35, 3, 26
]

def draw_wheel_scene(angle_deg, ball_deg, box_txt, msg, col, interactive=True):
    b = state["bet"]
    can_bet = interactive and state["coins"] >= b
    top_bar(f"ROULETTE (BET: {b})", True, open_roulette)

    wx, wy, rad = -68, 54, 46
    draw_bevel_panel(wx, wy, 108, 108, "#3b180b", "#fbbf24", "#1c0a04", "#fbbf24", lw=2)
    for i in range(12):
        seg_col = "#059669" if i == 0 else ("#dc2626" if i % 2 == 1 else "#0f172a")
        a1 = math.radians(angle_deg + i * 30)
        a2 = math.radians(angle_deg + (i + 1) * 30)
        pen.color("#fbbf24", seg_col)
        pen.goto(wx, wy)
        pen.begin_fill()
        pen.pendown()
        pen.goto(wx + rad * math.cos(a1), wy + rad * math.sin(a1))
        pen.goto(wx + rad * math.cos(a2), wy + rad * math.sin(a2))
        pen.goto(wx, wy)
        pen.end_fill()
        pen.penup()

    draw_rect(wx, wy, 18, 18, "#fbbf24", "#78350f", lw=1)
    bx = wx + (rad - 10) * math.cos(math.radians(ball_deg))
    by = wy + (rad - 10) * math.sin(math.radians(ball_deg))
    draw_rect(bx, by, 7, 7, "white", "#0f172a", lw=1)

    draw_bevel_panel(66, 54, 138, 64, "#0f172a", "#38bdf8", "#020617", "#fbbf24", lw=2)
    put(box_txt, 66, 42, col, 15)

    put(msg, 0, -10, "white", 10)
    btn("RED 2x", -114, -56, 102, 38, "#dc2626", lambda: spin_roul("red"), 10, enabled=can_bet)
    btn("BLACK 2x", 0, -56, 108, 38, "#1e293b", lambda: spin_roul("black"), 10, enabled=can_bet)
    btn("GREEN 14x", 116, -56, 110, 38, "#059669", lambda: spin_roul("green"), 10, enabled=can_bet)
    btn("LOBBY [ESC]", 0, -112, 150, 28, "#334155", home, 9, enabled=interactive)

def open_roulette(box_txt="--", msg="Red/Black 2x | Green 0 = 14x", col="white"):
    draw_wheel_scene(0, 90, box_txt, msg, col, interactive=True)
    end_frame()

def spin_roul(ch):
    if state["busy"]:
        return
    w = state["bet"]
    if not try_wager(w):
        open_roulette("--", "Not enough coins!", "#f87171")
        return

    r = random.randint(0, 36)
    col = "green" if r == 0 else ("red" if r in REDS else "black")
    hx = "#34d399" if col == "green" else ("#f87171" if col == "red" else "white")

    def _step(i):
        preview = WHEEL_ORDER[(r + i * 5) % 37]
        draw_wheel_scene(i * 42, -i * 68, f"{preview} ...", "Wheel spinning...", "#fbbf24", interactive=False)
        if i % 2 == 0:
            play_sfx("click")

    def _done():
        if ch == col:
            win = record_win(w, 14 if col == "green" else 2)
            open_roulette(f"{r} {col.upper()}", f"WIN! +{win} coins!", hx)
        else:
            record_loss(w)
            open_roulette(f"{r} {col.upper()}", "No match. Try again!", hx)

    run_anim(9, 45, _step, _done)
# --- DICE & HI-LO CARDS ---
PIP_MAP = {
    1: [(0, 0)],
    2: [(-12, 12), (12, -12)],
    3: [(-12, 12), (0, 0), (12, -12)],
    4: [(-12, 12), (12, 12), (-12, -12), (12, -12)],
    5: [(-12, 12), (12, 12), (0, 0), (-12, -12), (12, -12)],
    6: [(-12, 12), (12, 12), (-12, 0), (12, 0), (-12, -12), (12, -12)],
}

def draw_die(x, y, val):
    draw_rect(x + 3, y - 4, 48, 48, "#020617", "#020617", lw=1)
    draw_rect(x, y, 48, 48, "#fffbeb", "#0f172a", lw=2)
    draw_rect(x, y, 42, 42, "#fffbeb", "#fde68a", lw=1)
    pip_col = "#dc2626" if val in (1, 4) else "#0f172a"
    for px, py in PIP_MAP.get(val, []):
        draw_rect(x + px, y + py, 6, 6, pip_col, pip_col, lw=1)

def draw_dice_scene(d1, d2, off1=(0, 0), off2=(0, 0), msg="Under/Over 2x | Exact 7 = 5x", col="white", interactive=True):
    b = state["bet"]
    can_bet = interactive and state["coins"] >= b
    top_bar(f"DICE (BET: {b})", True, open_dice)
    draw_die(-44 + off1[0], 56 + off1[1], d1)
    draw_die(44 + off2[0], 56 + off2[1], d2)
    put(msg, 0, -4, col, 10)
    btn("UNDER 2x", -114, -54, 104, 40, "#2563eb", lambda: roll_dice("under"), 10, enabled=can_bet)
    btn("SEVEN 5x", 0, -54, 104, 40, "#d97706", lambda: roll_dice("7"), 10, enabled=can_bet)
    btn("OVER 2x", 114, -54, 104, 40, "#2563eb", lambda: roll_dice("over"), 10, enabled=can_bet)
    btn("LOBBY [ESC]", 0, -112, 150, 28, "#334155", home, 9, enabled=interactive)

def open_dice(msg="Under/Over 2x | Exact 7 = 5x", col="white"):
    draw_dice_scene(3, 4, msg=msg, col=col, interactive=True)
    end_frame()

def roll_dice(ch):
    if state["busy"]:
        return
    w = state["bet"]
    if not try_wager(w):
        open_dice("Not enough coins!", "#f87171")
        return

    d1, d2 = random.randint(1, 6), random.randint(1, 6)
    bounces = [(-14, 14), (12, -10), (-8, 9), (6, -5), (-3, 3)]

    def _step(i):
        bx, by = bounces[i]
        draw_dice_scene(random.randint(1, 6), random.randint(1, 6), (bx, by), (-bx, -by), "Rolling...", "#fbbf24", interactive=False)
        if i % 2 == 0:
            play_sfx("click")

    def _done():
        t = d1 + d2
        mult = 5 if (ch == "7" and t == 7) else (2 if (ch == "under" and t < 7) or (ch == "over" and t > 7) else 0)
        if mult:
            win = record_win(w, mult)
            draw_dice_scene(d1, d2, msg=f"ROLLED {t}! WIN +{win} coins!", col="#34d399", interactive=True)
        else:
            record_loss(w)
            draw_dice_scene(d1, d2, msg=f"ROLLED {t}. No match!", col="#f87171", interactive=True)
        end_frame()

    run_anim(len(bounces), 45, _step, _done)

# --- CARD ENGINE (HI-LO & BLACKJACK) ---
SUITS = ["\u2660", "\u2665", "\u2666", "\u2663"]
RANKS = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]

def draw_card_item():
    return (random.choice(RANKS), random.choice(SUITS))

def slide_card_async(target_x, target_y, val, suit, hidden=False, redraw_fn=None, done_fn=None):
    shoe_x, shoe_y = 175, 115
    fractions = (0.35, 0.72)

    def _step(i):
        t = fractions[i]
        if redraw_fn:
            redraw_fn()
        draw_card(shoe_x + (target_x - shoe_x) * t, shoe_y + (target_y - shoe_y) * t, val, suit, hidden=hidden)

    run_anim(len(fractions), 30, _step, done_fn)

def open_hilo(prev_card=None, msg="Guess next card (2 through Ace)", col="#fbbf24"):
    cur_r, cur_s = hilo["c"]
    b = state["bet"]
    can_bet = state["coins"] >= b
    top_bar(f"HI-LO (BET: {b})", True, open_hilo)

    if prev_card:
        draw_card(-46, 54, prev_card[0], prev_card[1])
        put("->", 0, 46, "#fbbf24", 14)
        draw_card(46, 54, cur_r, cur_s)
    else:
        draw_card(0, 54, cur_r, cur_s)

    put(msg, 0, -4, col, 10)
    btn("HIGHER 2x", -114, -54, 104, 40, "#059669", lambda: play_hilo("high"), 10, enabled=can_bet and cur_r < 14)
    btn("LOWER 2x", 0, -54, 102, 40, "#dc2626", lambda: play_hilo("low"), 10, enabled=can_bet and cur_r > 2)
    btn("SAME 6x", 114, -54, 98, 40, "#d97706", lambda: play_hilo("same"), 10, enabled=can_bet)
    btn("LOBBY [ESC]", 0, -112, 150, 28, "#334155", home, 9)
    end_frame()

def play_hilo(ch):
    if state["busy"]:
        return
    w = state["bet"]
    old_card = hilo["c"]
    if not try_wager(w):
        open_hilo(None, "Not enough coins!", "#f87171")
        return

    nxt_card = draw_card_item()

    def hilo_mid():
        top_bar(f"HI-LO (BET: {w})", True, open_hilo)
        draw_card(-46, 54, old_card[0], old_card[1])
        put("->", 0, 46, "#fbbf24", 14)
        put("Flipping card...", 0, -4, "#94a3b8", 10)

    def _finish():
        hilo["c"] = nxt_card
        old_r, nxt_r = old_card[0], nxt_card[0]
        mult = 6 if (ch == "same" and nxt_r == old_r) else (2 if (ch == "high" and nxt_r > old_r) or (ch == "low" and nxt_r < old_r) else 0)
        if mult:
            win = record_win(w, mult)
            open_hilo(old_card, f"WIN! +{win} coins!", "#34d399")
        else:
            record_loss(w)
            open_hilo(old_card, "Wrong guess!", "#f87171")

    slide_card_async(46, 54, 0, "", hidden=True, redraw_fn=hilo_mid, done_fn=_finish)
# --- BLACKJACK ---
def score(hand):
    total = sum(11 if r == 14 else (10 if r >= 10 else r) for r, _ in hand)
    aces = sum(1 for r, _ in hand if r == 14)
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total

def draw_bj_scene(msg="Press DEAL [SPACE] to start!", col="#fbbf24", interactive=True):
    active_bet = bj["bet"] if bj["on"] else state["bet"]
    top_bar(f"BLACKJACK (BET: {active_bet})", True, open_bj)

    can_deal = interactive and not bj["on"] and state["coins"] >= state["bet"]
    can_act = interactive and bj["on"]
    can_dbl = interactive and bj["on"] and len(bj["p"]) == 2 and state["coins"] >= bj["bet"]

    state["space_fn"] = bj_hit if can_act else (bj_deal if can_deal else None)
    state["s_fn"] = bj_stand if can_act else None
    state["d_fn"] = bj_dbl if can_dbl else None

    put("DEALER", -135, 80, "#cbd5e1", 10)
    if bj["d"]:
        if bj["on"]:
            draw_card(-45, 76, bj["d"][0][0], bj["d"][0][1])
            draw_card(5, 76, 0, "", hidden=True)
        else:
            put(f"({score(bj['d'])})", -135, 62, "#fbbf24", 10)
            for i, (r, s) in enumerate(bj["d"]):
                draw_card(-55 + i * 48, 76, r, s)

    put("YOU", -135, 14, "#cbd5e1", 10)
    if bj["p"]:
        put(f"({score(bj['p'])})", -135, -4, "#fbbf24", 10)
        for i, (r, s) in enumerate(bj["p"]):
            draw_card(-55 + i * 48, 10, r, s)

    put(msg, 0, -40, col, 10)
    btn("DEAL", -132, -74, 76, 36, "#059669", bj_deal, 10, enabled=can_deal)
    btn("HIT", -44, -74, 72, 36, "#2563eb", bj_hit, 10, enabled=can_act)
    btn("STAND", 44, -74, 80, 36, "#dc2626", bj_stand, 10, enabled=can_act)
    btn("DBL", 132, -74, 72, 36, "#d97706", bj_dbl, 10, enabled=can_dbl)
    btn("LOBBY [ESC]", 0, -124, 150, 28, "#334155", home, 9, enabled=interactive)

def open_bj(msg="Press DEAL [SPACE] to start!", col="#fbbf24"):
    draw_bj_scene(msg, col, interactive=True)
    end_frame()

def bj_deal():
    if bj["on"] or state["busy"]:
        return
    w = state["bet"]
    if not try_wager(w):
        open_bj("Finish hand or reload coins!", "#f87171")
        return

    bj["bet"] = w
    bj["p"] = []
    bj["d"] = []
    bj["on"] = True

    p1, d1 = draw_card_item(), draw_card_item()
    p2, d2 = draw_card_item(), draw_card_item()

    def _after_deal():
        if score(bj["p"]) == 21:
            bj["on"] = False
            if score(bj["d"]) == 21:
                state["coins"] += w
                save_state()
                open_bj(f"BOTH BLACKJACK! Push ({w} returned).", "white")
            else:
                win = record_win(w, 2.5)
                open_bj(f"NATURAL BLACKJACK! +{win} coins!", "#34d399")
        else:
            open_bj("HIT [SPACE], STAND [S], or DBL [D]", "#fbbf24")

    def _step4():
        bj["p"].append(p2)
        play_sfx("click")
        slide_card_async(5, 76, 0, "", hidden=True,
                         redraw_fn=lambda: draw_bj_scene("Dealing...", "#94a3b8", False),
                         done_fn=lambda: (bj["d"].append(d2), _after_deal()))

    def _step3():
        bj["d"].append(d1)
        play_sfx("click")
        slide_card_async(-7, 10, p2[0], p2[1],
                         redraw_fn=lambda: draw_bj_scene("Dealing...", "#94a3b8", False),
                         done_fn=_step4)

    def _step2():
        bj["p"].append(p1)
        play_sfx("click")
        slide_card_async(-45, 76, d1[0], d1[1],
                         redraw_fn=lambda: draw_bj_scene("Dealing...", "#94a3b8", False),
                         done_fn=_step3)

    slide_card_async(-55, 10, p1[0], p1[1],
                     redraw_fn=lambda: draw_bj_scene("Dealing...", "#94a3b8", False),
                     done_fn=_step2)

def bj_hit():
    if not bj["on"] or state["busy"]:
        return
    card = draw_card_item()
    tx = -55 + len(bj["p"]) * 48

    def _after_hit():
        bj["p"].append(card)
        play_sfx("click")
        s = score(bj["p"])
        if s > 21:
            bj["on"] = False
            record_loss(bj["bet"])
            open_bj(f"BUST ({s})! Over 21.", "#f87171")
        elif s == 21:
            bj_stand()
        else:
            open_bj("HIT [SPACE] or STAND [S]?", "#fbbf24")

    slide_card_async(tx, 10, card[0], card[1],
                     redraw_fn=lambda: draw_bj_scene("Drawing card...", "#94a3b8", False),
                     done_fn=_after_hit)

def bj_dbl():
    w = bj["bet"]
    if not bj["on"] or state["busy"] or len(bj["p"]) != 2 or not try_wager(w):
        return
    bj["bet"] *= 2
    card = draw_card_item()
    tx = -55 + len(bj["p"]) * 48

    def _after_dbl():
        bj["p"].append(card)
        play_sfx("click")
        if score(bj["p"]) > 21:
            bj["on"] = False
            record_loss(bj["bet"])
            open_bj("BUST on Double!", "#f87171")
        else:
            bj_stand()

    slide_card_async(tx, 10, card[0], card[1],
                     redraw_fn=lambda: draw_bj_scene("Doubling down...", "#fbbf24", False),
                     done_fn=_after_dbl)

def bj_stand():
    if not bj["on"] or state["busy"]:
        return
    bj["on"] = False

    def _resolve_dealer():
        p, d, w = score(bj["p"]), score(bj["d"]), bj["bet"]
        if d > 21 or p > d:
            win = record_win(w, 2)
            open_bj(f"YOU WIN! +{win} coins!", "#34d399")
        elif p == d:
            state["coins"] += w
            save_state()
            open_bj(f"PUSH! {w} returned.", "white")
        else:
            record_loss(w)
            open_bj("Dealer wins!", "#f87171")

    def _dealer_draw_loop():
        if score(bj["d"]) < 17:
            card = draw_card_item()
            tx = -55 + len(bj["d"]) * 48
            slide_card_async(tx, 76, card[0], card[1],
                             redraw_fn=lambda: draw_bj_scene("Dealer hits...", "#94a3b8", False),
                             done_fn=lambda: (bj["d"].append(card), play_sfx("click"), _dealer_draw_loop()))
        else:
            _resolve_dealer()

    draw_bj_scene("Dealer reveals hand...", "#94a3b8", False)
    screen.update()
    screen.ontimer(_dealer_draw_loop, 160)
# --- GAME 6: CRASH ROCKET ---
def draw_crash_scene(msg="Launch rocket & Cash Out before crash!", col="#fbbf24"):
    b = crash["bet"] if crash["on"] else state["bet"]
    top_bar(f"CRASH ROCKET (BET: {b})", True, open_crash)

    can_launch = not crash["on"] and state["coins"] >= state["bet"]
    state["space_fn"] = crash_cashout if crash["on"] else (crash_launch if can_launch else None)

    draw_bevel_panel(0, 52, 286, 78, "#0f172a", "#38bdf8", "#020617", "#f43f5e" if crash["crashed"] else "#fbbf24", lw=2)

    prog = min(1.0, (crash["mult"] - 1.0) / 6.0)
    rx = -110 + prog * 210
    ry = 24 + (prog ** 1.3) * 52

    pen.color("#f43f5e" if crash["crashed"] else "#38bdf8")
    pen.pensize(3)
    pen.goto(-110, 24)
    pen.pendown()
    pen.goto(rx, ry)
    pen.penup()
    pen.pensize(1)

    if crash["crashed"]:
        put("BOOM!", rx, ry - 6, "#f43f5e", 11)
        put(f"CRASHED @ {crash['mult']:.2f}x", 0, 50, "#f87171", 15)
    else:
        if crash["on"]:
            draw_rect(rx - 10, ry - 3, 8, 6, "#f97316", "#fef08a", lw=1)
        draw_rect(rx, ry, 15, 10, "#fef08a", "#dc2626", lw=1)
        put(f"{crash['mult']:.2f}x", 0, 50, "#34d399" if crash["on"] else "white", 16)

    put(msg, 0, -4, col, 10)

    if crash["on"]:
        payout = int(round(crash["bet"] * crash["mult"]))
        btn(f"CASH OUT (+{payout}) [SPACE]", 0, -54, 240, 40, "#059669", crash_cashout, 11, "#fef08a")
    else:
        btn(f"LAUNCH ({state['bet']}) [SPACE]", 0, -54, 240, 40, "#be185d", crash_launch, 11, enabled=can_launch)

    btn("LOBBY [ESC]", 0, -112, 150, 28, "#334155", home, 9)

def open_crash(msg="Launch rocket & Cash Out before crash!", col="#fbbf24"):
    crash["crashed"] = False
    draw_crash_scene(msg, col)
    end_frame()

def crash_tick():
    if not crash["on"]:
        return
    step_inc = 0.08 + (crash["mult"] - 1.0) * 0.045
    crash["mult"] = round(crash["mult"] + step_inc, 2)

    if crash["mult"] >= crash["target"]:
        crash["mult"] = crash["target"]
        crash["on"] = False
        crash["crashed"] = True
        play_sfx("boom")
        record_loss(crash["bet"])
        draw_crash_scene(f"ROCKET EXPLODED at {crash['target']:.2f}x!", "#f87171")
        end_frame()
    else:
        draw_crash_scene("Flying... Hit CASH OUT [SPACE]!", "#38bdf8")
        screen.update()
        screen.ontimer(crash_tick, 130)

def crash_launch():
    w = state["bet"]
    if crash["on"] or state["busy"] or not try_wager(w):
        open_crash("Not enough coins!", "#f87171")
        return

    if random.random() < 0.08:
        target = 1.05
    else:
        target = round(min(25.0, 1.15 / (1.0 - random.random() * 0.92)), 2)

    crash.update({"on": True, "crashed": False, "mult": 1.00, "target": target, "bet": w})
    play_sfx("click")
    draw_crash_scene("Liftoff! Hit CASH OUT [SPACE]!", "#38bdf8")
    screen.update()
    screen.ontimer(crash_tick, 130)

def crash_cashout():
    if not crash["on"]:
        return
    crash["on"] = False
    m = crash["mult"]
    if m >= 5.0:
        unlock_achievement("crash_5x")
    if m >= 10.0:
        unlock_achievement("crash_10x")
    win = record_win(crash["bet"], m)
    draw_crash_scene(f"CASHED OUT @ {m:.2f}x! +{win} coins!", "#34d399")
    end_frame()

# --- GAME 7: 5x5 MINES ---
def mines_mult():
    safe = len(mines["revealed"])
    return round(1.0 + safe * 0.35 + (safe ** 1.35) * 0.12, 2)

def draw_mines_scene(msg="Click tiles to find Gems! Avoid 4 Bombs.", col="#fbbf24", exploded=-1):
    b = mines["bet"] if mines["on"] else state["bet"]
    top_bar(f"MINES 5x5 (BET: {b})", True, open_mines)

    for idx in range(25):
        r, c = divmod(idx, 5)
        gx = -96 + c * 48
        gy = 92 - r * 26

        if idx == exploded:
            draw_bevel_panel(gx, gy, 42, 22, "#dc2626", "#f87171", "#7f1d1d", "#fef08a", lw=2)
            put("BOMB", gx, gy - 6, "white", 7)
        elif idx in mines["revealed"]:
            draw_bevel_panel(gx, gy, 42, 22, "#059669", "#34d399", "#064e3b", "#6ee7b7", lw=1)
            put("GEM", gx, gy - 6, "#fef08a", 7)
        elif not mines["on"] and mines["grid"] and mines["grid"][idx] == 1:
            draw_rect(gx, gy, 42, 22, "#450a0a", "#f87171", lw=1)
            put("X", gx, gy - 6, "#f87171", 7)
        else:
            bg = "#1e293b" if mines["on"] else "#0f172a"
            bd = "#38bdf8" if mines["on"] else "#334155"
            draw_bevel_panel(gx, gy, 42, 22, bg, "#475569", "#020617", bd, lw=1)
            if mines["on"]:
                buttons.append((gx - 21, gx + 21, gy - 11, gy + 11, lambda i=idx: mines_pick(i)))

    put(msg, 0, -48, col, 9)

    if mines["on"]:
        safe = len(mines["revealed"])
        payout = int(round(mines["bet"] * mines_mult()))
        btn(f"CASH OUT {mines_mult():.2f}x (+{payout})", 0, -86, 230, 34, "#059669", mines_cashout, 10, "#fef08a", enabled=safe > 0)
    else:
        can_start = state["coins"] >= state["bet"]
        btn(f"START MINES ({state['bet']})", 0, -86, 230, 34, "#0d9488", mines_start, 10, enabled=can_start)

    btn("LOBBY [ESC]", 0, -128, 150, 26, "#334155", home, 9)

def open_mines(msg="Uncover safe Gems! 4 Bombs hidden.", col="#fbbf24"):
    draw_mines_scene(msg, col)
    end_frame()

def mines_start():
    w = state["bet"]
    if mines["on"] or state["busy"] or not try_wager(w):
        open_mines("Not enough coins!", "#f87171")
        return
    grid = [1] * 4 + [0] * 21
    random.shuffle(grid)
    mines.update({"on": True, "grid": grid, "revealed": set(), "bet": w})
    play_sfx("click")
    open_mines("Pick a tile! Cash out anytime.", "#38bdf8")

def mines_pick(idx):
    if not mines["on"] or state["busy"] or idx in mines["revealed"]:
        return
    if mines["grid"][idx] == 1:
        mines["on"] = False
        play_sfx("boom")
        record_loss(mines["bet"])
        draw_mines_scene("BOOM! You hit a hidden bomb!", "#f87171", exploded=idx)
        end_frame()
    else:
        mines["revealed"].add(idx)
        play_sfx("click")
        safe = len(mines["revealed"])
        if safe >= 8:
            unlock_achievement("mines_8")
        if safe == 21:
            mines_cashout()
        else:
            open_mines(f"Safe! {safe} Gems ({mines_mult():.2f}x)", "#34d399")

def mines_cashout():
    if not mines["on"] or len(mines["revealed"]) == 0:
        return
    mines["on"] = False
    m = mines_mult()
    win = record_win(mines["bet"], m)
    draw_mines_scene(f"CASHED OUT @ {m:.2f}x! +{win} coins!", "#34d399")
    end_frame()
# --- GAME 8: MONEY BALLOON PUMP (10-SECOND TIMER) ---
def balloon_mult():
    return round(1.0 + balloon["pumps"] * 0.45, 2)

def draw_balloon_scene(msg="Pump the Money Balloon before 10s or POP!", col="#fbbf24"):
    b = balloon["bet"] if balloon["on"] else state["bet"]
    top_bar(f"MONEY BALLOON (BET: {b})", True, open_balloon)

    can_start = not balloon["on"] and state["coins"] >= state["bet"]
    state["space_fn"] = balloon_pump if balloon["on"] else (balloon_start if can_start else None)

    if balloon["on"]:
        rem = max(0.0, balloon["end_time"] - time.time())
        put(f"TIME LEFT: {rem:.1f}s   |   MULTIPLIER: {balloon_mult():.2f}x", 0, 114, "#fef08a" if rem > 3 else "#f43f5e", 9)
    else:
        put(f"PUMPS: {balloon['pumps']}   |   MULTIPLIER: {balloon_mult():.2f}x", 0, 114, "#a7f3d0", 9)

    # Left: Animated Air Pump & Hose
    px = -95
    draw_bevel_panel(px, 20, 34, 46, "#dc2626", "#f87171", "#7f1d1d", "#fbbf24", lw=2)
    hy = 48 if balloon["pump_down"] else 62
    draw_rect(px, hy - 10, 6, 22, "#cbd5e1", "#475569", lw=1)
    draw_rect(px, hy, 36, 8, "#1e293b", "#fbbf24", lw=1)

    pen.color("#94a3b8")
    pen.pensize(3)
    pen.goto(px + 17, 6)
    pen.pendown()
    pen.goto(15, 6)
    pen.goto(15, 20)
    pen.penup()
    pen.pensize(1)

    # Right: Growing Money Balloon
    bx, by = 15, 58
    if balloon["popped"]:
        put("POP!!", bx, by - 8, "#f43f5e", 18)
        for dx, dy in [(-28, 18), (28, 18), (-24, -16), (24, -16)]:
            draw_rect(bx + dx, by + dy, 12, 8, "#22c55e", "#14532d", lw=1)
            put("$", bx + dx, by + dy - 5, "#fef08a", 7, shadow=False)
    else:
        sz = 34 + balloon["pumps"] * 5
        draw_rect(bx, by - sz / 2 - 4, 10, 6, "#15803d", "#fef08a", lw=1)
        draw_bevel_panel(bx, by, sz, sz * 0.92, "#16a34a", "#4ade80", "#14532d", "#86efac", lw=2)
        put("$$$", bx, by - 7, "#fef08a", min(15, 9 + balloon["pumps"] // 2))

    put(msg, 0, -14, col, 9)

    if balloon["on"]:
        payout = int(round(balloon["bet"] * balloon_mult()))
        btn("PUMP! [SPACE]", -68, -56, 124, 38, "#d97706", balloon_pump, 10, "#fef08a")
        btn(f"COLLECT +{payout}", 68, -56, 124, 38, "#059669", balloon_collect, 10, "#fef08a", enabled=balloon["pumps"] > 0)
    else:
        btn(f"BLOW UP BALLOON ({state['bet']}) [SPACE]", 0, -56, 250, 38, "#16a34a", balloon_start, 10, enabled=can_start)

    btn("LOBBY [ESC]", 0, -108, 150, 26, "#334155", home, 9)

def open_balloon(msg="Pump the Money Balloon before 10s or POP!", col="#fbbf24"):
    balloon["popped"] = False
    draw_balloon_scene(msg, col)
    end_frame()

def balloon_tick():
    if not balloon["on"]:
        return
    if time.time() >= balloon["end_time"]:
        balloon["on"] = False
        balloon["popped"] = True
        play_sfx("boom")
        record_loss(balloon["bet"])
        draw_balloon_scene("TIME'S UP! Balloon popped!", "#f87171")
        end_frame()
    else:
        draw_balloon_scene("PUMP [SPACE] or COLLECT before it pops!", "#38bdf8")
        screen.update()
        screen.ontimer(balloon_tick, 200)

def balloon_start():
    w = state["bet"]
    if balloon["on"] or state["busy"] or not try_wager(w):
        open_balloon("Not enough coins!", "#f87171")
        return
    limit = random.randint(4, 15)
    balloon.update({"on": True, "pumps": 0, "limit": limit, "bet": w, "end_time": time.time() + 10.0, "popped": False, "pump_down": False})
    play_sfx("click")
    draw_balloon_scene("GO! Pump it up [SPACE]!", "#38bdf8")
    screen.update()
    screen.ontimer(balloon_tick, 200)

def balloon_pump():
    if not balloon["on"]:
        return
    balloon["pumps"] += 1
    balloon["pump_down"] = True
    play_sfx("click")

    if balloon["pumps"] >= balloon["limit"]:
        balloon["on"] = False
        balloon["popped"] = True
        play_sfx("boom")
        record_loss(balloon["bet"])
        draw_balloon_scene(f"OVERINFLATED! Popped at {balloon['pumps']} pumps!", "#f87171")
        end_frame()
        return

    draw_balloon_scene(f"Pumped {balloon['pumps']}x! Collect or risk more?", "#34d399")
    screen.update()

    def _spring_up():
        if balloon["on"]:
            balloon["pump_down"] = False
            draw_balloon_scene(f"Pumped {balloon['pumps']}x! Collect or risk more?", "#34d399")
            screen.update()

    screen.ontimer(_spring_up, 85)

def balloon_collect():
    if not balloon["on"] or balloon["pumps"] == 0:
        return
    balloon["on"] = False
    m = balloon_mult()
    win = record_win(balloon["bet"], m)
    draw_balloon_scene(f"CASHED OUT @ {m:.2f}x! +{win} coins!", "#34d399")
    end_frame()

# --- KELLY-CRITERION AI STRATEGY COACH & SETTINGS ---
def get_ai_analysis():
    c = state["coins"]
    s = state["streak"]
    total = state["wins"] + state["losses"]
    wr = (state["wins"] / total * 100) if total > 0 else 50.0
    req = 2 if "capacitor" in state.get("charms", []) else 3

    if c < 10:
        return "CRITICAL: Bankroll depleted. Reload +100 or ask Pit Boss for a Comp.", 10
    if s >= req:
        rec = max(10, min(c, int(c * 0.25)))
        return f"2X FEVER ACTIVE! AI recommends pressing your edge (~{rec} coins).", rec
    if wr < 40 and total >= 5:
        return "COLD STREAK: Play Blackjack or Hi-Lo with conservative 10-coin bets.", 10
    if c >= 1000:
        rec = max(25, int(c * 0.10))
        return f"STRONG STACK: Optimal 10% Kelly-lite wager is {rec} coins.", rec
    rec = max(10, min(25, int(c * 0.15)))
    return f"BALANCED ({wr:.1f}% Win Rate): Wager {rec} coins until Fever triggers.", rec

def open_ai_advisor():
    begin_frame()
    put("QUANTUM AI STRATEGY ENGINE", 0, 186, "#38bdf8", 11)
    put("Real-Time Bankroll & Risk Telemetry", 0, 166, "#a7f3d0", 8)

    c = state["coins"]
    advice, rec_bet = get_ai_analysis()
    risk = "LOW" if state["bet"] <= max(10, c * 0.12) else ("EXTREME" if state["bet"] >= c * 0.5 else "MODERATE")
    req = 2 if "capacitor" in state.get("charms", []) else 3

    rows = [
        ("Current Risk Exposure", risk, "#fbbf24"),
        ("AI Optimal Wager", f"{rec_bet} Coins", "#34d399"),
        ("Fever Multiplier", "ACTIVE (2.0x)" if state["streak"] >= req else f"CHARGING ({state['streak']}/{req})", "#fb7185"),
        ("Dealer & Relic Boost", f"{int((_relic_and_favor_mult(2) - 1) * 100)}% Active Bonus", "#f472b6"),
    ]

    y = 124
    for lbl, val, col in rows:
        draw_bevel_panel(0, y, 326, 28, "#0f172a", "#334155", "#020617", "#1e3a8a", lw=1)
        put(f"{lbl}:", -75, y - 6, "#94a3b8", 8)
        put(val, 82, y - 6, col, 8)
        y -= 34

    draw_bevel_panel(0, -24, 344, 40, "#022c22", "#10b981", "#011c16", "#38bdf8", lw=1)
    put(advice, 0, -30, "#fef08a", 8)

    btn("APPLY AI BET & LOBBY", 0, -78, 210, 32, "#0284c7", lambda: _apply_ai_bet(rec_bet), 9, "#fef08a")
    btn("BACK TO LOBBY [ESC]", 0, -122, 160, 28, "#334155", home, 9)
    end_frame()

def _apply_ai_bet(amt):
    state["bet"] = amt
    play_sfx("win")
    home(f"AI COACH: Wager locked to {amt} coins!")

def _toggle_setting(key):
    state[key] = not state.get(key, False)
    save_state()
    play_sfx("click")
    open_settings()

def open_settings():
    begin_frame()
    put("CASINO SETTINGS & PREFERENCES", 0, 186, "#fbbf24", 11)
    put("All preferences save automatically", 0, 166, "#a7f3d0", 8)

    toggles = [
        ("Sound Effects (SFX)", "sfx_on", 118),
        ("Big Win Coin Explosions", "fx_on", 74),
        ("24K Gold VIP Felt Theme", "gold_theme", 30),
        ("Disco Ceiling Bulbs", "disco_mode", -14),
    ]

    for label, key, y in toggles:
        on = state.get(key, False)
        draw_bevel_panel(0, y, 324, 32, "#0f172a", "#334155", "#020617", "#334155", lw=1)
        put(label, -52, y - 6, "white", 9)
        btn("ON" if on else "OFF", 108, y, 64, 24, "#059669" if on else "#475569", lambda k=key: _toggle_setting(k), 8, "#fef08a" if on else "white")

    btn("PRINT GITHUB README [R]", 0, -68, 220, 30, "#78350f", export_github_readme, 8, "#fbbf24")
    btn("BACK TO LOBBY [ESC]", 0, -118, 160, 28, "#334155", home, 9)
    end_frame()
# --- INFINITE PROCEDURAL PIT BOSS AI & 8-GAME LOBBY ---
PB_OPENERS = [
    "Listen close,", "Word on the casino floor is", "Between you and me,",
    "I've been running this pit for twenty years, and", "Security cams caught something weird—",
    "Keep this under your hat:", "An old high roller once told me", "Funny thing about this table:"
]

PB_SUBJECTS = [
    "the bartender's secret ledger", "a precious metal typed into the air",
    "three lucky digits on the keys", "the fine print stitched in the felt",
    "the ceiling marquee bulbs", "a five-letter word for good fortune",
    "the acrylic card shoe in the corner", "the chip stack under the left rail",
    "a hidden key that inspects the matrix", "speaking the casino's true name",
    "Dealer Eva's favorability when tipped", "the 3-dial vault safe on the floor"
]

PB_CLOSERS = [
    "doesn't behave like normal code.", "has a way of rewarding the curious.",
    "is more than just decoration.", "changes the rules when nobody's looking.",
    "still hasn't been figured out by most players.", "wakes up if you push your luck.",
    "is the real reason VIPs keep coming back.", "separates rookies from Quantum Overlords."
]

PB_INTROS = [
    "You're sitting on {coins} coins with a {rank} badge.",
    "I see {wins} wins on your tab and {fav}% favor with Dealer Eva.",
    "You've unlocked {trophies} trophies and {relics} Black Market relics.",
    "Your current streak is {streak} in Room #{room}.",
    "All-time best of {best} coins? You're making the pit nervous."
]

PB_REACTIONS = [
    "Keep pressing that edge before luck cools off.",
    "Play smart—the house always collects from reckless bettors.",
    "Try the Crash Rocket or Money Balloon if you want real adrenaline.",
    "Check the Relic Shop on the Floor if you want permanent edge.",
    "If the tables get cold, swing by the Quantum Lounge for a fresh mix.",
    "Nobody beats the house forever, unless they know the secrets."
]

PB_CORPUS = (
    "The house always watches the cards and the dice. "
    "High rollers know when to walk away from the table and when to press a streak. "
    "Luck is just math wearing a tuxedo in the Quantum Casino. "
    "Every chip on the emerald felt tells a story of risk and reward. "
    "Keep your eyes sharp, trust your gut, and never let the dealer see you sweat. "
    "Fortune favors the bold when Fever Mode ignites the marquee lights. "
    "Dealer Eva remembers every player who shows generosity at the table."
)

def _build_markov_chain(text):
    words = text.split()
    chain = {}
    for i in range(len(words) - 1):
        chain.setdefault(words[i], []).append(words[i + 1])
    return chain

PB_MARKOV = _build_markov_chain(PB_CORPUS)

def _generate_infinite_pit_boss_line(mode="banter"):
    rank_name, _ = get_vip_rank()
    ctx = {
        "coins": state["coins"],
        "best": state["best"],
        "wins": state["wins"],
        "streak": state["streak"],
        "fav": state.get("dealer_fav", 10),
        "relics": f"{len(state.get('charms', []))}/{len(RELICS)}",
        "room": mp_state["room"],
        "rank": rank_name,
        "trophies": f"{len(state['unlocked'])}/{len(ACHIEVEMENTS)}",
    }

    if mode == "rumor":
        line = f"{random.choice(PB_OPENERS)} {random.choice(PB_SUBJECTS)} {random.choice(PB_CLOSERS)}"
    elif mode == "markov":
        cur = random.choice([w for w in PB_MARKOV if w[0].isupper()])
        out = [cur]
        for _ in range(11):
            nxts = PB_MARKOV.get(cur)
            if not nxts:
                break
            cur = random.choice(nxts)
            out.append(cur)
            if cur.endswith(".") and len(out) >= 7:
                break
        line = " ".join(out)
        if not line.endswith("."):
            line += "."
    else:
        intro = random.choice(PB_INTROS).format(**ctx)
        react = random.choice(PB_REACTIONS)
        line = f"{intro} {react}"

    if len(line) > 78:
        line = line[:75].rsplit(" ", 1)[0] + "..."
    return f"PIT BOSS: '{line}'"

def _pit_boss_mood():
    req = 2 if "capacitor" in state.get("charms", []) else 3
    if state["streak"] >= req:
        return "SUSPICIOUS (2X Fever)", "#f43f5e"
    if state["coins"] >= 2000:
        return "IMPRESSED (High Roller)", "#fbbf24"
    if state["coins"] < 25:
        return "SYMPATHETIC", "#38bdf8"
    return "WATCHFUL", "#6ee7b7"

def open_pit_boss(reply=""):
    begin_frame()
    mood_txt, mood_col = _pit_boss_mood()
    if not reply:
        reply = _generate_infinite_pit_boss_line("banter")

    put("PIT BOSS OFFICE (AI ENGINE)", 0, 186, "#fbbf24", 11)
    put(f"Mood: {mood_txt}", 0, 166, mood_col, 9)

    draw_bevel_panel(0, 62, 68, 72, "#0f172a", "#fbbf24", "#020617", "#fbbf24", lw=2)
    draw_rect(0, 52, 22, 50, "#f8fafc", "#cbd5e1", lw=1)
    draw_rect(0, 66, 8, 28, "#dc2626", "#991b1b", lw=1)
    draw_rect(0, 102, 42, 40, "#fde68a", "#b45309", lw=2)
    draw_rect(-9, 106, 12, 7, "#020617", "#38bdf8", lw=1)
    draw_rect(9, 106, 12, 7, "#020617", "#38bdf8", lw=1)

    draw_bevel_panel(0, -8, 356, 42, "#022c22", "#10b981", "#011c16", "#fbbf24", lw=1)
    put(reply, 0, -14, "#fef08a", 8)

    btn("SECRET RUMOR", -114, -56, 104, 30, "#7c3aed", lambda: open_pit_boss(_generate_infinite_pit_boss_line("rumor")), 8, "#fef08a")
    btn("CHAT (AI)", 0, -56, 104, 30, "#2563eb", lambda: open_pit_boss(_generate_infinite_pit_boss_line("banter")), 8, "white")
    btn("WISDOM (AI)", 114, -56, 104, 30, "#0284c7", lambda: open_pit_boss(_generate_infinite_pit_boss_line("markov")), 8, "#38bdf8")

    btn("REQUEST VIP COMP", 0, -94, 180, 28, "#059669", pit_boss_comp, 8, "#fbbf24")
    btn("BACK TO LOBBY [ESC]", 0, -132, 160, 26, "#334155", home, 8)
    end_frame()

def pit_boss_comp():
    if state["coins"] < 25:
        state["coins"] += 25
        state["best"] = max(state["best"], state["coins"])
        save_state()
        play_sfx("win")
        open_pit_boss("PIT BOSS: 'Here is +25 on the house. Make it count!'")
    else:
        play_sfx("click")
        open_pit_boss("PIT BOSS: 'Comps are only for players under 25 coins!'")

def reload_coins():
    if state["coins"] < 10:
        state["coins"] += 100
        state["bet"] = 10
        unlock_achievement("reloader")
        save_state()
        play_sfx("win")
        home("Reloaded +100 coins!")

def reset_all():
    state["coins"] = 100
    state["streak"] = 0
    state["bet"] = 10
    save_state()
    home("Bankroll reset to 100 (Trophies & Relics kept)!")
# --- FRAME RENDERING, TOP BAR & SECRET EASTER EGG HANDLERS ---
def begin_frame():
    buttons.clear()
    pen.clear()
    state["space_fn"] = None
    state["s_fn"] = None
    state["d_fn"] = None

    # Felt & Trim Theme (Supports 24K Gold & Disco Easter Eggs)
    felt_col = "#78350f" if state.get("gold_theme") else "#064e3b"
    trim_col = "#fef08a" if state.get("gold_theme") else "#fbbf24"
    draw_rect(0, 0, 444, 464, felt_col, trim_col, lw=4)
    draw_rect(0, 0, 428, 448, felt_col, "#022c22", lw=2)

    # Marquee Ceiling Bulbs
    bulb_colors = ["#f43f5e", "#38bdf8", "#34d399", "#fbbf24", "#a855f7"]
    for i in range(11):
        bx = -190 + i * 38
        b_col = random.choice(bulb_colors) if state.get("disco_mode") else ("#fef08a" if i % 2 == 0 else "#f59e0b")
        draw_rect(bx, 214, 7, 7, b_col, "#020617", lw=1)
        draw_rect(bx, -214, 7, 7, b_col, "#020617", lw=1)

    # Interactive Corner Card Shoe (Secret Easter Egg)
    draw_rect(182, 128, 34, 44, "#1e293b", "#38bdf8", lw=2)
    put("SHOE", 182, 122, "#38bdf8", 6, shadow=False)
    buttons.append((165, 199, 106, 150, _secret_shoe_click))

    # Interactive Felt Fine-Print & Crown Emblem
    put("QUANTUM CASINO • ALL BETS FINAL", 0, -198, "#059669" if not state.get("gold_theme") else "#fbbf24", 6, shadow=False)
    buttons.append((-110, 110, -206, -188, _secret_felt_click))

    # Top Header HUD: Coins, VIP Rank & Streak
    rank_name, rank_col = get_vip_rank()
    draw_bevel_panel(0, 150, 384, 26, "#0f172a", "#334155", "#020617", trim_col, lw=1)
    put(f"COINS: {state['coins']:,}", -126, 144, "#fbbf24", 9)
    put(f"★ {rank_name}", 0, 144, rank_col, 8)
    put(f"STREAK: {state['streak']} ({fever_mult()}x)", 126, 144, "#f43f5e" if fever_mult() > 1 else "#6ee7b7", 8)
    buttons.append((-65, 65, 137, 163, _secret_crown_click))


def top_bar(title, show_bets=False, refresh_fn=None):
    begin_frame()
    put(title, 0, 184, "#fbbf24", 11)

    if show_bets and refresh_fn:
        put("WAGER:", -156, -162, "#cbd5e1", 8)
        bets = [("10", 10, -104), ("25", 25, -54), ("50", 50, -4), ("100", 100, 50), ("MAX", -1, 108)]
        for lbl, val, bx in bets:
            active = (state["bet"] == val) or (val == -1 and state["bet"] == state["coins"] and state["coins"] > 0)
            col = "#059669" if active else "#1e293b"
            bd = "#fef08a" if active else "#475569"
            btn(lbl, bx, -162, 44, 24, col, lambda v=val: set_bet(v, refresh_fn), 8, bd)


def end_frame():
    # Toast Banner Notifications
    if state.get("toast_frames", 0) > 0 and state.get("toast"):
        draw_bevel_panel(0, -172, 350, 26, "#7c2d12", "#fbbf24", "#431407", "#fef08a", lw=2)
        put(state["toast"], 0, -178, "#fef08a", 8)
        state["toast_frames"] -= 1

    # Big Win Coin Burst Effect
    if state.get("pending_win_fx", 0) > 0:
        for _ in range(14):
            cx = random.randint(-160, 160)
            cy = random.randint(-120, 130)
            draw_chip(cx, cy, "#fbbf24", "#dc2626")
        state["pending_win_fx"] = 0

    screen.update()


def _secret_shoe_click():
    unlock_achievement("secret_hunter")
    state["coins"] += 50
    state["best"] = max(state["best"], state["coins"])
    save_state()
    play_sfx("secret")
    home("Found 50 spare coins tucked under the Card Shoe!")


def _secret_felt_click():
    if not state.get("felt_looted"):
        state["felt_looted"] = True
        state["coins"] += 100
        state["best"] = max(state["best"], state["coins"])
        unlock_achievement("egg_felt")
        save_state()
        play_sfx("secret")
        home("You inspected the felt stitching and found +100c!")


def _secret_crown_click():
    if state["coins"] >= 1000:
        unlock_achievement("egg_crown")
        state["disco_mode"] = not state.get("disco_mode", False)
        unlock_achievement("egg_disco")
        save_state()
        play_sfx("secret")
        home("Royal Emblem touched! Disco Lights toggled!")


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
        play_sfx("secret")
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
        play_sfx("secret")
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
        play_sfx("secret")
        home("SPOKE 'QUANTUM': +500 Quantum Coins!")


def egg_dev_stats():
    if state["busy"]:
        return
    unlock_achievement("egg_dev")
    save_state()
    play_sfx("secret")
    open_achievements()

# --- 8-GAME LOBBY, INPUT HANDLERS & STARTUP ---
def home(msg=""):
    bj["on"] = False
    crash["on"] = False
    mines["on"] = False
    balloon["on"] = False

    ev = state.get("floor_event", "NORMAL FLOOR")
    title = f"QUANTUM CASINO  •  {ev}" if ev != "NORMAL FLOOR" else f"QUANTUM CASINO 4.0  [#{mp_state['room']}]"
    top_bar(title)

    # Exact 8 Games in a 2-column beveled grid
    btn("SLOTS (15x)", -72, 118, 136, 29, "#2563eb", open_slots, 10)
    btn("ROULETTE (14x)", 72, 118, 136, 29, "#dc2626", open_roulette, 10)
    btn("LUCKY DICE (5x)", -72, 83, 136, 29, "#059669", open_dice, 10)
    btn("HI-LO CARDS (6x)", 72, 83, 136, 29, "#d97706", open_hilo, 10)
    btn("CRASH ROCKET", -72, 48, 136, 29, "#be185d", open_crash, 10)
    btn("MINES (5x5)", 72, 48, 136, 29, "#0d9488", open_mines, 10)
    btn("BLACKJACK (2.5x)", -72, 13, 136, 29, "#7c3aed", open_bj, 10)
    btn("MONEY BALLOON", 72, 13, 136, 29, "#16a34a", open_balloon, 10)

    # RPG & Utility Dock
    btn("PIT BOSS [P]", -114, -27, 86, 25, "#78350f", open_pit_boss, 7, "#fbbf24")
    btn("AI COACH [A]", -38, -27, 86, 25, "#0369a1", open_ai_advisor, 7, "#38bdf8")
    btn("STATS [I]", 38, -27, 86, 25, "#1e3a8a", open_stats, 7, "#6ee7b7")
    btn("SETTINGS [M]", 114, -27, 86, 25, "#334155", open_settings, 7, "white")

    can_reload = state["coins"] < 10
    btn("RELOAD +100", -72, -60, 136, 25, "#0284c7", reload_coins, 8, enabled=can_reload)
    btn("RESET COINS", 72, -60, 136, 25, "#475569", reset_all, 8)

    # Live Chat / Pit Boss Ticker (Clickable to open Live Chat!)
    last_sender, last_chat, _ = mp_state["chat_log"][-1]
    banner = msg if msg else f"[{last_sender}]: {last_chat}"
    put(banner, 0, -96, "#fde047", 8)
    buttons.append((-185, 185, -108, -84, open_casino_chat))
    end_frame()

def click(x, y):
    if state["busy"]:
        return
    for x1, x2, y1, y2, fn in buttons:
        if x1 <= x <= x2 and y1 <= y <= y2:
            fn()
            break

def run_key(key_name):
    if state["busy"]:
        return
    fn = state.get(key_name)
    if fn:
        fn()

screen.onclick(click)
screen.listen()
screen.onkey(lambda: run_key("space_fn"), "space")
screen.onkey(lambda: run_key("space_fn"), "Return")
screen.onkey(lambda: run_key("s_fn"), "s")
screen.onkey(lambda: run_key("d_fn"), "d")
screen.onkey(lambda: on_secret_key("7"), "7")
for letter in "goldluckyquantm":
    screen.onkey(lambda ch=letter: on_word_key(ch), letter)
screen.onkey(egg_dev_stats, "h")
screen.onkey(open_bonus_wheel, "w")
screen.onkey(open_bar_lounge, "b")
screen.onkey(open_stats, "i")
screen.onkey(open_pit_boss, "p")
screen.onkey(open_ai_advisor, "a")
screen.onkey(open_settings, "m")
screen.onkey(open_multiplayer, "c")
screen.onkey(open_social_floor, "f")
screen.onkey(export_github_readme, "r")
screen.onkey(home, "Escape")

home()
turtle.done()
