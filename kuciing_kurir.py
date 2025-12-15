
import tkinter as tk
import random
import time
import math
import pygame

# -------------------------
# Config
# -------------------------
WIDTH = 960
HEIGHT = 620
FPS = 30

EMOTIONS = ['Bahagia', 'Lapar', 'Ngantuk', 'Baper', 'Kepo']
EMOTION_COLORS = {
    'Bahagia': '#FFD166',
    'Lapar': '#FF6B6B',
    'Ngantuk': '#8ecae6',
    'Baper': '#9d4edd',
    'Kepo': '#06d6a0'
}

# Power-up types
PU_SPEED = 'speed'
PU_MAGNET = 'magnet'

# Gameplay values
BASE_SPEED = 6
SPEED_BOOST_AMOUNT = 4
SPEED_BOOST_DURATION = 6.0  # seconds
MAGNET_DURATION = 6.0  # seconds
MAGNET_RADIUS = 140  # px attraction radius
POWERUP_SPAWN_INTERVAL = 18000  # ms (18s)
EMOTION_FALL_INTERVAL = 4000  # ms between falling emotion visuals

# Limits
MAX_NPCS = 6

# -------------------------
# Utils
# -------------------------
def clamp(v, a, b):
    return max(a, min(b, v))

def rect_collide(x1,y1,w1,h1, x2,y2,w2,h2):
    return not (x1+w1 < x2 or x2+w2 < x1 or y1+h1 < y2 or y2+h2 < y1)

def distance(a,b):
    return math.hypot(a[0]-b[0], a[1]-b[1])

# -------------------------
# Particle system (visual effects)
# -------------------------
class Particle:
    def __init__(self, canvas, x, y, color, life=700):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.color = color
        self.life = life
        self.start = time.time()
        self.id = canvas.create_oval(x-4, y-4, x+4, y+4, fill=color, outline='')
        self.vx = random.uniform(-1.6, 1.6)
        self.vy = random.uniform(-3.0, -0.6)

    def update(self):
        elapsed = (time.time() - self.start) * 1000.0
        if elapsed > self.life:
            try:
                self.canvas.delete(self.id)
            except:
                pass
            return False
        # simple physics
        self.vy += 0.12
        self.x += self.vx
        self.y += self.vy
        s = 4 + int(2 * (1 - elapsed/self.life))
        try:
            self.canvas.coords(self.id, self.x-s, self.y-s, self.x+s, self.y+s)
            alpha = int(255 * (1 - elapsed/self.life))
            # tkinter doesn't support alpha on shapes; we'll approximate by shrinking
        except:
            pass
        return True

# -------------------------
# Base Character
# -------------------------
class Character:
    def __init__(self, canvas, x, y, w=56, h=56):
        self.canvas = canvas
        self._x = x
        self._y = y
        self.w = w
        self.h = h

    def get_pos(self):
        return (self._x, self._y)

    def set_pos(self, x, y):
        self._x = clamp(x, 0, WIDTH - self.w)
        self._y = clamp(y, 40, HEIGHT - self.h - 20)
        self.sync()

    def get_box(self):
        return (self._x, self._y, self.w, self.h)

    def sync(self):
        pass

# -------------------------
# Cat (player) with animations
# -------------------------
class Cat(Character):
    def __init__(self, canvas, x, y):
        super().__init__(canvas, x, y, w=64, h=64)
        self.base_speed = BASE_SPEED
        self.speed_bonus = 0
        self.speed_boost_until = 0
        self.magnet_until = 0
        self.carrying = None
        self.face_state = 'idle'  # left/right/idle
        self.idle_blink_next = time.time() + random.uniform(2.5,4.0)
        self.health = 100
        # create graphics
        self.body = canvas.create_oval(x, y, x+64, y+64, fill='#f8dede', outline='#e07a8a', width=2)
        self.face = canvas.create_text(x+32, y+28, text='=^.^=', font=('Arial', 14, 'bold'))
        self.shadow = canvas.create_oval(x+8, y+56, x+56, y+64, fill='#000000', outline='', stipple='gray50')
        self.pkg_rect = None
        self.pkg_text = None

    def sync(self):
        x,y = self._x, self._y
        try:
            self.canvas.coords(self.body, x, y, x+64, y+64)
            self.canvas.coords(self.face, x+32, y+28)
            self.canvas.coords(self.shadow, x+8, y+56, x+56, y+64)
            if self.carrying:
                if not self.pkg_rect:
                    self.pkg_rect = self.canvas.create_rectangle(x+18, y-12, x+46, y-2, fill=EMOTION_COLORS[self.carrying], outline='#333')
                    self.pkg_text = self.canvas.create_text(x+32, y-7, text=self.carrying[0], font=('Arial', 9, 'bold'))
                else:
                    self.canvas.coords(self.pkg_rect, x+18, y-12, x+46, y-2)
                    self.canvas.coords(self.pkg_text, x+32, y-7)
            else:
                if self.pkg_rect:
                    try:
                        self.canvas.delete(self.pkg_rect)
                        self.canvas.delete(self.pkg_text)
                    except:
                        pass
                    self.pkg_rect = None
                    self.pkg_text = None
        except:
            pass

    def move(self, dx, dy):
        # compute current speed considering boost and health penalty
        now = time.time()
        speed = self.base_speed + (self.speed_bonus if now < self.speed_boost_until else 0)
        # health penalty: <30 health reduces speed
        if self.health < 30:
            speed *= 0.65
        nx = self._x + dx * speed
        ny = self._y + dy * speed
        self.set_pos(nx, ny)
        # face
        if dx > 0:
            self.face_state = 'right'
            self.canvas.itemconfig(self.face, text='=^ω^=')
        elif dx < 0:
            self.face_state = 'left'
            self.canvas.itemconfig(self.face, text='=^•ω•^=')
        # idle blink scheduling
        if time.time() > self.idle_blink_next:
            self.blink()

    def blink(self):
        # quick change face to show blink then revert
        old = self.canvas.itemcget(self.face, 'text')
        self.canvas.itemconfig(self.face, text='=^.^=')  # blink face
        self.idle_blink_next = time.time() + random.uniform(2.5, 4.5)
        self.canvas.after(200, lambda: self.canvas.itemconfig(self.face, text=old))

    def pick_package(self, emotion):
        self.carrying = emotion
        # sparkle effect
        x,y = self.get_pos()
        for _ in range(8):
            p = Particle(self.canvas, x+32, y+10, EMOTION_COLORS[emotion], life=600)
            Game.instance.add_particle(p)
        self.sync()

    def drop_package(self):
        self.carrying = None
        self.sync()

    def apply_speed_boost(self, duration=SPEED_BOOST_DURATION):
        self.speed_bonus = SPEED_BOOST_AMOUNT
        self.speed_boost_until = time.time() + duration

    def apply_magnet(self, duration=MAGNET_DURATION):
        self.magnet_until = time.time() + duration

    def has_magnet(self):
        return time.time() < self.magnet_until

    def update_status(self):
        # expire speed boost
        if time.time() > self.speed_boost_until:
            self.speed_bonus = 0
        # idle face reset
        if self.face_state == 'idle':
            # small random blink
            if time.time() > self.idle_blink_next:
                self.blink()

# -------------------------
# NPC class and specializations
# -------------------------
class NPC(Character):
    def __init__(self, canvas, x, y, name, emotion_needed=None):
        super().__init__(canvas, x, y, w=64, h=64)
        self.name = name
        self.emotion_needed = emotion_needed if emotion_needed else random.choice(EMOTIONS)
        self.is_happy = False
        self.last_blink = time.time() + random.uniform(1.0,4.0)
        self.consecutive_wrong = 0
        # canvas items
        self.box = canvas.create_rectangle(x, y, x+64, y+74, fill='#fff4c1', outline='#d8b400', width=2)
        self.face = canvas.create_text(x+32, y+32, text=self._emoji_text(), font=('Arial', 18))
        self.name_text = canvas.create_text(x+32, y+88, text=self.name, font=('Arial', 10))
        self.bubble = canvas.create_text(x+32, y-8, text=self.emotion_needed, font=('Arial', 10, 'italic'))
        self.blinking = False

    def _emoji_text(self):
        mapping = {
            'Bahagia': '😊',
            'Lapar': '🍗',
            'Ngantuk': '😴',
            'Baper': '😢',
            'Kepo': '🤔'
        }
        return mapping.get(self.emotion_needed, '?')

    def sync(self):
        x,y = self._x, self._y
        try:
            self.canvas.coords(self.box, x, y, x+64, y+74)
            self.canvas.coords(self.face, x+32, y+32)
            self.canvas.coords(self.name_text, x+32, y+88)
            self.canvas.coords(self.bubble, x+32, y-8)
        except:
            pass

    def update_ai(self):
        # blinking
        if time.time() > self.last_blink:
            self._blink()
            self.last_blink = time.time() + random.uniform(3.0,6.0)
        # small random hop when happy flag set recently
        # handled in react()

    def _blink(self):
        old = self.canvas.itemcget(self.face, 'text')
        self.canvas.itemconfig(self.face, text='•_•')
        self.canvas.after(250, lambda: self.canvas.itemconfig(self.face, text=old))

    def receive_package(self, emotion):
        if emotion == self.emotion_needed:
            self.react(True)
            return True
        else:
            self.react(False)
            return False

    def react(self, success):
        if success:
            self.is_happy = True
            self.consecutive_wrong = 0
            self.canvas.itemconfig(self.box, fill='#c8ffd4')
            self.canvas.itemconfig(self.bubble, text='Terima kasih! 😊')
            # small happy jump
            self._jump()
            Game.instance.schedule(lambda: self._reset_bubble(), 900)
            # success particles
            x,y = self.get_pos()
            for _ in range(12):
                p = Particle(self.canvas, x+32, y+10, '#ffd166', life=800)
                Game.instance.add_particle(p)
        else:
            self.is_happy = False
            self.consecutive_wrong += 1
            self.canvas.itemconfig(self.box, fill='#ffd6d6')
            self.canvas.itemconfig(self.bubble, text='Salah! 😠')
            Game.instance.schedule(lambda: self._reset_bubble(), 900)
            # if wrong twice in a row, angry behavior
            if self.consecutive_wrong >= 2:
                self._become_angry()

    def _reset_bubble(self):
        self.emotion_needed = random.choice(EMOTIONS)
        self.canvas.itemconfig(self.bubble, text=self.emotion_needed)
        self.canvas.itemconfig(self.face, text=self._emoji_text())
        self.canvas.itemconfig(self.box, fill='#fff4c1')
        self.consecutive_wrong = 0

    def _jump(self):
        # small jump animation
        orig_y = self._y
        def up(step=0):
            if step < 6:
                self.set_pos(self._x, orig_y - (6-step)*2)
                self.canvas.after(30, lambda: up(step+1))
            else:
                down(0)
        def down(step=0):
            if step < 6:
                self.set_pos(self._x, orig_y - step*2)
                self.canvas.after(30, lambda: down(step+1))
            else:
                self.set_pos(self._x, orig_y)
        up()

    def _become_angry(self):
        # NPC approaches the cat to scold (damage cat health)
        cat = Game.instance.cat
        cx, cy = cat.get_pos()
        nx, ny = self.get_pos()
        # quick lunge toward cat
        steps = 8
        dx = (cx - nx) / steps
        dy = (cy - ny) / steps
        def step(i=0):
            if i < steps:
                self.set_pos(self._x + dx, self._y + dy)
                self.canvas.after(40, lambda: step(i+1))
            else:
                # deal damage
                Game.instance.modify_health(-8)
                # then retreat
                self.canvas.after(200, lambda: self._retreat(nx, ny))
        step()

    def _retreat(self, orig_x, orig_y):
        # return to original spot
        self.set_pos(orig_x, orig_y)

    def set_pos(self, x, y):
        self._x = x
        self._y = y
        self.sync()

# -------------------------
# Emotion Station with animation
# -------------------------
class EmotionStation:
    def __init__(self, canvas, x, y):
        self.canvas = canvas
        self.x, self.y = x, y
        self.w, self.h = 160, 72
        self.box = canvas.create_rectangle(x, y, x+self.w, y+self.h, fill='#e6f0ff', outline='#4d7cff', width=2)
        self.label = canvas.create_text(x+80, y+10, text='Pohon Emosi\n(1-5)', font=('Arial', 10), anchor='n')
        self.swatches = []
        self._draw_swatches()
        # schedule falling item animation
        Game.instance.schedule(self._spawn_falling_emotion, EMOTION_FALL_INTERVAL)

    def _draw_swatches(self):
        base_x = self.x + 8
        y = self.y + 28
        self.swatches.clear()
        for i, emo in enumerate(EMOTIONS):
            rect = self.canvas.create_rectangle(base_x + i*28, y, base_x + i*28 + 24, y+24, fill=EMOTION_COLORS[emo], outline='#222')
            text = self.canvas.create_text(base_x + i*28 + 12, y+12, text=str(i+1), font=('Arial', 10, 'bold'))
            self.swatches.append((emo, rect, text))

    def pick(self, idx):
        if 1 <= idx <= len(self.swatches):
            emo = self.swatches[idx-1][0]
            return emo
        return None

    def _spawn_falling_emotion(self):
        # visual: a colored circle falls from top of station to indicate readiness
        fx = random.randint(self.x+20, self.x+self.w-20)
        fy = self.y - 10
        emo = random.choice(EMOTIONS)
        id_ = self.canvas.create_oval(fx-10, fy-10, fx+10, fy+10, fill=EMOTION_COLORS[emo], outline='')
        start = time.time()
        duration = 900
        def fall():
            t = (time.time() - start)*1000
            if t > duration:
                try:
                    self.canvas.delete(id_)
                except:
                    pass
                return
            # move down
            dy = 6
            self.canvas.move(id_, 0, dy)
            Game.instance.schedule(fall, 40)
        Game.instance.add_task(lambda: fall())
        # re-schedule next fall
        Game.instance.schedule(self._spawn_falling_emotion, EMOTION_FALL_INTERVAL + random.randint(-1200,1200))

# -------------------------
# Power-ups
# -------------------------
class PowerUp:
    def __init__(self, canvas, x, y, typ):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.type = typ
        self.id = None
        self.spawn()

    def spawn(self):
        color = '#ffd24d' if self.type == PU_SPEED else '#88ddff'
        symbol = '⚡' if self.type == PU_SPEED else '🧲'
        self.id = self.canvas.create_rectangle(self.x-14, self.y-14, self.x+14, self.y+14, fill=color, outline='')
        self.text = self.canvas.create_text(self.x, self.y, text=symbol, font=('Arial', 12, 'bold'))
        # float animation
        self._float_dir = 1
        self._float_step()

    def _float_step(self):
        try:
            self.canvas.move(self.id, 0, self._float_dir)
            self.canvas.move(self.text, 0, self._float_dir)
            self._float_dir *= -1
            Game.instance.schedule(self._float_step, 600)
        except:
            pass

    def collect(self):
        try:
            self.canvas.delete(self.id)
            self.canvas.delete(self.text)
        except:
            pass

# -------------------------
# Main Game
# -------------------------
class Game:
    def __init__(self, root):
        Game.instance = self
        self.root = root
        root.title("Kucing Kurir Emosi - Super Edition")
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg='#eaf0ff')
        self.canvas.pack()
        # state
        self.score = 0
        self.deliveries = 0
        self.start_time = time.time()
        self.remaining = 9999  # not timed in super edition; can be modified
        self.last_tick = time.time()
        self.particles = []
        self.tasks = []  # scheduled lambda functions
        self.scheduled = []  # (timestamp_ms, func)
        self.powerups = []
        self.combo = 0
        self.combo_display_until = 0
        self.health = 100
        # UI
        self._draw_background()
        self._draw_hud()
        # game world
        self.cat = Cat(self.canvas, 80, HEIGHT//2 - 40)
        self.station = EmotionStation(self.canvas, WIDTH - 200, 40)
        self.npcs = []
        self._spawn_npcs()
        self.key_state = {'Left':False, 'Right':False, 'Up':False, 'Down':False}
        self.bind_keys()
        # spawn powerups periodically
        self.schedule(self._spawn_powerup, POWERUP_SPAWN_INTERVAL)
        # loop
        self.running = True
        self._game_loop()

    # ========== MUSIC SETUP ==========
        pygame.mixer.init()
        try:
            pygame.mixer.music.load("Cartoon Background Music Funny Animation Free - Background Music for Videos.mp3")
            pygame.mixer.music.set_volume(0.6)
            pygame.mixer.music.play(-1)
        except:
            print("⚠️ Tidak bisa memulai musik, file tidak ditemukan.")


    # -------------------------
    # Scheduling helpers
    # -------------------------
    def schedule(self, func, delay_ms=0):
        # schedule to run after delay_ms
        ts = int(time.time()*1000) + delay_ms
        self.scheduled.append((ts, func))
        return ts

    def add_task(self, func):
        # immediate task (call once in loop)
        self.tasks.append(func)

    def add_particle(self, p):
        self.particles.append(p)

    # -------------------------
    # Background + HUD
    # -------------------------
    def _draw_background(self):
        # floor gradient
        for i in range(20):
            c = 240 - i*3
            hexc = '#%02x%02x%02x' % (c, c-10, c-8)
            self.canvas.create_rectangle(0, HEIGHT-140 + i*6, WIDTH, HEIGHT-140 + (i+1)*6, fill=hexc, outline=hexc)
        # moving clouds group
        self.clouds = []
        for i in range(4):
            cx = random.randint(80, WIDTH-200)
            cy = random.randint(30, 120)
            id1 = self.canvas.create_oval(cx, cy, cx+80, cy+40, fill='#ffffff', outline='')
            id2 = self.canvas.create_oval(cx+30, cy-10, cx+110, cy+30, fill='#ffffff', outline='')
            self.clouds.append([id1, id2, random.uniform(0.2, 0.8)])
        self._animate_clouds()

    def _animate_clouds(self):
        for c in self.clouds:
            for id_ in (c[0], c[1]):
                self.canvas.move(id_, c[2], 0)
            # wrap around
            coords = self.canvas.coords(c[0])
            if coords and coords[0] > WIDTH + 20:
                dx = -(WIDTH + 200)
                self.canvas.move(c[0], dx, 0)
                self.canvas.move(c[1], dx, 0)
        self.schedule(self._animate_clouds, 120)

    def _draw_hud(self):
        # score
        self.score_text = self.canvas.create_text(20, 12, text=f"Score: {self.score}", anchor='w', font=('Arial', 12, 'bold'))
        # combo UI
        self.combo_text = self.canvas.create_text(WIDTH//2, 20, text='', font=('Arial', 20, 'bold'), fill='#ff6600')
        # health bar
        self.canvas.create_text(20, 32, text='Health:', anchor='w', font=('Arial', 10))
        self.health_bg = self.canvas.create_rectangle(70, 24, 220, 40, fill='#ddd', outline='#bbb')
        self.health_fg = self.canvas.create_rectangle(72, 26, 72 + (self.health/100)*(220-72), 38, fill='#ff6b6b', outline='')

        # instructions
        inst = "Arrows = Move | 1-5 = Ambil | SPACE = Antar | M = Meow | R = Reset"
        self.canvas.create_text(WIDTH//2, HEIGHT-12, text=inst, font=('Arial', 10), fill='#444')

    def _update_hud(self):
        try:
            self.canvas.itemconfig(self.score_text, text=f"Score: {self.score}")
            # health
            w = 220 - 72
            neww = 72 + (self.health/100.0)*w
            self.canvas.coords(self.health_fg, 72, 26, neww, 38)
            # combo
            if time.time() < self.combo_display_until:
                self.canvas.itemconfig(self.combo_text, text=f"COMBO x{self.combo}!!! 💥")
            else:
                self.canvas.itemconfig(self.combo_text, text='')
        except:
            pass

    # -------------------------
    # Spawning NPCs, powerups
    # -------------------------
    def _spawn_npcs(self):
        positions = [(260, 120), (380, 300), (520, 160), (620, 380), (720, 120), (820, 300)]
        classes = [NPC] * len(positions)
        names = ['Domba','Kuda','Pingu','Kelinci','Monyet','Ayam']
        for i, pos in enumerate(positions[:MAX_NPCS]):
            npc = NPC(self.canvas, pos[0], pos[1], names[i], emotion_needed=random.choice(EMOTIONS))
            self.npcs.append(npc)

    def _spawn_powerup(self):
        # spawn at random free location on floor area
        x = random.randint(120, WIDTH - 300)
        y = random.randint(HEIGHT-120, HEIGHT-80)
        typ = random.choice([PU_SPEED, PU_MAGNET])
        pu = PowerUp(self.canvas, x, y, typ)
        self.powerups.append(pu)
        # schedule next spawn
        self.schedule(self._spawn_powerup, POWERUP_SPAWN_INTERVAL + random.randint(-4000,4000))

    # -------------------------
    # Input handling
    # -------------------------
    def bind_keys(self):
        self.root.bind('<KeyPress>', self._on_keypress)
        self.root.bind('<KeyRelease>', self._on_keyrelease)

    def _on_keypress(self, event):
        k = event.keysym
        if k in ('Left','Right','Up','Down'):
            self.key_state[k] = True
        elif k == 'space':
            self._attempt_deliver()
        elif k in ('1','2','3','4','5'):
            idx = int(k)
            emo = self.station.pick(idx)
            if emo:
                # if magnet active, auto pick multiple? keep simple: pick one
                self.cat.pick_package(emo)
                self._show_message(f"Diambil: {emo}", color='#333')
        elif k in ('m','M'):
            self._meow()
        elif k in ('r','R'):
            self._reset_game()

    def _on_keyrelease(self, event):
        k = event.keysym
        if k in ('Left','Right','Up','Down'):
            self.key_state[k] = False

    # -------------------------
    # Actions: Meow & deliver
    # -------------------------
    def _meow(self):
        # bubble near cat
        x,y = self.cat.get_pos()
        id_ = self.canvas.create_text(x+32, y-28, text='Meow!', font=('Arial', 12, 'italic'))
        # NPC turn toward cat a bit
        for npc in self.npcs:
            nx, ny = npc.get_pos()
            if abs(nx - x) < 260 and abs(ny - y) < 200:
                # nudge npc face a bit towards cat
                dx = clamp((x - nx)/8, -12, 12)
                npc.set_pos(nx + dx, ny)
                self.schedule(lambda: npc.set_pos(nx, ny), 600)
        self.schedule(lambda: self.canvas.delete(id_), 700)

    def _attempt_deliver(self):
        delivered_any = False
        for npc in list(self.npcs):
            nx, ny, nw, nh = npc.get_box()
            cx, cy, cw, ch = self.cat.get_box()
            if rect_collide(nx, ny, nw, nh, cx, cy, cw, ch):
                result = None
                if self.cat.carrying:
                    result = npc.receive_package(self.cat.carrying)
                else:
                    result = None
                if result is True:
                    self.score += 10
                    self.deliveries += 1
                    self.combo += 1
                    self.combo_display_until = time.time() + 2.2
                    # combo bonus
                    if self.combo > 0 and self.combo % 3 == 0:
                        self.score += 20
                        self._show_message(f"COMBO x{self.combo}! +20", color='#ff8800')
                    else:
                        self._show_message(f"Berhasil! {npc.name} senang.", color='#2a8')
                    # particle + sound (text)
                    x,y = self.cat.get_pos()
                    for _ in range(12):
                        p = Particle(self.canvas, x+32, y+10, '#ffd166', life=700)
                        self.add_particle(p)
                    self.cat.drop_package()
                    delivered_any = True
                elif result is False:
                    self.combo = 0
                    self.modify_health(-10)
                    self.cat.drop_package()
                    self._show_message("Salah paket! -10 health", color='#a22')
                    delivered_any = True
                else:
                    # nothing carried
                    self._show_message("Tidak membawa paket!", color='#666')
        if not delivered_any:
            self._show_message("Tidak ada penerima di dekatmu.", color='#666')
        self._update_ui()

    # -------------------------
    # Health and UI
    # -------------------------
    def modify_health(self, delta):
        self.health = clamp(self.health + delta, 0, 100)
        if self.health <= 0:
            self._game_over()
        # small flash
        self._update_hud()

    def _update_ui(self):
        self._update_hud()

    # -------------------------
    # Game loop
    # -------------------------
    def _game_loop(self):
        if not self.running:
            return
        now = time.time()
        dt = now - self.last_tick
        self.last_tick = now

        # handle scheduled tasks
        cur_ts = int(time.time()*1000)
        ready = [t for t in list(self.scheduled) if t[0] <= cur_ts]
        for ts, func in ready:
            try:
                func()
            except Exception as e:
                print("Scheduled func error:", e)
            try:
                self.scheduled.remove((ts, func))
            except:
                pass

        # process immediate tasks
        while self.tasks:
            f = self.tasks.pop(0)
            try:
                f()
            except:
                pass

        # input movement
        dirx = (1 if self.key_state['Right'] else 0) - (1 if self.key_state['Left'] else 0)
        diry = (1 if self.key_state['Down'] else 0) - (1 if self.key_state['Up'] else 0)
        if dirx != 0 or diry != 0:
            self.cat.move(dirx, diry)
        else:
            # if idle, small chance to blink
            if time.time() > self.cat.idle_blink_next:
                self.cat.blink()

        self.cat.update_status()

        # NPC AI updates
        for npc in self.npcs:
            npc.update_ai()

        # powerup collisions
        for pu in list(self.powerups):
            if pu and pu.id:
                px, py = pu.x, pu.y
                cx, cy = self.cat.get_pos()
                if distance((px,py),(cx+32,cy+32)) < 36:
                    # collect
                    if pu.type == PU_SPEED:
                        self.cat.apply_speed_boost()
                        self._show_message("Speed Boost! ⚡", color='#ff6600')
                    else:
                        self.cat.apply_magnet()
                        self._show_message("Magnet aktif! 🧲", color='#33aaff')
                    pu.collect()
                    try:
                        self.powerups.remove(pu)
                    except:
                        pass

        # auto-attract if magnet active
        if self.cat.has_magnet():
            cx,cy = self.cat.get_pos(); cx+=32; cy+=32
            # attract swatches from station area (visual only) => if cat within radius of station, auto pick
            sx, sy = self.station.x, self.station.y
            if distance((cx,cy),(sx+80, sy+34)) < MAGNET_RADIUS:
                # pick a random emotion
                emo = random.choice(EMOTIONS)
                self.cat.pick_package(emo)

        # update particles
        for p in list(self.particles):
            alive = p.update()
            if not alive:
                try:
                    self.particles.remove(p)
                except:
                    pass

        # spawn occasional powerups (if none exist)
        # already scheduled via self.schedule in init

        # update HUD & UI
        self._update_ui()

        # schedule next frame
        self.root.after(int(1000/FPS), self._game_loop)

    # -------------------------
    # messages and effects
    # -------------------------
    def _show_message(self, text, duration=1400, color='#333'):
        if hasattr(self, 'msg_id') and getattr(self,'msg_id',None):
            try:
                self.canvas.delete(self.msg_id)
            except:
                pass
        self.msg_id = self.canvas.create_text(WIDTH//2, 68, text=text, font=('Arial', 14, 'bold'), fill=color)
        self.schedule(lambda: self._clear_message(), duration)

    def _clear_message(self):
        try:
            if getattr(self,'msg_id',None):
                self.canvas.delete(self.msg_id)
                self.msg_id = None
        except:
            pass

    # -------------------------
    # reset / game over
    # -------------------------
    def _reset_game(self):
        try:
            self.canvas.delete("all")
        except:
            pass
        # re-init everything
        self.__init__(self.root)

    def _game_over(self):
        self.running = False
        self.canvas.create_rectangle(0,0,WIDTH,HEIGHT, fill='#000', stipple='gray50')
        self.canvas.create_text(WIDTH//2, HEIGHT//2 - 20, text="GAME OVER", font=('Arial', 36, 'bold'), fill='white')
        self.canvas.create_text(WIDTH//2, HEIGHT//2 + 20, text=f"Score: {self.score}", font=('Arial', 18), fill='white')
        self.canvas.create_text(WIDTH//2, HEIGHT//2 + 60, text="Tekan R untuk mencoba lagi", font=('Arial', 12), fill='white')
        # bind R
        self.root.bind('r', lambda e: self._reset_game())
        self.root.bind('R', lambda e: self._reset_game())

# -------------------------
# Entry point
# -------------------------
if __name__ == '__main__':
    root = tk.Tk()
    game = Game(root)
    root.mainloop()
