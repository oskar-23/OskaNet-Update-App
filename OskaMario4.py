import tkinter as tk
import random

# ============================================================
# OskaMario 4.0 - parannettu piirto ja koko näytön tuki
# 32 tasoa, 3 maailmaa, 2 elämää.
# Ohjaus: A/D tai nuolet, SPACE/W/ylös = hyppy, SHIFT = juoksu
# F11 = koko näyttö päälle/pois, ESC = ikkunatilaan
# ============================================================

WIDTH, HEIGHT = 900, 600
FPS_MS = 16
GRAVITY = 0.75
JUMP_SPEED = -13
MAX_FALL = 13
PLAYER_SPEED = 4.2
RUN_MULTIPLIER = 1.6
TOTAL_LEVELS = 32

root = tk.Tk()
root.title("OskaMario 4.0")
root.geometry("1100x720")
root.minsize(640, 420)
root.configure(bg="#18243a")

canvas = tk.Canvas(root, bg="#79c9f2", highlightthickness=0, bd=0)
canvas.pack(fill="both", expand=True)

fullscreen = False
def set_fullscreen(value):
    global fullscreen
    fullscreen = value
    root.attributes("-fullscreen", value)

def toggle_fullscreen(event=None):
    set_fullscreen(not fullscreen)
    return "break"

def leave_fullscreen(event=None):
    set_fullscreen(False)
    return "break"

root.bind("<F11>", toggle_fullscreen)
root.bind("<Escape>", leave_fullscreen)

# Pelimaailma pysyy aina 900 x 600 koordinaatistossa.
# Piirto sovitetaan joka ruudulla ikkunaan ilman Canvas.scale()-kutsuja.
view = {"scale": 1.0, "ox": 0.0, "oy": 0.0}
def update_view(event=None):
    w = max(1, canvas.winfo_width())
    h = max(1, canvas.winfo_height())
    s = min(w / WIDTH, h / HEIGHT)
    view["scale"] = s
    view["ox"] = (w - WIDTH * s) / 2
    view["oy"] = (h - HEIGHT * s) / 2

def point(x, y):
    s = view["scale"]
    return view["ox"] + x * s, view["oy"] + y * s

def rect(x1, y1, x2, y2, **kw):
    a, b = point(x1, y1)
    c, d = point(x2, y2)
    s = view["scale"]
    if "width" in kw:
        kw["width"] = max(1, kw["width"] * s)
    canvas.create_rectangle(a, b, c, d, **kw)

def oval(x1, y1, x2, y2, **kw):
    a, b = point(x1, y1)
    c, d = point(x2, y2)
    s = view["scale"]
    if "width" in kw:
        kw["width"] = max(1, kw["width"] * s)
    canvas.create_oval(a, b, c, d, **kw)

def text(x, y, value, **kw):
    a, b = point(x, y)
    s = view["scale"]
    if "font" in kw:
        f = kw["font"]
        if isinstance(f, tuple) and len(f) >= 2:
            size = max(7, round(abs(f[1]) * s))
            kw["font"] = (f[0], size, *f[2:])
    canvas.create_text(a, b, text=value, **kw)

keys = set()
state = "menu"
level_number = 1
score = 0
lives = 2
camera_x = 0.0
player = {"x": 70.0, "y": 450.0, "w": 30, "h": 38,
          "vx": 0.0, "vy": 0.0, "ground": False, "facing": 1}
platforms, coins, enemies = [], [], []
goal = None
boss_level = False

def world_for_level(n):
    return 1 if n <= 10 else (2 if n <= 20 else 3)

def enemy_speed_for_level(n):
    if n <= 10:
        return 0.8 + (n - 1) * 0.10
    if n <= 20:
        return 1.9 + (n - 11) * 0.17
    return 3.6 + (n - 21) * 0.20

def make_level(n):
    global platforms, coins, enemies, goal, boss_level
    world = world_for_level(n)
    boss_level = n in (10, 20, 32)
    if world == 1:
        length, gap, enemy_count = 1450 + n * 25, 235, (1 if n < 6 else 2)
    elif world == 2:
        length, gap, enemy_count = 1750 + (n - 10) * 45, 205, 2 + (n - 11) // 4
    else:
        length, gap, enemy_count = 2050 + (n - 20) * 55, 180, 3 + (n - 21) // 3

    platforms = [(0, 545, length, 55)]
    x, i = 300, 0
    while x < length - 250:
        if world == 1:
            y, w = 485 - (i % 2) * 25, 115
        elif world == 2:
            y, w = 475 - (i % 3) * 38, 95
        else:
            y, w = 465 - (i % 3) * 48, 85
        platforms.append((x, y, w, 18))
        x += gap
        i += 1

    coins = [(px + pw // 2 - 9, py - 30, False) for px, py, pw, ph in platforms[1:]]
    coins.extend((cx, 510, False) for cx in range(180, int(length) - 120, 420))

    enemies = []
    speed = enemy_speed_for_level(n)
    for i in range(enemy_count):
        ex = 420 + i * max(210, int((length - 600) / max(1, enemy_count)))
        ex = min(ex, length - 180)
        if boss_level and i == 0:
            enemies.append({"x": float(length - 330), "y": 475.0, "w": 58, "h": 70,
                            "vx": speed * 0.65, "min": float(length - 520),
                            "max": float(length - 130), "boss": True})
        else:
            enemies.append({"x": float(ex), "y": 515.0, "w": 30, "h": 30,
                            "vx": speed * (1 if i % 2 == 0 else -1),
                            "min": float(max(100, ex - 100)),
                            "max": float(min(length - 100, ex + 130)), "boss": False})
    goal = (length - 90, 475, 35, 70)

def reset_player():
    player.update({"x": 70.0, "y": 450.0, "vx": 0.0, "vy": 0.0,
                   "ground": False, "facing": 1})

def start_game():
    global state, level_number, score, lives, camera_x
    state, level_number, score, lives, camera_x = "game", 1, 0, 2, 0
    reset_player()
    make_level(level_number)

def key_down(event):
    keys.add(event.keysym.lower())

def key_up(event):
    keys.discard(event.keysym.lower())

root.bind_all("<KeyPress>", key_down)
root.bind_all("<KeyRelease>", key_up)
canvas.bind("<Configure>", update_view)

def hit(ax, ay, aw, ah, bx, by, bw, bh):
    return ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by

def lose_life():
    global lives, state
    lives -= 1
    if lives <= 0:
        state = "gameover"
    else:
        reset_player()

def move_player():
    speed = PLAYER_SPEED * (RUN_MULTIPLIER if ("shift_l" in keys or "shift_r" in keys) else 1)
    left = "left" in keys or "a" in keys
    right = "right" in keys or "d" in keys
    if left and not right:
        player["vx"], player["facing"] = -speed, -1
    elif right and not left:
        player["vx"], player["facing"] = speed, 1
    else:
        player["vx"] = 0

    if ("space" in keys or "up" in keys or "w" in keys) and player["ground"]:
        player["vy"], player["ground"] = JUMP_SPEED, False

    player["x"] = max(0, player["x"] + player["vx"])
    for px, py, pw, ph in platforms:
        if hit(player["x"], player["y"], player["w"], player["h"], px, py, pw, ph):
            if player["vx"] > 0:
                player["x"] = px - player["w"]
            elif player["vx"] < 0:
                player["x"] = px + pw

    player["vy"] = min(MAX_FALL, player["vy"] + GRAVITY)
    old_bottom = player["y"] + player["h"]
    player["y"] += player["vy"]
    player["ground"] = False
    for px, py, pw, ph in platforms:
        if hit(player["x"], player["y"], player["w"], player["h"], px, py, pw, ph):
            if player["vy"] > 0 and old_bottom <= py + 12:
                player["y"], player["vy"], player["ground"] = py - player["h"], 0, True
            elif player["vy"] < 0:
                player["y"], player["vy"] = py + ph, 0
    if player["y"] > HEIGHT + 100:
        lose_life()

def update_game():
    global score, level_number, state, camera_x, coins
    move_player()
    remaining = []
    for cx, cy, collected in coins:
        if not collected and hit(player["x"], player["y"], player["w"], player["h"], cx, cy, 18, 18):
            score += 1
        else:
            remaining.append((cx, cy, collected))
    coins = remaining

    for enemy in enemies:
        enemy["x"] += enemy["vx"]
        if enemy["x"] < enemy["min"] or enemy["x"] > enemy["max"]:
            enemy["vx"] *= -1
        if hit(player["x"], player["y"], player["w"], player["h"],
               enemy["x"], enemy["y"], enemy["w"], enemy["h"]):
            if player["vy"] > 0 and player["y"] + player["h"] - enemy["y"] < 18:
                enemy["defeated"] = True
                player["vy"] = -8
                score += 2
            else:
                lose_life()
                break
    enemies[:] = [e for e in enemies if not e.get("defeated", False)]

    if state != "game":
        return
    if hit(player["x"], player["y"], player["w"], player["h"], *goal):
        if level_number >= TOTAL_LEVELS:
            state = "win"
        else:
            level_number += 1
            reset_player()
            make_level(level_number)
    camera_x = max(0, min(goal[0] - WIDTH * 0.65, player["x"] - WIDTH * 0.35))

def draw_player():
    x, y = player["x"] - camera_x, player["y"]
    oval(x + 3, y, x + 27, y + 23, fill="#e53935", outline="#8b1717", width=2)
    rect(x + 4, y + 17, x + 26, y + 38, fill="#2878db", outline="#123f80", width=2)
    eye_x = x + (21 if player["facing"] > 0 else 8)
    oval(eye_x, y + 8, eye_x + 4, y + 12, fill="white", outline="black")

def draw():
    canvas.delete("all")
    update_view()
    world = world_for_level(level_number)
    bg = "#9be3ff" if world == 1 else ("#ffcf8a" if world == 2 else "#b8a0df")
    canvas.configure(bg=bg)
    # Letterbox-alue täytetään samalla taustavärillä.
    rect(0, 0, WIDTH, HEIGHT, fill=bg, outline=bg)
    oval(720, 55, 790, 125, fill="#ffe45c", outline="")
    rect(0, 545, WIDTH, HEIGHT, fill="#4caf50", outline="")
    for px, py, pw, ph in platforms:
        sx = px - camera_x
        if -pw < sx < WIDTH:
            rect(sx, py, sx + pw, py + ph, fill="#9b6337", outline="#57351e", width=2)
            rect(sx, py, sx + pw, py + 6, fill="#55b84b", outline="")
    for cx, cy, _ in coins:
        sx = cx - camera_x
        if -20 < sx < WIDTH + 20:
            oval(sx, cy, sx + 18, cy + 18, fill="#ffd928", outline="#d89c00", width=2)
    for enemy in enemies:
        sx = enemy["x"] - camera_x
        if enemy.get("boss"):
            rect(sx, enemy["y"], sx + enemy["w"], enemy["y"] + enemy["h"],
                 fill="#8435a8", outline="#40145a", width=3)
            text(sx + enemy["w"] / 2, enemy["y"] + 25, "BOSS",
                 fill="white", font=("Arial", 10, "bold"))
        else:
            oval(sx, enemy["y"], sx + enemy["w"], enemy["y"] + enemy["h"],
                 fill="#e53935", outline="#8d1010", width=2)
    gx, gy, gw, gh = goal
    rect(gx - camera_x, gy, gx + gw - camera_x, gy + gh,
         fill="#21a65b", outline="#126638", width=2)
    text(gx + gw / 2 - camera_x, gy - 12, "MAALI",
         fill="#14532d", font=("Arial", 10, "bold"))
    draw_player()

    world_name = f"Maailma {world}"
    rect(8, 8, 330, 76, fill="#ffffff", outline="#333333")
    text(18, 16, f"{world_name}  |  Taso {level_number}/{TOTAL_LEVELS}",
         anchor="nw", fill="#111111", font=("Arial", 14, "bold"))
    text(18, 39, f"Elämät: {'♥ ' * lives}    Kolikot: {score}",
         anchor="nw", fill="#111111", font=("Arial", 12, "bold"))
    if boss_level:
        text(WIDTH - 18, 18, "POMOTASO", anchor="ne",
             fill="#7b1fa2", font=("Arial", 14, "bold"))

def draw_menu():
    canvas.delete("all")
    update_view()
    canvas.configure(bg="#18243a")
    rect(0, 0, WIDTH, HEIGHT, fill="#18243a", outline="#18243a")
    text(WIDTH / 2, 145, "OSKAMARIO 4.0", fill="white", font=("Arial", 42, "bold"))
    text(WIDTH / 2, 205, "Aloittelijaystävällinen seikkailu",
         fill="#b9e6ff", font=("Arial", 19))
    text(WIDTH / 2, 290, "ENTER = Aloita peli", fill="white", font=("Arial", 20, "bold"))
    text(WIDTH / 2, 365,
         "Liiku: A / D tai nuolinäppäimet\nHyppää: SPACE (myös W tai ylös)\nJuokse: SHIFT\nSinulla on kaksi elämää!",
         fill="#eeeeee", font=("Arial", 15), justify="center")

def draw_end(title, subtitle):
    canvas.delete("all")
    update_view()
    canvas.configure(bg="#18243a")
    rect(0, 0, WIDTH, HEIGHT, fill="#18243a", outline="#18243a")
    text(WIDTH / 2, 220, title, fill="white", font=("Arial", 36, "bold"))
    text(WIDTH / 2, 290, subtitle, fill="#d9eaff", font=("Arial", 17))
    text(WIDTH / 2, 360, "ENTER = Valikko", fill="white", font=("Arial", 18))

def loop():
    global state
    if state == "menu":
        if "return" in keys:
            keys.discard("return")
            start_game()
        draw_menu()
    elif state == "game":
        update_game()
        if state == "game":
            draw()
        elif state == "gameover":
            draw_end("PELI PÄÄTTYI", f"Keräsit {score} kolikkoa.")
        elif state == "win":
            draw_end("VOITIT KOKO PELIN!", f"Kaikki {TOTAL_LEVELS} tasoa läpäisty! Pisteet: {score}")
    elif state == "gameover":
        draw_end("PELI PÄÄTTYI", f"Keräsit {score} kolikkoa.")
        if "return" in keys:
            keys.discard("return")
            state = "menu"
    elif state == "win":
        draw_end("VOITIT KOKO PELIN!", f"Kaikki {TOTAL_LEVELS} tasoa läpäisty! Pisteet: {score}")
        if "return" in keys:
            keys.discard("return")
            state = "menu"
    root.after(FPS_MS, loop)

update_view()
root.after(100, lambda: set_fullscreen(True))
root.after(FPS_MS, loop)
root.mainloop()
