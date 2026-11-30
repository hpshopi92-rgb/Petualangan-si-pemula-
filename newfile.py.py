import pygame
import sys
import math
import random
import io
import wave
import struct

# ============================================================
# PETUALANGAN SI PEMULA V6 - LEGENDARY ADVENTURE
# Pydroid 3 | Pygame | Touch + Keyboard | 3 themed levels
# ============================================================

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()

try:
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
except pygame.error:
    info = pygame.display.Info()
    screen = pygame.display.set_mode((info.current_w, info.current_h))

W, H = screen.get_size()
pygame.display.set_caption("Petualangan Si Pemula V5")
clock = pygame.time.Clock()
random.seed(12)

# ---------- Display scaling ----------
S = min(W / 900, H / 420)
def sc(v):
    return max(1, int(v * S))

WHITE = (255, 255, 255)
INK = (27, 34, 48)
DARK = (19, 30, 48)
GOLD = (255, 205, 55)
RED = (225, 65, 70)
BLUE = (48, 115, 230)
GREEN = (55, 185, 90)
GROUND_Y = H - sc(78)
GRAVITY = max(0.52, H / 790)
PLAYER_W, PLAYER_H = sc(48), sc(67)
MOVE_SPEED = max(4.5, W / 165)
JUMP_POWER = max(13, H / 35)

# ---------- Audio: generated in code, no extra audio files ----------
AUDIO_OK = False
def make_tone(freq, duration, volume=0.25, slide=0):
    rate = 22050
    count = int(rate * duration)
    buff = io.BytesIO()
    with wave.open(buff, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        frames = bytearray()
        for i in range(count):
            t = i / rate
            f = freq + slide * t
            fade = min(1.0, i / 240, (count-i) / 500)
            val = math.sin(2 * math.pi * f * t) * volume * fade
            frames.extend(struct.pack("<h", int(val * 32767)))
        wav.writeframes(frames)
    buff.seek(0)
    return pygame.mixer.Sound(buff)

try:
    snd_jump = make_tone(480, .20, .28, 850)
    snd_coin = make_tone(880, .15, .25, 700)
    snd_step = make_tone(125, .055, .08)
    snd_hit = make_tone(230, .42, .28, -150)
    snd_win = make_tone(520, .75, .25, 550)
    snd_click = make_tone(420, .08, .18, 250)
    # Looping, simple upbeat synthesized melody
    rate = 22050
    melody = [262,330,392,523,392,330,294,349,
              440,587,440,349,262,330,392,330]
    mb = io.BytesIO()
    with wave.open(mb, "wb") as wav:
        wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(rate)
        frames = bytearray()
        for i in range(rate * 8):
            t = i / rate
            f = melody[int(t * 2) % len(melody)]
            val = (math.sin(2*math.pi*f*t) +
                   .22*math.sin(2*math.pi*f*2*t)) * .095
            frames.extend(struct.pack("<h", int(val*32767)))
        wav.writeframes(frames)
    mb.seek(0)
    pygame.mixer.music.load(mb)
    pygame.mixer.music.set_volume(.24)
    pygame.mixer.music.play(-1)
    AUDIO_OK = True
except Exception as exc:
    print("Audio nonaktif:", exc)

def play(snd):
    if AUDIO_OK:
        try: snd.play()
        except Exception: pass

# ---------- Helpers ----------
def font(size):
    return pygame.font.SysFont("Arial", max(15, int(size)), bold=True)

def label(msg, size, color, x, y, center=False):
    surf = font(size).render(str(msg), True, color)
    rect = surf.get_rect()
    if center: rect.center = (int(x), int(y))
    else: rect.topleft = (int(x), int(y))
    screen.blit(surf, rect)

def rounded(rect, color, radius=12, border=None, width=2):
    pygame.draw.rect(screen, color, rect, border_radius=radius)
    if border:
        pygame.draw.rect(screen, border, rect, width, border_radius=radius)

def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i]-a[i])*t) for i in range(3))

# ---------- Themes ----------
THEMES = {
    1: {
        "name":"HUTAN HIJAU",
        "sky1":(65,166,235), "sky2":(175,229,250),
        "far":(89,166,130), "near":(49,132,91),
        "grass":(61,185,83), "soil":(112,69,45),
        "accent":(255,203,48)
    },
    2: {
        "name":"GURUN MISTERI",
        "sky1":(245,157,88), "sky2":(255,220,154),
        "far":(205,151,91), "near":(177,112,62),
        "grass":(202,151,75), "soil":(126,79,49),
        "accent":(255,230,95)
    },
    3: {
        "name":"MALAM KRISTAL",
        "sky1":(28,42,91), "sky2":(85,91,153),
        "far":(70,83,133), "near":(42,61,110),
        "grass":(75,165,145), "soil":(54,54,91),
        "accent":(111,232,255)
    }
}

# ---------- World ----------
MENU, PLAY, PAUSE, WIN, LOSE = "menu", "play", "pause", "win", "lose"
state = MENU
level = 1
score = 0
camera = 0.0
WORLD = int(W * 5)
player = pygame.Rect(int(W*.12), GROUND_Y-PLAYER_H, PLAYER_W, PLAYER_H)
vy = 0.0
grounded = True
facing = 1
walk_t = 0.0
anim_t = 0.0
step_timer = 0
platforms, coins, spikes, enemies = [], [], [], []
finish = pygame.Rect(0,0,sc(12),sc(90))
particles = []
best_score = 0

def make_level(lv):
    global WORLD, platforms, coins, spikes, enemies, finish
    WORLD = int(W * (4.7 + lv*.55))
    platforms, coins, spikes, enemies = [], [], [], []
    x = int(W*.40)
    while x < WORLD - int(W*.38):
        # Jarak platform dibuat bisa dijangkau dengan satu lompatan.
        gap = random.randint(int(W*(.17-lv*.008)), int(W*(.27-lv*.006)))
        ph = random.randint(sc(68), sc(112 + lv*8))
        pw = random.randint(int(W*.14), int(W*.21))
        p = pygame.Rect(x, GROUND_Y-ph, pw, sc(17))
        platforms.append(p)
        coins.append(pygame.Rect(p.centerx-sc(11), p.top-sc(39), sc(22), sc(22)))
        x += pw + gap

    for x in range(int(W*.28), WORLD-sc(100), int(W*.55)):
        coins.append(pygame.Rect(x, GROUND_Y-sc(43), sc(22), sc(22)))

    # Duri tunggal dan kelompok duri; jaraknya makin rapat per level.
    spike_gap = max(int(W*.38), int(W*(.57-lv*.035)))
    for x in range(int(W*1.05), WORLD-int(W*.35), spike_gap):
        width = int(W*random.uniform(.055,.095))
        spikes.append(pygame.Rect(x, GROUND_Y-sc(29), width, sc(29)))
        if random.random() < (.30 + lv*.10):
            spikes.append(pygame.Rect(x+width+sc(8), GROUND_Y-sc(29),
                                      int(width*.72), sc(29)))

    # Lebih banyak monster dengan beberapa tipe dan lintasan.
    enemy_gap = max(int(W*.48), int(W*(.72-lv*.035)))
    for idx, x in enumerate(range(int(W*1.35), WORLD-int(W*.30), enemy_gap)):
        kind = random.choice(("slime", "horn", "bat"))
        if kind == "bat":
            ey = GROUND_Y - random.randint(sc(105), sc(165))
            eh, ew = sc(32), sc(48)
        else:
            ey = GROUND_Y-sc(43)
            eh, ew = sc(43), sc(46)
        enemies.append({
            "rect":pygame.Rect(x, ey, ew, eh),
            "lo":x-int(W*.11), "hi":x+int(W*.11),
            "speed":max(1.6,W/510)*(1+lv*.24),
            "kind":kind, "base_y":ey,
            "phase":random.random()*6.28
        })
    finish = pygame.Rect(WORLD-sc(105), GROUND_Y-sc(94), sc(12), sc(94))

def reset_game():
    global score, camera, vy, grounded, walk_t, particles, state
    score, camera, vy, walk_t = 0, 0, 0.0, 0.0
    grounded = True
    particles = []
    player.x, player.y = int(W*.12), GROUND_Y-PLAYER_H
    make_level(level)
    state = PLAY

def next_level():
    global level, camera, vy, grounded
    level += 1
    camera, vy, grounded = 0, 0.0, True
    player.x, player.y = int(W*.12), GROUND_Y-PLAYER_H
    make_level(level)

# ---------- Particles ----------
def burst(x, y, color, amount=9):
    for _ in range(amount):
        particles.append([
            float(x), float(y),
            random.uniform(-3.5,3.5)*S,
            random.uniform(-5.5,-1)*S,
            random.randint(15,28), color
        ])

def update_particles():
    for p in particles[:]:
        p[0] += p[2]; p[1] += p[3]
        p[3] += .22*S
        p[4] -= 1
        if p[4] <= 0: particles.remove(p)
        else:
            pygame.draw.circle(screen, p[5],
                (int(p[0]-camera), int(p[1])),
                max(1, int(p[4]*.12*S)))

# ---------- Background art ----------
def draw_sky():
    theme = THEMES[level]
    for y in range(0,H,4):
        t = y / max(1,H)
        pygame.draw.rect(screen, lerp_color(theme["sky1"],theme["sky2"],t),
                         (0,y,W,5))

    # Sun / moon
    if level == 3:
        pygame.draw.circle(screen,(230,239,255),(int(W*.82),int(H*.16)),sc(28))
        pygame.draw.circle(screen,theme["sky1"],(int(W*.835),int(H*.145)),sc(25))
        for i in range(34):
            sx = (i*137 + 29) % W
            sy = (i*71 + 18) % int(H*.43)
            pygame.draw.circle(screen,(230,235,255),(sx,sy),max(1,sc(1.4)))
    else:
        pygame.draw.circle(screen,theme["accent"],(int(W*.83),int(H*.15)),sc(31))
        pygame.draw.circle(screen,(255,238,170),(int(W*.82),int(H*.14)),sc(22),sc(2))

    # Soft layered clouds with parallax
    for i in range(6):
        cx = int((i*W*.26 - camera*.12) % (W+sc(180)))
        cy = int(H*(.16+(i%3)*.075))
        r = sc(19)
        cloud = (255,255,255) if level != 3 else (166,190,230)
        pygame.draw.ellipse(screen,cloud,(cx-r,cy-r//2, r*3,r))
        pygame.draw.circle(screen,cloud,(cx,cy),r)
        pygame.draw.circle(screen,cloud,(cx+r,cy-r//3),int(r*1.1))
        pygame.draw.circle(screen,cloud,(cx+2*r,cy),int(r*.85))

    # Distant hills
    base = GROUND_Y + sc(12)
    for i in range(-2,9):
        x = int(i*W*.22 - (camera*.22)%(W*.22))
        pygame.draw.circle(screen,theme["far"],(x,base),int(H*.16))
    # Midground hills
    for i in range(-2,10):
        x = int(i*W*.31 - (camera*.38)%(W*.31))
        pygame.draw.circle(screen,theme["near"],(x,base+sc(15)),int(H*.115))

def draw_tree(x, y, variant=0):
    if level == 2:
        # cactus / desert rock silhouette
        pygame.draw.rect(screen,(69,133,83),(x-sc(7),y-sc(66),sc(14),sc(66)),border_radius=sc(6))
        pygame.draw.rect(screen,(69,133,83),(x-sc(25),y-sc(48),sc(13),sc(30)),border_radius=sc(6))
        pygame.draw.rect(screen,(69,133,83),(x-sc(25),y-sc(48),sc(25),sc(12)),border_radius=sc(5))
        pygame.draw.rect(screen,(69,133,83),(x+sc(12),y-sc(39),sc(13),sc(25)),border_radius=sc(6))
        pygame.draw.rect(screen,(69,133,83),(x+sc(1),y-sc(39),sc(24),sc(12)),border_radius=sc(5))
    elif level == 3:
        pygame.draw.rect(screen,(75,76,115),(x-sc(6),y-sc(55),sc(12),sc(55)))
        pygame.draw.polygon(screen,(57,175,167),[
            (x-sc(38),y-sc(48)),(x,y-sc(108)),(x+sc(38),y-sc(48))])
        pygame.draw.polygon(screen,(105,235,220),[
            (x-sc(20),y-sc(52)),(x,y-sc(98)),(x+sc(12),y-sc(52))])
    else:
        pygame.draw.rect(screen,(103,66,43),(x-sc(8),y-sc(60),sc(16),sc(60)))
        pygame.draw.circle(screen,(22,111,58),(x,y-sc(78)),sc(36))
        pygame.draw.circle(screen,(36,151,69),(x-sc(22),y-sc(65)),sc(24))
        pygame.draw.circle(screen,(49,174,76),(x+sc(19),y-sc(64)),sc(22))
        pygame.draw.circle(screen,(82,194,90),(x-sc(5),y-sc(91)),sc(19))

def draw_world():
    theme = THEMES[level]
    # Soil and grass cap
    pygame.draw.rect(screen,theme["soil"],
        (-int(camera),GROUND_Y,WORLD,H-GROUND_Y))
    pygame.draw.rect(screen,theme["grass"],
        (-int(camera),GROUND_Y,WORLD,sc(13)))
    # Repeating soil texture
    for wx in range(int(camera//sc(62))*sc(62),int(camera+W+sc(80)),sc(62)):
        sx = wx-int(camera)
        pygame.draw.line(screen,lerp_color(theme["soil"],(220,170,120),.42),
            (sx,GROUND_Y+sc(35)),(sx+sc(19),GROUND_Y+sc(35)),sc(2))
        pygame.draw.circle(screen,(83,57,43),(sx+sc(43),GROUND_Y+sc(54)),sc(2))

    # Decorative trees and stones
    for wx in range(90,WORLD, int(W*.34)):
        sx = wx-int(camera)
        if -sc(90) < sx < W+sc(90):
            draw_tree(sx,GROUND_Y,wx//100 % 3)
    for wx in range(170,WORLD,sc(270)):
        sx=wx-int(camera)
        if -sc(30)<sx<W+sc(30):
            pygame.draw.ellipse(screen,(106,112,105),(sx,GROUND_Y-sc(8),sc(24),sc(9)))
            pygame.draw.ellipse(screen,(145,149,135),(sx+sc(5),GROUND_Y-sc(8),sc(11),sc(4)))

    # Platforms with layered edges and highlights
    for p in platforms:
        r=p.move(-int(camera),0)
        if r.right<0 or r.left>W: continue
        pygame.draw.rect(screen,(66,48,43),(r.x,r.y+sc(5),r.width,r.height),border_radius=sc(5))
        pygame.draw.rect(screen,theme["soil"],r,border_radius=sc(5))
        pygame.draw.rect(screen,theme["grass"],(r.x,r.y,r.width,sc(9)),border_radius=sc(5))
        pygame.draw.line(screen,(255,255,255),(r.x+sc(8),r.y+sc(2)),
                         (r.x+r.width-sc(8),r.y+sc(2)),sc(2))

    # Coins
    for c in coins:
        sx=c.centerx-int(camera)
        pulse=math.sin(pygame.time.get_ticks()/120)
        rw=sc(11)+int(abs(pulse)*sc(2))
        pygame.draw.ellipse(screen,(153,94,0),(sx-rw,c.centery-sc(14),rw*2,sc(28)))
        pygame.draw.ellipse(screen,GOLD,(sx-rw+sc(2),c.centery-sc(12),rw*2-sc(4),sc(24)))
        pygame.draw.line(screen,(255,248,170),(sx-sc(2),c.centery-sc(8)),
                         (sx-sc(2),c.centery+sc(8)),sc(2))

    # Spikes
    for sp in spikes:
        sx=sp.x-int(camera)
        count=3
        for j in range(count):
            x=sx+j*sp.width//count
            pygame.draw.polygon(screen,(128,38,49),[
                (x,sp.bottom),(x+sp.width//count//2,sp.top),
                (x+sp.width//count,sp.bottom)])
            pygame.draw.polygon(screen,(235,78,80),[
                (x+sc(3),sp.bottom),(x+sp.width//count//2,sp.top+sc(5)),
                (x+sp.width//count-sc(3),sp.bottom)])

    # Monster variants: slime, horn beast, and flying bat
    for e in enemies:
        r=e["rect"]; sx=r.x-int(camera)
        kind=e.get("kind","slime")
        pulse=math.sin(pygame.time.get_ticks()/105 + e.get("phase",0))
        if kind == "bat":
            flap=int(pulse*sc(9))
            pygame.draw.ellipse(screen,(55,49,100),(sx+sc(12),r.y+sc(8),r.width-sc(24),r.height-sc(5)))
            pygame.draw.polygon(screen,(95,65,150),[
                (sx+sc(17),r.y+sc(17)),(sx-sc(4),r.y+flap),
                (sx+sc(8),r.y+sc(28)),(sx+sc(22),r.y+sc(24))])
            pygame.draw.polygon(screen,(95,65,150),[
                (sx+sc(31),r.y+sc(17)),(sx+r.width+sc(4),r.y+flap),
                (sx+r.width-sc(8),r.y+sc(28)),(sx+sc(26),r.y+sc(24))])
            pygame.draw.circle(screen,(255,80,95),(sx+sc(20),r.y+sc(17)),sc(3))
            pygame.draw.circle(screen,(255,80,95),(sx+sc(29),r.y+sc(17)),sc(3))
        elif kind == "horn":
            pygame.draw.ellipse(screen,(100,65,130),(sx,r.y+sc(5),r.width,r.height-sc(4)))
            pygame.draw.polygon(screen,(245,220,185),[
                (sx+sc(8),r.y+sc(10)),(sx+sc(5),r.y-sc(7)),(sx+sc(19),r.y+sc(7))])
            pygame.draw.polygon(screen,(245,220,185),[
                (sx+r.width-sc(8),r.y+sc(10)),
                (sx+r.width-sc(5),r.y-sc(7)),
                (sx+r.width-sc(19),r.y+sc(7))])
            pygame.draw.circle(screen,WHITE,(sx+sc(15),r.y+sc(20)),sc(5))
            pygame.draw.circle(screen,WHITE,(sx+sc(32),r.y+sc(20)),sc(5))
            pygame.draw.circle(screen,INK,(sx+sc(15),r.y+sc(20)),sc(2))
            pygame.draw.circle(screen,INK,(sx+sc(32),r.y+sc(20)),sc(2))
            pygame.draw.arc(screen,(35,25,48),(sx+sc(14),r.y+sc(25),sc(20),sc(10)),3.2,6.1,sc(2))
        else:
            squash=int(pulse*sc(2))
            pygame.draw.ellipse(screen,(24,75,48),(sx,r.y+sc(5),r.width,r.height-sc(3)))
            pygame.draw.ellipse(screen,(49,177,89),(sx,r.y+squash,r.width,r.height-sc(5)))
            pygame.draw.ellipse(screen,(111,220,130),(sx+sc(8),r.y+sc(5),sc(14),sc(7)))
            pygame.draw.circle(screen,WHITE,(sx+sc(14),r.y+sc(18)),sc(5))
            pygame.draw.circle(screen,WHITE,(sx+sc(32),r.y+sc(18)),sc(5))
            pygame.draw.circle(screen,INK,(sx+sc(15),r.y+sc(18)),sc(2))
            pygame.draw.circle(screen,INK,(sx+sc(31),r.y+sc(18)),sc(2))
            pygame.draw.arc(screen,(20,65,40),(sx+sc(16),r.y+sc(23),sc(15),sc(9)),3.3,6.0,sc(2))

    # Finish flag
    fx=finish.x-int(camera)
    pygame.draw.rect(screen,(238,238,245),(fx,finish.y,sc(7),finish.height))
    pygame.draw.rect(screen,(150,155,170),(fx-sc(3),finish.y+finish.height-sc(5),sc(13),sc(5)))
    pygame.draw.polygon(screen,(224,53,67),[
        (fx+sc(7),finish.y),(fx+sc(70),finish.y+sc(15)),
        (fx+sc(7),finish.y+sc(31))])
    pygame.draw.polygon(screen,(255,125,105),[
        (fx+sc(8),finish.y+sc(3)),(fx+sc(52),finish.y+sc(14)),
        (fx+sc(8),finish.y+sc(23))])

# ---------- More expressive hero character ----------
def draw_hero():
    x=int(player.x-camera); y=player.y
    moving=abs(math.sin(walk_t)) if grounded else 0
    stride=int(moving*sc(8))
    bob=int(abs(math.sin(walk_t*2))*sc(2)) if grounded else 0
    # shadow
    pygame.draw.ellipse(screen,(35,70,55),(x-sc(5),y+PLAYER_H-sc(5),PLAYER_W+sc(10),sc(10)))
    # Backpack behind body
    pygame.draw.rect(screen,(125,68,36),(x+sc(2),y+sc(26),sc(14),sc(25)),border_radius=sc(5))
    pygame.draw.rect(screen,(190,111,53),(x+sc(4),y+sc(29),sc(9),sc(15)),border_radius=sc(3))
    # Legs with boots
    hip_y=y+sc(48)+bob
    left_leg= stride if facing==1 else -stride
    right_leg=-left_leg
    pygame.draw.line(screen,(39,49,70),(x+sc(19),hip_y),(x+sc(17)+left_leg,y+PLAYER_H-sc(8)),sc(8))
    pygame.draw.line(screen,(39,49,70),(x+sc(34),hip_y),(x+sc(35)+right_leg,y+PLAYER_H-sc(8)),sc(8))
    pygame.draw.ellipse(screen,(35,37,48),(x+sc(8)+left_leg,y+PLAYER_H-sc(12),sc(19),sc(10)))
    pygame.draw.ellipse(screen,(35,37,48),(x+sc(27)+right_leg,y+PLAYER_H-sc(12),sc(19),sc(10)))
    # Body jacket, outline and shirt
    body=pygame.Rect(x+sc(9),y+sc(25)+bob,sc(34),sc(29))
    pygame.draw.rect(screen,(24,65,130),body.inflate(sc(4),sc(3)),border_radius=sc(9))
    pygame.draw.rect(screen,(38,116,222),body,border_radius=sc(8))
    pygame.draw.polygon(screen,(105,180,255),[
        (x+sc(14),y+sc(28)+bob),(x+sc(25),y+sc(31)+bob),
        (x+sc(18),y+sc(49)+bob),(x+sc(12),y+sc(46)+bob)])
    pygame.draw.rect(screen,(245,211,95),(x+sc(24),y+sc(31)+bob,sc(4),sc(19)),border_radius=sc(2))
    # Arms and gloves
    arm_swing=int(math.sin(walk_t)*sc(7)) if grounded else -sc(4)
    pygame.draw.line(screen,(235,164,119),(x+sc(10),y+sc(32)+bob),
                     (x+sc(3),y+sc(43)+arm_swing),sc(7))
    pygame.draw.line(screen,(235,164,119),(x+sc(41),y+sc(32)+bob),
                     (x+sc(47),y+sc(43)-arm_swing),sc(7))
    pygame.draw.circle(screen,(72,54,44),(x+sc(3),y+sc(44)+arm_swing),sc(4))
    pygame.draw.circle(screen,(72,54,44),(x+sc(47),y+sc(44)-arm_swing),sc(4))
    # Neck
    pygame.draw.rect(screen,(218,145,105),(x+sc(21),y+sc(19)+bob,sc(12),sc(10)))
    # Head and ears
    head_y=y+sc(14)+bob
    pygame.draw.circle(screen,(160,94,66),(x+sc(26),head_y),sc(19))
    pygame.draw.circle(screen,(245,190,145),(x+sc(26),head_y-sc(1)),sc(17))
    pygame.draw.circle(screen,(225,160,125),(x+sc(9),head_y+sc(1)),sc(4))
    # Hair cap + swept fringe
    pygame.draw.arc(screen,(65,39,29),(x+sc(9),head_y-sc(19),sc(35),sc(28)),3.1,6.35,sc(7))
    pygame.draw.polygon(screen,(65,39,29),[
        (x+sc(10),head_y-sc(6)),(x+sc(15),head_y-sc(18)),
        (x+sc(29),head_y-sc(20)),(x+sc(40),head_y-sc(12)),
        (x+sc(31),head_y-sc(10)),(x+sc(23),head_y-sc(5))])
    # Eyes looking direction, eyebrows, smile
    eye_x=x+(sc(32) if facing==1 else sc(19))
    pygame.draw.circle(screen,WHITE,(eye_x,head_y),sc(4))
    pygame.draw.circle(screen,(35,43,57),(eye_x+facing*sc(1),head_y),sc(2))
    pygame.draw.line(screen,(70,43,34),(eye_x-sc(4),head_y-sc(7)),
                     (eye_x+sc(4),head_y-sc(8)),sc(2))
    pygame.draw.arc(screen,(135,65,58),(x+sc(21),head_y+sc(3),sc(12),sc(8)),3.4,5.9,sc(2))
    # Explorer headband
    pygame.draw.arc(screen,(240,177,48),(x+sc(8),head_y-sc(18),sc(36),sc(28)),3.2,6.15,sc(3))
    pygame.draw.circle(screen,(240,177,48),(x+sc(42),head_y-sc(7)),sc(3))
    # Small explorer scarf and shoulder badge
    pygame.draw.polygon(screen,(220,65,62),[
        (x+sc(14),y+sc(27)+bob),(x+sc(24),y+sc(30)+bob),
        (x+sc(20),y+sc(38)+bob),(x+sc(13),y+sc(34)+bob)])
    pygame.draw.circle(screen,(255,224,105),
                       (x+sc(36),y+sc(37)+bob),sc(3))
    # Boot highlights
    pygame.draw.line(screen,(115,145,185),
                     (x+sc(13)+left_leg,y+PLAYER_H-sc(8)),
                     (x+sc(22)+left_leg,y+PLAYER_H-sc(8)),sc(2))
    pygame.draw.line(screen,(115,145,185),
                     (x+sc(32)+right_leg,y+PLAYER_H-sc(8)),
                     (x+sc(41)+right_leg,y+PLAYER_H-sc(8)),sc(2))

# ---------- UI ----------
btn_w=max(sc(90),min(sc(132),int(W*.12)))
btn_h=max(sc(76),min(sc(105),int(H*.18)))
left_btn=pygame.Rect(sc(18),H-btn_h-sc(18),btn_w,btn_h)
right_btn=pygame.Rect(sc(24)+btn_w,H-btn_h-sc(18),btn_w,btn_h)
jump_btn=pygame.Rect(W-btn_w-sc(20),H-btn_h-sc(18),btn_w,btn_h)
play_btn=pygame.Rect(int(W*.30),int(H*.62),int(W*.40),int(H*.13))
pause_btn=pygame.Rect(W-sc(66),sc(15),sc(48),sc(45))

def draw_button(rect, txt, color, pressed=False):
    pygame.draw.rect(screen,(20,25,38),rect.move(0,sc(5)),border_radius=sc(17))
    shade=.78 if pressed else 1
    c=tuple(int(v*shade) for v in color)
    pygame.draw.rect(screen,c,rect.inflate(-sc(5),-sc(5)),border_radius=sc(15))
    label(txt,max(sc(23),int(H*.045)),WHITE,rect.centerx,rect.centery,True)

def draw_hud():
    rounded(pygame.Rect(sc(13),sc(13),int(W*.22),sc(47)),(24,38,61),sc(12))
    label("KOIN: "+str(score),H*.039,GOLD,sc(25),sc(21))
    rounded(pygame.Rect(W-int(W*.20)-sc(13),sc(13),int(W*.20),sc(47)),(24,38,61),sc(12))
    label("LEVEL "+str(level),H*.038,WHITE,W-int(W*.10)-sc(13),sc(36),True)
    draw_button(pause_btn,"Ⅱ",(80,95,120))

def draw_menu():
    global camera
    camera=0
    draw_sky()
    # decorative foreground landscape
    for i in range(7):
        x=i*W//6
        draw_tree(x,GROUND_Y, i)
    pygame.draw.rect(screen,THEMES[1]["soil"],(0,GROUND_Y,W,H-GROUND_Y))
    pygame.draw.rect(screen,THEMES[1]["grass"],(0,GROUND_Y,W,sc(13)))
    # Hero preview
    oldx,oldy=player.x,player.y
    player.x=int(W*.47); player.y=int(H*.39)
    draw_hero()
    player.x,player.y=oldx,oldy
    panel=pygame.Rect(int(W*.12),int(H*.10),int(W*.76),int(H*.24))
    rounded(panel,(20,35,62),sc(22),(95,145,195),sc(2))
    label("LEGENDARY ADVENTURE",H*.062,GOLD,W/2,H*.18,True)
    label("PETUALANGAN SI PEMULA  V5",H*.032,WHITE,W/2,H*.275,True)
    pygame.draw.rect(screen,(18,80,45),play_btn.move(0,sc(5)),border_radius=sc(18))
    pygame.draw.rect(screen,(55,190,100),play_btn,border_radius=sc(18))
    label("MULAI PETUALANGAN",H*.044,WHITE,play_btn.centerx,play_btn.centery,True)
    label("3 DUNIA  •  MONSTER BARU  •  RINTANGAN LEBIH MENANTANG",
          H*.025,WHITE,W/2,H*.88,True)

def get_controls(touches, mouse_down, mouse_pos):
    pts=list(touches.values())
    if mouse_down: pts.append(mouse_pos)
    return (any(left_btn.collidepoint(p) for p in pts),
            any(right_btn.collidepoint(p) for p in pts),
            any(jump_btn.collidepoint(p) for p in pts))

# ---------- Main loop ----------
touches={}
mouse_down=False
mouse_pos=(-1000,-1000)
key_left=key_right=False
jump_request=False
step_timer=0
make_level(level)
running=True

while running:
    clock.tick(60)
    for event in pygame.event.get():
        if event.type==pygame.QUIT:
            running=False
        elif event.type==pygame.KEYDOWN:
            if event.key==pygame.K_ESCAPE:
                if state==PLAY: state=PAUSE
                elif state==PAUSE: state=PLAY
                else: running=False
            elif event.key in (pygame.K_LEFT,pygame.K_a): key_left=True
            elif event.key in (pygame.K_RIGHT,pygame.K_d): key_right=True
            elif event.key in (pygame.K_SPACE,pygame.K_UP,pygame.K_w): jump_request=True
            elif event.key==pygame.K_p and state==PLAY: state=PAUSE
            elif event.key==pygame.K_r and state in (WIN,LOSE):
                level=1; reset_game()
        elif event.type==pygame.KEYUP:
            if event.key in (pygame.K_LEFT,pygame.K_a): key_left=False
            if event.key in (pygame.K_RIGHT,pygame.K_d): key_right=False
        elif event.type==pygame.FINGERDOWN:
            pos=(int(event.x*W),int(event.y*H))
            touches[event.finger_id]=pos
            if state==MENU and play_btn.collidepoint(pos):
                play(snd_click); level=1; reset_game()
            elif state==PLAY and pause_btn.collidepoint(pos):
                state=PAUSE; play(snd_click)
            elif state==PAUSE:
                state=PLAY; play(snd_click)
            elif state in (WIN,LOSE):
                play(snd_click)
                if state==WIN and level<3: next_level(); state=PLAY
                else: level=1; reset_game()
            elif state==PLAY and jump_btn.collidepoint(pos):
                jump_request=True
        elif event.type==pygame.FINGERMOTION:
            if event.finger_id in touches:
                touches[event.finger_id]=(int(event.x*W),int(event.y*H))
        elif event.type==pygame.FINGERUP:
            touches.pop(event.finger_id,None)
        elif event.type==pygame.MOUSEBUTTONDOWN:
            mouse_down=True; mouse_pos=event.pos
            if state==MENU and play_btn.collidepoint(mouse_pos):
                play(snd_click); level=1; reset_game()
            elif state==PLAY and pause_btn.collidepoint(mouse_pos):
                state=PAUSE; play(snd_click)
            elif state==PAUSE:
                state=PLAY; play(snd_click)
            elif state in (WIN,LOSE):
                play(snd_click)
                if state==WIN and level<3: next_level(); state=PLAY
                else: level=1; reset_game()
            elif state==PLAY and jump_btn.collidepoint(mouse_pos):
                jump_request=True
        elif event.type==pygame.MOUSEMOTION and mouse_down:
            mouse_pos=event.pos
        elif event.type==pygame.MOUSEBUTTONUP:
            mouse_down=False; mouse_pos=(-1000,-1000)

    if state==MENU:
        draw_menu()

    elif state==PLAY:
        left,right,jump_held=get_controls(touches,mouse_down,mouse_pos)
        moving=False
        if left or key_left:
            player.x-=int(MOVE_SPEED); facing=-1; moving=True
        if right or key_right:
            player.x+=int(MOVE_SPEED); facing=1; moving=True
        player.x=max(0,min(player.x,WORLD-player.width))
        if moving and grounded:
            walk_t+=.24
            step_timer+=1
            if step_timer>=17:
                play(snd_step); step_timer=0
        else: step_timer=0

        if jump_request and grounded:
            vy=-JUMP_POWER; grounded=False; play(snd_jump)
            burst(player.centerx,player.bottom,(220,235,255),5)
        jump_request=False

        # Collision presisi: swept collision untuk mencegah tembus platform.
        previous_top = float(player.top)
        previous_bottom = float(player.bottom)
        vy += GRAVITY
        next_y = float(player.y) + vy
        grounded = False

        horizontal_platforms = [
            p for p in platforms
            if player.right > p.left and player.left < p.right
        ]

        if vy >= 0:
            # Cari permukaan tertinggi yang benar-benar dilewati saat jatuh.
            landing_tops = []
            if previous_bottom <= GROUND_Y and next_y + PLAYER_H >= GROUND_Y:
                landing_tops.append(GROUND_Y)
            for p in horizontal_platforms:
                if previous_bottom <= p.top and next_y + PLAYER_H >= p.top:
                    landing_tops.append(p.top)
            if landing_tops:
                landing_y = min(landing_tops)
                next_y = landing_y - PLAYER_H
                vy = 0.0
                grounded = True
        # Saat naik, karakter boleh melewati bagian bawah platform.
        # Saat turun, swept collision di atas memastikan karakter mendarat
        # tepat di permukaan dan tidak jatuh menembus platform.
        player.y = int(round(next_y))
        for c in coins[:]:
            if player.colliderect(c):
                coins.remove(c); score+=10
                play(snd_coin); burst(c.centerx,c.centery,GOLD,10)

        for e in enemies:
            r=e["rect"]; r.x+=int(e["speed"])
            if r.x>=e["hi"] or r.x<=e["lo"]: e["speed"]*=-1
            if e.get("kind")=="bat":
                e["phase"] += .09
                r.y = e["base_y"] + int(math.sin(e["phase"])*sc(15))
            if player.colliderect(r):
                state=LOSE; play(snd_hit); burst(player.centerx,player.centery,RED,14); break

        if state==PLAY:
            for sp in spikes:
                if player.colliderect(sp):
                    state=LOSE; play(snd_hit); burst(player.centerx,player.centery,RED,14); break

        if state==PLAY and player.top>H:
            state=LOSE; play(snd_hit)

        if state==PLAY and player.colliderect(finish):
            if level<3:
                next_level()
            else:
                state=WIN; play(snd_win); burst(player.centerx,player.centery,GOLD,25)

        camera=max(0,min(player.x-W*.32,WORLD-W))
        draw_sky()
        draw_world()
        draw_hero()
        update_particles()
        draw_hud()
        draw_button(left_btn,"◀",BLUE,left or key_left)
        draw_button(right_btn,"▶",BLUE,right or key_right)
        draw_button(jump_btn,"LOMPAT",RED,jump_held)

    elif state==PAUSE:
        draw_sky(); draw_world(); draw_hero(); draw_hud()
        overlay=pygame.Surface((W,H),pygame.SRCALPHA); overlay.fill((0,0,0,155))
        screen.blit(overlay,(0,0))
        label("DIJEDA",H*.09,GOLD,W/2,H*.43,True)
        label("SENTUH LAYAR UNTUK LANJUT",H*.035,WHITE,W/2,H*.58,True)

    elif state in (WIN,LOSE):
        draw_sky()
        overlay=pygame.Surface((W,H),pygame.SRCALPHA); overlay.fill((0,0,0,165))
        screen.blit(overlay,(0,0))
        panel=pygame.Rect(int(W*.12),int(H*.25),int(W*.76),int(H*.50))
        rounded(panel,(23,37,62),sc(24),(110,145,180),sc(2))
        if state==WIN:
            label("PETUALANGAN SELESAI!",H*.075,GOLD,W/2,H*.39,True)
            label("Kamu menaklukkan 3 dunia!",H*.034,WHITE,W/2,H*.51,True)
        else:
            label("GAME OVER",H*.09,RED,W/2,H*.39,True)
            label("Coba lagi dan kumpulkan lebih banyak koin!",H*.030,WHITE,W/2,H*.51,True)
        label("TOTAL KOIN: "+str(score),H*.043,GOLD,W/2,H*.60,True)
        if state==WIN and level<3: prompt="SENTUH UNTUK LEVEL BERIKUTNYA"
        else: prompt="SENTUH UNTUK MAIN LAGI"
        label(prompt,H*.030,WHITE,W/2,H*.68,True)

    pygame.display.flip()

pygame.quit()
sys.exit()
