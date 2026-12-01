# ===== משחק חלליות - Pygame =====
# משתמש במחלקות ה-State Pattern מהקבצים בפרויקט
# חצים / A-D: תזוזה | רווח: ירי | R: משחק חדש | ESC: יציאה

import importlib
import math
import random
import sys

import pygame

Spaceship = importlib.import_module("new game").Spaceship
NormalState = importlib.import_module("spaceship is safe").NormalState
DangerState = importlib.import_module("spaceship damaged").DangerState
WinState = importlib.import_module("game over win").WinState
LoseState = importlib.import_module("game over loss").LoseState


# ===== הגדרות =====
WIDTH, HEIGHT = 900, 680
FPS = 60

HIT_DAMAGE = 10          # נזק מפגיעת אסטרואיד
REPAIR_AMOUNT = 15       # תיקון מערכת תיקון
KILLS_PER_LEVEL = 10     # אסטרואידים להשמדה כדי לסיים שלב

WHITE = (240, 240, 245)
GREEN = (90, 230, 130)
RED = (255, 70, 60)
YELLOW = (255, 220, 90)
CYAN = (90, 220, 255)
ORANGE = (255, 150, 50)


# ===== עזרי ציור =====
def glow_surface(radius, color, strength=180):
    """עיגול זוהר רך (שקיפות שיורדת מהמרכז החוצה)"""
    surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for r in range(radius, 0, -1):
        alpha = int(strength * (1 - r / radius) ** 2)
        pygame.draw.circle(surf, (*color, alpha), (radius, radius), r)
    return surf


def add_glow(radius, color, strength=1.0):
    """הילה לציור בשיטת הוספת אור (BLEND_ADD): בהירה במרכז ודועכת לשחור"""
    surf = pygame.Surface((radius * 2, radius * 2))
    surf.fill((0, 0, 0))
    for r in range(radius, 0, -1):
        k = strength * (1 - r / radius) ** 2
        pygame.draw.circle(surf, tuple(int(c * k) for c in color), (radius, radius), r)
    return surf


def shade(color, factor):
    return tuple(max(0, min(255, int(c * factor))) for c in color)


# ===== רקע: ערפילית + כוכבים בשכבות (Parallax) =====
class Background:
    def __init__(self):
        self.nebula = pygame.Surface((WIDTH, HEIGHT))
        self.nebula.fill((4, 4, 14))
        for _ in range(7):
            color = random.choice([(90, 40, 140), (30, 60, 140), (140, 40, 90), (20, 90, 120)])
            radius = random.randint(160, 320)
            blob = glow_surface(radius, color, 70)
            self.nebula.blit(blob, (random.randint(-150, WIDTH - 150), random.randint(-150, HEIGHT - 150)))

        # שלוש שכבות כוכבים: רחוקים (איטיים), בינוניים, קרובים (מהירים)
        self.layers = []
        for speed, count, size, bright in [(0.3, 120, 1, 140), (0.8, 60, 1, 200), (1.8, 25, 2, 255)]:
            stars = [[random.uniform(0, WIDTH), random.uniform(0, HEIGHT), random.random() * 6.28]
                     for _ in range(count)]
            self.layers.append((speed, stars, size, bright))

    def update(self, level):
        boost = 1 + (level - 1) * 0.4
        for speed, stars, _, _ in self.layers:
            for star in stars:
                star[1] += speed * boost
                if star[1] > HEIGHT:
                    star[0], star[1] = random.uniform(0, WIDTH), 0

    def draw(self, screen, ticks):
        screen.blit(self.nebula, (0, 0))
        for _, stars, size, bright in self.layers:
            for x, y, phase in stars:
                b = int(bright * (0.7 + 0.3 * math.sin(ticks * 0.004 + phase)))  # נצנוץ
                pygame.draw.circle(screen, (b, b, min(255, b + 20)), (int(x), int(y)), size)


# ===== שחקן: ציור חללית מפורטת =====
class Player:
    WIDTH = 64
    HEIGHT = 76
    SPEED = 6.5

    def __init__(self):
        self.x = WIDTH / 2
        self.y = HEIGHT - 70
        self.tilt = 0
        self.sprites = {"normal": self.build_sprite((70, 160, 255)), "danger": self.build_sprite((255, 70, 50))}
        self.flame_glow = add_glow(26, (255, 140, 40), 0.9)

    @property
    def rect(self):
        r = pygame.Rect(0, 0, 40, 56)
        r.center = (int(self.x), int(self.y))
        return r

    @staticmethod
    def build_sprite(accent):
        w, h = Player.WIDTH, Player.HEIGHT
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        cx = w // 2
        hull, hull_dark, hull_light = (170, 178, 190), (95, 102, 115), (215, 222, 232)

        # כנפיים
        left_wing = [(cx - 8, 30), (2, 58), (4, 64), (cx - 8, 56)]
        right_wing = [(w - x, y) for x, y in left_wing]
        for wing in (left_wing, right_wing):
            pygame.draw.polygon(s, hull_dark, wing)
            pygame.draw.polygon(s, shade(hull_dark, 0.6), wing, 2)
        # פס צבע על הכנפיים
        pygame.draw.line(s, accent, (cx - 10, 40), (6, 59), 3)
        pygame.draw.line(s, accent, (w - (cx - 10), 40), (w - 6, 59), 3)
        # תותחים בקצות הכנפיים
        pygame.draw.rect(s, hull_light, (3, 46, 4, 14), border_radius=2)
        pygame.draw.rect(s, hull_light, (w - 7, 46, 4, 14), border_radius=2)

        # גוף מרכזי
        body = [(cx, 0), (cx + 10, 18), (cx + 12, 58), (cx + 7, 68), (cx - 7, 68), (cx - 12, 58), (cx - 10, 18)]
        pygame.draw.polygon(s, hull, body)
        pygame.draw.polygon(s, hull_light, [(cx, 0), (cx - 10, 18), (cx - 12, 58), (cx - 4, 66), (cx, 66)])  # צד מואר
        pygame.draw.polygon(s, shade(hull, 0.5), body, 2)
        # קווי פאנלים
        pygame.draw.line(s, hull_dark, (cx - 11, 40), (cx + 11, 40), 1)
        pygame.draw.line(s, hull_dark, (cx - 12, 52), (cx + 12, 52), 1)
        pygame.draw.line(s, accent, (cx, 42), (cx, 62), 2)

        # תא טייס (זכוכית)
        pygame.draw.ellipse(s, (20, 40, 80), (cx - 6, 14, 12, 22))
        pygame.draw.ellipse(s, (60, 140, 230), (cx - 5, 15, 10, 19))
        pygame.draw.ellipse(s, (200, 235, 255), (cx - 3, 17, 4, 8))  # השתקפות

        # מנועים
        for ex in (cx - 9, cx + 4):
            pygame.draw.rect(s, (60, 62, 70), (ex, 62, 6, 10), border_radius=2)
            pygame.draw.rect(s, (30, 30, 35), (ex + 1, 68, 4, 4))
        return s

    def move(self, keys):
        dx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= Player.SPEED
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += Player.SPEED
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.y -= Player.SPEED * 0.7
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.y += Player.SPEED * 0.7
        self.x = max(Player.WIDTH / 2, min(WIDTH - Player.WIDTH / 2, self.x + dx))
        self.y = max(HEIGHT * 0.45, min(HEIGHT - Player.HEIGHT / 2, self.y))
        self.tilt += (-dx * 2.2 - self.tilt) * 0.2  # הטיה בזמן תזוזה

    def gun_positions(self):
        return [(self.x - 28, self.y - 10), (self.x + 28, self.y - 10)]

    def draw(self, screen, danger, ticks):
        # להבת מנוע מהבהבת
        for ex in (-6, 7):
            length = random.randint(14, 24)
            fx, fy = int(self.x + ex), int(self.y + Player.HEIGHT / 2 - 2)
            pygame.draw.polygon(screen, (255, 120, 30), [(fx - 4, fy), (fx + 4, fy), (fx, fy + length)])
            pygame.draw.polygon(screen, (255, 240, 160), [(fx - 2, fy), (fx + 2, fy), (fx, fy + length * 0.55)])
        screen.blit(self.flame_glow, (self.x - 26, self.y + Player.HEIGHT / 2 - 18), special_flags=pygame.BLEND_ADD)

        sprite = self.sprites["danger" if danger else "normal"]
        rotated = pygame.transform.rotate(sprite, self.tilt)
        if danger and (ticks // 150) % 2 == 0:  # הבהוב במצב סכנה
            rotated = rotated.copy()
            rotated.fill((90, 0, 0, 0), special_flags=pygame.BLEND_RGBA_ADD)
        screen.blit(rotated, rotated.get_rect(center=(int(self.x), int(self.y))))


# ===== יריית לייזר =====
class Bullet:
    SPEED = 13
    GLOW = None

    def __init__(self, x, y):
        self.x, self.y = x, y
        if Bullet.GLOW is None:
            Bullet.GLOW = add_glow(16, CYAN, 0.8)

    @property
    def rect(self):
        return pygame.Rect(int(self.x) - 2, int(self.y) - 10, 4, 20)

    def update(self):
        self.y -= Bullet.SPEED

    def draw(self, screen):
        screen.blit(Bullet.GLOW, (self.x - 16, self.y - 16), special_flags=pygame.BLEND_ADD)
        pygame.draw.line(screen, CYAN, (self.x, self.y - 10), (self.x, self.y + 10), 4)
        pygame.draw.line(screen, WHITE, (self.x, self.y - 8), (self.x, self.y + 8), 2)


# ===== אסטרואיד: צורה סלעית לא סדירה עם מכתשים, מסתובב =====
class Asteroid:
    def __init__(self, level):
        self.radius = random.randint(18, 42)
        self.x = random.uniform(self.radius, WIDTH - self.radius)
        self.y = -self.radius * 2
        self.speed = random.uniform(1.8, 3.2) + level * 0.8  # מהירות עולה עם השלב
        self.drift = random.uniform(-0.8, 0.8)
        self.angle = random.uniform(0, 360)
        self.spin = random.uniform(-2.5, 2.5)
        self.image = self.build_image(self.radius)

    @staticmethod
    def build_image(radius):
        size = radius * 2 + 6
        s = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size / 2
        base = random.choice([(120, 105, 90), (105, 100, 98), (130, 112, 95), (95, 88, 82)])

        # קו מתאר סלעי
        points = []
        n = random.randint(10, 15)
        for i in range(n):
            a = i / n * math.tau
            r = radius * random.uniform(0.75, 1.0)
            points.append((c + math.cos(a) * r, c + math.sin(a) * r))
        pygame.draw.polygon(s, shade(base, 0.55), points)

        # הצללה: שכבה מוארת שזזה לכיוון האור (למעלה-שמאל)
        lit = [(c + (x - c) * 0.88 - radius * 0.08, c + (y - c) * 0.88 - radius * 0.08) for x, y in points]
        pygame.draw.polygon(s, base, lit)
        highlight = [(c + (x - c) * 0.5 - radius * 0.25, c + (y - c) * 0.5 - radius * 0.25) for x, y in points]
        pygame.draw.polygon(s, shade(base, 1.2), highlight)

        # מכתשים
        for _ in range(random.randint(3, 6)):
            cr = random.randint(max(2, radius // 8), max(3, radius // 4))
            a = random.uniform(0, math.tau)
            d = random.uniform(0, radius * 0.55)
            px, py = c + math.cos(a) * d, c + math.sin(a) * d
            pygame.draw.circle(s, shade(base, 0.6), (px, py), cr)
            pygame.draw.circle(s, shade(base, 1.25), (px + cr * 0.3, py + cr * 0.3), cr, 1)  # שפה מוארת
        pygame.draw.polygon(s, shade(base, 0.4), points, 2)
        return s

    @property
    def rect(self):
        r = int(self.radius * 0.8)
        return pygame.Rect(int(self.x) - r, int(self.y) - r, r * 2, r * 2)

    def update(self):
        self.y += self.speed
        self.x += self.drift
        self.angle += self.spin

    def draw(self, screen):
        rotated = pygame.transform.rotate(self.image, self.angle)
        screen.blit(rotated, rotated.get_rect(center=(int(self.x), int(self.y))))


# ===== ערכת תיקון: קפסולה זוהרת =====
class RepairKit:
    SPEED = 2.5

    def __init__(self):
        self.x = random.uniform(30, WIDTH - 30)
        self.y = -30
        self.glow = add_glow(30, GREEN, 0.7)

    @property
    def rect(self):
        return pygame.Rect(int(self.x) - 14, int(self.y) - 14, 28, 28)

    def update(self):
        self.y += RepairKit.SPEED

    def draw(self, screen, ticks):
        pulse = 0.8 + 0.2 * math.sin(ticks * 0.008)
        g = pygame.transform.smoothscale(self.glow, (int(60 * pulse), int(60 * pulse)))
        screen.blit(g, g.get_rect(center=(self.x, self.y)), special_flags=pygame.BLEND_ADD)
        box = pygame.Rect(0, 0, 26, 26)
        box.center = (int(self.x), int(self.y))
        pygame.draw.rect(screen, (225, 230, 235), box, border_radius=6)
        pygame.draw.rect(screen, (120, 130, 140), box, 2, border_radius=6)
        pygame.draw.rect(screen, GREEN, (box.centerx - 3, box.top + 5, 6, 16))
        pygame.draw.rect(screen, GREEN, (box.left + 5, box.centery - 3, 16, 6))


# ===== חלקיקים: פיצוצים, ניצוצות ועשן =====
class Particle:
    def __init__(self, x, y, color, speed, life, size, gravity=0.0):
        a = random.uniform(0, math.tau)
        v = random.uniform(0.3, 1) * speed
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(a) * v, math.sin(a) * v
        self.color, self.life, self.max_life, self.size, self.gravity = color, life, life, size, gravity

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vx *= 0.96
        self.vy = self.vy * 0.96 + self.gravity
        self.life -= 1

    def draw(self, screen):
        t = self.life / self.max_life
        r = max(1, int(self.size * t))
        color = tuple(int(c * (0.4 + 0.6 * t)) for c in self.color)
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), r)


def explosion(particles, x, y, scale=1.0):
    for _ in range(int(35 * scale)):
        particles.append(Particle(x, y, random.choice([(255, 220, 120), (255, 150, 50), (255, 80, 40)]),
                                  6 * scale, random.randint(20, 40), random.randint(2, 5)))
    for _ in range(int(15 * scale)):
        particles.append(Particle(x, y, (110, 100, 90), 3 * scale, random.randint(30, 50), random.randint(3, 6)))


# ===== המשחק =====
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Spaceship - State Pattern")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas,arial", 20, bold=True)
        self.big_font = pygame.font.SysFont("arial", 64, bold=True)
        self.background = Background()
        self.particles = []
        self.shake = 0

        self.ship = Spaceship()   # ה-Context של ה-State Pattern
        self.reset_level()

    # איפוס המסך לשלב חדש (נקודות הפגיעה נשמרות ב-ship)
    def reset_level(self):
        self.player = Player()
        self.bullets = []
        self.asteroids = []
        self.kits = []
        self.kills = 0
        self.spawn_timer = 0
        self.fire_cooldown = 0
        self.banner_text = f"LEVEL {self.ship.level}"
        self.banner_until = pygame.time.get_ticks() + 1600

    def new_game(self):
        self.ship.new_game()
        self.particles.clear()
        self.reset_level()

    def is_game_over(self):
        return isinstance(self.ship.state, (WinState, LoseState))

    # ----- קלט -----
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_r and self.is_game_over():
                    self.new_game()
        return True

    # ----- עדכון -----
    def update(self):
        self.background.update(self.ship.level)
        for p in self.particles:
            p.update()
        self.particles = [p for p in self.particles if p.life > 0]
        self.shake = max(0, self.shake - 1)

        if self.is_game_over():
            return

        keys = pygame.key.get_pressed()
        self.player.move(keys)

        # ירי (לחיצה ממושכת על רווח) משני התותחים
        self.fire_cooldown -= 1
        if keys[pygame.K_SPACE] and self.fire_cooldown <= 0:
            for gx, gy in self.player.gun_positions():
                self.bullets.append(Bullet(gx, gy))
            self.fire_cooldown = 12

        # עשן מהחללית במצב סכנה
        if isinstance(self.ship.state, DangerState) and random.random() < 0.5:
            self.particles.append(Particle(self.player.x + random.uniform(-10, 10), self.player.y + 10,
                                           (90, 90, 95), 1.2, 35, random.randint(3, 7), gravity=0.08))

        # יצירת אסטרואידים - קצב עולה עם השלב
        self.spawn_timer += 1
        if self.spawn_timer >= max(14, 48 - self.ship.level * 10):
            self.spawn_timer = 0
            self.asteroids.append(Asteroid(self.ship.level))

        # ערכת תיקון מופיעה לפעמים
        if random.random() < 0.0025:
            self.kits.append(RepairKit())

        for obj in self.bullets + self.asteroids + self.kits:
            obj.update()

        self.bullets = [b for b in self.bullets if b.y > -20]
        self.asteroids = [a for a in self.asteroids if a.y < HEIGHT + a.radius * 2]
        self.kits = [k for k in self.kits if k.y < HEIGHT + 30]

        # לייזר פוגע באסטרואיד
        for bullet in self.bullets[:]:
            for asteroid in self.asteroids[:]:
                if bullet.rect.colliderect(asteroid.rect):
                    self.bullets.remove(bullet)
                    self.asteroids.remove(asteroid)
                    explosion(self.particles, asteroid.x, asteroid.y, asteroid.radius / 30)
                    self.kills += 1
                    break

        # אסטרואיד פוגע בחללית -> take_hit (המצב מחליט מה קורה)
        for asteroid in self.asteroids[:]:
            if asteroid.rect.colliderect(self.player.rect):
                self.asteroids.remove(asteroid)
                explosion(self.particles, asteroid.x, asteroid.y, 0.8)
                self.shake = 15
                self.ship.take_hit(HIT_DAMAGE)
                if isinstance(self.ship.state, LoseState):
                    explosion(self.particles, self.player.x, self.player.y, 2.5)

        # איסוף ערכת תיקון -> repair
        for kit in self.kits[:]:
            if kit.rect.colliderect(self.player.rect):
                self.kits.remove(kit)
                for _ in range(25):
                    self.particles.append(Particle(kit.x, kit.y, GREEN, 4, 25, 3))
                self.ship.repair(REPAIR_AMOUNT)

        # סיום שלב -> complete_level (בשלב 3 עוברים ל-WinState)
        if self.kills >= KILLS_PER_LEVEL and not self.is_game_over():
            self.ship.complete_level()
            if not self.is_game_over():
                self.reset_level()

    # ----- ציור -----
    def draw_hud(self):
        panel = pygame.Surface((WIDTH, 78), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 120))
        self.canvas.blit(panel, (0, 0))

        danger = isinstance(self.ship.state, DangerState)
        bar_color = RED if danger else GREEN
        hp_ratio = self.ship.hp / Spaceship.MAX_HP
        pygame.draw.rect(self.canvas, (40, 40, 50), (20, 18, 240, 18), border_radius=9)
        if hp_ratio > 0:
            pygame.draw.rect(self.canvas, bar_color, (20, 18, int(240 * hp_ratio), 18), border_radius=9)
        pygame.draw.rect(self.canvas, (200, 200, 210), (20, 18, 240, 18), 2, border_radius=9)
        self.canvas.blit(self.font.render(f"HULL {self.ship.hp}/{Spaceship.MAX_HP}", True, WHITE), (272, 15))

        state_text = self.font.render(f"STATE: {self.ship.state.name.upper()}", True, bar_color)
        self.canvas.blit(state_text, (20, 46))

        level_text = self.font.render(f"LEVEL {self.ship.level}/{Spaceship.MAX_LEVEL}", True, WHITE)
        self.canvas.blit(level_text, (WIDTH - level_text.get_width() - 20, 15))
        kills_text = self.font.render(f"ASTEROIDS {self.kills}/{KILLS_PER_LEVEL}", True, YELLOW)
        self.canvas.blit(kills_text, (WIDTH - kills_text.get_width() - 20, 46))

    def draw_center(self, text, color, y_offset=0, font=None):
        font = font or self.big_font
        shadow = font.render(text, True, (0, 0, 0))
        surface = font.render(text, True, color)
        pos = surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 + y_offset))
        self.canvas.blit(shadow, pos.move(3, 3))
        self.canvas.blit(surface, pos)

    def draw(self):
        ticks = pygame.time.get_ticks()
        state = self.ship.state
        self.background.draw(self.canvas, ticks)

        for kit in self.kits:
            kit.draw(self.canvas, ticks)
        for asteroid in self.asteroids:
            asteroid.draw(self.canvas)
        for bullet in self.bullets:
            bullet.draw(self.canvas)

        if isinstance(state, (NormalState, DangerState, WinState)):
            self.player.draw(self.canvas, isinstance(state, DangerState), ticks)
        for p in self.particles:
            p.draw(self.canvas)

        self.draw_hud()

        if isinstance(state, DangerState) and (ticks // 300) % 2 == 0:
            self.draw_center("! DANGER !", RED, -HEIGHT // 2 + 110, self.font)

        if isinstance(state, WinState):
            self.draw_center("MISSION COMPLETE", GREEN)
            self.draw_center("Press R for a new game", WHITE, 60, self.font)
        elif isinstance(state, LoseState):
            self.draw_center("GAME OVER", RED)
            self.draw_center("Press R for a new game", WHITE, 60, self.font)
        elif ticks < self.banner_until:
            self.draw_center(self.banner_text, YELLOW)

        # רעידת מסך בפגיעה
        offset = (random.randint(-self.shake, self.shake), random.randint(-self.shake, self.shake)) if self.shake else (0, 0)
        self.screen.fill((0, 0, 0))
        self.screen.blit(self.canvas, offset)
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
