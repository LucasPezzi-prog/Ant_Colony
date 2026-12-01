
import csv
import math
import random
from datetime import datetime
from pathlib import Path

import pygame

# Settings
WIDTH, HEIGHT = 1200, 800
PANEL = 240
ANT_RADIUS = 4
HOLE_RADIUS = 15
FOOD_RADIUS = 13
FOOD_PER_PILE = 200
SPAWN_TIME = 0.7
FOOD_SIGHT = 100
TRAIL_SIZE = 20
TRAIL_FADE = 0.9985

ant_limit = 50
ant_speed = 1.2
use_trails = True

DATA_FILE = Path(__file__).parent / "data" / "ant_data.csv"
session = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
seed = random.randrange(1_000_000)
run = 0


def food_left():
    return sum(item["amount"] for item in food)


def save_data():
    new_file = not DATA_FILE.exists() or DATA_FILE.stat().st_size == 0
    with DATA_FILE.open("a", newline="") as file:
        writer = csv.writer(file)
        if new_file:
            writer.writerow(["run", "map_seed", "seconds", "ants", "ant_limit",
                             "speed", "pheromones", "delivered", "food_remaining"])
        writer.writerow([f"{session}_{run}", seed, round(seconds, 1),
                         sum(not a.home for a in ants), ant_limit, ant_speed,
                         use_trails, delivered, food_left()])


def reset(new_map=False):
    global seed, run, holes, food, trails, ants
    global delivered, seconds, last_spawn, last_save, paused, finished

    if run:
        save_data()
    if new_map:
        seed = random.randrange(1_000_000)
    random.seed(seed)

    # Six locations, each at least 230 pixels apart
    places = []
    while len(places) < 6:
        point = (random.randint(80, WIDTH - 80),
                 random.randint(80, HEIGHT - 80))
        if all(math.dist(point, p) > 230 for p in places):
            places.append(point)

    holes = places[:3]
    food = [{"x": x, "y": y, "amount": FOOD_PER_PILE}
            for x, y in places[3:]]
    trails = {}  # (grid x, grid y): [strength, direction, food index]
    ants = []
    delivered = 0
    seconds = last_spawn = last_save = 0
    paused = finished = False
    run += 1
    save_data()


class Ant:
    def __init__(self, x, y):
        self.x = self.home_x = x
        self.y = self.home_y = y
        self.angle = random.uniform(0, 2 * math.pi)
        self.carrying = False
        self.food_index = None
        self.home = False

    def move(self, no_food):
        if self.home:
            return 0

        if self.carrying or no_food:
            self.angle = math.atan2(self.home_y - self.y, self.home_x - self.x)
        else:
            # Look for food within sight
            nearest = None
            distance = FOOD_SIGHT
            for item in food:
                d = math.hypot(item["x"] - self.x, item["y"] - self.y)
                if item["amount"] > 0 and d < distance:
                    nearest, distance = item, d

            if nearest:
                self.angle = math.atan2(nearest["y"] - self.y,
                                        nearest["x"] - self.x)
            else:
                # Check invisible trails ahead, left and right
                strongest = 0
                if use_trails:
                    for turn in (-0.7, 0, 0.7):
                        direction = self.angle + turn
                        x = self.x + math.cos(direction) * 30
                        y = self.y + math.sin(direction) * 30
                        square = (int(x // TRAIL_SIZE), int(y // TRAIL_SIZE))
                        strength, heading, index = trails.get(square, (0, 0, 0))
                        if food[index]["amount"] > 0 and strength > strongest:
                            strongest = strength
                            best_heading = heading
                if strongest > 0.1:
                    self.angle = best_heading
                elif random.random() < 0.04:
                    self.angle += random.uniform(-0.6, 0.6)

        # Turn away from the nearest ant in front
        if not no_food:
            nearest_distance = 22
            turn = 0
            for other in ants:
                if other is self or other.home:
                    continue
                dx, dy = other.x - self.x, other.y - self.y
                d = math.hypot(dx, dy)
                ahead = dx * math.cos(self.angle) + dy * math.sin(self.angle)
                if 0 < d < nearest_distance and ahead > 0:
                    nearest_distance = d
                    side = math.cos(self.angle) * dy - math.sin(self.angle) * dx
                    turn = -0.85 if side >= 0 else 0.85
            self.angle += turn

        self.x += math.cos(self.angle) * ant_speed
        self.y += math.sin(self.angle) * ant_speed

        # Bounce off map edges
        if self.x < ANT_RADIUS or self.x > WIDTH - ANT_RADIUS:
            self.angle = math.pi - self.angle
            self.x = max(ANT_RADIUS, min(self.x, WIDTH - ANT_RADIUS))
        if self.y < ANT_RADIUS or self.y > HEIGHT - ANT_RADIUS:
            self.angle = -self.angle
            self.y = max(ANT_RADIUS, min(self.y, HEIGHT - ANT_RADIUS))

        distance_home = math.hypot(self.x - self.home_x, self.y - self.home_y)

        if self.carrying:
            # Coat the trail while the food pile still has food
            target = food[self.food_index]
            if use_trails and target["amount"] > 0:
                square = (int(self.x // TRAIL_SIZE), int(self.y // TRAIL_SIZE))
                direction = math.atan2(target["y"] - self.y,
                                        target["x"] - self.x)
                strength = trails.get(square, [0, 0, 0])[0]
                trails[square] = [min(4, strength + 0.1),
                                  direction, self.food_index]

            if distance_home < HOLE_RADIUS:
                self.carrying = False
                if no_food:
                    self.home = True
                else:
                    self.angle += math.pi
                return 1

        elif no_food:
            if distance_home < HOLE_RADIUS:
                self.home = True

        else:
            # Pick up one unit of food
            for i, item in enumerate(food):
                d = math.hypot(item["x"] - self.x, item["y"] - self.y)
                if item["amount"] > 0 and d < FOOD_RADIUS + ANT_RADIUS + 2:
                    item["amount"] -= 1
                    self.food_index = i
                    self.carrying = True
                    self.angle += math.pi
                    break

        return 0

    def draw(self):
        if self.home:
            return
        body = (int(self.x), int(self.y))
        head = (int(self.x + math.cos(self.angle) * 6),
                int(self.y + math.sin(self.angle) * 6))
        pygame.draw.circle(screen, (130, 70, 30), body, ANT_RADIUS)
        pygame.draw.circle(screen, (65, 35, 20), head, 2)
        if self.carrying:
            pygame.draw.circle(screen, (50, 180, 65), head, 3)


def separate_ants(a, b):
    if a.home or b.home:
        return
    dx, dy = b.x - a.x, b.y - a.y
    d = math.hypot(dx, dy)
    if d == 0:
        dx, dy, d = 1, 0, 1
    if d < 2 * ANT_RADIUS:
        overlap = (2 * ANT_RADIUS - d) / (2 * d)
        a.x -= dx * overlap
        a.y -= dy * overlap
        b.x += dx * overlap
        b.y += dy * overlap


def draw_screen():
    screen.fill("white")
    for x in range(0, WIDTH, 50):
        pygame.draw.line(screen, (225, 225, 225), (x, 0), (x, HEIGHT))
    for y in range(0, HEIGHT, 50):
        pygame.draw.line(screen, (225, 225, 225), (0, y), (WIDTH, y))
    for x, y in holes:
        pygame.draw.circle(screen, (165, 110, 65), (x, y), HOLE_RADIUS)
        pygame.draw.circle(screen, (65, 35, 20), (x, y), 10)
    for item in food:
        if item["amount"]:
            pygame.draw.circle(screen, (50, 180, 65),
                               (item["x"], item["y"]), FOOD_RADIUS)
    for ant in ants:
        ant.draw()

    # Control panel
    pygame.draw.rect(screen, (32, 40, 52), (WIDTH, 0, PANEL, HEIGHT))
    x = WIDTH + 20
    info = ["ANT COLONY", f"Ants: {sum(not a.home for a in ants)} / {ant_limit}",
            f"Delivered: {delivered}", f"Food left: {food_left()}",
            f"Time: {seconds:.0f} s", f"Run: {run}",
            f"Status: {'Complete' if finished else 'Paused' if paused else 'Running'}"]
    for i, line in enumerate(info):
        text_font = title_font if i == 0 else font
        screen.blit(text_font.render(line, True, "white"), (x, 25 + i * 35))

    screen.blit(font.render(f"Ant limit: {ant_limit}", True, "white"), (x, 300))
    screen.blit(font.render(f"Speed: {ant_speed:.1f}", True, "white"), (x, 390))
    labels = ["- 10", "+ 10", "- 0.2", "+ 0.2",
              f"Pheromones: {'ON' if use_trails else 'OFF'}",
              "Resume" if paused else "Pause", "Reset (same map)", "New random map"]
    for button, label in zip(buttons.values(), labels):
        pygame.draw.rect(screen, (69, 88, 109), button, border_radius=6)
        text = font.render(label, True, "white")
        screen.blit(text, text.get_rect(center=button.center))

    for i, line in enumerate(["CSV records every 5 seconds",
                              "Reset/toggle starts a new run", "File: ant_data.csv"]):
        screen.blit(small_font.render(line, True, (200, 210, 220)),
                    (x, HEIGHT - 70 + i * 22))

    if finished:
        box = pygame.Rect(WIDTH // 2 - 240, HEIGHT // 2 - 55, 480, 110)
        pygame.draw.rect(screen, (32, 40, 52), box, border_radius=12)
        title = title_font.render("RUN COMPLETE", True, "white")
        result = font.render(f"All ants home | {delivered} food delivered", True, "white")
        screen.blit(title, title.get_rect(center=(box.centerx, box.centery - 18)))
        screen.blit(result, result.get_rect(center=(box.centerx, box.centery + 20)))


pygame.init()
screen = pygame.display.set_mode((WIDTH + PANEL, HEIGHT))
pygame.display.set_caption("Ant Colony Simulation")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 26)
title_font = pygame.font.Font(None, 33)
small_font = pygame.font.Font(None, 19)

buttons = {
    "ants_minus": pygame.Rect(WIDTH + 20, 330, 91, 32),
    "ants_plus": pygame.Rect(WIDTH + 129, 330, 91, 32),
    "speed_minus": pygame.Rect(WIDTH + 20, 420, 91, 32),
    "speed_plus": pygame.Rect(WIDTH + 129, 420, 91, 32),
    "trails": pygame.Rect(WIDTH + 20, 490, 200, 38),
    "pause": pygame.Rect(WIDTH + 20, 545, 200, 38),
    "reset": pygame.Rect(WIDTH + 20, 600, 200, 38),
    "new_map": pygame.Rect(WIDTH + 20, 655, 200, 38),
}

reset()
running = True
while running:
    dt = min(clock.tick(60) / 1000, 0.1)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for name, button in buttons.items():
                if not button.collidepoint(event.pos):
                    continue
                if name == "ants_minus":
                    ant_limit = max(10, ant_limit - 10)
                elif name == "ants_plus":
                    ant_limit = min(150, ant_limit + 10)
                elif name == "speed_minus":
                    ant_speed = round(max(0.4, ant_speed - 0.2), 1)
                elif name == "speed_plus":
                    ant_speed = round(min(3, ant_speed + 0.2), 1)
                elif name == "trails":
                    use_trails = not use_trails
                    reset()
                elif name == "pause" and not finished:
                    paused = not paused
                elif name == "reset":
                    reset()
                elif name == "new_map":
                    reset(new_map=True)
                break

    if running and not paused and not finished:
        seconds += dt
        no_food = food_left() == 0

        if not no_food and seconds - last_spawn >= SPAWN_TIME:
            if len(ants) < ant_limit:
                x, y = random.choice(holes)
                if all(math.hypot(a.x - x, a.y - y) > 14 for a in ants):
                    ants.append(Ant(x, y))
            last_spawn = seconds

        for ant in ants:
            delivered += ant.move(no_food)

        if not no_food:
            for i in range(len(ants)):
                for j in range(i + 1, len(ants)):
                    separate_ants(ants[i], ants[j])

        # Old trails fade; used trails are refreshed by returning ants
        for square in list(trails):
            trail = trails[square]
            trail[0] *= TRAIL_FADE
            if food[trail[2]]["amount"] == 0:
                trail[0] *= 0.99
            if trail[0] < 0.03:
                del trails[square]

        if seconds - last_save >= 5:
            save_data()
            last_save = seconds

        if food_left() == 0 and all(a.home for a in ants):
            finished = True
            save_data()

    draw_screen()
    pygame.display.flip()

save_data()
pygame.quit()
