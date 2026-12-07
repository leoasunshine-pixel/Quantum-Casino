import json
import math
import os
import random
import time
import turtle

# --- BROWSER (PYODIDE) & DESKTOP SAFE FILE PATHS ---
try:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
except Exception:
    BASE_DIR = "."
SAVE_FILE = os.path.join(BASE_DIR, "quantum_casino_v4.json")

# --- SOUND ENGINE (WINDOWS + SILENT FALLBACK) ---
try:
    import winsound

    def play_sfx(kind):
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


# --- 45 UNLOCKABLE ACHIEVEMENTS (SECRETS HIDDEN FOR FANDOM WIKI) ---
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
    # Bankroll & Wagers
    "whale_500": ("High Roller", "Reach 500 coins"),
    "bank_1k": ("Comma Club", "Reach 1,000 coins"),
    "whale_2000": ("Casino Mogul", "Reach 2,000 coins"),
    "bank_5k": ("Pit Boss Favorite", "Reach 5,000 coins"),
    "bank_10k": ("Penthouse Suite", "Reach 10,000 coins"),
    "bank_25k": ("Casino Owner", "Reach 25,000 coins"),
    "bank_100k": ("Quantum Deity", "Reach 100,000 coins"),
    "bet_100": ("Big Spender", "Wager 100+ coins at once"),
    "bet_500": ("Heart of Steel", "Wager 500+ coins at once"),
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
    "egg_vault": ("???", "Three lucky digits unlock a hidden safe."),
    "egg_gold": ("???", "Speak the name of a precious metal..."),
    "egg_lucky": ("???", "Whisper a five-letter word for fortune..."),
    "egg_felt": ("???", "Read the fine print on the felt closely."),
    "egg_disco": ("???", "Even the ceiling bulbs want to dance."),
    "egg_dev": ("???", "Inspectors know which key opens the matrix."),
    "completionist": ("Grand Master", "Unlock 35+ Trophies"),
}

VIP_TIERS = [
    (50000, "QUANTUM VIP", "#f43f5e"),
    (10000, "PLATINUM", "#38bdf8"),
    (2000, "GOLD VIP", "#fbbf24"),
    (500, "SILVER", "#cbd5e1"),
    (0, "BRONZE", "#d97706"),
]
# --- PART 2: SAVE ENGINE, GLOBAL STATE & GRAPHICS PRIMITIVES ---
def load_state():
    default = {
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
        "vault_used": False,
        "gold_claimed": False,
        "gold_theme": False,
        "disco_mode": False,
        "felt_looted": False,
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

bj = {"p": [], "d": [], "on": False, "bet": 10}
hilo = {"c": (7, "\u2660")}
crash = {"on": False, "mult": 1.0, "target": 2.0, "bet": 10, "crashed": False}
mines = {"on": False, "grid": [], "revealed": set(), "bet": 10, "bombs": 4}
buttons = []


def save_state():
    persistent_keys = [
        "coins", "best", "streak", "wins", "losses", "total_wagered",
        "biggest_win", "rounds_played", "wheel_ready", "drinks",
        "drink_name", "vault_used", "gold_claimed", "gold_theme",
        "disco_mode", "felt_looted", "unlocked"
    ]
    payload = {k: state[k] for k in persistent_keys}
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    except Exception:
        pass


# --- ZERO-LAG TURTLE GRAPHICS ENGINE ---
screen = turtle.Screen()
screen.title("Quantum Casino 4.0")
screen.setup(width=460, height=480)
screen.bgcolor("#1c0a04")
screen.tracer(0, 0)

pen = turtle.Turtle(visible=False)
pen.penup()
pen.speed(0)


def put(txt, x, y, col="white", sz=12):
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


def draw_chip(x, y, main_col, stripe_col):
    draw_rect(x + 1, y - 2, 20, 20, "#021c16", "#021c16", lw=1)
    draw_rect(x, y, 20, 20, main_col, stripe_col, lw=2)
    draw_rect(x, y, 9, 9, stripe_col, main_col, lw=1)


def draw_card(x, y, val, suit, hidden=False):
    draw_rect(x + 3, y - 3, 46, 64, "#021c16", "#021c16", lw=1)
    if hidden:
        draw_rect(x, y, 46, 64, "#f8fafc", "#0f172a", lw=1)
        draw_rect(x, y, 40, 58, "#1e3a8a", "#fbbf24", lw=2)
        draw_rect(x, y, 28, 44, "#172554", "#60a5fa", lw=1)
        put("\u2726", x, y - 9, "#fbbf24", 13)
        return

    draw_rect(x, y, 46, 64, "#fffbeb", "#0f172a", lw=2)
    col = "#dc2626" if suit in ("\u2665", "\u2666") else "#0f172a"
    labels = {11: "J", 12: "Q", 13: "K", 14: "A"}
    lbl = labels.get(val, str(val))
    put(lbl, x - 12, y + 13, col, 9)
    put(suit, x - 12, y + 3, col, 8)
    put(suit, x + 2, y - 13, col, 17)


def btn(txt, x, y, w, h, fill, fn, sz=10, border="white", enabled=True):
    bg = fill if enabled else "#1e293b"
    bd = border if enabled else "#475569"
    tc = "white" if enabled else "#64748b"
    draw_rect(x + 2, y - 3, w, h, "#021c16", "#021c16", lw=1)
    draw_rect(x, y, w, h, bg, bd, lw=2 if enabled else 1)
    if enabled:
        pen.color("#fef3c7" if border == "#fbbf24" else "#cbd5e1")
        pen.goto(x - w / 2 + 4, y + h / 2 - 2)
        pen.pendown()
        pen.goto(x + w / 2 - 4, y + h / 2 - 2)
        pen.penup()
    put(txt, x, y - sz * 0.65, tc, sz)
    if enabled and fn:
        buttons.append((x - w / 2, x + w / 2, y - h / 2, y + h / 2, fn))
# --- PART 3: ECONOMY, VIP RANKS & ACHIEVEMENT ENGINE ---
PIT_BOSS_WIN = [
    "PIT BOSS: 'Easy now, you're cleaning out the vault!'",
    "PIT BOSS: 'Lady Luck is sitting right at your shoulder!'",
    "PIT BOSS: 'Security, keep an eye on this high roller...'",
    "PIT BOSS: 'Smooth play! The house is sweating.'",
]

PIT_BOSS_LOSS = [
    "PIT BOSS: 'The house always gets a turn. Shake it off!'",
    "PIT BOSS: 'So close! Next hand has your name on it.'",
    "PIT BOSS: 'Grab a drink in the Lounge and reset your luck!'",
    "PIT BOSS: 'Every legend takes a hit before the comeback.'",
]


def get_vip_rank():
    b = state["best"]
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
    c = state["coins"]
    s = state["streak"]
    w = state["wins"]

    if w >= 1:
        unlock_achievement("first_win")
    if w >= 5:
        unlock_achievement("wins_5")
    if w >= 15:
        unlock_achievement("wins_15")
    if w >= 30:
        unlock_achievement("wins_30")
    if w >= 50:
        unlock_achievement("wins_50")
    if w >= 100:
        unlock_achievement("wins_100")

    if s >= 3:
        unlock_achievement("fever")
    if s >= 5:
        unlock_achievement("streak_5")
    if s >= 7:
        unlock_achievement("streak_7")
    if s >= 10:
        unlock_achievement("streak_10")

    if c >= 500:
        unlock_achievement("whale_500")
    if c >= 1000:
        unlock_achievement("bank_1k")
    if c >= 2000:
        unlock_achievement("whale_2000")
    if c >= 5000:
        unlock_achievement("bank_5k")
    if c >= 10000:
        unlock_achievement("bank_10k")
    if c >= 25000:
        unlock_achievement("bank_25k")
    if c >= 100000:
        unlock_achievement("bank_100k")

    if wager >= 100:
        unlock_achievement("bet_100")
    if wager >= 500:
        unlock_achievement("bet_500")

    if mult == 15:
        unlock_achievement("jackpot_777")
    elif mult == 8:
        unlock_achievement("slot_gem")
    elif mult == 1.5:
        unlock_achievement("slot_pair")
    elif mult == 2.5:
        unlock_achievement("nat_21")
    elif mult == 14:
        unlock_achievement("green_zero")
    elif mult == 5:
        unlock_achievement("dice_7")
    elif mult == 6:
        unlock_achievement("hilo_same")

    if len(bj.get("p", [])) >= 5 and not bj.get("on", False):
        unlock_achievement("bj_5card")

    if len(state["unlocked"]) >= 35:
        unlock_achievement("completionist")


def fever_mult():
    return 2 if state["streak"] >= 3 else 1


def record_win(wager, mult):
    old_rank, _ = get_vip_rank()
    state["streak"] += 1
    state["wins"] += 1
    state["rounds_played"] += 1

    win = int(round(wager * mult * fever_mult()))
    state["coins"] += win
    state["best"] = max(state["best"], state["coins"])
    state["biggest_win"] = max(state["biggest_win"], win)
    state["pending_win_fx"] = win

    if state["rounds_played"] >= 5 and not state["wheel_ready"]:
        state["wheel_ready"] = True
        state["toast"] = "VIP BONUS WHEEL READY!"
        state["toast_frames"] = 2

    new_rank, _ = get_vip_rank()
    if new_rank != old_rank:
        state["pit_msg"] = f"PIT BOSS: 'PROMOTED TO {new_rank} STATUS!'"
    elif wager >= 50 and state["coins"] - win == 0:
        state["pit_msg"] = "PIT BOSS: 'ALL-IN AND WON?! Unbelievable!'"
    else:
        state["pit_msg"] = random.choice(PIT_BOSS_WIN)

    check_all_achievements(wager, mult)
    save_state()
    return win


def record_loss():
    state["streak"] = 0
    state["losses"] += 1
    state["rounds_played"] += 1
    if state["rounds_played"] >= 5 and not state["wheel_ready"]:
        state["wheel_ready"] = True
        state["toast"] = "VIP BONUS WHEEL READY!"
        state["toast_frames"] = 2
    state["pit_msg"] = random.choice(PIT_BOSS_LOSS)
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
    if bj["on"] or crash["on"] or mines["on"] or state["busy"]:
        return
    c = state["coins"]
    if c <= 0:
        state["bet"] = 10
    elif v == -1:
        state["bet"] = c
    else:
        state["bet"] = min(v, c)
    play_sfx("click")
    refresh()
# --- PART 4 & 5: EASTER EGGS, TABLE FRAME, COIN BURST & LOBBY ---
def egg_shoe_click():
    unlock_achievement("secret_hunter")
    home("PIT BOSS: 'Eyes off the shoe—no card counting!'")


def egg_chips_click():
    if state["coins"] == 0:
        state["coins"] += 25
        state["best"] = max(state["best"], state["coins"])
        save_state()
        unlock_achievement("secret_hunter")
        home("SECRET: Found a $25 chip under the rail!")
    else:
        play_sfx("click")
        home("House Chips: $10 Blue, $25 Red, $50 Green.")


def egg_felt_click():
    unlock_achievement("secret_hunter")
    unlock_achievement("egg_felt")
    if not state["felt_looted"]:
        state["felt_looted"] = True
        state["coins"] += 15
        state["best"] = max(state["best"], state["coins"])
        save_state()
        home("SECRET: Found a $15 chip under the felt text!")
    else:
        home("HOUSE RULE: Blackjack pays 3 to 2!")


def egg_disco_click():
    state["disco_mode"] = not state["disco_mode"]
    unlock_achievement("secret_hunter")
    unlock_achievement("egg_disco")
    play_sfx("secret")
    home("DISCO MARQUEE MODE: " + ("ON!" if state["disco_mode"] else "OFF"))


def egg_dev_stats():
    unlock_achievement("secret_hunter")
    unlock_achievement("egg_dev")
    play_sfx("secret")
    home(f"DEV: W={state['wins']} L={state['losses']} | Drinks={state['drinks']} | Trophies={len(state['unlocked'])}/{len(ACHIEVEMENTS)}")


def on_secret_key(ch):
    if state["busy"]:
        return
    state["secret_buf"] = (state["secret_buf"] + ch)[-3:]
    if state["secret_buf"] == "777":
        state["secret_buf"] = ""
        unlock_achievement("secret_hunter")
        unlock_achievement("egg_vault")
        if not state["vault_used"]:
            state["vault_used"] = True
            state["coins"] += 777
            state["best"] = max(state["best"], state["coins"])
            check_all_achievements()
            save_state()
            home("SECRET VAULT (777): +777 VIP COINS UNLOCKED!")
        else:
            home("VIP Vault already claimed on this save!")


def on_word_key(ch):
    if state["busy"]:
        return
    state["word_buf"] = (state["word_buf"] + ch.upper())[-6:]
    buf = state["word_buf"]

    if buf.endswith("GOLD"):
        state["word_buf"] = ""
        state["gold_theme"] = not state["gold_theme"]
        unlock_achievement("secret_hunter")
        unlock_achievement("egg_gold")
        if not state["gold_claimed"]:
            state["gold_claimed"] = True
            state["coins"] += 250
            state["best"] = max(state["best"], state["coins"])
            check_all_achievements()
            save_state()
            home("MIDAS SECRET: 24K Gold Table + 250 Coins!")
        else:
            save_state()
            home("24K Gold Table Theme toggled!")

    elif buf.endswith("LUCKY"):
        state["word_buf"] = ""
        state["streak"] = max(state["streak"], 3)
        unlock_achievement("secret_hunter")
        unlock_achievement("egg_lucky")
        unlock_achievement("fever")
        save_state()
        home("LUCKY CHARM: Instant 2X Fever Mode activated!")


# --- CLEAN 3-ZONE TABLE FRAME & GOLD COIN BURST ---
def begin_frame():
    pen.clear()
    buttons.clear()
    state["space_fn"] = None
    state["s_fn"] = None
    state["d_fn"] = None

    # Mahogany Wood Rail & Brass Trim
    draw_rect(0, 0, 446, 464, "#3b180b", "#78350f", lw=3)
    draw_rect(0, 0, 432, 450, "#451a03", "#d97706", lw=1)

    # Felt Surface (24K Gold VIP Theme or Classic Emerald)
    if state["gold_theme"]:
        draw_rect(0, 0, 418, 436, "#713f12", "#fef08a", lw=3)
        felt_arc_col = "#fef08a"
        felt_txt = "24K VIP GOLD TABLE  \u2022  FEVER 2X ON 3 WINS"
    else:
        draw_rect(0, 0, 418, 436, "#064e3b", "#fbbf24", lw=2)
        felt_arc_col = "#059669"
        felt_txt = "BLACKJACK PAYS 3 TO 2  \u2022  FEVER 2X ON 3 WINS"

    # Top Marquee Bulbs (Clickable Disco Easter Egg)
    disco_cols = ["#f43f5e", "#38bdf8", "#a855f7", "#34d399", "#fbbf24"]
    for idx, bx in enumerate(range(-180, 185, 24)):
        if state["disco_mode"]:
            c = disco_cols[(idx + state["wins"] + random.randint(0, 4)) % len(disco_cols)]
        else:
            c = "#fef08a" if (idx + state["wins"]) % 2 == 0 else "#f43f5e"
        draw_rect(bx, 211, 5, 5, c, c, lw=1)
    buttons.append((-195, 195, 204, 218, egg_disco_click))

    # Top Header Bar
    draw_rect(0, 184, 404, 44, "#022c22", "#047857", lw=1)
    rank_name, rank_col = get_vip_rank()
    put(f"\u265B {rank_name}", -146, 191, rank_col, 8)
    put(f"WINS: {state['wins']}", 154, 191, "#a7f3d0", 8)

    # Center Table Arc & Felt Easter Egg Hitbox
    pen.color("#047857" if not state["gold_theme"] else "#ca8a04")
    pen.pensize(1)
    pen.goto(-150, 20)
    pen.pendown()
    pen.goto(-105, -20)
    pen.goto(105, -20)
    pen.goto(150, 20)
    pen.penup()
    put(felt_txt, 0, -25, felt_arc_col, 7)
    buttons.append((-125, 125, -30, -14, egg_felt_click))

    # Side Table Props (Card Shoe Top-Right & Chips Bottom-Left)
    draw_rect(182, 118, 26, 36, "#0f172a", "#94a3b8", lw=1)
    draw_rect(182, 121, 18, 26, "#1e3a8a", "#fbbf24", lw=1)
    buttons.append((166, 198, 98, 138, egg_shoe_click))

    draw_chip(-182, -108, "#1d4ed8", "#ffffff")
    draw_chip(-182, -102, "#b91c1c", "#ffffff")
    buttons.append((-196, -168, -122, -90, egg_chips_click))

    # Clean 5-Button Bottom Navigation Dock
    draw_rect(0, -190, 404, 38, "#022c22", "#047857", lw=1)
    wheel_lbl = "WHEEL!" if state["wheel_ready"] else f"SPIN {state['rounds_played']}/5"
    wheel_col = "#b45309" if state["wheel_ready"] else "#1e293b"

    btn(f"TROPHY {len(state['unlocked'])}/{len(ACHIEVEMENTS)}", -156, -190, 82, 26, "#78350f", open_achievements, 7, "#fbbf24")
    btn(wheel_lbl, -76, -190, 68, 26, wheel_col, open_bonus_wheel, 7, "#fbbf24")
    btn("BAR", -4, -190, 66, 26, "#7c2d12", open_bar_lounge, 8, "#fbbf24")
    btn("STATS", 68, -190, 68, 26, "#1e3a8a", open_stats, 8, "#38bdf8")
    btn("LOBBY", 148, -190, 80, 26, "#334155", home, 8, "white")


def end_frame():
    if state["toast"] and state["toast_frames"] > 0:
        draw_rect(0, -152, 316, 24, "#78350f", "#fef08a", lw=2)
        put(f"\u2605 {state['toast']} \u2605", 0, -159, "#fef08a", 9)
        state["toast_frames"] -= 1
        if state["toast_frames"] <= 0:
            state["toast"] = ""

    screen.update()

    if state["pending_win_fx"] > 0:
        win = state["pending_win_fx"]
        state["pending_win_fx"] = 0
        play_sfx("win")

        particles = []
        for _ in range(16):
            ang = random.uniform(0, 2 * math.pi)
            spd = random.uniform(16, 40)
            particles.append([0.0, 20.0, math.cos(ang) * spd, math.sin(ang) * spd + 14])

        for frame in range(6):
            pulse = "#fef08a" if frame % 2 == 0 else "#f43f5e"
            pen.pensize(4)
            pen.color(pulse)
            pen.goto(-209, 218)
            pen.pendown()
            for px, py in [(209, 218), (209, -218), (-209, -218), (-209, 218)]:
                pen.goto(px, py)
            pen.penup()
            pen.pensize(1)

            for p in particles:
                p[0] += p[2]
                p[1] += p[3]
                p[3] -= 8
                if -185 < p[0] < 185 and -160 < p[1] < 160:
                    draw_rect(p[0], p[1], 14, 14, "#fbbf24", "#92400e", lw=1)
                    put("$", p[0], p[1] - 6, "#78350f", 8)

            draw_rect(0, 24, 236, 36, "#78350f", "#fef08a", lw=2)
            put(f"\u2605 BIG WIN! +{win} COINS \u2605", 0, 15, "#fef08a", 12)
            screen.update()
            time.sleep(0.05)


def top_bar(title, show_bets=False, refresh=None):
    begin_frame()
    c = state["coins"]
    if c > 0 and state["bet"] > c:
        state["bet"] = c
    elif c == 0:
        state["bet"] = 10

    s = state["streak"]
    fever_txt = f"FEVER 2X ({s})" if s >= 3 else f"STREAK {s}/3"
    fever_col = "#fb7185" if s >= 3 else "#6ee7b7"

    put(f"COINS: {c}  |  BEST: {state['best']}", 0, 190, "#fbbf24", 10)
    put(f"{title}  [{fever_txt}]", 0, 169, fever_col, 10)

    if show_bets and refresh:
        locked = bj["on"] or crash["on"] or mines["on"]
        for lbl, val, bx in [("10", 10, -132), ("25", 25, -44), ("50", 50, 44), ("MAX", -1, 132)]:
            active = (val == -1 and state["bet"] == c and c not in (10, 25, 50)) or state["bet"] == val
            btn(
                lbl,
                bx,
                142,
                76,
                24,
                "#0284c7" if active else "#0f172a",
                lambda v=val: set_bet(v, refresh),
                9,
                "#fbbf24" if active else "white",
                enabled=not locked,
            )


def home(msg=""):
    bj["on"] = False
    crash["on"] = False
    mines["on"] = False
    top_bar("QUANTUM CASINO 4.0")

    # 7 Games arranged cleanly in 2 columns + full-width Blackjack
    btn("SLOTS (15x)", -72, 114, 136, 32, "#2563eb", open_slots, 10)
    btn("ROULETTE (14x)", 72, 114, 136, 32, "#dc2626", open_roulette, 10)
    btn("LUCKY DICE (5x)", -72, 75, 136, 32, "#059669", open_dice, 10)
    btn("HI-LO CARDS (6x)", 72, 75, 136, 32, "#d97706", open_hilo, 10)
    btn("CRASH ROCKET", -72, 36, 136, 32, "#be185d", open_crash, 10)
    btn("MINES (5x5)", 72, 36, 136, 32, "#0d9488", open_mines, 10)
    btn("BLACKJACK  (2x / 2.5x Natural)", 0, -4, 280, 34, "#7c3aed", open_bj, 10)

    can_reload = state["coins"] < 10
    btn("RELOAD +100", -72, -52, 136, 28, "#0284c7", reload_coins, 9, enabled=can_reload)
    btn("RESET COINS", 72, -52, 136, 28, "#475569", reset_all, 9)

    banner = msg if msg else state.get("pit_msg", "3 Wins in a row = 2X FEVER MODE!")
    put(banner, 0, -96, "#fde047", 9)
    end_frame()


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
    home("Bankroll reset to 100 (Trophies kept)!")
# --- PART 6: CAREER STATS, TROPHY ROOM & SPOILER-FREE README ---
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
        ("Total Wagered", f"{state['total_wagered']} Coins", "#cbd5e1"),
        ("Record (W - L)", f"{state['wins']}W - {state['losses']}L ({win_rate}%)", "#6ee7b7"),
        ("Current Streak", f"{state['streak']} Wins", "#fb7185"),
        ("Trophies Unlocked", f"{len(state['unlocked'])} / {len(ACHIEVEMENTS)}", "#fde047"),
    ]

    y = 126
    for label, val, col in rows:
        draw_rect(0, y, 320, 26, "#0f172a", "#334155", lw=1)
        put(f"{label}:", -75, y - 6, "#94a3b8", 9)
        put(val, 80, y - 6, col, 9)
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
    put(f"Unlocked: {len(state['unlocked'])}/{len(ACHIEVEMENTS)}  |  [G] Print README.md", 0, 166, "#6ee7b7", 8)

    y = 132
    for key, (title, desc) in chunk:
        done = key in state["unlocked"]
        bg = "#065f46" if done else "#0f172a"
        bd = "#fbbf24" if done else "#334155"
        icon = "\u2605" if done else "\u2610"
        draw_rect(0, y, 336, 25, bg, bd, lw=1)
        put(f"{icon} {title.strip()}:", -96, y - 6, "#fef08a" if done else "#64748b", 9)
        put(desc, 56, y - 6, "#e2e8f0" if done else "#475569", 8)
        y -= 30

    btn("< PREV", -115, -138, 86, 26, "#1e293b", lambda: change_trophy_page(-1), 9, "#fbbf24")
    btn("LOBBY [ESC]", 0, -138, 118, 26, "#334155", home, 9)
    btn("NEXT >", 115, -138, 86, 26, "#1e293b", lambda: change_trophy_page(1), 9, "#fbbf24")
    end_frame()


def export_github_readme():
    lines = [
        "# Quantum Casino 4.0 (Python Turtle)",
        "",
        "Zero-dependency arcade casino built with Python's standard `turtle` library.",
        "",
        "## 7 Animated Games",
        "- **3-Reel Slots:** Mechanical lever pull & staggered reel locks (up to `15x`).",
        "- **European Roulette:** Spinning color wheel & orbiting ball (`2x` / `14x`).",
        "- **Lucky 7 Dice:** Tumbling pip dice (`2x` Under/Over, `5x` Exact 7).",
        "- **Blackjack:** Sliding cards, `2.5x` Natural 21, Hit, Stand, and Double Down.",
        "- **Hi-Lo Cards:** Face-down card flips (`2x` Higher/Lower, `6x` Exact Match).",
        "- **Crash Rocket:** Live multiplier climb—cash out before explosion!",
        "- **Mines (5x5):** Uncover hidden gems and avoid the bombs.",
        "",
        "## Secrets & Community Wiki",
        "45 unlockable trophies and hidden Easter eggs are buried throughout the casino.",
        "Check the in-game Trophy Room for cryptic clues—no spoilers here!",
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
# --- PART 7: VIP BONUS WHEEL & SPOILER-FREE BARTENDER AI ---
WHEEL_PRIZES = [
    ("+50", 50, "#2563eb"),
    ("FEVER!", 0, "#f43f5e"),
    ("+100", 100, "#059669"),
    ("+25", 25, "#475569"),
    ("+500", 500, "#d97706"),
    ("+150", 150, "#7c3aed"),
]


def open_bonus_wheel(angle=0, status="Spin the VIP Bonus Wheel!"):
    begin_frame()
    state["space_fn"] = spin_bonus_wheel if state["wheel_ready"] else None
    put("VIP BONUS PRIZE WHEEL", 0, 186, "#fbbf24", 12)
    put(status, 0, 166, "#6ee7b7", 9)

    wx, wy, rad = 0, 38, 76
    draw_rect(wx, wy, 168, 168, "#3b180b", "#fbbf24", lw=3)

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

    draw_rect(wx, wy, 22, 22, "#fbbf24", "#78350f", lw=2)
    draw_rect(wx, wy + rad + 6, 12, 14, "#fef08a", "#dc2626", lw=2)

    can_spin = state["wheel_ready"]
    btn("SPIN WHEEL! [SPACE]" if can_spin else "PLAY 5 ROUNDS TO UNLOCK", 0, -82, 210, 34, "#059669", spin_bonus_wheel, 10, enabled=can_spin)
    btn("LOBBY [ESC]", 0, -130, 140, 28, "#334155", home, 10)
    end_frame()


def spin_bonus_wheel():
    if not state["wheel_ready"]:
        return
    state["wheel_ready"] = False
    state["rounds_played"] = 0
    unlock_achievement("wheel_spin")

    win_idx = random.randint(0, len(WHEEL_PRIZES) - 1)
    target_angle = 90 - (win_idx * 60 + 30) + 720

    for step in range(14):
        prog = 1 - ((1 - (step + 1) / 14) ** 2)
        open_bonus_wheel(target_angle * prog, "Spinning...")
        time.sleep(0.03 + step * 0.008)

    _, coins_won, _ = WHEEL_PRIZES[win_idx]
    if coins_won > 0:
        state["coins"] += coins_won
        state["best"] = max(state["best"], state["coins"])
        msg = f"WHEEL PRIZE: Won +{coins_won} VIP Coins!"
    else:
        state["streak"] = max(state["streak"], 3)
        msg = "WHEEL PRIZE: Instant 2X Fever Mode!"

    check_all_achievements()
    save_state()
    play_sfx("secret")
    open_bonus_wheel(target_angle, msg)


# --- ANIMATED BARTENDER LOUNGE & INFINITE AI DRINKS (ZERO SPOILERS) ---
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
MILESTONES = [5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000]


def is_secret_drink_milestone(count):
    return count in MILESTONES or (count > 5000 and count % 1000 == 0)


def generate_ai_secret_drink(count):
    rng = random.Random(count * 7919)
    name = f"{rng.choice(DRINK_PREFIXES)} {rng.choice(DRINK_CORES)} {rng.choice(DRINK_STYLES)}"
    color = rng.choice(DRINK_COLORS)
    bonus = min(5000, max(50, int(count * 2.5)))
    return name, color, bonus


def draw_bartender_scene(shake_dx=0, shake_dy=0, glass_fill=0.0, liquid_col="#38bdf8", msg=""):
    begin_frame()
    state["space_fn"] = serve_animated_drink
    put("THE QUANTUM LOUNGE", 0, 186, "#fbbf24", 12)
    put(f"Drink: {state['drink_name']}  |  Served: {state['drinks']}", 0, 166, "#6ee7b7", 9)

    draw_rect(0, -18, 320, 16, "#78350f", "#fbbf24", lw=2)
    draw_rect(0, -52, 300, 52, "#451a03", "#78350f", lw=1)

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
    btn("ORDER DRINK [SPACE]", 0, -134, 230, 34, "#d97706", serve_animated_drink, 10, "#fef08a")
    screen.update()


def open_bar_lounge():
    draw_bartender_scene(msg="Click ORDER DRINK [SPACE] to mix a cocktail!")


def serve_animated_drink():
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

    for step in range(6):
        dx = 8 if step % 2 == 0 else -8
        dy = 10 if step % 2 == 0 else -6
        draw_bartender_scene(dx, dy, 0.0, liq_col, "Bartender is shaking...")
        time.sleep(0.045)

    for fill in (0.35, 0.70, 1.0):
        draw_bartender_scene(0, 0, fill, liq_col, "Pouring...")
        time.sleep(0.045)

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
        check_all_achievements()
        save_state()
        play_sfx("secret")
        msg = f"SECRET MIX: {name} (+{bonus} Coins)!"
    else:
        save_state()
        play_sfx("click")
        msg = f"Served {name}! ({d} total drinks)"

    draw_bartender_scene(0, 0, 1.0, liq_col, msg)
# --- PART 8: ANIMATED SLOTS & EUROPEAN ROULETTE ---
SLOT_SYMBOLS = [
    ("777", 15, 2),
    ("GEM", 8, 3),
    ("BELL", 5, 4),
    ("CHERRY", 3, 6),
]


def draw_slot_frame(reels, msg, col="#fbbf24", lever_down=False):
    b = state["bet"]
    top_bar(f"SLOTS (BET: {b})", True, open_slots)
    state["space_fn"] = spin_slots

    draw_rect(0, 52, 294, 76, "#1e293b", "#fbbf24", lw=2)
    pen.color("#94a3b8")
    pen.pensize(4)
    pen.goto(152, 52)
    pen.pendown()
    pen.goto(168, 28 if lever_down else 78)
    pen.penup()
    pen.pensize(1)
    draw_rect(168, 28 if lever_down else 78, 14, 14, "#dc2626", "#fbbf24", lw=1)

    for idx, sym in enumerate(reels):
        rx = (idx - 1) * 90
        draw_rect(rx, 52, 80, 58, "#0f172a", "#fbbf24", lw=2)
        put(sym, rx, 41, col, 13)

    put(msg, 0, -4, "white", 10)
    btn(f"SPIN ({b}) [SPACE]", 0, -56, 236, 40, "#2563eb", spin_slots, 11, enabled=state["coins"] >= b)
    btn("LOBBY [ESC]", 0, -112, 150, 28, "#334155", home, 9)


def open_slots(reels=("?", "?", "?"), msg="Triple: 3x-15x | Pair: 1.5x", col="#fbbf24"):
    draw_slot_frame(reels, msg, col, lever_down=False)
    end_frame()


def spin_slots():
    w = state["bet"]
    if not try_wager(w):
        open_slots(("!", "!", "!"), "Not enough coins! Reload in Lobby.", "#f87171")
        return

    pool = [sym for sym, _, weight in SLOT_SYMBOLS for _ in range(weight)]
    payouts = {sym: mult for sym, mult, _ in SLOT_SYMBOLS}
    final = [random.choice(pool), random.choice(pool), random.choice(pool)]

    for step in range(9):
        r1 = final[0] if step >= 4 else random.choice(pool)
        r2 = final[1] if step >= 6 else random.choice(pool)
        r3 = final[2] if step >= 8 else random.choice(pool)
        draw_slot_frame((r1, r2, r3), "Spinning reels...", "#94a3b8", lever_down=(step < 3))
        screen.update()
        time.sleep(0.04)

    r1, r2, r3 = final
    if r1 == r2 == r3:
        win = record_win(w, payouts[r1])
        open_slots((r1, r2, r3), f"TRIPLE {r1}! +{win} coins!", "#34d399")
    elif r1 == r2 or r2 == r3 or r1 == r3:
        win = record_win(w, 1.5)
        open_slots((r1, r2, r3), f"PAIR! +{win} coins!", "#38bdf8")
    else:
        record_loss()
        open_slots((r1, r2, r3), "No match. Spin again!", "#f87171")


# --- EUROPEAN ROULETTE ---
REDS = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
WHEEL_ORDER = [
    0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10,
    5, 24, 16, 33, 1, 20, 14, 31, 9, 22, 18, 29, 7, 28, 12, 35, 3, 26
]


def draw_wheel_scene(angle_deg, ball_deg, box_txt, msg, col):
    b = state["bet"]
    can_bet = state["coins"] >= b
    top_bar(f"ROULETTE (BET: {b})", True, open_roulette)

    wx, wy, rad = -68, 54, 46
    draw_rect(wx, wy, 104, 104, "#3b180b", "#fbbf24", lw=2)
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

    draw_rect(66, 54, 136, 62, "#0f172a", "#fbbf24", lw=2)
    put(box_txt, 66, 42, col, 15)

    put(msg, 0, -10, "white", 10)
    btn("RED 2x", -114, -56, 102, 38, "#dc2626", lambda: spin_roul("red"), 10, enabled=can_bet)
    btn("BLACK 2x", 0, -56, 108, 38, "#1e293b", lambda: spin_roul("black"), 10, enabled=can_bet)
    btn("GREEN 14x", 116, -56, 110, 38, "#059669", lambda: spin_roul("green"), 10, enabled=can_bet)
    btn("LOBBY [ESC]", 0, -112, 150, 28, "#334155", home, 9)


def open_roulette(box_txt="--", msg="Red/Black 2x | Green 0 = 14x", col="white"):
    draw_wheel_scene(0, 90, box_txt, msg, col)
    end_frame()


def spin_roul(ch):
    w = state["bet"]
    if not try_wager(w):
        open_roulette("--", "Not enough coins!", "#f87171")
        return

    r = random.randint(0, 36)
    col = "green" if r == 0 else ("red" if r in REDS else "black")
    hx = "#34d399" if col == "green" else ("#f87171" if col == "red" else "white")

    delays = [0.02, 0.025, 0.03, 0.04, 0.055, 0.075, 0.10]
    for idx, d in enumerate(delays):
        preview = WHEEL_ORDER[(r + idx * 5) % 37]
        draw_wheel_scene(idx * 42, -idx * 68, f"{preview} ...", "Wheel spinning...", "#fbbf24")
        screen.update()
        time.sleep(d)

    if ch == col:
        win = record_win(w, 14 if col == "green" else 2)
        open_roulette(f"{r} {col.upper()}", f"WIN! +{win} coins!", hx)
    else:
        record_loss()
        open_roulette(f"{r} {col.upper()}", "No match. Try again!", hx)
# --- PART 9 & 10: DICE, HI-LO CARDS & BLACKJACK ---
PIP_MAP = {
    1: [(0, 0)],
    2: [(-12, 12), (12, -12)],
    3: [(-12, 12), (0, 0), (12, -12)],
    4: [(-12, 12), (12, 12), (-12, -12), (12, -12)],
    5: [(-12, 12), (12, 12), (0, 0), (-12, -12), (12, -12)],
    6: [(-12, 12), (12, 12), (-12, 0), (12, 0), (-12, -12), (12, -12)],
}


def draw_die(x, y, val):
    draw_rect(x + 2, y - 3, 46, 46, "#021c16", "#021c16", lw=1)
    draw_rect(x, y, 46, 46, "#fffbeb", "#0f172a", lw=2)
    pip_col = "#dc2626" if val in (1, 4) else "#0f172a"
    for px, py in PIP_MAP.get(val, []):
        draw_rect(x + px, y + py, 6, 6, pip_col, pip_col, lw=1)


def draw_dice_scene(d1, d2, off1=(0, 0), off2=(0, 0), msg="Under/Over 2x | Exact 7 = 5x", col="white"):
    b = state["bet"]
    can_bet = state["coins"] >= b
    top_bar(f"DICE (BET: {b})", True, open_dice)
    draw_die(-44 + off1[0], 56 + off1[1], d1)
    draw_die(44 + off2[0], 56 + off2[1], d2)
    put(msg, 0, -4, col, 10)
    btn("UNDER 2x", -114, -54, 104, 40, "#2563eb", lambda: roll_dice("under"), 10, enabled=can_bet)
    btn("SEVEN 5x", 0, -54, 104, 40, "#d97706", lambda: roll_dice("7"), 10, enabled=can_bet)
    btn("OVER 2x", 114, -54, 104, 40, "#2563eb", lambda: roll_dice("over"), 10, enabled=can_bet)
    btn("LOBBY [ESC]", 0, -112, 150, 28, "#334155", home, 9)


def open_dice(msg="Under/Over 2x | Exact 7 = 5x", col="white"):
    draw_dice_scene(3, 4, msg=msg, col=col)
    end_frame()


def roll_dice(ch):
    w = state["bet"]
    if not try_wager(w):
        open_dice("Not enough coins!", "#f87171")
        return

    d1, d2 = random.randint(1, 6), random.randint(1, 6)
    for bx, by in [(-14, 14), (12, -10), (-8, 9), (6, -5), (-3, 3)]:
        draw_dice_scene(random.randint(1, 6), random.randint(1, 6), (bx, by), (-bx, -by), "Rolling...", "#fbbf24")
        screen.update()
        time.sleep(0.045)

    t = d1 + d2
    mult = 5 if (ch == "7" and t == 7) else (2 if (ch == "under" and t < 7) or (ch == "over" and t > 7) else 0)
    if mult:
        win = record_win(w, mult)
        draw_dice_scene(d1, d2, msg=f"ROLLED {t}! WIN +{win} coins!", col="#34d399")
    else:
        record_loss()
        draw_dice_scene(d1, d2, msg=f"ROLLED {t}. No match!", col="#f87171")
    end_frame()


# --- CARD ENGINE (HI-LO & BLACKJACK) ---
SUITS = ["\u2660", "\u2665", "\u2666", "\u2663"]
RANKS = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]


def draw_card_item():
    return (random.choice(RANKS), random.choice(SUITS))


def slide_card(target_x, target_y, val, suit, hidden=False, redraw_fn=None):
    shoe_x, shoe_y = 175, 115
    for t in (0.35, 0.72):
        if redraw_fn:
            redraw_fn()
        draw_card(shoe_x + (target_x - shoe_x) * t, shoe_y + (target_y - shoe_y) * t, val, suit, hidden=hidden)
        screen.update()
        time.sleep(0.025)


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
        btn("LOBBY [ESC]", 0, -112, 150, 28, "#334155", home, 9)

    slide_card(46, 54, 0, "", hidden=True, redraw_fn=hilo_mid)

    hilo["c"] = nxt_card
    old_r, nxt_r = old_card[0], nxt_card[0]
    mult = 6 if (ch == "same" and nxt_r == old_r) else (2 if (ch == "high" and nxt_r > old_r) or (ch == "low" and nxt_r < old_r) else 0)

    if mult:
        win = record_win(w, mult)
        open_hilo(old_card, f"WIN! +{win} coins!", "#34d399")
    else:
        record_loss()
        open_hilo(old_card, "Wrong guess!", "#f87171")


# --- BLACKJACK ---
def score(hand):
    total = sum(11 if r == 14 else (10 if r >= 10 else r) for r, _ in hand)
    aces = sum(1 for r, _ in hand if r == 14)
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total


def draw_bj_scene(msg="Press DEAL [SPACE] to start!", col="#fbbf24"):
    active_bet = bj["bet"] if bj["on"] else state["bet"]
    top_bar(f"BLACKJACK (BET: {active_bet})", True, open_bj)

    can_deal = not bj["on"] and state["coins"] >= state["bet"]
    can_act = bj["on"]
    can_dbl = bj["on"] and len(bj["p"]) == 2 and state["coins"] >= bj["bet"]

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
    btn("LOBBY [ESC]", 0, -124, 150, 28, "#334155", home, 9)


def open_bj(msg="Press DEAL [SPACE] to start!", col="#fbbf24"):
    draw_bj_scene(msg, col)
    end_frame()
# --- PART 11: BLACKJACK ACTIONS & CRASH ROCKET ---
def bj_deal():
    w = state["bet"]
    if bj["on"] or not try_wager(w):
        open_bj("Finish hand or reload coins!", "#f87171")
        return

    bj["bet"] = w
    bj["p"] = []
    bj["d"] = []
    bj["on"] = True

    p1, d1 = draw_card_item(), draw_card_item()
    p2, d2 = draw_card_item(), draw_card_item()

    slide_card(-55, 10, p1[0], p1[1], redraw_fn=lambda: draw_bj_scene("Dealing...", "#94a3b8"))
    bj["p"].append(p1)
    slide_card(-45, 76, d1[0], d1[1], redraw_fn=lambda: draw_bj_scene("Dealing...", "#94a3b8"))
    bj["d"].append(d1)
    slide_card(-7, 10, p2[0], p2[1], redraw_fn=lambda: draw_bj_scene("Dealing...", "#94a3b8"))
    bj["p"].append(p2)
    slide_card(5, 76, 0, "", hidden=True, redraw_fn=lambda: draw_bj_scene("Dealing...", "#94a3b8"))
    bj["d"].append(d2)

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


def bj_hit():
    if not bj["on"]:
        return
    card = draw_card_item()
    slide_card(-55 + len(bj["p"]) * 48, 10, card[0], card[1], redraw_fn=lambda: draw_bj_scene("Drawing card...", "#94a3b8"))
    bj["p"].append(card)

    s = score(bj["p"])
    if s > 21:
        bj["on"] = False
        record_loss()
        open_bj(f"BUST ({s})! Over 21.", "#f87171")
    elif s == 21:
        bj_stand()
    else:
        open_bj("HIT [SPACE] or STAND [S]?", "#fbbf24")


def bj_dbl():
    w = bj["bet"]
    if not bj["on"] or len(bj["p"]) != 2 or not try_wager(w):
        return
    bj["bet"] *= 2
    card = draw_card_item()
    slide_card(-55 + len(bj["p"]) * 48, 10, card[0], card[1], redraw_fn=lambda: draw_bj_scene("Doubling down...", "#fbbf24"))
    bj["p"].append(card)

    if score(bj["p"]) > 21:
        bj["on"] = False
        record_loss()
        open_bj("BUST on Double!", "#f87171")
    else:
        bj_stand()


def bj_stand():
    if not bj["on"]:
        return
    bj["on"] = False
    draw_bj_scene("Dealer reveals hand...", "#94a3b8")
    screen.update()
    time.sleep(0.16)

    while score(bj["d"]) < 17:
        card = draw_card_item()
        slide_card(-55 + len(bj["d"]) * 48, 76, card[0], card[1], redraw_fn=lambda: draw_bj_scene("Dealer hits...", "#94a3b8"))
        bj["d"].append(card)
        draw_bj_scene("Dealer hits...", "#94a3b8")
        screen.update()
        time.sleep(0.10)

    p, d, w = score(bj["p"]), score(bj["d"]), bj["bet"]
    if d > 21 or p > d:
        win = record_win(w, 2)
        open_bj(f"YOU WIN! +{win} coins!", "#34d399")
    elif p == d:
        state["coins"] += w
        save_state()
        open_bj(f"PUSH! {w} returned.", "white")
    else:
        record_loss()
        open_bj("Dealer wins!", "#f87171")


# --- NEW GAME 6: CRASH ROCKET ---
def draw_crash_scene(msg="Launch rocket & Cash Out before crash!", col="#fbbf24"):
    b = crash["bet"] if crash["on"] else state["bet"]
    top_bar(f"CRASH ROCKET (BET: {b})", True, open_crash)

    can_launch = not crash["on"] and state["coins"] >= state["bet"]
    state["space_fn"] = crash_cashout if crash["on"] else (crash_launch if can_launch else None)

    draw_rect(0, 52, 280, 74, "#0f172a", "#f43f5e" if crash["crashed"] else "#fbbf24", lw=2)

    # Trajectory Curve & Rocket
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
        draw_rect(rx, ry, 14, 10, "#fef08a", "#dc2626", lw=1)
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
        record_loss()
        draw_crash_scene(f"ROCKET EXPLODED at {crash['target']:.2f}x!", "#f87171")
        end_frame()
    else:
        draw_crash_scene("Flying... Hit CASH OUT [SPACE]!", "#38bdf8")
        screen.update()
        screen.ontimer(crash_tick, 140)


def crash_launch():
    w = state["bet"]
    if crash["on"] or not try_wager(w):
        open_crash("Not enough coins!", "#f87171")
        return

    # House edge crash point (instant bust 8% of time, else Pareto curve)
    if random.random() < 0.08:
        target = 1.05
    else:
        target = round(min(25.0, 1.15 / (1.0 - random.random() * 0.92)), 2)

    crash.update({"on": True, "crashed": False, "mult": 1.00, "target": target, "bet": w})
    draw_crash_scene("Liftoff! Hit CASH OUT [SPACE]!", "#38bdf8")
    screen.update()
    screen.ontimer(crash_tick, 140)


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
# --- PART 12: 5x5 MINES & MONEY BALLOON PUMP ---
def mines_mult():
    safe = len(mines["revealed"])
    return round(1.0 + safe * 0.35 + (safe ** 1.35) * 0.12, 2)


def draw_mines_scene(msg="Click tiles to find Gems! Avoid 4 Bombs.", col="#fbbf24", exploded=-1):
    b = mines["bet"] if mines["on"] else state["bet"]
    top_bar(f"MINES 5x5 (BET: {b})", True, open_mines)

    # 5x5 Grid
    for idx in range(25):
        r, c = divmod(idx, 5)
        gx = -96 + c * 48
        gy = 92 - r * 26

        if idx == exploded:
            draw_rect(gx, gy, 42, 22, "#dc2626", "#fef08a", lw=2)
            put("BOMB", gx, gy - 6, "white", 7)
        elif idx in mines["revealed"]:
            draw_rect(gx, gy, 42, 22, "#059669", "#6ee7b7", lw=1)
            put("GEM", gx, gy - 6, "#fef08a", 7)
        elif not mines["on"] and mines["grid"] and mines["grid"][idx] == 1:
            draw_rect(gx, gy, 42, 22, "#450a0a", "#f87171", lw=1)
            put("X", gx, gy - 6, "#f87171", 7)
        else:
            bg = "#1e293b" if mines["on"] else "#0f172a"
            bd = "#38bdf8" if mines["on"] else "#334155"
            draw_rect(gx, gy, 42, 22, bg, bd, lw=1)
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
    if mines["on"] or not try_wager(w):
        open_mines("Not enough coins!", "#f87171")
        return
    grid = [1] * 4 + [0] * 21
    random.shuffle(grid)
    mines.update({"on": True, "grid": grid, "revealed": set(), "bet": w})
    open_mines("Pick a tile! Cash out anytime.", "#38bdf8")


def mines_pick(idx):
    if not mines["on"] or idx in mines["revealed"]:
        return
    if mines["grid"][idx] == 1:
        mines["on"] = False
        play_sfx("boom")
        record_loss()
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


# --- NEW GAME 8: MONEY BALLOON PUMP (10-SECOND TIMER) ---
balloon = {"on": False, "pumps": 0, "limit": 10, "bet": 10, "end_time": 0.0, "popped": False, "pump_down": False}


def balloon_mult():
    return round(1.0 + balloon["pumps"] * 0.45, 2)


def draw_balloon_scene(msg="Pump the Money Balloon before 10s or POP!", col="#fbbf24"):
    b = balloon["bet"] if balloon["on"] else state["bet"]
    top_bar(f"MONEY BALLOON (BET: {b})", True, open_balloon)

    can_start = not balloon["on"] and state["coins"] >= state["bet"]
    state["space_fn"] = balloon_pump if balloon["on"] else (balloon_start if can_start else None)

    # Countdown Timer Bar
    if balloon["on"]:
        rem = max(0.0, balloon["end_time"] - time.time())
        put(f"TIME LEFT: {rem:.1f}s   |   MULTIPLIER: {balloon_mult():.2f}x", 0, 114, "#fef08a" if rem > 3 else "#f43f5e", 9)
    else:
        put(f"PUMPS: {balloon['pumps']}   |   MULTIPLIER: {balloon_mult():.2f}x", 0, 114, "#a7f3d0", 9)

    # Left: Animated Air Pump & Hose
    px = -95
    draw_rect(px, 20, 34, 46, "#dc2626", "#fbbf24", lw=2)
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
            put("$", bx + dx, by + dy - 5, "#fef08a", 7)
    else:
        sz = 34 + balloon["pumps"] * 5
        draw_rect(bx, by - sz / 2 - 4, 10, 6, "#15803d", "#fef08a", lw=1)
        draw_rect(bx, by, sz, sz * 0.92, "#16a34a", "#86efac", lw=2)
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
        record_loss()
        draw_balloon_scene("TIME'S UP! Balloon popped!", "#f87171")
        end_frame()
    else:
        draw_balloon_scene("PUMP [SPACE] or COLLECT before it pops!", "#38bdf8")
        screen.update()
        screen.ontimer(balloon_tick, 200)


def balloon_start():
    w = state["bet"]
    if balloon["on"] or not try_wager(w):
        open_balloon("Not enough coins!", "#f87171")
        return
    limit = random.randint(4, 15)
    balloon.update({"on": True, "pumps": 0, "limit": limit, "bet": w, "end_time": time.time() + 10.0, "popped": False, "pump_down": False})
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
        record_loss()
        draw_balloon_scene(f"OVERINFLATED! Popped at {balloon['pumps']} pumps!", "#f87171")
        end_frame()
        return

    draw_balloon_scene(f"Pumped {balloon['pumps']}x! Collect or risk more?", "#34d399")
    screen.update()
    time.sleep(0.05)
    balloon["pump_down"] = False


def balloon_collect():
    if not balloon["on"] or balloon["pumps"] == 0:
        return
    balloon["on"] = False
    m = balloon_mult()
    win = record_win(balloon["bet"], m)
    draw_balloon_scene(f"CASHED OUT @ {m:.2f}x! +{win} coins!", "#34d399")
    end_frame()
# --- PART 13: 8-GAME LOBBY, INPUT HANDLERS & STARTUP ---
_orig_set_bet = set_bet


def set_bet(v, refresh):
    if balloon["on"]:
        return
    _orig_set_bet(v, refresh)


def home(msg=""):
    bj["on"] = False
    crash["on"] = False
    mines["on"] = False
    balloon["on"] = False
    top_bar("QUANTUM CASINO 4.0")

    # 8 Games in a neat 2-column grid
    btn("SLOTS (15x)", -72, 114, 136, 31, "#2563eb", open_slots, 10)
    btn("ROULETTE (14x)", 72, 114, 136, 31, "#dc2626", open_roulette, 10)
    btn("LUCKY DICE (5x)", -72, 76, 136, 31, "#059669", open_dice, 10)
    btn("HI-LO CARDS (6x)", 72, 76, 136, 31, "#d97706", open_hilo, 10)
    btn("CRASH ROCKET", -72, 38, 136, 31, "#be185d", open_crash, 10)
    btn("MINES (5x5)", 72, 38, 136, 31, "#0d9488", open_mines, 10)
    btn("BLACKJACK (2.5x)", -72, 0, 136, 31, "#7c3aed", open_bj, 10)
    btn("MONEY BALLOON", 72, 0, 136, 31, "#16a34a", open_balloon, 10)

    can_reload = state["coins"] < 10
    btn("RELOAD +100", -72, -48, 136, 28, "#0284c7", reload_coins, 9, enabled=can_reload)
    btn("RESET COINS", 72, -48, 136, 28, "#475569", reset_all, 9)

    banner = msg if msg else state.get("pit_msg", "3 Wins in a row = 2X FEVER MODE!")
    put(banner, 0, -92, "#fde047", 9)
    end_frame()


def click(x, y):
    if state["busy"]:
        return
    state["busy"] = True
    try:
        for x1, x2, y1, y2, fn in buttons:
            if x1 <= x <= x2 and y1 <= y <= y2:
                fn()
                break
    finally:
        state["busy"] = False


def run_key(key_name):
    if state["busy"]:
        return
    fn = state.get(key_name)
    if fn:
        state["busy"] = True
        try:
            fn()
        finally:
            state["busy"] = False

# ============================================================
# --- PART 14A: AI ENGINES, SETTINGS & CORE FIXES ---
# ============================================================

state.setdefault("sfx_on", True)
state.setdefault("fx_on", True)

# Wrap sound & win celebration with Settings toggles
_raw_play_sfx = play_sfx


def play_sfx(kind):
    if state.get("sfx_on", True):
        _raw_play_sfx(kind)


_raw_record_win = record_win


def record_win(wager, mult):
    win = _raw_record_win(wager, mult)
    if not state.get("fx_on", True):
        state["pending_win_fx"] = 0
    return win


# Fix: Make Money Balloon pump handle spring back up cleanly
_raw_balloon_pump = balloon_pump


def balloon_pump():
    _raw_balloon_pump()
    if balloon["on"]:
        balloon["pump_down"] = False
        draw_balloon_scene(f"Pumped {balloon['pumps']}x! Collect or risk more?", "#34d399")
        screen.update()


# --- AI ENGINE 1: KELLY-CRITERION BANKROLL & STRATEGY COACH ---
def get_ai_analysis():
    c = state["coins"]
    s = state["streak"]
    total = state["wins"] + state["losses"]
    wr = (state["wins"] / total * 100) if total > 0 else 50.0

    if c < 10:
        return "CRITICAL: Bankroll depleted. Reload +100 or ask Pit Boss for a Comp.", 10
    if s >= 3:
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

    rows = [
        ("Current Risk Exposure", risk, "#fbbf24"),
        ("AI Optimal Wager", f"{rec_bet} Coins", "#34d399"),
        ("Fever Multiplier", "ACTIVE (2.0x)" if state["streak"] >= 3 else f"CHARGING ({state['streak']}/3)", "#fb7185"),
        ("Highest EV Games", "Blackjack (2.5x) & Hi-Lo", "#38bdf8"),
    ]

    y = 124
    for lbl, val, col in rows:
        draw_rect(0, y, 326, 28, "#0f172a", "#1e3a8a", lw=1)
        put(f"{lbl}:", -75, y - 6, "#94a3b8", 8)
        put(val, 82, y - 6, col, 8)
        y -= 34

    draw_rect(0, -24, 340, 40, "#022c22", "#38bdf8", lw=1)
    put(advice, 0, -30, "#fef08a", 8)

    btn("APPLY AI BET & LOBBY", 0, -78, 210, 32, "#0284c7", lambda: _apply_ai_bet(rec_bet), 9, "#fef08a")
    btn("BACK TO LOBBY [ESC]", 0, -122, 160, 28, "#334155", home, 9)
    end_frame()


def _apply_ai_bet(amt):
    state["bet"] = amt
    play_sfx("win")
    home(f"AI COACH: Wager locked to {amt} coins!")


# --- SETTINGS & PREFERENCES MENU ---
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
        draw_rect(0, y, 320, 32, "#0f172a", "#334155", lw=1)
        put(label, -52, y - 6, "white", 9)
        btn("ON" if on else "OFF", 108, y, 64, 24, "#059669" if on else "#475569", lambda k=key: _toggle_setting(k), 8, "#fef08a" if on else "white")

    btn("PRINT GITHUB README [G]", 0, -68, 220, 30, "#78350f", export_github_readme, 8, "#fbbf24")
    btn("BACK TO LOBBY [ESC]", 0, -118, 160, 28, "#334155", home, 9)
    end_frame()
# ============================================================
# --- PART 14B: INFINITE PROCEDURAL PIT BOSS AI & STARTUP ---
# ============================================================

# 1. Procedural Rumor & Banter Grammars (Thousands of Unique Combinations)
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
    "a hidden key that inspects the matrix"
]

PB_CLOSERS = [
    "doesn't behave like normal code.", "has a way of rewarding the curious.",
    "is more than just decoration.", "changes the rules when nobody's looking.",
    "still hasn't been figured out by most players.", "wakes up if you push your luck.",
    "is the real reason VIPs keep coming back."
]

PB_INTROS = [
    "You're sitting on {coins} coins with a {rank} badge.",
    "I see {wins} wins on your tab and a {drink} in your hand.",
    "You've unlocked {trophies} trophies so far—not bad.",
    "Your current streak is {streak}, and the house is watching.",
    "All-time best of {best} coins? You're making the pit nervous."
]

PB_REACTIONS = [
    "Keep pressing that edge before luck cools off.",
    "Play smart—the house always collects from reckless bettors.",
    "Try the Crash Rocket or Money Balloon if you want real adrenaline.",
    "Remember: three wins in a row lights up 2X Fever Mode.",
    "If the tables get cold, swing by the Quantum Lounge for a fresh mix.",
    "Nobody beats the house forever, unless they know the secrets."
]

# 2. Markov Chain Corpus for Infinite Freestyle Dialogue
PB_CORPUS = (
    "The house always watches the cards and the dice. "
    "High rollers know when to walk away from the table and when to press a streak. "
    "Luck is just math wearing a tuxedo in the Quantum Casino. "
    "Every chip on the emerald felt tells a story of risk and reward. "
    "Keep your eyes sharp, trust your gut, and never let the dealer see you sweat. "
    "Fortune favors the bold when Fever Mode ignites the marquee lights."
)


def _build_markov_chain(text):
    words = text.split()
    chain = {}
    for i in range(len(words) - 1):
        chain.setdefault(words[i], []).append(words[i + 1])
    return chain


PB_MARKOV = _build_markov_chain(PB_CORPUS)


def _generate_infinite_pit_boss_line(mode="banter"):
    """Synthesizes dynamic, context-aware Pit Boss dialogue infinitely."""
    rank_name, _ = get_vip_rank()
    ctx = {
        "coins": state["coins"],
        "best": state["best"],
        "wins": state["wins"],
        "streak": state["streak"],
        "drink": state["drink_name"],
        "rank": rank_name,
        "trophies": f"{len(state['unlocked'])}/{len(ACHIEVEMENTS)}",
    }

    if mode == "rumor":
        line = f"{random.choice(PB_OPENERS)} {random.choice(PB_SUBJECTS)} {random.choice(PB_CLOSERS)}"
    elif mode == "markov":
        # Procedural Markov walk + live stat injection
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

    # Keep line crisp so it fits cleanly inside the dialogue box
    if len(line) > 78:
        line = line[:75].rsplit(" ", 1)[0] + "..."
    return f"PIT BOSS: '{line}'"


def _pit_boss_mood():
    if state["streak"] >= 3:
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

    # Pit Boss Portrait
    draw_rect(0, 62, 68, 72, "#0f172a", "#fbbf24", lw=2)
    draw_rect(0, 52, 22, 50, "#f8fafc", "#cbd5e1", lw=1)
    draw_rect(0, 66, 8, 28, "#dc2626", "#991b1b", lw=1)
    draw_rect(0, 102, 42, 40, "#fde68a", "#b45309", lw=2)
    draw_rect(-9, 106, 12, 7, "#020617", "#38bdf8", lw=1)
    draw_rect(9, 106, 12, 7, "#020617", "#38bdf8", lw=1)

    # Dialogue Box
    draw_rect(0, -8, 356, 42, "#022c22", "#fbbf24", lw=1)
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


# --- UPDATED LOBBY WITH PIT BOSS, AI COACH & SETTINGS ---
def home(msg=""):
    bj["on"] = False
    crash["on"] = False
    mines["on"] = False
    balloon["on"] = False
    top_bar("QUANTUM CASINO 4.0")

    btn("SLOTS (15x)", -72, 116, 136, 30, "#2563eb", open_slots, 10)
    btn("ROULETTE (14x)", 72, 116, 136, 30, "#dc2626", open_roulette, 10)
    btn("LUCKY DICE (5x)", -72, 80, 136, 30, "#059669", open_dice, 10)
    btn("HI-LO CARDS (6x)", 72, 80, 136, 30, "#d97706", open_hilo, 10)
    btn("CRASH ROCKET", -72, 44, 136, 30, "#be185d", open_crash, 10)
    btn("MINES (5x5)", 72, 44, 136, 30, "#0d9488", open_mines, 10)
    btn("BLACKJACK (2.5x)", -72, 8, 136, 30, "#7c3aed", open_bj, 10)
    btn("MONEY BALLOON", 72, 8, 136, 30, "#16a34a", open_balloon, 10)

    btn("PIT BOSS [P]", -96, -34, 88, 26, "#78350f", open_pit_boss, 8, "#fbbf24")
    btn("AI COACH [A]", 0, -34, 88, 26, "#0369a1", open_ai_advisor, 8, "#38bdf8")
    btn("SETTINGS [O]", 96, -34, 88, 26, "#334155", open_settings, 8, "white")

    can_reload = state["coins"] < 10
    btn("RELOAD +100", -72, -68, 136, 26, "#0284c7", reload_coins, 8, enabled=can_reload)
    btn("RESET COINS", 72, -68, 136, 26, "#475569", reset_all, 8)

    banner = msg if msg else state.get("pit_msg", "3 Wins in a row = 2X FEVER MODE!")
    put(banner, 0, -104, "#fde047", 8)
    buttons.append((-175, 175, -114, -92, open_pit_boss))
    end_frame()


_prev_begin_frame = begin_frame


def _final_begin_frame():
    _prev_begin_frame()
    btn("LOBBY", 148, -190, 80, 26, "#334155", home, 8, "white")


begin_frame = _final_begin_frame

screen.onclick(click)
screen.listen()
screen.onkey(lambda: run_key("space_fn"), "space")
screen.onkey(lambda: run_key("space_fn"), "Return")
screen.onkey(lambda: run_key("s_fn"), "s")
screen.onkey(lambda: run_key("d_fn"), "d")
screen.onkey(lambda: on_secret_key("7"), "7")
for letter in "goldlucky":
    screen.onkey(lambda ch=letter: on_word_key(ch), letter)
screen.onkey(lambda: on_word_key("o"), "o")
screen.onkey(egg_dev_stats, "h")
screen.onkey(open_bonus_wheel, "w")
screen.onkey(open_bar_lounge, "b")
screen.onkey(open_stats, "i")
screen.onkey(open_pit_boss, "p")
screen.onkey(open_ai_advisor, "a")
screen.onkey(open_settings, "m")
screen.onkey(export_github_readme, "r")
screen.onkey(home, "Escape")

home()
turtle.done()


