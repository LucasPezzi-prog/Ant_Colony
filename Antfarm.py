
import csv
import math
import random
from datetime import datetime
from pathlib import Path

import pygame

# Simulation settings
WIDTH, HEIGHT = 1200, 800
PANEL_WIDTH = 240
GRID_SIZE = 50
ANT_RADIUS = 4
HOLE_RADIUS = 15
FOOD_RADIUS = 13
FOOD_PER_PILE = 200
SPAWN_INTERVAL = 0.7
FOOD_SIGHT = 100
AVOID_DISTANCE = 22
TRAIL_SIZE = 20
TRAIL_FADE = 0.9985

ant_limit = 50
ant_speed = 1.2
use_pheromones = True

CSV_FILE = Path(__file__).with_name("ant_data.csv")
session_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
run_number = 0
map_seed = random.randrange(1_000_000)


def save_sample():
    new_file = not CSV_FILE.exists() or CSV_FILE.stat().st_size == 0

    with CSV_FILE.open("a", newline="") as file:
        writer = csv.writer(file)

        if new_file:
            writer.writerow([
                "run", "map_seed", "seconds", "ants",
                "ant_limit", "speed", "pheromones",
                "delivered", "food_remaining"
            ])

        writer.writerow([
            f"{session_id}_{run_number}",
            map_seed,
            round(elapsed, 1),
            len(ants),
            ant_limit,
            ant_speed,
            use_pheromones,
            delivered,
            sum(item["amount"] for item in food)
        ])


def reset(new_map=False, pheromones=None):
    global ants, holes, food, trails, delivered
    global elapsed, last_spawn, last_sample
    global run_number, map_seed, paused, finished, use_pheromones

    if run_number:
        save_sample()

    if pheromones is not None:
        use_pheromones = pheromones

    if new_map:
        map_seed = random.randrange(1_000_000)

    random.seed(map_seed)

    # Random locations for holes and food
    places = []

    while len(places) < 6:
        point = (
            random.randint(80, WIDTH - 80),
            random.randint(80, HEIGHT - 80)
        )

        if all(math.dist(point, other) > 230 for other in places):
            places.append(point)

    holes = places[:3]

    food = [
        {"x": x, "y": y, "amount": FOOD_PER_PILE}
        for x, y in places[3:]
    ]

    # Each trail stores strength, direction, and food source
    trails = {}

    ants = []
    delivered = 0
    elapsed = 0.0
    last_spawn = 0.0
    last_sample = 0.0
    paused = False
    finished = False
    run_number += 1

    save_sample()


class Ant:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.home_x, self.home_y = x, y
        self.angle = random.uniform(0, 2 * math.pi)
        self.carrying = False
        self.food_index = None
        self.home = False

    def avoid_ants(self):
        nearest = AVOID_DISTANCE
        turn = 0

        for other in ants:
            if other is self or other.home:
                continue

            dx = other.x - self.x
            dy = other.y - self.y
            distance = math.hypot(dx, dy)

            ahead = (
                dx * math.cos(self.angle)
                + dy * math.sin(self.angle)
            )

            if 0 < distance < nearest and ahead > 0:
                nearest = distance

                side = (
                    math.cos(self.angle) * dy
                    - math.sin(self.angle) * dx
                )

                turn = -0.85 if side >= 0 else 0.85

        self.angle += turn

    def move(self, food_gone):
        if self.home:
            return 0

        if self.carrying or food_gone:
            # Return to original nest
            self.angle = math.atan2(
                self.home_y - self.y,
                self.home_x - self.x
            )

        else:
            # Search for nearby food
            nearest_food = None
            nearest_distance = FOOD_SIGHT

            for i, item in enumerate(food):
                distance = math.hypot(
                    item["x"] - self.x,
                    item["y"] - self.y
                )

                if item["amount"] > 0 and distance < nearest_distance:
                    nearest_food = i
                    nearest_distance = distance

            if nearest_food is not None:
                item = food[nearest_food]

                self.angle = math.atan2(
                    item["y"] - self.y,
                    item["x"] - self.x
                )

            else:
                # Follow useful pheromones or wander
                best_strength = 0

                if use_pheromones:
                    for turn in (-0.7, 0, 0.7):
                        direction = self.angle + turn

                        x = self.x + math.cos(direction) * 30
                        y = self.y + math.sin(direction) * 30

                        square = (
                            int(x // TRAIL_SIZE),
                            int(y // TRAIL_SIZE)
                        )

                        strength, trail_direction, food_index = trails.get(
                            square, (0, 0, 0)
                        )

                        # Ignore trails leading to empty food piles
                        if food[food_index]["amount"] > 0 and strength > best_strength:
                            best_strength = strength
                            best_direction = trail_direction

                if best_strength > 0.1:
                    self.angle = best_direction

                elif random.random() < 0.04:
                    self.angle += random.uniform(-0.6, 0.6)

        if not food_gone:
            self.avoid_ants()

        # Move forward
        self.x += math.cos(self.angle) * ant_speed
        self.y += math.sin(self.angle) * ant_speed

        # Stay inside the map
        if self.x < ANT_RADIUS or self.x > WIDTH - ANT_RADIUS:
            self.angle = math.pi - self.angle
            self.x = max(ANT_RADIUS, min(self.x, WIDTH - ANT_RADIUS))

        if self.y < ANT_RADIUS or self.y > HEIGHT - ANT_RADIUS:
            self.angle = -self.angle
            self.y = max(ANT_RADIUS, min(self.y, HEIGHT - ANT_RADIUS))

        distance_home = math.hypot(
            self.x - self.home_x,
            self.y - self.home_y
        )

        if self.carrying:
            # Refresh trails while their food source still exists
            if use_pheromones and food[self.food_index]["amount"] > 0:
                square = (
                    int(self.x // TRAIL_SIZE),
                    int(self.y // TRAIL_SIZE)
                )

                target = food[self.food_index]

                direction = math.atan2(
                    target["y"] - self.y,
                    target["x"] - self.x
                )

                if square not in trails:
                    trails[square] = [0, direction, self.food_index]

                trails[square] = [
                    min(4, trails[square][0] + 0.1),
                    direction,
                    self.food_index
                ]

            # Deliver food at home
            if distance_home < HOLE_RADIUS:
                self.carrying = False

                if food_gone:
                    self.home = True
                else:
                    self.angle += math.pi

                return 1

        elif food_gone:
            # Return underground when food is gone
            if distance_home < HOLE_RADIUS:
                self.home = True

        else:
            # Pick up one unit of food
            for i, item in enumerate(food):
                distance = math.hypot(
                    item["x"] - self.x,
                    item["y"] - self.y
                )

                if item["amount"] > 0 and distance < FOOD_RADIUS + ANT_RADIUS + 2:
                    item["amount"] -= 1
                    self.carrying = True
                    self.food_index = i
                    self.angle += math.pi
                    break

        return 0

    def draw(self):
        if self.home:
            return

        body = (int(self.x), int(self.y))

        head = (
            int(self.x + math.cos(self.angle) * 6),
            int(self.y + math.sin(self.angle) * 6)
        )

        pygame.draw.circle(screen, (130, 70, 30), body, ANT_RADIUS)
        pygame.draw.circle(screen, (65, 35, 20), head, 2)

        if self.carrying:
            pygame.draw.circle(screen, (50, 180, 65), head, 3)


def separate_ants(a, b):
    if a.home or b.home:
        return

    dx = b.x - a.x
    dy = b.y - a.y
    distance = math.hypot(dx, dy)

    if distance == 0:
        dx, dy, distance = 1, 0, 1

    if distance < ANT_RADIUS * 2:
        overlap = (ANT_RADIUS * 2 - distance) / (2 * distance)

        a.x -= dx * overlap
        a.y -= dy * overlap
        b.x += dx * overlap
        b.y += dy * overlap


def draw_world():
    screen.fill((255, 255, 255))

    # Grid
    for x in range(0, WIDTH, GRID_SIZE):
        pygame.draw.line(
            screen, (225, 225, 225),
            (x, 0), (x, HEIGHT)
        )

    for y in range(0, HEIGHT, GRID_SIZE):
        pygame.draw.line(
            screen, (225, 225, 225),
            (0, y), (WIDTH, y)
        )

    # Colony entrances
    for x, y in holes:
        pygame.draw.circle(
            screen, (165, 110, 65),
            (x, y), HOLE_RADIUS
        )
        pygame.draw.circle(screen, (65, 35, 20), (x, y), 10)

    # Food piles
    for item in food:
        if item["amount"] > 0:
            pygame.draw.circle(
                screen, (50, 180, 65),
                (item["x"], item["y"]),
                FOOD_RADIUS
            )

    # Ants
    for ant in ants:
        ant.draw()

    # End message
    if finished:
        box = pygame.Rect(
            WIDTH // 2 - 240,
            HEIGHT // 2 - 55,
            480, 110
        )

        pygame.draw.rect(
            screen, (32, 40, 52),
            box, border_radius=12
        )

        headline = title_font.render(
            "RUN COMPLETE", True, (255, 255, 255)
        )

        detail = font.render(
            f"All ants home  |  {delivered} food delivered",
            True, (245, 245, 245)
        )

        screen.blit(
            headline,
            headline.get_rect(center=(box.centerx, box.centery - 18))
        )

        screen.blit(
            detail,
            detail.get_rect(center=(box.centerx, box.centery + 20))
        )


def draw_panel():
    pygame.draw.rect(
        screen, (32, 40, 52),
        (WIDTH, 0, PANEL_WIDTH, HEIGHT)
    )

    x = WIDTH + 20

    lines = [
        "ANT COLONY",
        f"Ants: {len(ants)} / {ant_limit}",
        f"Delivered: {delivered}",
        f"Food left: {sum(item['amount'] for item in food)}",
        f"Time: {elapsed:.0f} s",
        f"Run: {run_number}",
        f"Status: {'Complete' if finished else 'Paused' if paused else 'Running'}"
    ]

    for i, line in enumerate(lines):
        size = title_font if i == 0 else font
        screen.blit(
            size.render(line, True, (245, 245, 245)),
            (x, 25 + i * 35)
        )

    screen.blit(
        font.render(f"Ant limit: {ant_limit}", True, (245, 245, 245)),
        (x, 300)
    )

    screen.blit(
        font.render(f"Speed: {ant_speed:.1f}", True, (245, 245, 245)),
        (x, 390)
    )

    labels = {
        "ants_minus": "- 10",
        "ants_plus": "+ 10",
        "speed_minus": "- 0.2",
        "speed_plus": "+ 0.2",
        "pheromones": f"Pheromones: {'ON' if use_pheromones else 'OFF'}",
        "pause": "Resume" if paused else "Pause",
        "reset": "Reset (same map)",
        "new_map": "New random map"
    }

    for name, rect in buttons.items():
        pygame.draw.rect(
            screen, (69, 88, 109),
            rect, border_radius=6
        )

        label = font.render(labels[name], True, (255, 255, 255))
        screen.blit(label, label.get_rect(center=rect.center))

    screen.blit(
        small_font.render("CSV records every 5 seconds", True, (200, 210, 220)),
        (x, HEIGHT - 70)
    )

    screen.blit(
        small_font.render("Reset/toggle starts a new run", True, (200, 210, 220)),
        (x, HEIGHT - 48)
    )

    screen.blit(
        small_font.render("File: ant_data.csv", True, (200, 210, 220)),
        (x, HEIGHT - 26)
    )


pygame.init()

screen = pygame.display.set_mode((WIDTH + PANEL_WIDTH, HEIGHT))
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
    "pheromones": pygame.Rect(WIDTH + 20, 490, 200, 38),
    "pause": pygame.Rect(WIDTH + 20, 545, 200, 38),
    "reset": pygame.Rect(WIDTH + 20, 600, 200, 38),
    "new_map": pygame.Rect(WIDTH + 20, 655, 200, 38)
}

reset()
running = True

while running:
    dt = min(clock.tick(60) / 1000, 0.1)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for name, rect in buttons.items():
                if not rect.collidepoint(event.pos):
                    continue

                if name == "ants_minus":
                    ant_limit = max(10, ant_limit - 10)

                elif name == "ants_plus":
                    ant_limit = min(150, ant_limit + 10)

                elif name == "speed_minus":
                    ant_speed = round(max(0.4, ant_speed - 0.2), 1)

                elif name == "speed_plus":
                    ant_speed = round(min(3.0, ant_speed + 0.2), 1)

                elif name == "pheromones":
                    reset(pheromones=not use_pheromones)

                elif name == "pause" and not finished:
                    paused = not paused

                elif name == "reset":
                    reset()

                elif name == "new_map":
                    reset(new_map=True)

                break

    if not paused and not finished and running:
        elapsed += dt
        food_gone = all(item["amount"] == 0 for item in food)

        # Spawn ants gradually
        if not food_gone and elapsed - last_spawn >= SPAWN_INTERVAL:
            if len(ants) < ant_limit:
                x, y = random.choice(holes)

                if all(
                    math.hypot(a.x - x, a.y - y) > ANT_RADIUS * 3 + 2
                    for a in ants if not a.home
                ):
                    ants.append(Ant(x, y))

            last_spawn = elapsed

        # Move ants
        for ant in ants:
            delivered += ant.move(food_gone)

        # Prevent collisions while searching
        if not food_gone:
            for i in range(len(ants)):
                for j in range(i + 1, len(ants)):
                    separate_ants(ants[i], ants[j])

        # Pheromones gradually evaporate
        for square in list(trails):
            trails[square][0] *= TRAIL_FADE

            # Empty food sources make their trails fade faster
            if food[trails[square][2]]["amount"] == 0:
                trails[square][0] *= 0.99

            if trails[square][0] < 0.03:
                del trails[square]

        # Record experiment data
        if elapsed - last_sample >= 5:
            save_sample()
            last_sample = elapsed

        # Finish when all food is gone and all ants are home
        if all(item["amount"] == 0 for item in food) and all(a.home for a in ants):
            finished = True
            save_sample()

    draw_world()
    draw_panel()
    pygame.display.flip()

save_sample()
pygame.quit()
