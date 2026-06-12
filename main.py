"""
Kong's Legacy - A Data-Driven Vertical Platformer
===================================================
Climb the tower, dodge barrels, rescue your friend.
Your best run becomes a ghost you race against.
Player data is collected and visualized in an analytics dashboard.

Controls:
  Arrow Keys / A,D  - Move left/right
  Space / W / Up    - Jump
  Tab               - View analytics (when on title/gameover screen)
  Enter / Space     - Start / Restart
  Esc               - Quit
"""

import pygame
import sys
import math
import random
import json
import os
import time
from datetime import datetime

# ─── Initialize ───
pygame.init()
try:
    pygame.mixer.init()
except pygame.error:
    pass

# ─── Constants ───
SCREEN_W = 500
SCREEN_H = 750
FPS = 60

PLAYER_W = 24
PLAYER_H = 30
GRAVITY = 0.6
JUMP_FORCE = -13
MOVE_SPEED = 5.5

PLATFORM_H = 12
BARREL_SIZE = 20
BARREL_SPEED_BASE = 2.0

LEVEL_HEIGHT = 6000
TOP_ZONE = 150
SCROLL_THRESHOLD = 300
VERT_GAP = 70  # vertical gap between rows — comfortable jump height

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "player_data.json")

# ─── Colors ───
C = {
    "bg1": (12, 10, 30),
    "bg2": (25, 20, 55),
    "bg3": (35, 28, 70),
    "player_body": (220, 50, 50),
    "player_dark": (170, 30, 30),
    "player_belt": (80, 60, 20),
    "player_skin": (255, 200, 160),
    "player_hair": (60, 30, 10),
    "player_eye": (255, 255, 255),
    "player_pupil": (0, 0, 0),
    "player_shoe": (60, 40, 20),
    "ghost": (100, 200, 255),
    "ghost_label": (96, 207, 255),
    "plat_main": (160, 130, 70),
    "plat_top": (200, 170, 100),
    "plat_dark": (100, 80, 40),
    "plat_rivet": (80, 60, 30),
    "plat_edge": (120, 100, 50),
    "barrel_main": (160, 70, 25),
    "barrel_light": (200, 100, 40),
    "barrel_dark": (100, 40, 10),
    "barrel_band": (70, 30, 5),
    "kong_fur": (140, 75, 30),
    "kong_fur_light": (180, 110, 50),
    "kong_belly": (160, 120, 70),
    "kong_face": (120, 90, 60),
    "kong_eye": (255, 255, 255),
    "kong_pupil": (20, 20, 20),
    "kong_mouth": (80, 20, 20),
    "friend_body": (100, 180, 255),
    "friend_skin": (255, 200, 160),
    "friend_hair": (255, 220, 100),
    "banana": (255, 220, 50),
    "banana_dark": (200, 170, 30),
    "hud_text": (255, 204, 0),
    "hud_best": (96, 207, 255),
    "white": (255, 255, 255),
    "gray": (170, 170, 170),
    "dark_gray": (100, 100, 100),
    "danger": (255, 50, 50),
    "safe": (50, 255, 100),
    "accent": (255, 140, 0),
    "gold": (255, 215, 0),
    "star": (255, 230, 120),
    "scaffold": (60, 55, 50),
    "scaffold_light": (80, 75, 65),
    "beam_v": (50, 45, 42),
}

screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("Kong's Legacy")
clock = pygame.time.Clock()


# ─── Data ───
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                return json.load(f)
        except:
            pass
    return {"attempts": 0, "deaths": [], "completions": [], "best_time": None,
            "ghost_frames": None, "heights_reached": [], "sessions": []}


def save_data(data):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    try:
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except:
        pass


# ─── Platform Generation ───
def safe_randint(a, b):
    """randint that never crashes — swaps or clamps if needed."""
    a, b = int(a), int(b)
    if a > b:
        a, b = b, a
    return random.randint(a, b)


def generate_platforms():
    """
    Generate platforms row by row. Each row has 1-3 platforms.
    Every row guarantees at least one platform is reachable from the row below.
    """
    platforms = []
    JUMP_REACH = 170
    margin = 15

    # Full-width ground
    platforms.append({"x": 0, "y": LEVEL_HEIGHT - 25, "w": SCREEN_W, "type": "ground"})
    prev_centers = [SCREEN_W // 2]

    y = LEVEL_HEIGHT - 110

    while y > TOP_ZONE + 80:
        count = random.choice([1, 2, 2, 2, 3, 3])
        row_platforms = []

        if count == 1:
            w = 110 + random.randint(0, 50)
            ref = random.choice(prev_centers)
            lo = max(margin, ref - JUMP_REACH)
            hi = min(SCREEN_W - w - margin, ref + JUMP_REACH - w)
            x = safe_randint(lo, hi)
            row_platforms.append({"x": x, "y": y, "w": w, "type": "girder"})

        elif count == 2:
            w1 = 85 + random.randint(0, 30)
            w2 = 85 + random.randint(0, 30)
            # Left platform
            x1 = safe_randint(margin, SCREEN_W // 2 - w1 - 10)
            # Right platform
            x2 = safe_randint(SCREEN_W // 2 + 10, SCREEN_W - w2 - margin)
            row_platforms.append({"x": x1, "y": y, "w": w1, "type": "girder"})
            row_platforms.append({"x": x2, "y": y, "w": w2, "type": "girder"})

        elif count == 3:
            w = 70 + random.randint(0, 15)
            spacing = max(20, (SCREEN_W - margin * 2 - w * 3) // 2)
            x1 = margin + random.randint(0, 10)
            x2 = x1 + w + spacing
            x3 = x2 + w + spacing
            x3 = min(x3, SCREEN_W - w - margin)
            row_platforms.append({"x": x1, "y": y, "w": w, "type": "girder"})
            row_platforms.append({"x": x2, "y": y, "w": w, "type": "girder"})
            row_platforms.append({"x": x3, "y": y, "w": w, "type": "girder"})

        # Check reachability from previous row
        reachable = False
        for rp in row_platforms:
            rc = rp["x"] + rp["w"] // 2
            for pc in prev_centers:
                if abs(rc - pc) < JUMP_REACH:
                    reachable = True
                    break
            if reachable:
                break

        # If none reachable, move first platform near a previous center
        if not reachable and row_platforms:
            ref = random.choice(prev_centers)
            rp = row_platforms[0]
            rp["x"] = max(margin, min(SCREEN_W - rp["w"] - margin,
                                       ref - rp["w"] // 2 + random.randint(-40, 40)))

        platforms.extend(row_platforms)
        prev_centers = [rp["x"] + rp["w"] // 2 for rp in row_platforms]
        y -= VERT_GAP + random.randint(0, 12)

    # Top rescue platform
    platforms.append({"x": SCREEN_W // 2 - 70, "y": TOP_ZONE, "w": 140, "type": "top"})
    return platforms


# ─── Banana/Collectible Generation ───
def generate_bananas(platforms):
    bananas = []
    for p in platforms:
        if p["type"] == "girder" and random.random() < 0.4:
            bananas.append({
                "x": p["x"] + p["w"] // 2 - 8 + random.randint(-20, 20),
                "y": p["y"] - 30,
                "collected": False,
                "bob_phase": random.random() * math.pi * 2,
            })
    return bananas


# ─── Barrel ───
def spawn_barrel(scroll_y, platforms, attempt):
    visible = [p for p in platforms if p["type"] == "girder"
               and scroll_y - 80 < p["y"] < scroll_y + SCREEN_H + 40]
    if not visible:
        return None
    p = random.choice(visible)
    from_left = random.random() > 0.5
    speed = BARREL_SPEED_BASE + random.random() * 1.2 + min(attempt * 0.08, 2.0)
    return {"x": -BARREL_SIZE if from_left else SCREEN_W, "y": p["y"] - BARREL_SIZE - 1,
            "vx": speed if from_left else -speed, "vy": 0, "on_plat": True,
            "rot": 0, "active": True}


# ─── Stars ───
def make_stars(n=80):
    return [{"x": random.random() * SCREEN_W, "y": random.random() * LEVEL_HEIGHT,
             "s": 0.5 + random.random() * 1.5, "p": random.random() * 6.28} for _ in range(n)]


# ─── Scaffolding beams (background decoration) ───
def make_scaffolding():
    beams = []
    y = LEVEL_HEIGHT - 200
    while y > TOP_ZONE - 100:
        beams.append({"y": y, "x1": random.randint(0, SCREEN_W // 3),
                       "x2": random.randint(SCREEN_W * 2 // 3, SCREEN_W)})
        y -= 180 + random.randint(0, 80)
    return beams


# ─── Particle ───
class Particle:
    def __init__(self, x, y, vx, vy, color, life=20, size=3):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.color, self.life, self.max_life, self.size = color, life, life, size

    def update(self):
        self.x += self.vx; self.y += self.vy; self.vy += 0.12; self.life -= 1

    def draw(self, surf, sy):
        if self.life <= 0: return
        a = self.life / self.max_life
        s = max(1, int(self.size * a))
        py = int(self.y - sy)
        if -5 < py < SCREEN_H + 5:
            ps = pygame.Surface((s * 2, s * 2), pygame.SRCALPHA)
            ps.fill((*self.color[:3], int(220 * a)))
            surf.blit(ps, (int(self.x - s), py - s))


# ─── Ghost ───
def record_frame(p, sy):
    return {"x": p["x"], "y": p["y"], "t": time.time()}


# ─── Drawing ───
def draw_bg(surf, sy, stars, scaff, t):
    # Gradient sky
    for row in range(0, SCREEN_H, 4):
        ratio = row / SCREEN_H
        r = int(C["bg1"][0] * (1 - ratio) + C["bg2"][0] * ratio)
        g = int(C["bg1"][1] * (1 - ratio) + C["bg2"][1] * ratio)
        b = int(C["bg1"][2] * (1 - ratio) + C["bg2"][2] * ratio)
        pygame.draw.rect(surf, (r, g, b), (0, row, SCREEN_W, 4))

    # Scaffolding background
    for beam in scaff:
        by = beam["y"] - sy
        if -20 < by < SCREEN_H + 20:
            pygame.draw.rect(surf, C["scaffold"], (beam["x1"], by, beam["x2"] - beam["x1"], 6))
            pygame.draw.rect(surf, C["beam_v"], (beam["x1"], by - 60, 5, 120))
            pygame.draw.rect(surf, C["beam_v"], (beam["x2"] - 5, by - 60, 5, 120))
            # X-brace
            pygame.draw.line(surf, C["scaffold_light"], (beam["x1"], by - 40), (beam["x2"], by + 40), 1)
            pygame.draw.line(surf, C["scaffold_light"], (beam["x1"], by + 40), (beam["x2"], by - 40), 1)

    # Stars
    for s in stars:
        sy2 = s["y"] - sy
        if -3 < sy2 < SCREEN_H + 3:
            tw = 0.3 + 0.7 * abs(math.sin(t * 0.025 + s["p"]))
            ps = pygame.Surface((int(s["s"] * 2 + 2), int(s["s"] * 2 + 2)), pygame.SRCALPHA)
            pygame.draw.circle(ps, (*C["star"], int(200 * tw)),
                               (int(s["s"] + 1), int(s["s"] + 1)), max(1, int(s["s"])))
            surf.blit(ps, (int(s["x"] - s["s"]), int(sy2 - s["s"])))


def draw_platform(surf, p, sy):
    py = p["y"] - sy
    if py < -20 or py > SCREEN_H + 20: return

    if p["type"] == "top":
        # Golden rescue platform with glow
        glow = pygame.Surface((p["w"] + 20, 30), pygame.SRCALPHA)
        glow.fill((255, 215, 0, 25))
        surf.blit(glow, (p["x"] - 10, py - 10))
        pygame.draw.rect(surf, C["gold"], (p["x"], py, p["w"], PLATFORM_H), border_radius=3)
        pygame.draw.rect(surf, C["white"], (p["x"], py, p["w"], 3), border_radius=2)
        f = pygame.font.SysFont("arial", 13, bold=True)
        lbl = f.render("★ RESCUE ★", True, C["white"])
        surf.blit(lbl, (p["x"] + p["w"] // 2 - lbl.get_width() // 2, py - 18))
    elif p["type"] == "ground":
        pygame.draw.rect(surf, C["plat_dark"], (p["x"], py + 2, p["w"], PLATFORM_H + 4))
        pygame.draw.rect(surf, C["plat_main"], (p["x"], py, p["w"], PLATFORM_H))
        pygame.draw.rect(surf, C["plat_top"], (p["x"], py, p["w"], 3))
    else:
        # Girder with 3D effect
        pygame.draw.rect(surf, C["plat_dark"], (p["x"] + 2, py + 3, p["w"], PLATFORM_H))
        pygame.draw.rect(surf, C["plat_main"], (p["x"], py, p["w"], PLATFORM_H))
        pygame.draw.rect(surf, C["plat_top"], (p["x"], py, p["w"], 3))
        pygame.draw.rect(surf, C["plat_edge"], (p["x"], py + PLATFORM_H - 2, p["w"], 2))
        # Rivets
        for rx in range(int(p["x"]) + 10, int(p["x"] + p["w"]) - 5, 18):
            pygame.draw.circle(surf, C["plat_rivet"], (rx, int(py + PLATFORM_H // 2)), 2)
            pygame.draw.circle(surf, C["plat_top"], (rx - 1, int(py + PLATFORM_H // 2 - 1)), 1)


def draw_player(surf, p, sy, t):
    px, py = int(p["x"]), int(p["y"] - sy)
    f = p["facing"]
    anim = int(t * 0.15) % 4 if abs(p["vx"]) > 1 and p["on_ground"] else 0

    # Shadow
    sh = pygame.Surface((PLAYER_W + 4, 4), pygame.SRCALPHA)
    sh.fill((0, 0, 0, 40))
    surf.blit(sh, (px - 2, py + PLAYER_H - 2))

    # Shoes
    leg_off = int(math.sin(anim * 1.8) * 3) if p["on_ground"] and abs(p["vx"]) > 1 else 0
    pygame.draw.rect(surf, C["player_shoe"], (px + 3 + leg_off, py + PLAYER_H - 6, 7, 6))
    pygame.draw.rect(surf, C["player_shoe"], (px + PLAYER_W - 10 - leg_off, py + PLAYER_H - 6, 7, 6))

    # Body (overalls)
    pygame.draw.rect(surf, C["player_body"], (px + 3, py + 10, PLAYER_W - 6, PLAYER_H - 16))
    # Belt
    pygame.draw.rect(surf, C["player_belt"], (px + 3, py + 14, PLAYER_W - 6, 3))
    # Belt buckle
    pygame.draw.rect(surf, C["gold"], (px + PLAYER_W // 2 - 2, py + 14, 4, 3))

    # Arms
    arm_y = py + 12
    if not p["on_ground"]:
        # Arms up when jumping
        pygame.draw.rect(surf, C["player_body"], (px - 1, arm_y - 6, 5, 8))
        pygame.draw.rect(surf, C["player_body"], (px + PLAYER_W - 4, arm_y - 6, 5, 8))
        pygame.draw.rect(surf, C["player_skin"], (px, arm_y - 8, 3, 3))
        pygame.draw.rect(surf, C["player_skin"], (px + PLAYER_W - 3, arm_y - 8, 3, 3))
    else:
        pygame.draw.rect(surf, C["player_body"], (px, arm_y, 4, 9))
        pygame.draw.rect(surf, C["player_body"], (px + PLAYER_W - 4, arm_y, 4, 9))
        pygame.draw.rect(surf, C["player_skin"], (px, arm_y + 8, 3, 3))
        pygame.draw.rect(surf, C["player_skin"], (px + PLAYER_W - 3, arm_y + 8, 3, 3))

    # Head
    pygame.draw.circle(surf, C["player_skin"], (px + PLAYER_W // 2, py + 6), 8)

    # Hair/hat (cap)
    hat_pts = [(px + 2, py + 4), (px + PLAYER_W - 2, py + 4),
               (px + PLAYER_W - 1, py + 1), (px + 1, py + 1)]
    pygame.draw.polygon(surf, C["player_body"], hat_pts)
    # Cap brim
    brim_x = px + PLAYER_W // 2 + f * 4
    pygame.draw.rect(surf, C["player_dark"], (brim_x - 5, py + 3, 10, 3))

    # Eyes
    ex = px + PLAYER_W // 2 + f * 2
    pygame.draw.circle(surf, C["player_eye"], (ex - 2, py + 6), 2)
    pygame.draw.circle(surf, C["player_eye"], (ex + 3, py + 6), 2)
    pygame.draw.circle(surf, C["player_pupil"], (ex - 2 + f, py + 6), 1)
    pygame.draw.circle(surf, C["player_pupil"], (ex + 3 + f, py + 6), 1)

    # Mouth
    if not p["on_ground"]:
        pygame.draw.ellipse(surf, (200, 100, 100), (ex - 1, py + 9, 4, 3))
    else:
        pygame.draw.line(surf, C["player_dark"], (ex - 1, py + 10), (ex + 2, py + 10), 1)


def draw_kong(surf, sy, t):
    ky = TOP_ZONE - 85 - sy
    if ky < -150 or ky > SCREEN_H + 100: return
    cx = SCREEN_W // 2

    # Kong body (big and imposing)
    # Belly
    pygame.draw.ellipse(surf, C["kong_belly"], (cx - 32, int(ky) + 15, 64, 50))
    # Main body
    pygame.draw.ellipse(surf, C["kong_fur"], (cx - 35, int(ky) + 5, 70, 55))
    # Head
    pygame.draw.circle(surf, C["kong_fur"], (cx, int(ky) - 5), 28)
    # Brow ridge
    pygame.draw.ellipse(surf, C["kong_fur_light"], (cx - 20, int(ky) - 20, 40, 12))
    # Face
    pygame.draw.ellipse(surf, C["kong_face"], (cx - 14, int(ky) - 8, 28, 22))
    # Eyes (menacing)
    ey = int(ky) - 6
    pygame.draw.circle(surf, C["kong_eye"], (cx - 8, ey), 5)
    pygame.draw.circle(surf, C["kong_eye"], (cx + 8, ey), 5)
    pygame.draw.circle(surf, C["kong_pupil"], (cx - 7, ey), 3)
    pygame.draw.circle(surf, C["kong_pupil"], (cx + 9, ey), 3)
    # Angry eyebrows
    pygame.draw.line(surf, C["kong_fur"], (cx - 14, ey - 6), (cx - 4, ey - 4), 3)
    pygame.draw.line(surf, C["kong_fur"], (cx + 14, ey - 6), (cx + 4, ey - 4), 3)
    # Nostrils
    pygame.draw.circle(surf, C["kong_mouth"], (cx - 3, int(ky) + 4), 2)
    pygame.draw.circle(surf, C["kong_mouth"], (cx + 3, int(ky) + 4), 2)
    # Mouth (roaring)
    mouth_open = 4 + int(math.sin(t * 0.04) * 2)
    pygame.draw.ellipse(surf, C["kong_mouth"], (cx - 10, int(ky) + 7, 20, mouth_open + 4))
    # Teeth
    for tx in range(-6, 7, 4):
        pygame.draw.rect(surf, C["white"], (cx + tx, int(ky) + 7, 3, 3))

    # Arms (animated, beating chest)
    arm_phase = int(t * 0.06) % 2
    # Left arm
    la_angle = -0.8 + arm_phase * 0.4
    la_surf = pygame.Surface((30, 14), pygame.SRCALPHA)
    la_surf.fill(C["kong_fur"])
    la_rot = pygame.transform.rotate(la_surf, math.degrees(la_angle))
    surf.blit(la_rot, (cx - 55, int(ky) + 10))
    # Right arm
    ra_surf = pygame.Surface((30, 14), pygame.SRCALPHA)
    ra_surf.fill(C["kong_fur"])
    ra_rot = pygame.transform.rotate(ra_surf, math.degrees(-la_angle))
    surf.blit(ra_rot, (cx + 28, int(ky) + 10))
    # Fists
    pygame.draw.circle(surf, C["kong_fur_light"], (cx - 50 + arm_phase * 5, int(ky) + 20), 8)
    pygame.draw.circle(surf, C["kong_fur_light"], (cx + 50 - arm_phase * 5, int(ky) + 20), 8)

    # Legs
    pygame.draw.ellipse(surf, C["kong_fur"], (cx - 22, int(ky) + 48, 18, 14))
    pygame.draw.ellipse(surf, C["kong_fur"], (cx + 4, int(ky) + 48, 18, 14))

    # Friend (captured, above kong)
    fy = int(ky) - 50 + int(math.sin(t * 0.05) * 4)
    # Body
    pygame.draw.rect(surf, C["friend_body"], (cx - 5, fy + 8, 10, 12))
    # Head
    pygame.draw.circle(surf, C["friend_skin"], (cx, fy + 2), 7)
    # Hair
    pygame.draw.ellipse(surf, C["friend_hair"], (cx - 7, fy - 6, 14, 8))
    # Arms waving
    wave = int(math.sin(t * 0.1) * 4)
    pygame.draw.line(surf, C["friend_body"], (cx - 5, fy + 10), (cx - 12, fy + 2 + wave), 2)
    pygame.draw.line(surf, C["friend_body"], (cx + 5, fy + 10), (cx + 12, fy + 2 - wave), 2)
    # Eyes (scared)
    pygame.draw.circle(surf, C["white"], (cx - 2, fy + 1), 2)
    pygame.draw.circle(surf, C["white"], (cx + 3, fy + 1), 2)
    pygame.draw.circle(surf, C["player_pupil"], (cx - 2, fy + 1), 1)
    pygame.draw.circle(surf, C["player_pupil"], (cx + 3, fy + 1), 1)
    # HELP text
    f = pygame.font.SysFont("arial", 11, bold=True)
    hlp = f.render("HELP!", True, C["danger"])
    surf.blit(hlp, (cx - hlp.get_width() // 2, fy - 22))


def draw_banana(surf, b, sy, t):
    if b["collected"]: return
    by = b["y"] - sy + math.sin(t * 0.04 + b["bob_phase"]) * 4
    if by < -15 or by > SCREEN_H + 15: return
    bx = b["x"]
    # Banana shape
    pygame.draw.ellipse(surf, C["banana"], (bx, int(by), 16, 10))
    pygame.draw.ellipse(surf, C["banana_dark"], (bx + 2, int(by) + 2, 12, 6))
    # Stem
    pygame.draw.line(surf, C["banana_dark"], (bx + 8, int(by)), (bx + 10, int(by) - 4), 2)
    # Sparkle
    if int(t * 0.08 + b["bob_phase"]) % 5 == 0:
        pygame.draw.circle(surf, C["white"], (bx + 14, int(by) - 2), 2)


def draw_barrel(surf, b, sy):
    by = int(b["y"] - sy)
    if by < -30 or by > SCREEN_H + 30: return
    bx = int(b["x"]) + BARREL_SIZE // 2
    byc = by + BARREL_SIZE // 2

    # Shadow
    sh = pygame.Surface((BARREL_SIZE + 4, 6), pygame.SRCALPHA)
    sh.fill((0, 0, 0, 30))
    surf.blit(sh, (bx - BARREL_SIZE // 2 - 2, byc + BARREL_SIZE // 2))

    # Barrel body
    pygame.draw.circle(surf, C["barrel_main"], (bx, byc), BARREL_SIZE // 2)
    # Bands
    pygame.draw.circle(surf, C["barrel_band"], (bx, byc), BARREL_SIZE // 2, 2)
    pygame.draw.circle(surf, C["barrel_band"], (bx, byc), BARREL_SIZE // 2 - 4, 1)
    # Stripe
    stripe = pygame.Surface((BARREL_SIZE, 5), pygame.SRCALPHA)
    stripe.fill(C["barrel_light"])
    rot = pygame.transform.rotate(stripe, math.degrees(b["rot"]))
    surf.blit(rot, (bx - rot.get_width() // 2, byc - rot.get_height() // 2))
    # Highlight
    pygame.draw.circle(surf, C["barrel_light"], (bx - 3, byc - 3), 4)


def draw_ghost(surf, gframes, elapsed, sy):
    if not gframes or len(gframes) == 0: return None
    gs = gframes[0]["t"]
    gi = 0
    for i, gf in enumerate(gframes):
        if gf["t"] - gs <= elapsed:
            gi = i
        else:
            break
    gf = gframes[gi]
    gx, gy = int(gf["x"]), int(gf["y"] - sy)

    # Trail
    for ti in range(max(0, gi - 5), gi):
        tf = gframes[ti]
        a = 8 + 6 * (ti - gi + 5)
        ts = pygame.Surface((PLAYER_W - 6, PLAYER_H - 6), pygame.SRCALPHA)
        ts.fill((*C["ghost"], a))
        surf.blit(ts, (int(tf["x"]) + 3, int(tf["y"] - sy) + 3))

    # Ghost body
    gs_surf = pygame.Surface((PLAYER_W, PLAYER_H), pygame.SRCALPHA)
    gs_surf.fill((*C["ghost"], 50))
    surf.blit(gs_surf, (gx, gy))
    pygame.draw.rect(surf, (*C["ghost_label"], 80), (gx, gy, PLAYER_W, PLAYER_H), 1)
    # Label
    f = pygame.font.SysFont("arial", 8)
    lbl = f.render("GHOST", True, C["ghost_label"])
    surf.blit(lbl, (gx + PLAYER_W // 2 - lbl.get_width() // 2, gy - 10))
    return gi


def draw_hud(surf, elapsed, h_pct, attempt, best, score, ghost_pct=None):
    hud = pygame.Surface((SCREEN_W, 42), pygame.SRCALPHA)
    hud.fill((0, 0, 0, 160))
    surf.blit(hud, (0, 0))

    f = pygame.font.SysFont("arial", 13, bold=True)
    fs = pygame.font.SysFont("arial", 11)

    surf.blit(f.render(f"TIME {elapsed:.1f}s", True, C["hud_text"]), (10, 5))
    surf.blit(f.render(f"HEIGHT {h_pct:.0f}%", True, C["hud_text"]), (10, 22))
    surf.blit(f.render(f"#{attempt}", True, C["hud_text"]), (SCREEN_W - 40, 5))

    # Score (bananas)
    banana_txt = f.render(f"🍌 {score}", True, C["banana"])
    surf.blit(banana_txt, (SCREEN_W // 2 - banana_txt.get_width() // 2, 5))

    if best is not None:
        surf.blit(fs.render(f"BEST {best:.1f}s", True, C["hud_best"]), (SCREEN_W - 85, 24))

    # Height bar
    bx = SCREEN_W - 12
    bt, bh = 48, SCREEN_H - 58
    bar = pygame.Surface((8, bh), pygame.SRCALPHA)
    bar.fill((255, 255, 255, 25))
    surf.blit(bar, (bx, bt))
    fh = int((h_pct / 100) * bh)
    if fh > 0:
        pygame.draw.rect(surf, C["safe"], (bx, bt + bh - fh, 8, fh))
    # Ghost marker
    if ghost_pct is not None:
        gby = bt + bh - int((ghost_pct / 100) * bh)
        pygame.draw.rect(surf, C["ghost_label"], (bx - 2, gby - 1, 12, 3))


# ─── Screens ───
def draw_title(surf, data, t):
    surf.fill(C["bg1"])
    cx = SCREEN_W // 2

    # Animated dots
    for i in range(15):
        x = (i * 41 + t * 0.4) % SCREEN_W
        y = (i * 67 + t * 0.2) % SCREEN_H
        a = 15 + int(10 * math.sin(t * 0.02 + i))
        ds = pygame.Surface((3, 3), pygame.SRCALPHA)
        ds.fill((*C["star"], a))
        surf.blit(ds, (int(x), int(y)))

    f_sub = pygame.font.SysFont("arial", 12)
    f_big = pygame.font.SysFont("arial", 48, bold=True)
    f_desc = pygame.font.SysFont("arial", 14)
    f_btn = pygame.font.SysFont("arial", 16, bold=True)
    f_tiny = pygame.font.SysFont("arial", 11)

    sub = f_sub.render("A DATA-DRIVEN ARCADE EXPERIENCE", True, C["accent"])
    surf.blit(sub, (cx - sub.get_width() // 2, SCREEN_H // 2 - 160))

    t1 = f_big.render("KONG'S", True, C["hud_text"])
    t2 = f_big.render("LEGACY", True, C["hud_text"])
    surf.blit(t1, (cx - t1.get_width() // 2, SCREEN_H // 2 - 130))
    surf.blit(t2, (cx - t2.get_width() // 2, SCREEN_H // 2 - 80))

    lines = ["Climb the tower. Dodge the barrels.",
             "Rescue your friend. Race your ghost.", "",
             "Your best run becomes a ghost",
             "you race against. Beat yourself!"]
    for i, line in enumerate(lines):
        txt = f_desc.render(line, True, C["gray"])
        surf.blit(txt, (cx - txt.get_width() // 2, SCREEN_H // 2 + 5 + i * 22))

    # Pulsing start button
    pulse = int(abs(math.sin(t * 0.04)) * 40)
    btn_color = (200 + pulse // 3, 140 + pulse // 2, 0)
    start = f_btn.render("[ ENTER ]  START CLIMBING", True, btn_color)
    surf.blit(start, (cx - start.get_width() // 2, SCREEN_H // 2 + 145))

    if data["attempts"] > 0:
        dt = f_tiny.render(f"[ TAB ]  VIEW DATA  ({data['attempts']} runs)", True, C["ghost_label"])
        surf.blit(dt, (cx - dt.get_width() // 2, SCREEN_H // 2 + 178))

    ctrl = f_tiny.render("Arrows / WASD to move  |  Space to jump", True, C["dark_gray"])
    surf.blit(ctrl, (cx - ctrl.get_width() // 2, SCREEN_H - 30))


def draw_gameover(surf, data, h_pct, t):
    surf.fill(C["bg1"])
    cx = SCREEN_W // 2
    fb = pygame.font.SysFont("arial", 36, bold=True)
    fm = pygame.font.SysFont("arial", 14)
    fs = pygame.font.SysFont("arial", 12)
    fbtn = pygame.font.SysFont("arial", 16, bold=True)

    # Shake effect on text
    sx = int(math.sin(t * 0.3) * max(0, 10 - t * 0.05))

    title = fb.render("WRECKED!", True, C["danger"])
    surf.blit(title, (cx - title.get_width() // 2 + sx, SCREEN_H // 2 - 90))

    info = fm.render(f"Reached {h_pct:.0f}% on attempt #{data['attempts']}", True, C["gray"])
    surf.blit(info, (cx - info.get_width() // 2, SCREEN_H // 2 - 30))

    if data["best_time"]:
        g = fs.render(f"Ghost from your {data['best_time']:.1f}s run", True, C["ghost_label"])
        surf.blit(g, (cx - g.get_width() // 2, SCREEN_H // 2))

    retry = fbtn.render("[ ENTER ]  TRY AGAIN", True, C["hud_text"])
    surf.blit(retry, (cx - retry.get_width() // 2, SCREEN_H // 2 + 50))
    tab = fs.render("[ TAB ] DATA   [ ESC ] TITLE", True, C["dark_gray"])
    surf.blit(tab, (cx - tab.get_width() // 2, SCREEN_H // 2 + 85))


def draw_win(surf, data, comp_time, is_best, t):
    surf.fill(C["bg1"])
    cx = SCREEN_W // 2
    fb = pygame.font.SysFont("arial", 34, bold=True)
    fm = pygame.font.SysFont("arial", 14)
    fs = pygame.font.SysFont("arial", 12)
    fbtn = pygame.font.SysFont("arial", 16, bold=True)

    # Celebration particles
    for i in range(16):
        angle = t * 0.015 + i * (math.pi * 2 / 16)
        r = 90 + 30 * math.sin(t * 0.025 + i)
        sx = cx + int(math.cos(angle) * r)
        sy2 = SCREEN_H // 2 - 80 + int(math.sin(angle) * 35)
        color = [C["gold"], C["safe"], C["accent"], C["ghost_label"]][i % 4]
        pygame.draw.circle(surf, color, (sx, sy2), 3)

    title = fb.render("★ RESCUED! ★", True, C["gold"])
    surf.blit(title, (cx - title.get_width() // 2, SCREEN_H // 2 - 90))

    tt = fm.render(f"Time: {comp_time:.1f}s", True, C["safe"])
    surf.blit(tt, (cx - tt.get_width() // 2, SCREEN_H // 2 - 35))

    if is_best:
        bt = fm.render("NEW BEST! Ghost updated!", True, C["accent"])
        surf.blit(bt, (cx - bt.get_width() // 2, SCREEN_H // 2 - 5))
    elif data["best_time"]:
        diff = comp_time - data["best_time"]
        bt = fs.render(f"Best: {data['best_time']:.1f}s  (+{diff:.1f}s)", True, C["gray"])
        surf.blit(bt, (cx - bt.get_width() // 2, SCREEN_H // 2 - 5))

    again = fbtn.render("[ ENTER ]  CLIMB AGAIN", True, C["hud_text"])
    surf.blit(again, (cx - again.get_width() // 2, SCREEN_H // 2 + 45))
    tab = fs.render("[ TAB ] DATA", True, C["ghost_label"])
    surf.blit(tab, (cx - tab.get_width() // 2, SCREEN_H // 2 + 80))


def draw_stats(surf, data, t):
    surf.fill(C["bg1"])
    cx = SCREEN_W // 2
    ft = pygame.font.SysFont("arial", 20, bold=True)
    fl = pygame.font.SysFont("arial", 10)
    fv = pygame.font.SysFont("arial", 15, bold=True)
    fs = pygame.font.SysFont("arial", 11)
    fbtn = pygame.font.SysFont("arial", 14, bold=True)

    surf.blit(ft.render("PLAYER ANALYTICS", True, C["hud_text"]),
              (cx - ft.size("PLAYER ANALYTICS")[0] // 2, 25))

    att = data["attempts"]
    comp = len(data["completions"])
    cr = (comp / att * 100) if att > 0 else 0
    bt = data["best_time"]
    at_val = sum(data["completions"]) / len(data["completions"]) if data["completions"] else None
    hs = data["heights_reached"]
    ah = sum(hs) / len(hs) if hs else 0

    stats = [("Attempts", str(att)), ("Completions", str(comp)),
             ("Win Rate", f"{cr:.0f}%"), ("Best Time", f"{bt:.1f}s" if bt else "—"),
             ("Avg Time", f"{at_val:.1f}s" if at_val else "—"), ("Avg Height", f"{ah:.0f}%"),
             ("Deaths", str(len(data["deaths"]))), ("Ghost", "Yes" if data["ghost_frames"] else "No")]

    cw = 210
    for i, (label, value) in enumerate(stats):
        col, row = i % 2, i // 2
        x = cx - cw - 8 + col * (cw + 16)
        y = 65 + row * 50
        card = pygame.Surface((cw, 42), pygame.SRCALPHA)
        card.fill((255, 255, 255, 8))
        pygame.draw.rect(card, (255, 255, 255, 20), (0, 0, cw, 42), 1, border_radius=4)
        surf.blit(card, (x, y))
        surf.blit(fl.render(label, True, C["dark_gray"]), (x + 10, y + 6))
        surf.blit(fv.render(value, True, C["hud_text"]), (x + 10, y + 22))

    chart_y = 275
    # Death heatmap
    if data["deaths"]:
        surf.blit(fs.render("DEATH HEATMAP (by height zone)", True, C["gray"]),
                  (cx - fs.size("DEATH HEATMAP (by height zone)")[0] // 2, chart_y))
        buckets = [0] * 10
        for d in data["deaths"]:
            b = min(9, int(d["height_pct"] / 100 * 10))
            buckets[b] += 1
        mb = max(1, max(buckets))
        bw, mh = 32, 65
        tw = 10 * bw + 9 * 3
        sx = cx - tw // 2
        for i, cnt in enumerate(buckets):
            bx = sx + i * (bw + 3)
            bh = max(3, int(cnt / mb * mh))
            by2 = chart_y + 22 + mh - bh
            r2 = min(255, 180 + cnt * 15)
            g2 = max(0, 180 - cnt * 30)
            b2 = max(0, 100 - cnt * 20)
            pygame.draw.rect(surf, (r2, g2, b2), (bx, by2, bw, bh), border_radius=2)
            surf.blit(fl.render(f"{i * 10}%", True, C["dark_gray"]),
                      (bx + bw // 2 - fl.size(f"{i * 10}%")[0] // 2, chart_y + 22 + mh + 4))
        chart_y += mh + 50

    # Completion times
    if len(data["completions"]) > 1:
        surf.blit(fs.render("COMPLETION TIMES", True, C["gray"]),
                  (cx - fs.size("COMPLETION TIMES")[0] // 2, chart_y))
        times = data["completions"]
        mt = max(times)
        n = len(times)
        bw2 = min(28, max(10, (SCREEN_W - 80) // n))
        tw2 = n * bw2 + (n - 1) * 3
        sx2 = cx - tw2 // 2
        mh2 = 55
        for i2, tv in enumerate(times):
            bx2 = sx2 + i2 * (bw2 + 3)
            bh2 = max(3, int(tv / mt * mh2))
            by3 = chart_y + 22 + mh2 - bh2
            col2 = C["safe"] if tv == bt else C["accent"]
            pygame.draw.rect(surf, col2, (bx2, by3, bw2, bh2), border_radius=2)

    surf.blit(fbtn.render("[ ENTER ] PLAY    [ ESC ] BACK", True, C["hud_text"]),
              (cx - fbtn.size("[ ENTER ] PLAY    [ ESC ] BACK")[0] // 2, SCREEN_H - 40))


# ─── Main ───
def main():
    data = load_data()
    state = "title"
    t = 0

    player = None; platforms = None; barrels = None; particles = None
    bananas = None; stars = make_stars(); scaff = make_scaffolding()
    scroll_y = 0; barrel_timer = 0; start_time = 0; cur_frames = []
    max_h = LEVEL_HEIGHT; shake = 0; shake_x = 0; shake_y = 0
    last_h_pct = 0; last_comp = 0; was_best = False; prev_state = "title"
    score = 0

    def init_game():
        nonlocal player, platforms, barrels, particles, bananas, scroll_y
        nonlocal barrel_timer, start_time, cur_frames, max_h, shake, shake_x, shake_y, score
        platforms = generate_platforms()
        bananas = generate_bananas(platforms)
        player = {"x": SCREEN_W / 2 - PLAYER_W / 2, "y": LEVEL_HEIGHT - 25 - PLAYER_H,
                  "vx": 0, "vy": 0, "on_ground": True, "facing": 1, "frame": 0}
        barrels = []; particles = []; scroll_y = LEVEL_HEIGHT - SCREEN_H
        barrel_timer = 0; start_time = time.time(); cur_frames = []
        max_h = LEVEL_HEIGHT; shake = 0; shake_x = 0; shake_y = 0; score = 0
        data["attempts"] += 1

    running = True
    while running:
        clock.tick(FPS); t += 1

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_data(data); running = False; break
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if state in ("gameover", "win", "stats"): state = "title"
                    elif state == "title": save_data(data); running = False
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE) and state != "game":
                    if state in ("title", "gameover", "win", "stats"):
                        init_game(); state = "game"
                elif event.key == pygame.K_TAB and state in ("title", "gameover", "win"):
                    prev_state = state; state = "stats"
                elif event.key == pygame.K_TAB and state == "stats":
                    state = prev_state

        if not running: break

        if state == "title":
            draw_title(screen, data, t); pygame.display.flip(); continue
        if state == "stats":
            draw_stats(screen, data, t); pygame.display.flip(); continue
        if state == "gameover":
            draw_gameover(screen, data, last_h_pct, t); pygame.display.flip(); continue
        if state == "win":
            draw_win(screen, data, last_comp, was_best, t); pygame.display.flip(); continue

        # ── Game Logic ──
        keys = pygame.key.get_pressed()
        p = player

        # Countdown phase — first 3.8 seconds, player can't move
        game_elapsed = time.time() - start_time
        in_countdown = game_elapsed < 3.8

        if p.get("alive", True):
            if not in_countdown:
                # Normal movement (only after countdown)
                moving = False
                if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                    p["vx"] = -MOVE_SPEED; p["facing"] = -1; moving = True
                elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                    p["vx"] = MOVE_SPEED; p["facing"] = 1; moving = True
                else:
                    p["vx"] *= 0.7
                if moving:
                    p["frame"] += 1

                if (keys[pygame.K_UP] or keys[pygame.K_w] or keys[pygame.K_SPACE]) and p["on_ground"]:
                    p["vy"] = JUMP_FORCE; p["on_ground"] = False
                    for _ in range(6):
                        particles.append(Particle(p["x"] + PLAYER_W / 2, p["y"] + PLAYER_H,
                                                  (random.random() - 0.5) * 3, -random.random() * 2,
                                                  C["hud_text"], 18, 3))

            p["vy"] += GRAVITY; p["x"] += p["vx"]; p["y"] += p["vy"]

            # Wall wrap
            if p["x"] < -PLAYER_W: p["x"] = SCREEN_W
            if p["x"] > SCREEN_W: p["x"] = -PLAYER_W

            # Platform collision
            p["on_ground"] = False
            for pl in platforms:
                if (p["vy"] >= 0 and p["x"] + PLAYER_W > pl["x"] and p["x"] < pl["x"] + pl["w"]
                    and p["y"] + PLAYER_H >= pl["y"] and p["y"] + PLAYER_H <= pl["y"] + PLATFORM_H + p["vy"] + 2):
                    p["y"] = pl["y"] - PLAYER_H; p["vy"] = 0; p["on_ground"] = True

            # Fall death
            if p["y"] > scroll_y + SCREEN_H + 80:
                p["alive"] = False; shake = 12

            if p["y"] < max_h: max_h = p["y"]

            # Camera
            screen_y = p["y"] - scroll_y
            if screen_y < SCROLL_THRESHOLD:
                scroll_y = p["y"] - SCROLL_THRESHOLD
            if scroll_y < 0: scroll_y = 0

            # Ghost record
            if t % 3 == 0:
                cur_frames.append(record_frame(p, scroll_y))

            # Banana collection
            for b in bananas:
                if not b["collected"]:
                    dx = p["x"] + PLAYER_W / 2 - (b["x"] + 8)
                    dy = p["y"] + PLAYER_H / 2 - b["y"]
                    if abs(dx) < 20 and abs(dy) < 20:
                        b["collected"] = True; score += 1
                        for _ in range(5):
                            particles.append(Particle(b["x"] + 8, b["y"],
                                                      (random.random() - 0.5) * 4, -random.random() * 3,
                                                      C["banana"], 15, 2))

            # Win
            if p["y"] < TOP_ZONE + 30:
                elapsed = time.time() - start_time - 3.8  # subtract countdown
                last_comp = elapsed
                data["completions"].append(round(elapsed, 2))
                h_pct = min(100, (LEVEL_HEIGHT - p["y"]) / (LEVEL_HEIGHT - TOP_ZONE) * 100)
                data["heights_reached"].append(round(h_pct, 1))
                if data["best_time"] is None or elapsed < data["best_time"]:
                    data["best_time"] = round(elapsed, 2)
                    data["ghost_frames"] = cur_frames[:]; was_best = True
                else:
                    was_best = False
                data["sessions"].append({"date": datetime.now().isoformat(), "result": "win",
                                         "time": round(elapsed, 2), "attempt": data["attempts"]})
                save_data(data); state = "win"; continue

            # Barrel collision
            for b in barrels:
                if not b["active"]: continue
                dx = p["x"] + PLAYER_W / 2 - (b["x"] + BARREL_SIZE / 2)
                dy = p["y"] + PLAYER_H / 2 - (b["y"] + BARREL_SIZE / 2)
                if math.sqrt(dx * dx + dy * dy) < (PLAYER_W + BARREL_SIZE) / 2 - 5:
                    p["alive"] = False; shake = 15
                    for _ in range(15):
                        particles.append(Particle(p["x"] + PLAYER_W / 2, p["y"] + PLAYER_H / 2,
                                                  (random.random() - 0.5) * 7, (random.random() - 0.5) * 7,
                                                  random.choice([C["danger"], C["accent"]]), 25, 4))
        else:
            h_pct = min(100, (LEVEL_HEIGHT - max_h) / (LEVEL_HEIGHT - TOP_ZONE) * 100)
            last_h_pct = h_pct
            data["deaths"].append({"x": round(p["x"], 1), "y": round(p["y"], 1),
                                   "height_pct": round(h_pct, 1), "attempt": data["attempts"]})
            data["heights_reached"].append(round(h_pct, 1))
            data["sessions"].append({"date": datetime.now().isoformat(), "result": "death",
                                     "height_pct": round(h_pct, 1), "attempt": data["attempts"]})
            save_data(data); state = "gameover"; continue

        # Barrels — difficulty scales with height, not just attempts
        # No barrels during countdown
        if not in_countdown:
            barrel_timer += 1
            h_progress = min(100, (LEVEL_HEIGHT - p["y"]) / (LEVEL_HEIGHT - TOP_ZONE) * 100)
            # At 0% height: spawn every 200 frames (very rare)
            # At 50% height: spawn every 100 frames
            # At 100% height: spawn every 45 frames (intense)
            sr = max(45, int(200 - h_progress * 1.6))
            if barrel_timer > sr:
                barrel_timer = 0
                nb = spawn_barrel(scroll_y, platforms, data["attempts"])
                if nb: barrels.append(nb)

        for b in barrels:
            if not b["active"]: continue
            b["x"] += b["vx"]; b["rot"] += b["vx"] * 0.06
            if not b["on_plat"]:
                b["vy"] += GRAVITY * 0.8; b["y"] += b["vy"]
            on_any = False
            for pl in platforms:
                if (b["x"] + BARREL_SIZE > pl["x"] and b["x"] < pl["x"] + pl["w"]
                    and b["y"] + BARREL_SIZE >= pl["y"] and b["y"] + BARREL_SIZE <= pl["y"] + PLATFORM_H + 4):
                    b["y"] = pl["y"] - BARREL_SIZE; b["vy"] = 0; b["on_plat"] = True; on_any = True
            if not on_any: b["on_plat"] = False
            if b["x"] < -50 or b["x"] > SCREEN_W + 50 or b["y"] > LEVEL_HEIGHT + 50:
                b["active"] = False
        barrels = [b for b in barrels if b["active"]]

        # Particles
        for pt in particles: pt.update()
        particles = [pt for pt in particles if pt.life > 0]

        # Shake
        if shake > 0:
            shake -= 1
            shake_x = (random.random() - 0.5) * shake * 0.8
            shake_y = (random.random() - 0.5) * shake * 0.8
        else:
            shake_x = 0; shake_y = 0

        # ── Draw ──
        draw_bg(screen, scroll_y, stars, scaff, t)
        game_surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)

        for pl in platforms: draw_platform(game_surf, pl, scroll_y)
        draw_kong(game_surf, scroll_y, t)
        for b in bananas: draw_banana(game_surf, b, scroll_y, t)

        # Ghost
        g_h_pct = None
        if data["ghost_frames"]:
            elapsed2 = time.time() - start_time
            gi = draw_ghost(game_surf, data["ghost_frames"], elapsed2, scroll_y)
            if gi is not None and gi < len(data["ghost_frames"]):
                gf = data["ghost_frames"][gi]
                g_h_pct = min(100, (LEVEL_HEIGHT - gf["y"]) / (LEVEL_HEIGHT - TOP_ZONE) * 100)

        for b in barrels: draw_barrel(game_surf, b, scroll_y)
        if p.get("alive", True): draw_player(game_surf, p, scroll_y, t)
        for pt in particles: pt.draw(game_surf, scroll_y)

        screen.blit(game_surf, (int(shake_x), int(shake_y)))

        elapsed = time.time() - start_time
        display_elapsed = max(0, elapsed - 3.8)  # Timer starts after countdown
        h_pct = min(100, (LEVEL_HEIGHT - p["y"]) / (LEVEL_HEIGHT - TOP_ZONE) * 100)
        draw_hud(screen, display_elapsed, h_pct, data["attempts"], data["best_time"], score, g_h_pct)

        # Countdown overlay
        if in_countdown:
            overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 140))
            screen.blit(overlay, (0, 0))

            f_cd = pygame.font.SysFont("arial", 80, bold=True)
            f_cd_sm = pygame.font.SysFont("arial", 18)
            cx = SCREEN_W // 2

            if game_elapsed < 1.0:
                cd_txt = f_cd.render("3", True, C["danger"])
            elif game_elapsed < 2.0:
                cd_txt = f_cd.render("2", True, C["accent"])
            elif game_elapsed < 3.0:
                cd_txt = f_cd.render("1", True, C["hud_text"])
            else:
                cd_txt = f_cd.render("GO!", True, C["safe"])

            pulse = 1.0 + 0.15 * abs(math.sin((game_elapsed % 1.0) * math.pi))
            scaled = pygame.transform.scale(cd_txt, (int(cd_txt.get_width() * pulse), int(cd_txt.get_height() * pulse)))
            screen.blit(scaled, (cx - scaled.get_width() // 2, SCREEN_H // 2 - scaled.get_height() // 2 - 30))

            ready = f_cd_sm.render("GET READY!", True, C["white"])
            screen.blit(ready, (cx - ready.get_width() // 2, SCREEN_H // 2 + 50))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
