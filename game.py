import random
import sys
from dataclasses import dataclass

import pygame


SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
WORLD_WIDTH = 3200
WORLD_HEIGHT = 3200
PLAYER_SPEED = 4
NPC_SPEED = 2
CAR_SPEED = 5

ROAD_COLOR = (45, 45, 45)
GRASS_COLOR = (72, 134, 76)
SIDEWALK_COLOR = (115, 115, 115)
BUILDING_COLORS = [(184, 90, 90), (90, 130, 184), (182, 170, 92), (140, 92, 176)]


@dataclass
class CharacterProfile:
    name: str
    gender: str


class Player:
    def __init__(self, x: int, y: int, profile: CharacterProfile):
        self.rect = pygame.Rect(x, y, 32, 32)
        self.profile = profile
        self.color = (60, 180, 255) if profile.gender == "Женский" else (255, 190, 80)

    def update(self, keys):
        dx = dy = 0
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= PLAYER_SPEED
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += PLAYER_SPEED
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= PLAYER_SPEED
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += PLAYER_SPEED

        self.rect.x = max(0, min(WORLD_WIDTH - self.rect.width, self.rect.x + dx))
        self.rect.y = max(0, min(WORLD_HEIGHT - self.rect.height, self.rect.y + dy))

    def draw(self, surface, camera_x, camera_y):
        pygame.draw.rect(
            surface,
            self.color,
            pygame.Rect(self.rect.x - camera_x, self.rect.y - camera_y, self.rect.width, self.rect.height),
            border_radius=6,
        )


class NPC:
    def __init__(self, x: int, y: int):
        self.rect = pygame.Rect(x, y, 28, 28)
        self.color = (255, 255, 255)
        self.direction = pygame.Vector2(random.choice([-1, 1]), random.choice([-1, 1]))
        self.direction.scale_to_length(NPC_SPEED)
        self.change_direction_timer = random.randint(30, 120)

    def update(self):
        self.change_direction_timer -= 1
        if self.change_direction_timer <= 0:
            self.direction = pygame.Vector2(random.uniform(-1, 1), random.uniform(-1, 1))
            if self.direction.length() == 0:
                self.direction = pygame.Vector2(1, 0)
            self.direction.scale_to_length(NPC_SPEED)
            self.change_direction_timer = random.randint(30, 120)

        self.rect.x += int(self.direction.x)
        self.rect.y += int(self.direction.y)

        if self.rect.left < 0 or self.rect.right > WORLD_WIDTH:
            self.direction.x *= -1
        if self.rect.top < 0 or self.rect.bottom > WORLD_HEIGHT:
            self.direction.y *= -1

        self.rect.clamp_ip(pygame.Rect(0, 0, WORLD_WIDTH, WORLD_HEIGHT))

    def draw(self, surface, camera_x, camera_y):
        pygame.draw.rect(
            surface,
            self.color,
            pygame.Rect(self.rect.x - camera_x, self.rect.y - camera_y, self.rect.width, self.rect.height),
            border_radius=6,
        )


class Car:
    def __init__(self, road_axis: str, fixed_pos: int):
        self.road_axis = road_axis
        self.fixed_pos = fixed_pos
        self.color = random.choice([(240, 70, 70), (70, 100, 240), (245, 220, 70), (90, 230, 120)])
        self.length = 42
        self.width = 22

        if road_axis == "horizontal":
            self.rect = pygame.Rect(random.randint(0, WORLD_WIDTH), fixed_pos - self.width // 2, self.length, self.width)
            self.velocity = pygame.Vector2(CAR_SPEED * random.choice([-1, 1]), 0)
        else:
            self.rect = pygame.Rect(fixed_pos - self.width // 2, random.randint(0, WORLD_HEIGHT), self.width, self.length)
            self.velocity = pygame.Vector2(0, CAR_SPEED * random.choice([-1, 1]))

    def update(self):
        self.rect.x += int(self.velocity.x)
        self.rect.y += int(self.velocity.y)

        if self.road_axis == "horizontal":
            self.rect.y = self.fixed_pos - self.rect.height // 2
            if self.rect.right < 0:
                self.rect.left = WORLD_WIDTH
            elif self.rect.left > WORLD_WIDTH:
                self.rect.right = 0
        else:
            self.rect.x = self.fixed_pos - self.rect.width // 2
            if self.rect.bottom < 0:
                self.rect.top = WORLD_HEIGHT
            elif self.rect.top > WORLD_HEIGHT:
                self.rect.bottom = 0

    def draw(self, surface, camera_x, camera_y):
        pygame.draw.rect(
            surface,
            self.color,
            pygame.Rect(self.rect.x - camera_x, self.rect.y - camera_y, self.rect.width, self.rect.height),
            border_radius=4,
        )


def draw_world(surface, camera_x, camera_y, roads, buildings):
    surface.fill(GRASS_COLOR)

    for road in roads:
        visible = road.move(-camera_x, -camera_y)
        pygame.draw.rect(surface, ROAD_COLOR, visible)
        if road.width > road.height:
            pygame.draw.rect(surface, SIDEWALK_COLOR, (visible.x, visible.y, visible.width, 8))
            pygame.draw.rect(surface, SIDEWALK_COLOR, (visible.x, visible.bottom - 8, visible.width, 8))
        else:
            pygame.draw.rect(surface, SIDEWALK_COLOR, (visible.x, visible.y, 8, visible.height))
            pygame.draw.rect(surface, SIDEWALK_COLOR, (visible.right - 8, visible.y, 8, visible.height))

    for building in buildings:
        brect, color = building
        visible = brect.move(-camera_x, -camera_y)
        pygame.draw.rect(surface, color, visible, border_radius=8)


def create_city_layout():
    roads = []
    buildings = []

    horizontal_lines = [450, 1100, 1750, 2400]
    vertical_lines = [500, 1200, 1900, 2600]

    for y in horizontal_lines:
        roads.append(pygame.Rect(0, y, WORLD_WIDTH, 130))
    for x in vertical_lines:
        roads.append(pygame.Rect(x, 0, 130, WORLD_HEIGHT))

    block_size = 430
    margin = 55
    for grid_x in range(0, WORLD_WIDTH, 650):
        for grid_y in range(0, WORLD_HEIGHT, 650):
            bx = grid_x + margin
            by = grid_y + margin
            if bx + block_size < WORLD_WIDTH and by + block_size < WORLD_HEIGHT:
                buildings.append((pygame.Rect(bx, by, block_size, block_size), random.choice(BUILDING_COLORS)))

    return roads, buildings, horizontal_lines, vertical_lines


def character_creation(screen, clock):
    font = pygame.font.SysFont("arial", 32)
    title_font = pygame.font.SysFont("arial", 46, bold=True)
    input_box = pygame.Rect(SCREEN_WIDTH // 2 - 220, 250, 440, 56)

    name = ""
    gender_options = ["Мужской", "Женский"]
    selected_gender = 0

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN and name.strip():
                    return CharacterProfile(name=name.strip(), gender=gender_options[selected_gender])
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    selected_gender = (selected_gender - 1) % len(gender_options)
                if event.key in (pygame.K_RIGHT, pygame.K_d):
                    selected_gender = (selected_gender + 1) % len(gender_options)
                if event.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                elif event.unicode.isprintable() and len(name) < 18:
                    name += event.unicode

        screen.fill((18, 20, 30))

        title = title_font.render("Создание героя", True, (235, 240, 255))
        screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 80))

        prompt = font.render("Введите имя персонажа:", True, (220, 220, 220))
        screen.blit(prompt, (SCREEN_WIDTH // 2 - prompt.get_width() // 2, 210))

        pygame.draw.rect(screen, (245, 245, 245), input_box, border_radius=10)
        entered_name = font.render(name or "...", True, (35, 35, 35))
        screen.blit(entered_name, (input_box.x + 14, input_box.y + 11))

        gender_text = font.render("Выберите пол (←/→):", True, (220, 220, 220))
        screen.blit(gender_text, (SCREEN_WIDTH // 2 - gender_text.get_width() // 2, 360))

        for i, gender in enumerate(gender_options):
            color = (120, 220, 140) if i == selected_gender else (140, 140, 150)
            label = font.render(gender, True, color)
            screen.blit(label, (SCREEN_WIDTH // 2 - 190 + i * 210, 410))

        hint = font.render("Enter — начать игру", True, (210, 210, 220))
        screen.blit(hint, (SCREEN_WIDTH // 2 - hint.get_width() // 2, 540))

        pygame.display.flip()
        clock.tick(60)


def draw_hud(screen, profile, fps):
    hud_font = pygame.font.SysFont("arial", 24)
    small_font = pygame.font.SysFont("arial", 18)

    name_text = hud_font.render(f"Герой: {profile.name}", True, (255, 255, 255))
    gender_text = small_font.render(f"Пол: {profile.gender}", True, (225, 225, 225))
    help_text = small_font.render("WASD / стрелки — движение", True, (225, 225, 225))
    fps_text = small_font.render(f"FPS: {fps:.0f}", True, (225, 225, 225))

    pygame.draw.rect(screen, (0, 0, 0, 120), pygame.Rect(12, 12, 290, 96), border_radius=10)
    screen.blit(name_text, (24, 20))
    screen.blit(gender_text, (24, 50))
    screen.blit(help_text, (24, 72))
    screen.blit(fps_text, (24, 92))


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Open World City Prototype")
    clock = pygame.time.Clock()

    profile = character_creation(screen, clock)

    roads, buildings, horizontal_roads, vertical_roads = create_city_layout()

    player = Player(WORLD_WIDTH // 2, WORLD_HEIGHT // 2, profile)

    npcs = [NPC(random.randint(50, WORLD_WIDTH - 50), random.randint(50, WORLD_HEIGHT - 50)) for _ in range(42)]

    cars = []
    for y in horizontal_roads:
        for _ in range(5):
            cars.append(Car("horizontal", y + 65))
    for x in vertical_roads:
        for _ in range(5):
            cars.append(Car("vertical", x + 65))

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        keys = pygame.key.get_pressed()
        player.update(keys)

        for npc in npcs:
            npc.update()

        for car in cars:
            car.update()

        camera_x = max(0, min(WORLD_WIDTH - SCREEN_WIDTH, player.rect.centerx - SCREEN_WIDTH // 2))
        camera_y = max(0, min(WORLD_HEIGHT - SCREEN_HEIGHT, player.rect.centery - SCREEN_HEIGHT // 2))

        draw_world(screen, camera_x, camera_y, roads, buildings)

        for car in cars:
            car.draw(screen, camera_x, camera_y)
        for npc in npcs:
            npc.draw(screen, camera_x, camera_y)
        player.draw(screen, camera_x, camera_y)

        draw_hud(screen, profile, clock.get_fps())

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()
