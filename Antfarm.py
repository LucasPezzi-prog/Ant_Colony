
import pygame
import random
import math

# Simulation settings
WIDTH, HEIGHT = 800, 600
ANT_COUNT = 50
ANT_SPEED = 1.2
ANT_RADIUS = 6
SPAWN_INTERVAL = 700
FOOD_SIGHT = 90
AVOID_DISTANCE = 28
TRAIL_SIZE = 20
TRAIL_FADE = 0.9997

# Random positions for three holes and three food piles
places = []
while len(places) < 6:
    point = (random.randint(70, WIDTH - 70), random.randint(70, HEIGHT - 70))
    if all(math.dist(point, other) > 140 for other in places):
        places.append(point)

holes = places[:3]
food = [{"x": x, "y": y, "amount": 200} for x, y in places[3:]]
trails = {}  # Each square stores [strength, direction]


class Ant:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.home_x, self.home_y = x, y
        self.angle = random.uniform(0, 2 * math.pi)
        self.carrying = False

    def avoid_ants(self, ants):
        nearest = AVOID_DISTANCE
        turn = 0

        for other in ants:
            if other is self:
                continue

            dx, dy = other.x - self.x, other.y - self.y
            distance = math.hypot(dx, dy)
            forward = dx * math.cos(self.angle) + dy * math.sin(self.angle)

            if 0 < distance < nearest and forward > 0:
                nearest = distance
                side = math.cos(self.angle) * dy - math.sin(self.angle) * dx
                turn = -0.85 if side >= 0 else 0.85

        self.angle += turn

    def move(self, ants):
        if self.carrying:
            self.angle = math.atan2(self.home_y - self.y, self.home_x - self.x)
        else:
            # Look for food nearby
            nearest_food = None
            nearest_distance = FOOD_SIGHT

            for item in food:
                distance = math.hypot(item["x"] - self.x, item["y"] - self.y)
                if item["amount"] > 0 and distance < nearest_distance:
                    nearest_food = item
                    nearest_distance = distance

            if nearest_food:
                self.angle = math.atan2(
                    nearest_food["y"] - self.y,
                    nearest_food["x"] - self.x
                )
            else:
                # Look for a pheromone trail ahead, left, or right
                best_strength = 0
                best_direction = self.angle

                for turn in (-0.7, 0, 0.7):
                    direction = self.angle + turn
                    x = self.x + math.cos(direction) * 30
                    y = self.y + math.sin(direction) * 30
                    square = (int(x // TRAIL_SIZE), int(y // TRAIL_SIZE))
                    strength, trail_direction = trails.get(square, (0, 0))

                    if strength > best_strength:
                        best_strength = strength
                        best_direction = trail_direction

                if best_strength > 0.1:
                    self.angle = best_direction
                elif random.random() < 0.04:
                    self.angle += random.uniform(-0.6, 0.6)

        self.avoid_ants(ants)
        self.x += math.cos(self.angle) * ANT_SPEED
        self.y += math.sin(self.angle) * ANT_SPEED

        # Stay inside the window
        if self.x < ANT_RADIUS or self.x > WIDTH - ANT_RADIUS:
            self.angle = math.pi - self.angle
            self.x = max(ANT_RADIUS, min(self.x, WIDTH - ANT_RADIUS))
        if self.y < ANT_RADIUS or self.y > HEIGHT - ANT_RADIUS:
            self.angle = -self.angle
            self.y = max(ANT_RADIUS, min(self.y, HEIGHT - ANT_RADIUS))

        if self.carrying:
            # Leave an invisible trail that points toward food
            square = (int(self.x // TRAIL_SIZE), int(self.y // TRAIL_SIZE))
            direction = math.atan2(self.y - self.home_y, self.x - self.home_x)
            if square not in trails:
                trails[square] = [0, direction]
            trails[square][0] = min(4, trails[square][0] + 0.1)
            trails[square][1] = direction

            if math.hypot(self.x - self.home_x, self.y - self.home_y) < 20:
                self.carrying = False
                self.angle += math.pi
                return 1
        else:
            # Pick up one unit of food
            for item in food:
                distance = math.hypot(item["x"] - self.x, item["y"] - self.y)
                if item["amount"] > 0 and distance < 24:
                    item["amount"] -= 1
                    self.carrying = True
                    self.angle += math.pi
                    break

        return 0

    def draw(self, screen):
        body = (int(self.x), int(self.y))
        head = (
            int(self.x + math.cos(self.angle) * 8),
            int(self.y + math.sin(self.angle) * 8)
        )
        pygame.draw.circle(screen, (130, 70, 30), body, ANT_RADIUS)
        pygame.draw.circle(screen, (65, 35, 20), head, 3)
        if self.carrying:
            pygame.draw.circle(screen, (50, 180, 65), head, 4)


def separate_ants(a, b):
    dx, dy = b.x - a.x, b.y - a.y
    distance = math.hypot(dx, dy)
    if distance == 0:
        dx, dy, distance = 1, 0, 1

    if distance < 2 * ANT_RADIUS:
        overlap = (2 * ANT_RADIUS - distance) / (2 * distance)
        a.x -= dx * overlap
        a.y -= dy * overlap
        b.x += dx * overlap
        b.y += dy * overlap


pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Ant Colony Simulation")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 25)
ants = []
delivered = 0
last_spawn = pygame.time.get_ticks()
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    now = pygame.time.get_ticks()
    if now - last_spawn >= SPAWN_INTERVAL:
        if len(ants) < ANT_COUNT:
            x, y = random.choice(holes)
            if all(math.hypot(a.x - x, a.y - y) > 18 for a in ants):
                ants.append(Ant(x, y))
        last_spawn = now

    for ant in ants:
        delivered += ant.move(ants)

    for i in range(len(ants)):
        for j in range(i + 1, len(ants)):
            separate_ants(ants[i], ants[j])

    # Pheromones fade but are never drawn
    for square in list(trails):
        trails[square][0] *= TRAIL_FADE
        if trails[square][0] < 0.03:
            del trails[square]

    screen.fill((255, 255, 255))

    for x in range(0, WIDTH, 40):
        pygame.draw.line(screen, (225, 225, 225), (x, 0), (x, HEIGHT))
    for y in range(0, HEIGHT, 40):
        pygame.draw.line(screen, (225, 225, 225), (0, y), (WIDTH, y))

    for x, y in holes:
        pygame.draw.circle(screen, (165, 110, 65), (x, y), 24)
        pygame.draw.circle(screen, (65, 35, 20), (x, y), 17)

    for item in food:
        if item["amount"] > 0:
            pygame.draw.circle(screen, (50, 180, 65), (item["x"], item["y"]), 19)

    for ant in ants:
        ant.draw(screen)

    remaining = sum(item["amount"] for item in food)
    label = f"Ants: {len(ants)}   Delivered: {delivered}   Food left: {remaining}"
    screen.blit(font.render(label, True, (40, 40, 40)), (10, 10))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
