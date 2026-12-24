import array
import json
import math
import os
import random
import sys
import pygame

# ---------------------------------------------------------
# الإعدادات العامة والثوابت (Constants)
# ---------------------------------------------------------
WIDTH, HEIGHT = 800, 600
FPS = 60
HIGHSCORE_FILE = "highscore.json"

# الألوان (Palette)
BG_DARK = (18, 6, 12)  # لون داكن يمثل مجرى الدم العميق
BG_VESSEL = (38, 10, 18)
WHITE = (245, 250, 255)
CYAN = (0, 230, 255)
BLUE_GLOW = (50, 150, 255)
RED_BLOOD = (145, 25, 40)
RED_BLOOD_DARK = (95, 14, 24)
GREEN_BACTERIA = (80, 220, 100)
PURPLE_VIRUS = (200, 70, 230)
ORANGE_VIT_C = (255, 165, 30)
PINK_BOSS = (255, 50, 110)
TOXIN_YELLOW = (230, 255, 50)
HEART_RED = (255, 65, 90)
WATER_BLUE = (40, 190, 255)
GOLD = (255, 215, 0)

# قائمة المعلومات الصحية التوعوية (9 معلومات)
HEALTH_TIPS = [
    "Wash your hands with soap for at least 20 seconds to destroy germs!",
    "Drink plenty of water daily; hydration helps your immune system work best.",
    "Vitamin C (found in oranges & peppers) supports white blood cell function.",
    "Sleep 7-9 hours each night so your body can repair and fight infections.",
    "Never take antibiotics for viral infections like the common cold or flu.",
    "Overusing antibiotics can create 'Superbugs' resistant to medicine!",
    "Eating colorful fruits and vegetables provides vital antioxidants.",
    "Regular physical activity boosts blood circulation and immunity.",
    "Cover your mouth and nose with your elbow when coughing or sneezing.",
]


# ---------------------------------------------------------
# مولد الصوت البرمجي (Procedural Audio Generator)
# ---------------------------------------------------------
class SoundGenerator:
    def __init__(self):
        self.enabled = False
        self.sounds = {}
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.sample_rate = 22050
            self.enabled = True
            self._generate_all_sounds()
        except Exception as e:
            print(f"[Audio Warning] Sound disabled: {e}")
            self.enabled = False

    def _make_sound(self, samples):
        buf = array.array("h", [max(-32767, min(32767, int(s * 32767))) for s in samples])
        return pygame.mixer.Sound(buffer=buf)

    def _generate_all_sounds(self):
        # 1. صوت إطلاق الأجسام المضادة (Laser/Pop sweep)
        n = int(self.sample_rate * 0.09)
        shoot_samples = []
        for i in range(n):
            t = i / self.sample_rate
            freq = 900 - (t / 0.09) * 550
            env = 1.0 - (i / n)
            shoot_samples.append(math.sin(2 * math.pi * freq * t) * env * 0.25)
        self.sounds["shoot"] = self._make_sound(shoot_samples)

        # 2. صوت القضاء على عدو (Crunch / Pop)
        n = int(self.sample_rate * 0.16)
        hit_samples = []
        for i in range(n):
            t = i / self.sample_rate
            env = (1.0 - (i / n)) ** 1.5
            noise = random.uniform(-1, 1) * 0.4
            tone = math.sin(2 * math.pi * (240 - t * 600) * t) * 0.6
            hit_samples.append((noise + tone) * env * 0.35)
        self.sounds["enemy_die"] = self._make_sound(hit_samples)

        # 3. صوت التقاط تعزيز (Power-up chime)
        n = int(self.sample_rate * 0.28)
        pow_samples = []
        for i in range(n):
            t = i / self.sample_rate
            freq = 523.25 if t < 0.09 else (659.25 if t < 0.18 else 783.99)
            env = 1.0 - (i / n) * 0.6
            pow_samples.append(math.sin(2 * math.pi * freq * t) * env * 0.3)
        self.sounds["powerup"] = self._make_sound(pow_samples)

        # 4. صوت إصابة اللاعب (Low buzz thud)
        n = int(self.sample_rate * 0.25)
        hurt_samples = []
        for i in range(n):
            t = i / self.sample_rate
            freq = 160 - (t / 0.25) * 90
            env = 1.0 - (i / n)
            wave = 1.0 if math.sin(2 * math.pi * freq * t) > 0 else -1.0
            hurt_samples.append(wave * env * 0.35)
        self.sounds["player_hit"] = self._make_sound(hurt_samples)

        # 5. صوت هزيمة الزعيم (Big victory burst)
        n = int(self.sample_rate * 0.45)
        boss_samples = []
        for i in range(n):
            t = i / self.sample_rate
            env = (1.0 - (i / n)) ** 1.2
            noise = random.uniform(-1, 1) * 0.5
            tone = math.sin(2 * math.pi * (120 + math.sin(t * 40) * 60) * t) * 0.5
            boss_samples.append((noise + tone) * env * 0.4)
        self.sounds["boss_die"] = self._make_sound(boss_samples)

    def play(self, name):
        if self.enabled and name in self.sounds:
            try:
                self.sounds[name].play()
            except Exception:
                pass


# ---------------------------------------------------------
# كريات الدم الحمراء في الخلفية (Parallax Background)
# ---------------------------------------------------------
class RedBloodCell:
    def __init__(self, random_y=True):
        self.depth = random.uniform(0.3, 1.0)
        self.radius = int(14 + self.depth * 24)
        self.x = random.randint(0, WIDTH)
        self.y = random.randint(0, HEIGHT) if random_y else -self.radius * 2
        self.speed = 25 + self.depth * 55
        self.wobble_phase = random.uniform(0, math.pi * 2)
        self.wobble_speed = random.uniform(0.8, 1.8)
        self.tilt = random.uniform(0.55, 0.85)

    def update(self, dt):
        self.y += self.speed * dt
        self.wobble_phase += self.wobble_speed * dt
        self.x += math.sin(self.wobble_phase) * 12 * self.depth * dt
        if self.y - self.radius > HEIGHT:
            self.y = -self.radius * 2
            self.x = random.randint(0, WIDTH)

    def draw(self, surf):
        w = int(self.radius * 2)
        h = int(self.radius * 2 * self.tilt)
        rect = pygame.Rect(int(self.x - w // 2), int(self.y - h // 2), w, h)
        color_outer = (
            int(RED_BLOOD[0] * self.depth),
            int(RED_BLOOD[1] * self.depth),
            int(RED_BLOOD[2] * self.depth),
        )
        color_inner = (
            int(RED_BLOOD_DARK[0] * self.depth),
            int(RED_BLOOD_DARK[1] * self.depth),
            int(RED_BLOOD_DARK[2] * self.depth),
        )
        pygame.draw.ellipse(surf, color_outer, rect)
        inner_rect = rect.inflate(-int(w * 0.48), -int(h * 0.48))
        if inner_rect.width > 2 and inner_rect.height > 2:
            pygame.draw.ellipse(surf, color_inner, inner_rect)


# ---------------------------------------------------------
# الجزيئات (Particles)
# ---------------------------------------------------------
class Particle:
    def __init__(self, x, y, color, speed=150, size=4, life=0.5):
        angle = random.uniform(0, math.pi * 2)
        mag = random.uniform(speed * 0.3, speed)
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * mag
        self.vy = math.sin(angle) * mag
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.96
        self.vy *= 0.96
        self.life -= dt

    def draw(self, surf):
        if self.life <= 0:
            return
        ratio = self.life / self.max_life
        r = max(1, int(self.size * ratio))
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), r)


# ---------------------------------------------------------
# المقذوفات (Bullets: Antibodies & Toxins)
# ---------------------------------------------------------
class Bullet:
    def __init__(self, x, y, vx, vy, is_player=True, color=CYAN):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.is_player = is_player
        self.color = color
        self.radius = 6 if is_player else 5
        self.alive = True

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y < -30 or self.y > HEIGHT + 30 or self.x < -30 or self.x > WIDTH + 30:
            self.alive = False

    def get_rect(self):
        return pygame.Rect(
            int(self.x - self.radius), int(self.y - self.radius), self.radius * 2, self.radius * 2
        )

    def draw(self, surf):
        ix, iy = int(self.x), int(self.y)
        if self.is_player:
            # شكل جسم مضاد مبسط (Y-shape Antibody)
            pygame.draw.line(surf, self.color, (ix, iy + 7), (ix, iy - 1), 3)
            pygame.draw.line(surf, self.color, (ix, iy - 1), (ix - 6, iy - 7), 3)
            pygame.draw.line(surf, self.color, (ix, iy - 1), (ix + 6, iy - 7), 3)
            pygame.draw.circle(surf, WHITE, (ix, iy - 1), 2)
        else:
            # سموم الفيروسات
            pygame.draw.circle(surf, self.color, (ix, iy), self.radius + 1)
            pygame.draw.circle(surf, (120, 140, 20), (ix, iy), self.radius - 2)


# ---------------------------------------------------------
# التعزيزات الصحية (Power-Ups)
# ---------------------------------------------------------
class PowerUp:
    def __init__(self, x, y, kind):
        self.x = x
        self.y = y
        self.kind = kind  # 'vit_c', 'shield', 'water'
        self.speed = 95
        self.radius = 15
        self.alive = True
        self.pulse = 0.0

    def update(self, dt):
        self.y += self.speed * dt
        self.pulse += dt * 5
        if self.y > HEIGHT + 30:
            self.alive = False

    def get_rect(self):
        return pygame.Rect(
            int(self.x - self.radius), int(self.y - self.radius), self.radius * 2, self.radius * 2
        )

    def draw(self, surf):
        ix, iy = int(self.x), int(self.y)
        r = self.radius + int(math.sin(self.pulse) * 2)
        if self.kind == "vit_c":
            pygame.draw.circle(surf, ORANGE_VIT_C, (ix, iy), r)
            pygame.draw.circle(surf, (255, 220, 120), (ix, iy), r - 4)
            # علامة + أو حرف C
            pygame.draw.arc(surf, WHITE, (ix - 7, iy - 7, 14, 14), 0.7, 5.5, 3)
        elif self.kind == "shield":
            pygame.draw.circle(surf, (120, 240, 255), (ix, iy), r, 2)
            pygame.draw.circle(surf, (200, 250, 255), (ix - 4, iy - 4), 4)
            pygame.draw.circle(surf, (200, 250, 255), (ix + 5, iy + 3), 3)
            pygame.draw.circle(surf, WHITE, (ix + 2, iy - 6), 2)
        elif self.kind == "water":
            # شكل قطرة ماء
            points = [(ix, iy - r), (ix + r - 3, iy + 4), (ix, iy + r - 2), (ix - r + 3, iy + 4)]
            pygame.draw.polygon(surf, WATER_BLUE, points)
            pygame.draw.circle(surf, WATER_BLUE, (ix, iy + 4), r - 4)
            pygame.draw.circle(surf, WHITE, (ix - 4, iy + 1), 3)


# ---------------------------------------------------------
# اللاعب (Player - White Blood Cell)
# ---------------------------------------------------------
class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 320
        self.radius = 20
        self.lives = 3
        self.max_lives = 5
        self.shield = False
        self.triple_shot_timer = 0.0
        self.shoot_cooldown = 0.0
        self.invuln_timer = 0.0
        self.pulse = 0.0

    def update(self, dt, keys):
        self.pulse += dt * 4
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= dt
        if self.triple_shot_timer > 0:
            self.triple_shot_timer -= dt
        if self.invuln_timer > 0:
            self.invuln_timer -= dt

        dx = dy = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += 1
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy -= 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy += 1

        if dx != 0 and dy != 0:
            dx *= 0.7071
            dy *= 0.7071

        self.x += dx * self.speed * dt
        self.y += dy * self.speed * dt

        # إبقاء اللاعب داخل الشاشة
        self.x = max(self.radius + 10, min(WIDTH - self.radius - 10, self.x))
        self.y = max(HEIGHT * 0.45, min(HEIGHT - self.radius - 15, self.y))

    def try_shoot(self):
        if self.shoot_cooldown > 0:
            return []
        bullets = []
        if self.triple_shot_timer > 0:
            self.shoot_cooldown = 0.14
            bullets.append(Bullet(self.x, self.y - 20, 0, -560, True, ORANGE_VIT_C))
            bullets.append(Bullet(self.x - 10, self.y - 14, -120, -530, True, ORANGE_VIT_C))
            bullets.append(Bullet(self.x + 10, self.y - 14, 120, -530, True, ORANGE_VIT_C))
        else:
            self.shoot_cooldown = 0.22
            bullets.append(Bullet(self.x, self.y - 20, 0, -540, True, CYAN))
        return bullets

    def get_rect(self):
        r = self.radius - 4
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

    def draw(self, surf):
        # وميض عند الحماية المؤقتة بعد الإصابة
        if self.invuln_timer > 0 and int(self.invuln_timer * 15) % 2 == 0:
            return

        ix, iy = int(self.x), int(self.y)
        r = self.radius + math.sin(self.pulse) * 1.5

        # هالة متوهجة (Glow)
        glow_surf = pygame.Surface((int(r * 4), int(r * 4)), pygame.SRCALPHA)
        center = (int(r * 2), int(r * 2))
        pygame.draw.circle(glow_surf, (60, 200, 255, 45), center, int(r * 1.65))
        pygame.draw.circle(glow_surf, (150, 230, 255, 70), center, int(r * 1.25))
        surf.blit(glow_surf, (ix - center[0], iy - center[1]))

        # جسم كرية الدم البيضاء (حواف مموجة ناعمة)
        for i in range(8):
            angle = i * (math.pi / 4) + self.pulse * 0.15
            bx = ix + math.cos(angle) * (r * 0.65)
            by = iy + math.sin(angle) * (r * 0.65)
            pygame.draw.circle(surf, WHITE, (int(bx), int(by)), int(r * 0.55))
        pygame.draw.circle(surf, WHITE, (ix, iy), int(r * 0.85))

        # النواة الزرقاء الداخلية
        pygame.draw.circle(surf, BLUE_GLOW, (ix - 4, iy + 2), 6)
        pygame.draw.circle(surf, BLUE_GLOW, (ix + 5, iy + 1), 5)
        pygame.draw.circle(surf, CYAN, (ix, iy - 5), 4)

        # درع النظافة (Soap Shield)
        if self.shield:
            sr = int(r + 12 + math.sin(self.pulse * 1.5) * 2)
            pygame.draw.circle(surf, (120, 245, 255), (ix, iy), sr, 3)
            pygame.draw.circle(surf, WHITE, (ix - int(sr * 0.5), iy - int(sr * 0.5)), 4)


# ---------------------------------------------------------
# الأعداء (Enemies: Bacteria, Virus, Superbug Boss)
# ---------------------------------------------------------
class Enemy:
    def __init__(self, x, y, kind="bacteria", wave=1):
        self.x = x
        self.y = y
        self.base_x = x
        self.kind = kind  # 'bacteria', 'virus', 'boss'
        self.alive = True
        self.phase = random.uniform(0, math.pi * 2)
        self.shoot_timer = random.uniform(1.2, 3.5)

        if kind == "bacteria":
            self.radius = 18
            self.hp = 1
            self.max_hp = 1
            self.points = 10
            self.color = GREEN_BACTERIA
        elif kind == "virus":
            self.radius = 20
            self.hp = 2
            self.max_hp = 2
            self.points = 25
            self.color = PURPLE_VIRUS
        elif kind == "boss":
            self.radius = 52
            self.hp = 22 + wave * 6
            self.max_hp = self.hp
            self.points = 250
            self.color = PINK_BOSS
            self.shoot_timer = 1.0

    def update(self, dt, move_dir, move_speed, drop_down):
        self.phase += dt * 3.5
        if self.kind == "bacteria":
            self.x += move_dir * move_speed * dt
            if drop_down:
                self.y += 22
        elif self.kind == "virus":
            self.x += move_dir * (move_speed * 0.65) * dt
            self.y += math.sin(self.phase) * 35 * dt + (18 if drop_down else 0)
            self.x += math.cos(self.phase * 1.4) * 30 * dt
        elif self.kind == "boss":
            # حركة الزعيم الجانبية والتموج
            self.x += move_dir * (move_speed * 1.45) * dt
            self.y = 115 + math.sin(self.phase * 0.6) * 20

        self.shoot_timer -= dt

    def try_shoot(self):
        if self.shoot_timer > 0:
            return []
        bullets = []
        if self.kind == "virus":
            self.shoot_timer = random.uniform(2.5, 4.8)
            bullets.append(Bullet(self.x, self.y + self18 if False else self.y + 18, 0, 210, False, TOXIN_YELLOW))
        elif self.kind == "boss":
            self.shoot_timer = random.uniform(0.9, 1.5)
            for angle_deg in (-35, 0, 35):
                ang = math.radians(90 + angle_deg)
                bullets.append(
                    Bullet(
                        self.x,
                        self.y + self.radius - 10,
                        math.cos(ang) * 230,
                        math.sin(ang) * 230,
                        False,
                        TOXIN_YELLOW,
                    )
                )
        return bullets

    def get_rect(self):
        r = self.radius
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

    def draw(self, surf):
        ix, iy = int(self.x), int(self.y)
        r = self.radius

        if self.kind == "bacteria":
            # شكل كبسولة بكتيرية مع أهداب صغيرة
            rect = pygame.Rect(ix - r, iy - int(r * 0.65), r * 2, int(r * 1.3))
            pygame.draw.rect(surf, self.color, rect, border_radius=12)
            pygame.draw.rect(surf, (40, 140, 60), rect, 2, border_radius=12)
            # عيون بسيطة
            pygame.draw.circle(surf, BG_DARK, (ix - 6, iy - 2), 3)
            pygame.draw.circle(surf, BG_DARK, (ix + 6, iy - 2), 3)
            pygame.draw.line(surf, BG_DARK, (ix - 5, iy + 5), (ix + 5, iy + 5), 2)

        elif self.kind == "virus":
            # فيروس دائري ذو أشواك (Spikes)
            num_spikes = 10
            for i in range(num_spikes):
                ang = i * (2 * math.pi / num_spikes) + self.phase * 0.25
                sx = ix + math.cos(ang) * (r + 8)
                sy = iy + math.sin(ang) * (r + 8)
                pygame.draw.line(surf, self.color, (ix, iy), (int(sx), int(sy)), 3)
                pygame.draw.circle(surf, (255, 130, 255), (int(sx), int(sy)), 4)
            pygame.draw.circle(surf, self.color, (ix, iy), r - 2)
            pygame.draw.circle(surf, (110, 20, 130), (ix, iy), r - 2, 2)
            pygame.draw.circle(surf, TOXIN_YELLOW, (ix - 6, iy - 3), 3)
            pygame.draw.circle(surf, TOXIN_YELLOW, (ix + 6, iy - 3), 3)

        elif self.kind == "boss":
            # زعيم Superbug
            num_spikes = 14
            for i in range(num_spikes):
                ang = i * (2 * math.pi / num_spikes) - self.phase * 0.2
                sx = ix + math.cos(ang) * (r + 16)
                sy = iy + math.sin(ang) * (r + 16)
                pygame.draw.line(surf, (200, 30, 80), (ix, iy), (int(sx), int(sy)), 5)
                pygame.draw.circle(surf, TOXIN_YELLOW, (int(sx), int(sy)), 6)
            pygame.draw.circle(surf, self.color, (ix, iy), r)
            pygame.draw.circle(surf, (130, 10, 45), (ix, iy), r, 4)
            # عيون غاضبة
            pygame.draw.circle(surf, TOXIN_YELLOW, (ix - 18, iy - 8), 8)
            pygame.draw.circle(surf, TOXIN_YELLOW, (ix + 18, iy - 8), 8)
            pygame.draw.circle(surf, BG_DARK, (ix - 18, iy - 6), 4)
            pygame.draw.circle(surf, BG_DARK, (ix + 18, iy - 6), 4)
            pygame.draw.arc(surf, BG_DARK, (ix - 20, iy + 8, 40, 22), 0.2, 2.94, 4)

            # شريط صحة الزعيم
            bar_w = 120
            bar_h = 10
            bx = ix - bar_w // 2
            by = iy - r - 26
            pygame.draw.rect(surf, (50, 20, 30), (bx, by, bar_w, bar_h), border_radius=4)
            fill_w = int(bar_w * max(0, self.hp / self.max_hp))
            pygame.draw.rect(surf, GOLD, (bx, by, fill_w, bar_h), border_radius=4)


# ---------------------------------------------------------
# إدارة اللعبة الرئيسية (Game Controller)
# ---------------------------------------------------------
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Immune Defender")
        self.clock = pygame.time.Clock()

        # الخطوط الافتراضية المدمجة في pygame (بدون ملفات خارجية)
        self.font_title = pygame.font.Font(None, 72)
        self.font_lg = pygame.font.Font(None, 44)
        self.font_md = pygame.font.Font(None, 30)
        self.font_sm = pygame.font.Font(None, 23)

        self.sound = SoundGenerator()
        self.high_score = self._load_high_score()

        self.rbcs = [RedBloodCell(True) for _ in range(22)]
        self.state = "TITLE"  # TITLE, PLAYING, WAVE_CLEAR, GAME_OVER
        self.current_tip = ""
        self.reset_game()

    def _load_high_score(self):
        try:
            if os.path.exists(HIGHSCORE_FILE):
                with open(HIGHSCORE_FILE, "r", encoding="utf-8") as f:
                    return int(json.load(f).get("high_score", 0))
        except Exception:
            pass
        return 0

    def _save_high_score(self):
        try:
            if self.score > self.high_score:
                self.high_score = self.score
                with open(HIGHSCORE_FILE, "w", encoding="utf-8") as f:
                    json.dump({"high_score": self.high_score}, f)
        except Exception:
            pass

    def reset_game(self):
        self.player = Player(WIDTH // 2, HEIGHT - 70)
        self.score = 0
        self.wave = 1
        self.bullets = []
        self.enemies = []
        self.powerups = []
        self.particles = []
        self.enemy_dir = 1
        self.enemy_speed = 65
        self._spawn_wave()

    def _spawn_wave(self):
        self.enemies.clear()
        self.bullets.clear()
        self.enemy_dir = 1
        self.enemy_speed = 65 + self.wave * 10

        if self.wave % 3 == 0:
            # ظهور الزعيم Superbug في كل مرحلة ثالثة
            self.enemies.append(Enemy(WIDTH // 2, 115, "boss", self.wave))
            # مع مرافقة فيروسين
            self.enemies.append(Enemy(WIDTH // 2 - 190, 140, "virus", self.wave))
            self.enemies.append(Enemy(WIDTH // 2 + 190, 140, "virus", self.wave))
        else:
            rows = min(4, 2 + (self.wave // 2))
            cols = 7
            start_x = 135
            start_y = 90
            spacing_x = 88
            spacing_y = 62
            for r in range(rows):
                for c in range(cols):
                    kind = "virus" if r == 0 else "bacteria"
                    self.enemies.append(
                        Enemy(start_x + c * spacing_x, start_y + r * spacing_y, kind, self.wave)
                    )

    def _spawn_particles(self, x, y, color, count=14):
        for _ in range(count):
            self.particles.append(Particle(x, y, color, speed=random.uniform(90, 220), size=5, life=0.55))

    def _maybe_drop_powerup(self, x, y):
        if random.random() < 0.20:  # احتمال 20%
            kind = random.choice(["vit_c", "shield", "water"])
            self.powerups.append(PowerUp(x, y, kind))

    def _draw_text_centered(self, text, font, color, y):
        surf = font.render(text, True, color)
        rect = surf.get_rect(center=(WIDTH // 2, y))
        self.screen.blit(surf, rect)

    def _draw_heart(self, surf, x, y, size=10):
        pygame.draw.circle(surf, HEART_RED, (x - size // 2, y), size // 2 + 1)
        pygame.draw.circle(surf, HEART_RED, (x + size // 2, y), size // 2 + 1)
        pts = [(x - size, y + 1), (x + size, y + 1), (x, y + size + 4)]
        pygame.draw.polygon(surf, HEART_RED, pts)

    def _draw_hud(self):
        # شريط علوي شفاف خفيف
        hud_bg = pygame.Surface((WIDTH, 48), pygame.SRCALPHA)
        hud_bg.fill((10, 4, 8, 165))
        self.screen.blit(hud_bg, (0, 0))

        # النقاط والمرحلة
        score_txt = self.font_md.render(f"Score: {self.score}", True, WHITE)
        wave_txt = self.font_md.render(f"Wave: {self.wave}", True, GOLD)
        self.screen.blit(score_txt, (18, 12))
        self.screen.blit(wave_txt, (WIDTH // 2 - wave_txt.get_width() // 2, 12))

        # القلوب (Lives)
        for i in range(self.player.lives):
            self._draw_heart(self.screen, WIDTH - 28 - i * 28, 20, size=9)

        # حالة التعزيزات النشطة
        status_y = 56
        if self.player.shield:
            s_txt = self.font_sm.render("SOAP SHIELD: ACTIVE", True, CYAN)
            self.screen.blit(s_txt, (18, status_y))
            status_y += 22
        if self.player.triple_shot_timer > 0:
            t_txt = self.font_sm.render(
                f"VITAMIN C (TRIPLE SHOT): {self.player.triple_shot_timer:.1f}s", True, ORANGE_VIT_C
            )
            self.screen.blit(t_txt, (18, status_y))

    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            dt = min(dt, 0.05)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self._save_high_score()
                    pygame.quit()
                    sys.exit()

                if event.type == pygame.KEYDOWN:
                    if self.state == "TITLE" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.reset_game()
                        self.state = "PLAYING"
                    elif self.state == "WAVE_CLEAR" and event.key == pygame.K_RETURN:
                        self.wave += 1
                        self._spawn_wave()
                        self.state = "PLAYING"
                    elif self.state == "GAME_OVER" and event.key in (pygame.K_r, pygame.K_RETURN):
                        self.reset_game()
                        self.state = "PLAYING"

            # تحديث الخلفية في جميع الحالات
            for rbc in self.rbcs:
                rbc.update(dt)

            if self.state == "PLAYING":
                self._update_playing(dt)

            self._draw()
            pygame.display.flip()

    def _update_playing(self, dt):
        keys = pygame.key.get_pressed()
        self.player.update(dt, keys)

        # إطلاق النار (Space أو Shift)
        if keys[pygame.K_SPACE] or keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
            new_bullets = self.player.try_shoot()
            if new_bullets:
                self.bullets.extend(new_bullets)
                self.sound.play("shoot")

        # تحديث الأعداء
        drop_down = False
        hit_edge = False
        for e in self.enemies:
            if e.x - e.radius < 22 and self.enemy_dir < 0:
                hit_edge = True
            elif e.x + e.radius > WIDTH - 22 and self.enemy_dir > 0:
                hit_edge = True
        if hit_edge:
            self.enemy_dir *= -1
            drop_down = True

        for e in self.enemies:
            e.update(dt, self.enemy_dir, self.enemy_speed, drop_down)
            e_bullets = e.try_shoot()
            if e_bullets:
                self.bullets.extend(e_bullets)

            # إذا وصل عدو لأسفل الشاشة
            if e.y + e.radius >= HEIGHT - 15:
                self._damage_player()
                e.alive = False

        # تحديث المقذوفات
        for b in self.bullets:
            b.update(dt)

        # تحديث التعزيزات والجزيئات
        for p in self.powerups:
            p.update(dt)
        for pt in self.particles:
            pt.update(dt)

        # تصادم طلقات اللاعب مع الأعداء
        for b in self.bullets:
            if not b.alive or not b.is_player:
                continue
            b_rect = b.get_rect()
            for e in self.enemies:
                if not e.alive:
                    continue
                if b_rect.colliderect(e.get_rect()):
                    b.alive = False
                    e.hp -= 1
                    self._spawn_particles(b.x, b.y, WHITE, count=5)
                    if e.hp <= 0:
                        e.alive = False
                        self.score += e.points
                        self._spawn_particles(
                            e.x, e.y, e.color, count=36 if e.kind == "boss" else 16
                        )
                        self.sound.play("boss_die" if e.kind == "boss" else "enemy_die")
                        self._maybe_drop_powerup(e.x, e.y)
                    break

        # تصادم طلقات الأعداء أو الأعداء أنفسهم مع اللاعب
        p_rect = self.player.get_rect()
        for b in self.bullets:
            if b.alive and not b.is_player and b.get_rect().colliderect(p_rect):
                b.alive = False
                self._damage_player()

        for e in self.enemies:
            if e.alive and e.get_rect().colliderect(p_rect):
                e.alive = False
                self._spawn_particles(e.x, e.y, e.color, count=14)
                self._damage_player()

        # التقاط التعزيزات (Power-ups)
        for p in self.powerups:
            if p.alive and p.get_rect().colliderect(p_rect):
                p.alive = False
                self.sound.play("powerup")
                if p.kind == "vit_c":
                    self.player.triple_shot_timer = 8.0
                    self._spawn_particles(p.x, p.y, ORANGE_VIT_C, count=12)
                elif p.kind == "shield":
                    self.player.shield = True
                    self._spawn_particles(p.x, p.y, CYAN, count=12)
                elif p.kind == "water":
                    self.player.lives = min(self.player.max_lives, self.player.lives + 1)
                    self._spawn_particles(p.x, p.y, WATER_BLUE, count=12)

        # تنظيف الكيانات المنتهية
        self.bullets = [b for b in self.bullets if b.alive]
        self.enemies = [e for e in self.enemies if e.alive]
        self.powerups = [p for p in self.powerups if p.alive]
        self.particles = [pt for pt in self.particles if pt.life > 0]

        # الانتقال لشاشة المعلومة الصحية عند القضاء على جميع الأعداء
        if not self.enemies and self.state == "PLAYING":
            self.current_tip = random.choice(HEALTH_TIPS)
            self.state = "WAVE_CLEAR"

    def _damage_player(self):
        if self.player.invuln_timer > 0:
            return
        if self.player.shield:
            self.player.shield = False
            self.player.invuln_timer = 1.0
            self._spawn_particles(self.player.x, self.player.y, CYAN, count=20)
            self.sound.play("player_hit")
            return

        self.player.lives -= 1
        self.player.invuln_timer = 1.5
        self._spawn_particles(self.player.x, self.player.y, HEART_RED, count=24)
        self.sound.play("player_hit")

        if self.player.lives <= 0:
            self._save_high_score()
            self.state = "GAME_OVER"

    def _draw(self):
        self.screen.fill(BG_DARK)
        # جدران مجرى الدم على الجانبين
        pygame.draw.rect(self.screen, BG_VESSEL, (0, 0, 14, HEIGHT))
        pygame.draw.rect(self.screen, BG_VESSEL, (WIDTH - 14, 0, 14, HEIGHT))

        for rbc in self.rbcs:
            rbc.draw(self.screen)

        if self.state == "TITLE":
            self._draw_text_centered("IMMUNE DEFENDER", self.font_title, CYAN, 175)
            self._draw_text_centered("Protect the Bloodstream from Germs!", self.font_md, WHITE, 235)
            self._draw_text_centered("Arrows / WASD: Move   |   Space / Shift: Shoot Antibodies", self.font_sm, (200, 220, 235), 320)
            self._draw_text_centered("Power-ups:  Vitamin C (Triple)  |  Soap Shield  |  Water (+1 Heart)", self.font_sm, ORANGE_VIT_C, 355)
            self._draw_text_centered("Press ENTER or SPACE to Start", self.font_lg, GOLD, 445)
            self._draw_text_centered(f"High Score: {self.high_score}", self.font_md, (190, 190, 210), 515)

        elif self.state in ("PLAYING", "WAVE_CLEAR"):
            for p in self.powerups:
                p.draw(self.screen)
            for e in self.enemies:
                e.draw(self.screen)
            for b in self.bullets:
                b.draw(self.screen)
            self.player.draw(self.screen)
            for pt in self.particles:
                pt.draw(self.screen)
            self._draw_hud()

            if self.state == "WAVE_CLEAR":
                overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill((10, 4, 10, 200))
                self.screen.blit(overlay, (0, 0))

                self._draw_text_centered(f"WAVE {self.wave} CLEARED!", self.font_title, GREEN_BACTERIA, 180)
                self._draw_text_centered("QUICK HEALTH TIP:", self.font_lg, GOLD, 260)

                # تقسيم النص التوعوي لسطرين إذا كان طويلاً
                words = self.current_tip.split()
                line1, line2 = "", ""
                for w in words:
                    if len(line1) < 42:
                        line1 += w + " "
                    else:
                        line2 += w + " "
                self._draw_text_centered(line1.strip(), self.font_md, WHITE, 320)
                if line2:
                    self._draw_text_centered(line2.strip(), self.font_md, WHITE, 355)

                self._draw_text_centered("Press ENTER for Next Wave", self.font_lg, CYAN, 450)

        elif self.state == "GAME_OVER":
            self._draw_text_centered("GAME OVER", self.font_title, HEART_RED, 190)
            self._draw_text_centered(f"Final Score: {self.score}", self.font_lg, WHITE, 275)
            self._draw_text_centered(f"High Score: {self.high_score}", self.font_lg, GOLD, 325)
            self._draw_text_centered("Press R or ENTER to Play Again", self.font_md, CYAN, 430)


if __name__ == "__main__":
    Game().run()