"""
City Taxi - a top-down driving game built on the Facade and Proxy car code.

Driving goes through the Facade (car), and the dispatcher screen
(fuel and location) goes through the Proxy (viewer).
"""
import io
import math
import random
import contextlib

import pygame

from Facade import Facade
from proxy import Proxy


# ---------------- settings ----------------
WIDTH, HEIGHT = 1240, 760
PANEL_W = 310           # info panel on the right
VIEW_W = WIDTH - PANEL_W
MINIMAP = 200
FPS = 60
TICK_MS = 200          # how often car.drive() is called
PX = 12                # pixels per one location unit
GRID = 16              # distance between streets, in location units
ROADS = 4              # streets go from -ROADS to +ROADS
MIN_C, MAX_C = -ROADS * GRID, ROADS * GRID
MARGIN = 6             # city edge beyond the last street, in units
MAX_SPEED = 5
STOP_RANGE = 2         # how close to a spot you must stop, in units

DIRS = {"North": (0, 1), "East": (1, 0), "South": (0, -1), "West": (-1, 0)}
ANGLE = {"North": 0, "West": 90, "South": 180, "East": -90}

# colors
GRASS = (78, 128, 76)
GRASS_DARK = (66, 112, 64)
SIDEWALK = (196, 192, 182)
ASPHALT = (54, 57, 63)
ASPHALT_EDGE = (44, 46, 52)
LINE = (232, 220, 150)
WHITE = (245, 246, 248)
INK = (22, 24, 30)
PANEL = (20, 23, 30)
PANEL_LINE = (52, 58, 72)
MUTED = (150, 158, 175)
YELLOW = (250, 204, 40)
GREEN = (90, 210, 130)
ORANGE = (245, 150, 60)
RED = (235, 85, 85)
BLUE = (90, 160, 250)
ROOFS = [(176, 98, 82), (120, 132, 150), (164, 150, 120), (98, 112, 128),
         (186, 170, 140), (140, 108, 96), (110, 122, 104)]


def run_quietly(func, *args):
    """Runs a function from your code and catches its print() output."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = func(*args)
    lines = [line for line in buffer.getvalue().splitlines() if line.strip()]
    return result, lines


def to_px(x, y):
    """Location units -> pixel on the city map (North is up)."""
    return (x - MIN_C + MARGIN) * PX, (MAX_C + MARGIN - y) * PX


def curb(spot, distance):
    """A point next to the road, on the sidewalk side of a spot."""
    x, y = spot
    if x % GRID == 0:          # vertical street
        return x + distance, y
    return x, y + distance     # horizontal street


def lerp(a, b, t):
    return a + (b - a) * t


def font(size, bold=False):
    return pygame.font.SysFont("segoeui,arial,helvetica", size, bold=bold)


# ---------------- drawing the city (done once) ----------------
def draw_tree(surface, cx, cy, r):
    pygame.draw.circle(surface, (40, 70, 40), (cx + 3, cy + 4), r)
    pygame.draw.circle(surface, (56, 110, 58), (cx, cy), r)
    pygame.draw.circle(surface, (78, 140, 74), (cx - r // 3, cy - r // 3), r // 2)


def draw_building(surface, rect, color):
    shadow = rect.move(6, 6)
    shade = pygame.Surface(shadow.size, pygame.SRCALPHA)
    shade.fill((0, 0, 0, 70))
    surface.blit(shade, shadow.topleft)
    pygame.draw.rect(surface, color, rect, border_radius=3)
    darker = tuple(max(0, c - 28) for c in color)
    pygame.draw.rect(surface, darker, rect, 2, border_radius=3)
    inner = rect.inflate(-rect.w * 0.45, -rect.h * 0.45)
    lighter = tuple(min(255, c + 18) for c in color)
    pygame.draw.rect(surface, lighter, inner, border_radius=2)


def draw_block(surface, rect, rng):
    pygame.draw.rect(surface, SIDEWALK, rect)
    inner = rect.inflate(-14, -14)
    if inner.w < 70 or inner.h < 70:                    # thin strip at the city edge
        pygame.draw.rect(surface, GRASS, inner)
        step = 34
        for tx in range(inner.left + 14, inner.right - 8, step):
            for ty in range(inner.top + 14, inner.bottom - 8, step):
                draw_tree(surface, tx + rng.randint(-4, 4), ty + rng.randint(-4, 4), 10)
        return
    kind = rng.random()
    if kind < 0.18:                                     # park
        pygame.draw.rect(surface, GRASS, inner, border_radius=6)
        pond = pygame.Rect(0, 0, inner.w // 3, inner.h // 4)
        pond.center = (inner.centerx + rng.randint(-15, 15), inner.centery + rng.randint(-15, 15))
        pygame.draw.ellipse(surface, (70, 130, 170), pond)
        for _ in range(9):
            draw_tree(surface, rng.randint(inner.left + 10, inner.right - 10),
                      rng.randint(inner.top + 10, inner.bottom - 10), rng.randint(7, 11))
    elif kind < 0.28:                                   # parking lot
        pygame.draw.rect(surface, (88, 92, 98), inner, border_radius=4)
        for i in range(1, 6):
            x = inner.left + i * inner.w // 6
            pygame.draw.line(surface, (200, 200, 200), (x, inner.top + 6), (x, inner.top + inner.h // 3))
            pygame.draw.line(surface, (200, 200, 200), (x, inner.bottom - 6), (x, inner.bottom - inner.h // 3))
        for _ in range(4):
            col = rng.choice([(200, 60, 60), (60, 90, 200), (230, 230, 230), (40, 40, 40)])
            slot = rng.randint(0, 4)
            x = inner.left + slot * inner.w // 6 + inner.w // 12 + 4
            top = rng.random() < 0.5
            car = pygame.Rect(0, 0, 14, 24)
            car.center = (x, inner.top + inner.h // 6 + 4 if top else inner.bottom - inner.h // 6 - 4)
            pygame.draw.rect(surface, col, car, border_radius=4)
    else:                                               # buildings
        pygame.draw.rect(surface, GRASS_DARK, inner, border_radius=4)
        half_w, half_h = inner.w // 2, inner.h // 2
        for qx in range(2):
            for qy in range(2):
                cell = pygame.Rect(inner.left + qx * half_w, inner.top + qy * half_h, half_w, half_h)
                if rng.random() < 0.85:
                    b = cell.inflate(-rng.randint(10, 22), -rng.randint(10, 22))
                    draw_building(surface, b, rng.choice(ROOFS))
                else:
                    draw_tree(surface, cell.centerx, cell.centery, 10)


def build_city():
    size_units = (MAX_C - MIN_C) + 2 * MARGIN
    surface = pygame.Surface((size_units * PX, size_units * PX))
    surface.fill(GRASS_DARK)
    rng = random.Random(7)
    road_half = int(2.5 * PX)

    # blocks between streets (and around the edge)
    lines = list(range(MIN_C, MAX_C + 1, GRID))
    edges = [MIN_C - MARGIN] + lines + [MAX_C + MARGIN]
    for i in range(len(edges) - 1):
        for j in range(len(edges) - 1):
            x0, _ = to_px(edges[i], 0)
            x1, _ = to_px(edges[i + 1], 0)
            _, y0 = to_px(0, edges[j + 1])
            _, y1 = to_px(0, edges[j])
            rect = pygame.Rect(x0 + road_half, y0 + road_half, x1 - x0 - 2 * road_half, y1 - y0 - 2 * road_half)
            if edges[i] == MIN_C - MARGIN:
                rect.left, rect.width = 0, rect.right
            if edges[i + 1] == MAX_C + MARGIN:
                rect.width = surface.get_width() - rect.left
            if edges[j + 1] == MAX_C + MARGIN:
                rect.top, rect.height = 0, rect.bottom
            if edges[j] == MIN_C - MARGIN:
                rect.height = surface.get_height() - rect.top
            draw_block(surface, rect, rng)

    # roads
    top_px = to_px(0, MAX_C)[1] - road_half
    bottom_px = to_px(0, MIN_C)[1] + road_half
    left_px = to_px(MIN_C, 0)[0] - road_half
    right_px = to_px(MAX_C, 0)[0] + road_half
    for c in lines:
        x, _ = to_px(c, 0)
        pygame.draw.rect(surface, ASPHALT, (x - road_half, top_px, road_half * 2, bottom_px - top_px))
        _, y = to_px(0, c)
        pygame.draw.rect(surface, ASPHALT, (left_px, y - road_half, right_px - left_px, road_half * 2))
    for c in lines:
        x, _ = to_px(c, 0)
        _, y = to_px(0, c)
        pygame.draw.line(surface, ASPHALT_EDGE, (x - road_half, top_px), (x - road_half, bottom_px), 2)
        pygame.draw.line(surface, ASPHALT_EDGE, (x + road_half, top_px), (x + road_half, bottom_px), 2)
        pygame.draw.line(surface, ASPHALT_EDGE, (left_px, y - road_half), (right_px, y - road_half), 2)
        pygame.draw.line(surface, ASPHALT_EDGE, (left_px, y + road_half), (right_px, y + road_half), 2)

    # dashed center lines (skipping intersections)
    for c in lines:
        for start in lines[:-1]:
            for k in range(4, GRID - 3, 2):
                a = to_px(c, start + k)
                b = to_px(c, start + k + 1)
                pygame.draw.line(surface, LINE, a, b, 2)
                a = to_px(start + k, c)
                b = to_px(start + k + 1, c)
                pygame.draw.line(surface, LINE, a, b, 2)

    # crosswalks
    for cx in lines:
        for cy in lines:
            x, y = to_px(cx, cy)
            for side in (-1, 1):
                for s in range(-road_half + 6, road_half - 4, 8):
                    pygame.draw.rect(surface, (210, 210, 210), (x + s, y + side * (road_half + 4) - 3, 5, 7))
                    pygame.draw.rect(surface, (210, 210, 210), (x + side * (road_half + 4) - 3, y + s, 7, 5))
    return surface


def make_taxi():
    w, h = 22, 38
    image = pygame.Surface((w + 6, h + 6), pygame.SRCALPHA)
    pygame.draw.rect(image, (0, 0, 0, 80), (5, 6, w, h), border_radius=7)          # shadow
    body = pygame.Rect(2, 2, w, h)
    pygame.draw.rect(image, YELLOW, body, border_radius=7)
    pygame.draw.rect(image, (200, 150, 20), body, 2, border_radius=7)
    pygame.draw.rect(image, (40, 60, 80), (5, 9, w - 6, 8), border_radius=3)      # windshield
    pygame.draw.rect(image, (40, 60, 80), (5, h - 8, w - 6, 6), border_radius=3)  # rear window
    pygame.draw.rect(image, WHITE, (8, 19, w - 12, 6), border_radius=2)           # taxi sign
    pygame.draw.rect(image, (255, 250, 200), (4, 2, 5, 3))                         # headlights
    pygame.draw.rect(image, (255, 250, 200), (w - 5, 2, 5, 3))
    pygame.draw.rect(image, (220, 50, 50), (4, h - 1, 5, 3))                       # taillights
    pygame.draw.rect(image, (220, 50, 50), (w - 5, h - 1, 5, 3))
    return image


# ---------------- the game ----------------
class Game:
    def __init__(self):
        pygame.init()
        pygame.key.set_repeat(220, 90)
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("City Taxi")
        self.clock = pygame.time.Clock()
        self.f_tiny = font(13)
        self.f_small = font(15)
        self.f_mono = pygame.font.SysFont("consolas,menlo,dejavusansmono,couriernew", 14)
        self.f_mid = font(19, bold=True)
        self.f_big = font(34, bold=True)
        self.f_huge = font(52, bold=True)
        self.city = build_city()
        self.taxi = make_taxi()
        self.minimap = self.make_minimap()
        self.gas_stations = [(8, 16), (-56, 0), (40, 32), (8, -48), (-24, -32), (48, -8)]
        self.reset()

    # ---------- setup ----------
    def reset(self):
        (self.car, _) = run_quietly(Facade)
        (self.viewer, _) = run_quietly(Proxy, self.car)
        self.money = 0.0
        self.trips = 0
        self.pending_turn = None
        self.show_keys = getattr(self, "show_keys", True)
        self.messages = []
        self.game_over = False
        self.prev_pos = (0, 0)
        self.cur_pos = (0, 0)
        self.last_tick = pygame.time.get_ticks()
        self.visual_angle = ANGLE["North"]
        self.lane = [0.0, 0.0]
        self.passenger = None
        self.destination = None
        self.fare = 0
        self.new_passenger()

    def random_spot(self, avoid=None):
        lines = list(range(MIN_C, MAX_C + 1, GRID))
        while True:
            fixed = random.choice(lines)
            start = random.choice(lines[:-1])
            along = start + random.randint(4, GRID - 4)
            spot = (fixed, along) if random.random() < 0.5 else (along, fixed)
            if avoid and abs(spot[0] - avoid[0]) + abs(spot[1] - avoid[1]) < 40:
                continue
            if spot in self.gas_stations:
                continue
            return spot

    def new_passenger(self):
        x, y = self.viewer_location()
        self.passenger = self.random_spot(avoid=(x, y))
        self.destination = None

    def say(self, text):
        self.messages.append([text, pygame.time.get_ticks()])
        self.messages = self.messages[-4:]

    def call(self, func, *args):
        """Every action goes through the Facade; its prints become on-screen messages."""
        result, lines = run_quietly(func, *args)
        for line in lines:
            self.say(line)
        return result

    # ---------- what the Proxy (dispatcher) sees ----------
    def viewer_fuel(self):
        return run_quietly(self.viewer.show_fuel_status)[0]

    def viewer_location(self):
        return run_quietly(self.viewer.show_location)[0]

    # ---------- input ----------
    def handle_key(self, key):
        if key == pygame.K_h:
            self.show_keys = not self.show_keys
            return
        if self.game_over:
            if key == pygame.K_r:
                self.reset()
            return
        engine = self.car.engine
        if key == pygame.K_SPACE:
            if not engine.is_driving:
                self.call(self.car.start_driving)
        elif key == pygame.K_s:
            if engine.is_driving:
                self.call(self.car.stop_driving)
        elif key == pygame.K_UP:
            if not engine.is_driving:
                self.say("Start the engine first (SPACE)")
            elif engine.speed < MAX_SPEED:
                self.call(self.car.increase_speed)
        elif key == pygame.K_DOWN:
            self.call(self.car.decrease_speed)
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            turn = "left" if key == pygame.K_LEFT else "right"
            x, y = self.viewer_location()
            if x % GRID == 0 and y % GRID == 0 and engine.speed == 0:
                self.do_turn(turn)
            else:
                self.pending_turn = None if self.pending_turn == turn else turn
        elif key == pygame.K_f:
            self.refuel()

    def do_turn(self, turn):
        self.call(self.car.turn_left if turn == "left" else self.car.turn_right)

    def refuel(self):
        x, y = self.viewer_location()
        engine = self.car.engine
        near = [g for g in self.gas_stations if self.close_to(g, x, y)]
        if not near:
            self.say("No gas station here - find a red GAS sign")
            return
        if engine.speed > 0:
            self.say("Stop the taxi to refuel")
            return
        tank = self.car.status
        liters = tank.full_tank - tank.fuel_status
        if liters <= 0.01:
            self.say("The tank is already full")
            return
        tank.fuel_status = tank.full_tank
        self.say(f"Tank filled: +{liters:.1f} L")
        self.call(self.viewer.show_fuel_status)

    # ---------- movement ----------
    @staticmethod
    def outside(x, y):
        return not (MIN_C <= x <= MAX_C and MIN_C <= y <= MAX_C)

    @staticmethod
    def close_to(spot, x, y):
        return (spot[0] == x and abs(spot[1] - y) <= STOP_RANGE) or \
               (spot[1] == y and abs(spot[0] - x) <= STOP_RANGE)

    def drive_exactly(self, distance):
        """Drives a shorter distance this tick, by lowering the speed for one drive() call."""
        engine = self.car.engine
        real_speed = engine.speed
        engine.speed = distance
        self.call(self.car.drive)
        engine.speed = real_speed

    def brake_to_zero(self):
        while self.car.engine.speed > 0:
            self.call(self.car.decrease_speed)

    def tick(self):
        engine = self.car.engine
        x, y = self.viewer_location()
        self.prev_pos = (x, y)
        if engine.speed == 0:
            self.cur_pos = (x, y)
            return

        at_crossing = x % GRID == 0 and y % GRID == 0
        if at_crossing and self.pending_turn:
            self.do_turn(self.pending_turn)
            self.pending_turn = None

        dx, dy = DIRS[engine.way_of_driving]
        if at_crossing and self.outside(x + dx * GRID, y + dy * GRID):
            self.brake_to_zero()
            self.say("End of the city - turn left or right")
            self.cur_pos = (x, y)
            return

        along = x if dx else y
        sign = dx or dy
        rest = along % GRID
        if sign > 0:
            to_next = GRID - rest if rest else GRID
        else:
            to_next = rest if rest else GRID
        next_x, next_y = x + dx * to_next, y + dy * to_next
        edge_ahead = self.outside(next_x + dx * GRID, next_y + dy * GRID)

        if to_next <= engine.speed and (self.pending_turn or edge_ahead):
            self.drive_exactly(to_next)
            if self.pending_turn:
                self.do_turn(self.pending_turn)
                self.pending_turn = None
            else:
                self.brake_to_zero()
                self.say("End of the city - turn left or right")
        else:
            self.call(self.car.drive)

        self.cur_pos = self.viewer_location()

    # ---------- game rules ----------
    def update(self):
        if self.game_over:
            return
        now = pygame.time.get_ticks()
        if now - self.last_tick >= TICK_MS:
            self.last_tick = now
            self.tick()

        x, y = self.viewer_location()
        stopped = self.car.engine.speed == 0

        if stopped and self.passenger and self.close_to(self.passenger, x, y):
            self.destination = self.random_spot(avoid=self.passenger)
            distance = abs(self.destination[0] - x) + abs(self.destination[1] - y)
            self.fare = 4 + distance * 0.3
            self.passenger = None
            self.say(f"Passenger picked up! Fare: ${self.fare:.2f}")

        if stopped and self.destination and self.close_to(self.destination, x, y):
            self.money += self.fare
            self.trips += 1
            self.say(f"Passenger dropped off. +${self.fare:.2f}")
            self.new_passenger()

        if self.viewer_fuel() <= 0:
            self.call(self.car.stop_driving)
            self.game_over = True

    # ---------------- drawing ----------------
    def make_minimap(self):
        size = MINIMAP
        surface = pygame.Surface((size, size), pygame.SRCALPHA)
        surface.fill((30, 34, 44))
        scale = size / ((MAX_C - MIN_C) + 2 * MARGIN)
        for c in range(MIN_C, MAX_C + 1, GRID):
            p = int((c - MIN_C + MARGIN) * scale)
            pygame.draw.line(surface, (78, 84, 100), (p, 0), (p, size), 3)
            pygame.draw.line(surface, (78, 84, 100), (0, p), (size, p), 3)
        return surface

    def minimap_point(self, x, y, origin):
        scale = MINIMAP / ((MAX_C - MIN_C) + 2 * MARGIN)
        return (origin[0] + int((x - MIN_C + MARGIN) * scale),
                origin[1] + int((MAX_C + MARGIN - y) * scale))

    def draw_marker(self, pos, color, label, cam):
        px, py = to_px(*pos)
        sx, sy = px - cam[0], py - cam[1]
        pulse = 4 * math.sin(pygame.time.get_ticks() / 180)
        ring = pygame.Surface((80, 80), pygame.SRCALPHA)
        pygame.draw.circle(ring, (*color, 70), (40, 40), int(30 + pulse))
        pygame.draw.circle(ring, (*color, 220), (40, 40), int(30 + pulse), 3)
        self.screen.blit(ring, (sx - 40, sy - 40))
        tag = self.f_small.render(label, True, INK)
        box = tag.get_rect(midbottom=(sx, sy - 34)).inflate(12, 6)
        pygame.draw.rect(self.screen, color, box, border_radius=6)
        self.screen.blit(tag, tag.get_rect(center=box.center))

    def draw_person(self, pos, cam):
        px, py = to_px(*curb(pos, 3.3))
        x, y = px - cam[0], py - cam[1]
        bob = 2 * math.sin(pygame.time.get_ticks() / 150)
        pygame.draw.circle(self.screen, (60, 90, 200), (x, int(y + bob)), 8)
        pygame.draw.circle(self.screen, (240, 200, 170), (x, int(y - 10 + bob)), 6)

    def draw_gas(self, pos, cam):
        bx, by = to_px(*curb(pos, 5.2))
        x, y = bx - cam[0], by - cam[1]
        lot = pygame.Rect(0, 0, 96, 58)
        lot.center = (x, y)
        pygame.draw.rect(self.screen, (110, 114, 120), lot, border_radius=6)
        canopy = lot.inflate(-14, -18)
        shadow = pygame.Surface(canopy.size, pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 80))
        self.screen.blit(shadow, canopy.move(5, 5).topleft)
        pygame.draw.rect(self.screen, (225, 60, 55), canopy, border_radius=5)
        pygame.draw.rect(self.screen, WHITE, canopy, 2, border_radius=5)
        text = self.f_small.render("GAS  [F]", True, WHITE)
        self.screen.blit(text, text.get_rect(center=canopy.center))
        rx, ry = to_px(*pos)
        ring = pygame.Surface((60, 60), pygame.SRCALPHA)
        pygame.draw.circle(ring, (225, 60, 55, 60), (30, 30), 24)
        pygame.draw.circle(ring, (225, 60, 55, 200), (30, 30), 24, 2)
        self.screen.blit(ring, (rx - cam[0] - 30, ry - cam[1] - 30))

    def card(self, rect, alpha=190):
        shade = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(shade, (14, 16, 22, alpha), shade.get_rect(), border_radius=10)
        self.screen.blit(shade, rect.topleft)

    def draw_world(self, rx, ry):
        px, py = to_px(rx, ry)
        cam_x = max(0, min(self.city.get_width() - VIEW_W, px - VIEW_W / 2))
        cam_y = max(0, min(self.city.get_height() - HEIGHT, py - HEIGHT / 2))
        cam = (int(cam_x), int(cam_y))
        self.screen.fill(GRASS_DARK)
        self.screen.blit(self.city, (-cam[0], -cam[1]))

        for station in self.gas_stations:
            self.draw_gas(station, cam)
        if self.passenger:
            self.draw_marker(self.passenger, GREEN, "Pick up", cam)
            self.draw_person(self.passenger, cam)
        if self.destination:
            self.draw_marker(self.destination, BLUE, "Drop off", cam)

        # taxi, slightly to the right lane
        heading = self.car.engine.way_of_driving
        dx, dy = DIRS[heading]
        target_lane = (dy * 1.2, -dx * 1.2)
        self.lane[0] = lerp(self.lane[0], target_lane[0], 0.2)
        self.lane[1] = lerp(self.lane[1], target_lane[1], 0.2)
        target = ANGLE[heading]
        diff = (target - self.visual_angle + 180) % 360 - 180
        self.visual_angle += diff * 0.25
        image = pygame.transform.rotate(self.taxi, self.visual_angle)
        tx, ty = to_px(rx + self.lane[0], ry + self.lane[1])
        self.screen.blit(image, image.get_rect(center=(tx - cam[0], ty - cam[1])))

        # blinker
        if self.pending_turn and (pygame.time.get_ticks() // 300) % 2 == 0:
            side = (-dy, dx) if self.pending_turn == "left" else (dy, -dx)
            bx, by = to_px(rx + self.lane[0] + side[0] * 0.9 + dx * 1.4,
                           ry + self.lane[1] + side[1] * 0.9 + dy * 1.4)
            pygame.draw.circle(self.screen, ORANGE, (int(bx - cam[0]), int(by - cam[1])), 5)

        # hint above the taxi
        hint = self.current_hint()
        if hint:
            label = self.f_mid.render(hint, True, INK)
            box = label.get_rect(midbottom=(tx - cam[0], ty - cam[1] - 34)).inflate(18, 8)
            pygame.draw.rect(self.screen, YELLOW, box, border_radius=8)
            self.screen.blit(label, label.get_rect(center=box.center))

    def current_hint(self):
        x, y = self.viewer_location()
        engine = self.car.engine
        if self.game_over:
            return None
        if not engine.is_driving:
            return "Press SPACE to start the engine"
        near_gas = any(self.close_to(g, x, y) for g in self.gas_stations)
        if near_gas:
            return "Press F to fill the tank" if engine.speed == 0 else "Stop here to refuel"
        if self.passenger and self.close_to(self.passenger, x, y) and engine.speed > 0:
            return "Stop here to pick up"
        if self.destination and self.close_to(self.destination, x, y) and engine.speed > 0:
            return "Stop here to drop off"
        return None

    def draw_top_card(self):
        rect = pygame.Rect(14, 14, 330, 70)
        self.card(rect)
        money = self.f_big.render(f"${self.money:.2f}", True, YELLOW)
        self.screen.blit(money, (rect.left + 14, rect.top + 6))
        trips = self.f_small.render(f"Trips: {self.trips}", True, MUTED)
        self.screen.blit(trips, (rect.right - trips.get_width() - 14, rect.top + 14))
        job = "Go to the GREEN marker (passenger)" if self.passenger else "Go to the BLUE marker (drop off)"
        self.screen.blit(self.f_small.render(job, True, WHITE), (rect.left + 14, rect.top + 46))

    def draw_legend(self):
        keys = [
            ("SPACE", "Start the engine"),
            ("S", "Stop the engine"),
            ("UP", "Gas (+1 speed)"),
            ("DOWN", "Brake (-1 speed)"),
            ("LEFT", "Turn left at next crossing"),
            ("RIGHT", "Turn right at next crossing"),
            ("F", "Fill the tank (at a GAS station)"),
            ("H", "Hide / show this legend"),
            ("R", "Play again (after game over)"),
            ("ESC", "Quit"),
        ]
        if not self.show_keys:
            rect = pygame.Rect(14, HEIGHT - 44, 150, 30)
            self.card(rect)
            self.screen.blit(self.f_small.render("H = show keys", True, WHITE), (rect.left + 12, rect.top + 5))
            return
        row = 24
        rect = pygame.Rect(14, HEIGHT - 20 - 34 - row * len(keys), 330, 34 + row * len(keys) + 6)
        self.card(rect, 205)
        self.screen.blit(self.f_mid.render("KEYS", True, WHITE), (rect.left + 14, rect.top + 8))
        for i, (key, action) in enumerate(keys):
            y = rect.top + 38 + i * row
            cap = self.f_small.render(key, True, INK)
            box = pygame.Rect(rect.left + 14, y, 64, 20)
            pygame.draw.rect(self.screen, (225, 228, 235), box, border_radius=5)
            self.screen.blit(cap, cap.get_rect(center=box.center))
            self.screen.blit(self.f_small.render(action, True, WHITE), (rect.left + 90, y))

    def draw_messages(self):
        now = pygame.time.get_ticks()
        shown = [m for m in self.messages if now - m[1] < 4000]
        for i, (text, born) in enumerate(reversed(shown)):
            alpha = max(0, min(255, int(255 * (4000 - (now - born)) / 1000)))
            label = self.f_mid.render(text, True, WHITE)
            box = label.get_rect(midtop=(VIEW_W // 2 + 90, 18 + i * 38)).inflate(24, 12)
            card = pygame.Surface(box.size, pygame.SRCALPHA)
            card.fill((15, 17, 22, min(200, alpha)))
            self.screen.blit(card, box.topleft)
            label.set_alpha(alpha)
            self.screen.blit(label, label.get_rect(center=box.center))

    def section(self, title, y, subtitle=None):
        left = VIEW_W + 18
        self.screen.blit(self.f_mid.render(title, True, WHITE), (left, y))
        if subtitle:
            sub = self.f_tiny.render(subtitle, True, MUTED)
            self.screen.blit(sub, (WIDTH - sub.get_width() - 18, y + 5))
        pygame.draw.line(self.screen, PANEL_LINE, (left, y + 28), (WIDTH - 18, y + 28), 1)
        return y + 36

    def console_lines(self, lines, y, color=GREEN):
        """Shows the exact text your code printed, wrapped to fit the panel."""
        left = VIEW_W + 18
        max_w = PANEL_W - 36
        for line in lines:
            words = ("> " + line).split(" ")
            row = ""
            for word in words:
                test = (row + " " + word).strip() if row else word
                if self.f_mono.size(test)[0] > max_w and row:
                    self.screen.blit(self.f_mono.render(row, True, color), (left, y))
                    y += 18
                    row = "  " + word
                else:
                    row = test if not row.startswith("  ") or row.strip() else row + word
            self.screen.blit(self.f_mono.render(row, True, color), (left, y))
            y += 20
        return y

    def draw_panel(self, fuel, x, y):
        left = VIEW_W + 18
        pygame.draw.rect(self.screen, PANEL, (VIEW_W, 0, PANEL_W, HEIGHT))
        pygame.draw.line(self.screen, PANEL_LINE, (VIEW_W, 0), (VIEW_W, HEIGHT), 2)
        engine = self.car.engine
        tank = self.car.status

        # ----- dispatcher: only what the Proxy gives -----
        top = self.section("DISPATCHER", 14, "via Proxy")
        origin = (left + (PANEL_W - 36 - MINIMAP) // 2, top)
        self.screen.blit(self.minimap, origin)
        for station in self.gas_stations:
            pygame.draw.circle(self.screen, RED, self.minimap_point(*station, origin), 4)
        if self.passenger:
            pygame.draw.circle(self.screen, GREEN, self.minimap_point(*self.passenger, origin), 5)
        if self.destination:
            pygame.draw.circle(self.screen, BLUE, self.minimap_point(*self.destination, origin), 5)
        dot = self.minimap_point(x, y, origin)
        pygame.draw.circle(self.screen, YELLOW, dot, 5)
        pygame.draw.circle(self.screen, INK, dot, 5, 1)
        top += MINIMAP + 10

        ratio = max(0.0, min(1.0, fuel / tank.full_tank))
        color = GREEN if fuel >= 10 else ORANGE if fuel >= 4 else RED
        pygame.draw.rect(self.screen, (40, 45, 56), (left, top, PANEL_W - 36, 14), border_radius=7)
        pygame.draw.rect(self.screen, color, (left, top, max(8, int((PANEL_W - 36) * ratio)), 14), border_radius=7)
        top += 22
        proxy_lines = run_quietly(self.viewer.show_fuel_status)[1] + run_quietly(self.viewer.show_location)[1]
        top = self.console_lines(proxy_lines, top) + 12

        # ----- trip computer: your Fuel_Status code -----
        top = self.section("TRIP COMPUTER", top, "Fuel_Status")
        fuel_lines = run_quietly(tank.kilometer_drove)[1] + run_quietly(tank.show_range)[1]
        warn = [l for l in fuel_lines if "fill" in l]
        normal = [l for l in fuel_lines if "fill" not in l]
        top = self.console_lines(normal, top)
        top = self.console_lines(warn, top, RED if fuel < 3 else ORANGE)
        odometer = tank.start_kilometer_drive + tank.kilometer_drove_overall
        info = [f"Odometer: {round(odometer, 1)} KM",
                f"Consumption: {tank.liter_per_kilometer} L per KM",
                f"Last drive used: {round(tank.fuel_spend, 2)} L",
                f"Tank size: {tank.full_tank} L"]
        for line in info:
            self.screen.blit(self.f_small.render(line, True, MUTED), (left, top))
            top += 20
        top += 12

        # ----- engine: your Driving code -----
        top = self.section("ENGINE", top, "Driving")
        state = "ON" if engine.is_driving else "OFF"
        rows = [("Engine", state, GREEN if engine.is_driving else RED),
                ("Speed", f"{engine.speed} / {MAX_SPEED}", WHITE),
                ("Heading", engine.way_of_driving, WHITE),
                ("Next turn", self.pending_turn or "-", ORANGE if self.pending_turn else MUTED)]
        for name, value, col in rows:
            self.screen.blit(self.f_small.render(name, True, MUTED), (left, top))
            text = self.f_small.render(value, True, col)
            self.screen.blit(text, (WIDTH - 18 - text.get_width(), top))
            top += 21

    def draw_game_over(self):
        shade = pygame.Surface((VIEW_W, HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 170))
        self.screen.blit(shade, (0, 0))
        cx = VIEW_W // 2
        title = self.f_huge.render("Out of fuel!", True, WHITE)
        self.screen.blit(title, title.get_rect(center=(cx, HEIGHT // 2 - 50)))
        sub = self.f_mid.render(f"Trips: {self.trips}     Money: ${self.money:.2f}", True, YELLOW)
        self.screen.blit(sub, sub.get_rect(center=(cx, HEIGHT // 2 + 10)))
        again = self.f_small.render("Press R to play again", True, MUTED)
        self.screen.blit(again, again.get_rect(center=(cx, HEIGHT // 2 + 48)))

    def draw(self):
        fuel = self.viewer_fuel()
        x, y = self.viewer_location()
        t = min(1.0, (pygame.time.get_ticks() - self.last_tick) / TICK_MS)
        rx = lerp(self.prev_pos[0], self.cur_pos[0], t)
        ry = lerp(self.prev_pos[1], self.cur_pos[1], t)
        self.draw_world(rx, ry)
        self.draw_top_card()
        self.draw_messages()
        self.draw_legend()
        if self.game_over:
            self.draw_game_over()
        self.draw_panel(fuel, x, y)
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    else:
                        self.handle_key(event.key)
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()


if __name__ == "__main__":
    Game().run()
