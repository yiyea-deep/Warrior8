import pygame
import random
import sys
import math
import cv2
import numpy as np
import os
import threading

def resource_path(relative):
    """获取资源文件的正确路径，兼容 PyInstaller 打包后的临时目录"""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative)
    return os.path.join(os.path.abspath("."), relative)

pygame.init()

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("8号战机")
clock = pygame.time.Clock()
FPS = 60

# 加载背景地图
try:
    background_img = pygame.image.load(resource_path("background_map.jpg")).convert()
    background_img = pygame.transform.scale(background_img, (SCREEN_WIDTH, SCREEN_HEIGHT))
except Exception as e:
    print(f"警告：无法加载背景地图 background_map.jpg: {e}")
    background_img = None

# 加载主菜单背景图
menu_bg = None
try:
    menu_bg = pygame.image.load(resource_path("ditu_zjm.jpg")).convert()
    menu_bg = pygame.transform.scale(menu_bg, (SCREEN_WIDTH, SCREEN_HEIGHT))
except Exception as e:
    print(f"警告：无法加载主菜单背景图: {e}")

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 100, 255)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
GRAY = (128, 128, 128)
DARK_GRAY = (50, 50, 50)
CYAN = (0, 255, 255)
PURPLE = (160, 32, 240)

def get_font(size):
    font_names = [
        'SimHei', 'Microsoft YaHei', 'WenQuanYi Micro Hei',
        'Noto Sans CJK SC', 'PingFang SC', 'Heiti SC', 'Arial Unicode MS'
    ]
    for name in font_names:
        try:
            return pygame.font.SysFont(name, size)
        except:
            continue
    return pygame.font.Font(None, size)

font = get_font(36)
big_font = get_font(72)
small_font = get_font(24)
tiny_font = get_font(18)

# ========== 绘制齿轮按钮的函数 ==========
def draw_gear_button(surface, rect, hover=False):
    gear_color = (180, 180, 180) if not hover else (255, 255, 100)
    center_color = (60, 60, 60) if not hover else (120, 120, 0)
    border_color = (200, 200, 200) if not hover else (255, 255, 200)
    cx, cy = rect.center
    radius = min(rect.width, rect.height) // 2 - 6
    tooth_length = radius * 0.3
    tooth_width = radius * 0.25
    num_teeth = 8
    pygame.draw.circle(surface, center_color, (cx, cy), radius * 0.6)
    for i in range(num_teeth):
        angle = math.radians(i * (360 / num_teeth))
        start_x = cx + (radius - 2) * math.cos(angle)
        start_y = cy + (radius - 2) * math.sin(angle)
        end_x = cx + (radius + tooth_length) * math.cos(angle)
        end_y = cy + (radius + tooth_length) * math.sin(angle)
        perp_angle = angle + math.pi / 2
        half_width = tooth_width / 2
        points = [
            (start_x + half_width * math.cos(perp_angle), start_y + half_width * math.sin(perp_angle)),
            (end_x + half_width * math.cos(perp_angle), end_y + half_width * math.sin(perp_angle)),
            (end_x - half_width * math.cos(perp_angle), end_y - half_width * math.sin(perp_angle)),
            (start_x - half_width * math.cos(perp_angle), start_y - half_width * math.sin(perp_angle))
        ]
        pygame.draw.polygon(surface, gear_color, points)
        pygame.draw.polygon(surface, border_color, points, 2)
    pygame.draw.circle(surface, border_color, (cx, cy), radius, 3)

# ========== 战机皮肤数据定义 ==========
FIGHTER_SKINS = {
    "default": {
        "name": "8号战机",
        "image_file": "player_plane.jpg",
        "description": "均衡型战机，标准射击",
        "ability": "中型机炮",
        "ability_desc": "发射普通子弹",
    },
    "leihuo": {
        "name": "雷火-V22",
        "image_file": "airplane_leihuo.jpg",
        "description": "追踪型战机，自动索敌",
        "ability": "机载防空导弹",
        "ability_desc": "发射自动追踪敌人的子弹",
        "price": 60,
    },
}

class Player(pygame.sprite.Sprite):
    def __init__(self, move_scheme="wasd", skin="default"):
        super().__init__()
        self.skin = skin
        skin_data = FIGHTER_SKINS.get(skin, FIGHTER_SKINS["default"])
        try:
            self.original_image = pygame.image.load(resource_path(skin_data["image_file"])).convert_alpha()
        except Exception:
            self.original_image = pygame.image.load(resource_path("player_plane.jpg")).convert_alpha()
        # 去除白色背景
        for y in range(self.original_image.get_height()):
            for x in range(self.original_image.get_width()):
                color = self.original_image.get_at((x, y))
                if len(color) >= 4 and color[3] == 0:
                    continue
                gray = color[0] * 0.299 + color[1] * 0.587 + color[2] * 0.114
                if gray >= 250 or gray <= 20:
                    self.original_image.set_at((x, y), (0, 0, 0, 0))
        # 保持纵横比缩放
        orig_w = self.original_image.get_width()
        orig_h = self.original_image.get_height()
        if orig_h > 0:
            scale = 40 / max(orig_w, orig_h)
        else:
            scale = 1
        new_w = max(int(orig_w * scale), 20)
        new_h = max(int(orig_h * scale), 20)
        self.image = pygame.transform.scale(self.original_image, (new_w, new_h))
        self.rect = self.image.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 80))
        self.speed = 5
        self.health = 5
        self.max_health = 5
        self.shoot_cooldown = 0
        self.shoot_delay = 2
        self.bullets = pygame.sprite.Group()
        self.invincible = 0
        self.move_scheme = move_scheme
        self.enemy_group_ref = None

    def set_enemy_group(self, enemy_group):
        self.enemy_group_ref = enemy_group

    def update(self):
        keys = pygame.key.get_pressed()
        if self.move_scheme == "wasd":
            left, right, up, down = pygame.K_a, pygame.K_d, pygame.K_w, pygame.K_s
        else:
            left, right, up, down = pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN

        if keys[left] and self.rect.left > 0:
            self.rect.x -= self.speed
        if keys[right] and self.rect.right < SCREEN_WIDTH:
            self.rect.x += self.speed
        if keys[up] and self.rect.top > 0:
            self.rect.y -= self.speed
        if keys[down] and self.rect.bottom < SCREEN_HEIGHT:
            self.rect.y += self.speed

        self.autofire()
        if self.invincible > 0:
            self.invincible -= 1
        self.bullets.update()

    def autofire(self):
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1
        else:
            if self.skin == "leihuo" and self.enemy_group_ref is not None:
                self.shoot_homing(self.enemy_group_ref)
                self.shoot_cooldown = max(self.shoot_delay, 8)
            else:
                self.shoot()
                self.shoot_cooldown = self.shoot_delay

    def shoot(self):
        bullet = Bullet(self.rect.centerx, self.rect.top, -8)
        self.bullets.add(bullet)

    def shoot_homing(self, enemy_group):
        """发射追踪子弹（雷火战机专用）"""
        bullet = HomingBullet(self.rect.centerx, self.rect.top, 6, enemy_group)
        self.bullets.add(bullet)

    def hit(self):
        if self.invincible == 0:
            self.health -= 1
            self.invincible = 60
            if self.health <= 0:
                self.kill()
                return True
        return False

    def draw_health_bar(self, surface):
        bar_width = 40
        bar_height = 6
        fill = (self.health / self.max_health) * bar_width
        outline_rect = pygame.Rect(self.rect.x, self.rect.y - 12, bar_width, bar_height)
        fill_rect = pygame.Rect(self.rect.x, self.rect.y - 12, fill, bar_height)
        pygame.draw.rect(surface, RED, fill_rect)
        pygame.draw.rect(surface, WHITE, outline_rect, 1)

class Enemy(pygame.sprite.Sprite):
    _enemy_image = None
    def __init__(self, x, y, speed_x, speed_y, health=1, size=40):
        super().__init__()
        self.size = size
        if Enemy._enemy_image is None:
            try:
                img = pygame.image.load(resource_path("player_pyt.jpg")).convert_alpha() 
                for py in range(img.get_height()):
                    for px in range(img.get_width()):
                        color = img.get_at((px, py))
                        gray = color[0] * 0.299 + color[1] * 0.587 + color[2] * 0.114
                        if gray <= 10:
                            img.set_at((px, py), (0, 0, 0, 0))
                Enemy._enemy_image = img
            except Exception as e:
                print(f"警告：无法加载 enemy_plane.jpg: {e}")
                Enemy._enemy_image = None
        if Enemy._enemy_image is not None:
            self.image = pygame.transform.scale(Enemy._enemy_image, (size, size))
        else:
            self.image = pygame.Surface((size, size), pygame.SRCALPHA)
            pygame.draw.polygon(self.image, RED, [(size//2, size), (0, 0), (size, 0)])
        self.rect = self.image.get_rect(center=(x, y))
        self.speed_x = speed_x
        self.speed_y = speed_y
        self.health = health
        self.max_health = health
        self.points = health * 100
        self.bullet_timer = random.randint(60, 120)
        self.bullets = pygame.sprite.Group()

    def update(self):
        self.rect.x += self.speed_x
        self.rect.y += self.speed_y
        if self.rect.left < 0 or self.rect.right > SCREEN_WIDTH:
            self.speed_x = -self.speed_x
        if self.rect.bottom > SCREEN_HEIGHT:
            self.rect.y = 0
        if self.rect.top < 0:
            self.rect.y = 0
        self.bullet_timer -= 1
        if self.bullet_timer <= 0:
            self.shoot()
            self.bullet_timer = random.randint(60, 180)
        self.bullets.update()

    def shoot(self):
        bullet = EnemyBullet(self.rect.centerx, self.rect.bottom, 5)
        self.bullets.add(bullet)

    def hit(self, damage=1):
        self.health -= damage
        if self.health <= 0:
            self.kill()
            return self.points
        return 0

class TurretEnemy(pygame.sprite.Sprite):
    _turret_image = None
    def __init__(self, x, y):
        super().__init__()
        self.size = 50
        if TurretEnemy._turret_image is None:
            try:
                img = pygame.image.load(resource_path("turret_enemy.jpg")).convert_alpha()
                for py in range(img.get_height()):
                    for px in range(img.get_width()):
                        color = img.get_at((px, py))
                        gray = color[0] * 0.299 + color[1] * 0.587 + color[2] * 0.114
                        if gray >= 240:
                            img.set_at((px, py), (0, 0, 0, 0))
                TurretEnemy._turret_image = img
            except Exception as e:
                print(f"警告：无法加载 turret_enemy.jpg: {e}")
                TurretEnemy._turret_image = None
        if TurretEnemy._turret_image is not None:
            self.image = pygame.transform.scale(TurretEnemy._turret_image, (self.size, self.size))
        else:
            self.image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
            pygame.draw.polygon(self.image, (128, 0, 128), [
                (self.size//2, 0), (self.size-10, self.size//4), (self.size-10, self.size*3//4),
                (self.size//2, self.size), (10, self.size*3//4), (10, self.size//4)
            ])
        self.rect = self.image.get_rect(center=(x, y))
        self.health = 3
        self.max_health = 3
        self.points = 300
        self.bullet_timer = 120
        self.bullets = pygame.sprite.Group()
        self.shoot_group_count = 0
        self.group_interval = 5

    def update(self):
        self.bullet_timer -= 1
        if self.bullet_timer <= 0:
            self.shoot_group()
            self.shoot_group_count += 1
            if self.shoot_group_count >= 5:
                self.bullet_timer = 120
                self.shoot_group_count = 0
            else:
                self.bullet_timer = self.group_interval
        self.bullets.update()

    def shoot_group(self):
        bullet_count = 5
        bullet_speed = 4
        start_angle = random.randint(0, 360)
        for i in range(bullet_count):
            angle = start_angle + (360 / bullet_count) * i
            bullet = EnemyBullet(self.rect.centerx, self.rect.centery, bullet_speed, angle, color=(0, 200, 255))
            self.bullets.add(bullet)

    def hit(self, damage=1):
        self.health -= damage
        if self.health <= 0:
            self.kill()
            return self.points
        return 0

class LaserTurretEnemy(pygame.sprite.Sprite):
    _laser_turret_image = None
    def __init__(self, x, y, player_ref):
        super().__init__()
        self.size = 45
        if LaserTurretEnemy._laser_turret_image is None:
            try:
                img = pygame.image.load(resource_path("laser_turret.jpg")).convert_alpha()
                for py in range(img.get_height()):
                    for px in range(img.get_width()):
                        color = img.get_at((px, py))
                        gray = color[0] * 0.299 + color[1] * 0.587 + color[2] * 0.114
                        if gray >= 240:
                            img.set_at((px, py), (0, 0, 0, 0))
                LaserTurretEnemy._laser_turret_image = img
            except Exception as e:
                print(f"警告：无法加载 laser_turret.jpg: {e}")
                LaserTurretEnemy._laser_turret_image = None
        if LaserTurretEnemy._laser_turret_image is not None:
            self.image = pygame.transform.scale(LaserTurretEnemy._laser_turret_image, (self.size, self.size))
        else:
            self.image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
            pygame.draw.circle(self.image, (0, 200, 255), (self.size//2, self.size//2), self.size//2)
            pygame.draw.circle(self.image, (0, 100, 200), (self.size//2, self.size//2), self.size//3)
        self.rect = self.image.get_rect(center=(x, y))
        self.health = 5
        self.max_health = 5
        self.points = 500
        self.player_ref = player_ref
        self.track_timer = 0
        self.track_duration = 120
        self.hold_timer = 0
        self.hold_duration = 60
        self.hold_pos = (0, 0)
        self.target_pos = (0, 0)
        self.laser_active = False
        self.laser_timer = 0
        self.laser_duration = 60
        self.laser_start = (0, 0)
        self.laser_end = (0, 0)
        self.bullets = pygame.sprite.Group()
        self.state = "tracking"

    def update(self):
        if self.player_ref is None:
            return
        if self.state == "tracking":
            self.track_timer += 1
            self.target_pos = self.player_ref.rect.center
            if self.track_timer >= self.track_duration:
                self.hold_pos = self.player_ref.rect.center
                self.target_pos = self.hold_pos
                self.state = "holding"
                self.hold_timer = self.hold_duration
        elif self.state == "holding":
            self.hold_timer -= 1
            if self.hold_timer <= 0:
                self.fire_laser()
                self.state = "firing"
        elif self.state == "firing":
            self.laser_timer -= 1
            if self.laser_timer <= 0:
                self.laser_active = False
                self.state = "tracking"
                self.track_timer = 0

    def fire_laser(self):
        if self.player_ref is None:
            return
        self.laser_active = True
        self.laser_timer = self.laser_duration
        self.laser_start = self.rect.center
        target = self.hold_pos
        dx = target[0] - self.laser_start[0]
        dy = target[1] - self.laser_start[1]
        length = math.hypot(dx, dy)
        if length == 0:
            dx, dy = 0, 1
            length = 1
        ux = dx / length
        uy = dy / length
        max_dist = max(SCREEN_WIDTH, SCREEN_HEIGHT) * 2
        self.laser_end = (int(self.laser_start[0] + ux * max_dist), int(self.laser_start[1] + uy * max_dist))

    def get_laser_line(self):
        return self.laser_start, self.laser_end

    def get_tracking_line(self):
        return self.rect.center, self.target_pos

    def hit(self, damage=1):
        self.health -= damage
        if self.health <= 0:
            self.kill()
            return self.points
        return 0

class Boss(pygame.sprite.Sprite):
    _boss_image = None
    def __init__(self):
        super().__init__()
        self.size = 120
        if Boss._boss_image is None:
            try:
                img = pygame.image.load(resource_path("boss_boss.png")).convert_alpha()
                Boss._boss_image = img
            except Exception as e:
                print(f"警告：无法加载 boss_boss.png: {e}")
                Boss._boss_image = None
        if Boss._boss_image is not None:
            self.image = pygame.transform.scale(Boss._boss_image, (self.size, self.size))
        else:
            self.image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
            pygame.draw.polygon(self.image, ORANGE, [(self.size//2, self.size), (0, 0), (self.size, 0)])
            pygame.draw.rect(self.image, YELLOW, (self.size//4, self.size//4, self.size//2, self.size//2))
        self.rect = self.image.get_rect(center=(SCREEN_WIDTH // 2, 100))
        self.speed_x = 2
        self.speed_y = 1
        self.health = 20
        self.max_health = 20
        self.bullet_timer = 30
        self.bullets = pygame.sprite.Group()
        self.move_pattern = 0
        self.pattern_timer = 0
        self.attack_mode = "normal"
        self.attack_timer = 0
        self.attack_duration = 180
        self.spiral_angle = 0
        self.circle_burst_count = 0

    def update(self):
        self.pattern_timer += 1
        if self.pattern_timer < 100:
            self.rect.x += self.speed_x
            if self.rect.left < 0 or self.rect.right > SCREEN_WIDTH:
                self.speed_x = -self.speed_x
        else:
            self.rect.y += self.speed_y
            if self.rect.top < 50 or self.rect.bottom > 200:
                self.speed_y = -self.speed_y
            if self.pattern_timer > 200:
                self.pattern_timer = 0
        self.attack_timer += 1
        if self.attack_timer >= self.attack_duration:
            self.attack_timer = 0
            modes = ["normal", "circle", "spiral"]
            self.attack_mode = random.choice(modes)
            self.circle_burst_count = 0
            self.spiral_angle = 0
        if self.attack_mode == "normal":
            self.bullet_timer -= 1
            if self.bullet_timer <= 0:
                self.shoot()
                self.bullet_timer = 20
        elif self.attack_mode == "circle":
            self.bullet_timer -= 1
            if self.bullet_timer <= 0:
                self.shoot_circle()
                self.bullet_timer = 30
                self.circle_burst_count += 1
        elif self.attack_mode == "spiral":
            self.bullet_timer -= 1
            if self.bullet_timer <= 0:
                self.shoot_spiral()
                self.bullet_timer = 3
        self.bullets.update()

    def shoot(self):
        for angle in [-15, 0, 15]:
            bullet = EnemyBullet(self.rect.centerx, self.rect.bottom, 4, angle)
            self.bullets.add(bullet)

    def shoot_circle(self):
        bullet_count = 24
        bullet_speed = 3
        for i in range(bullet_count):
            angle = (360 / bullet_count) * i + random.uniform(-5, 5)
            bullet = EnemyBullet(self.rect.centerx, self.rect.centery, bullet_speed, angle)
            self.bullets.add(bullet)

    def shoot_spiral(self):
        self.spiral_angle += 15
        if self.spiral_angle >= 360:
            self.spiral_angle -= 360
        bullet_speed = 4
        for i in range(3):
            angle = self.spiral_angle + (i * 120)
            bullet = EnemyBullet(self.rect.centerx, self.rect.centery, bullet_speed, angle)
            self.bullets.add(bullet)

    def hit(self, damage=1):
        self.health -= damage
        if self.health <= 0:
            self.kill()
            return 5000
        return 0

class Explosion(pygame.sprite.Sprite):
    _frames_cache = None
    _frame_delay = 2
    @classmethod
    def load_frames(cls, video_path):
        if cls._frames_cache is not None:
            return
        cls._frames_cache = []
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                print(f"警告：无法打开爆炸视频 {video_path}")
                return
            fps = cap.get(cv2.CAP_PROP_FPS)
            if fps <= 0:
                fps = 30
            target_size = 100
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w = frame_rgb.shape[:2]
                scale = target_size / max(w, h)
                new_w, new_h = int(w * scale), int(h * scale)
                frame_resized = cv2.resize(frame_rgb, (new_w, new_h))
                surf = pygame.Surface((new_w, new_h), pygame.SRCALPHA)
                for y in range(new_h):
                    for x in range(new_w):
                        r, g, b = frame_resized[y, x]
                        if g > 100 and g > r * 1.3 and g > b * 1.3:
                            surf.set_at((x, y), (0, 0, 0, 0))
                        else:
                            surf.set_at((x, y), (int(r), int(g), int(b), 255))
                cls._frames_cache.append(surf)
            cap.release()
            print(f"爆炸视频帧加载完成，共 {len(cls._frames_cache)} 帧")
        except Exception as e:
            print(f"加载爆炸视频失败: {e}")
            cls._frames_cache = []

    def __init__(self, x, y, size=80):
        super().__init__()
        if not Explosion._frames_cache:
            self._fallback = True
            self.image = pygame.Surface((size, size), pygame.SRCALPHA)
            self.radius = 0
            self.max_radius = size // 2
            self.rect = self.image.get_rect(center=(x, y))
        else:
            self._fallback = False
            self._frames = Explosion._frames_cache
            self._current_frame = 0
            self._delay_counter = 0
            scale = size / max(self._frames[0].get_width(), self._frames[0].get_height())
            new_w = int(self._frames[0].get_width() * scale)
            new_h = int(self._frames[0].get_height() * scale)
            self._scaled_frames = [pygame.transform.scale(f, (new_w, new_h)) for f in self._frames]
            self.image = self._scaled_frames[0]
            self.rect = self.image.get_rect(center=(x, y))

    def update(self):
        if self._fallback:
            self.radius += 3
            if self.radius > self.max_radius:
                self.kill()
                return True
            self.image.fill((0, 0, 0, 0))
            pygame.draw.circle(self.image, (255, 165, 0, 200), (self.max_radius, self.max_radius), self.radius)
            pygame.draw.circle(self.image, (255, 255, 0, 150), (self.max_radius, self.max_radius), max(0, self.radius - 5))
            return False
        else:
            self._delay_counter += 1
            if self._delay_counter >= Explosion._frame_delay:
                self._delay_counter = 0
                self._current_frame += 1
                if self._current_frame >= len(self._scaled_frames):
                    self.kill()
                    return True
                self.image = self._scaled_frames[self._current_frame]
            return False

class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, speed_y):
        super().__init__()
        self.image = pygame.Surface((4, 12))
        self.image.fill(YELLOW)
        self.rect = self.image.get_rect(center=(x, y))
        self.speed_y = speed_y

    def update(self):
        self.rect.y += self.speed_y
        if self.rect.bottom < 0 or self.rect.top > SCREEN_HEIGHT:
            self.kill()

class HomingBullet(pygame.sprite.Sprite):
    """追踪子弹，自动追踪最近的敌人"""
    def __init__(self, x, y, speed, target_group):
        super().__init__()
        self.image = pygame.Surface((10, 10), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (100, 255, 255), (5, 5), 5)
        pygame.draw.circle(self.image, (255, 255, 255), (5, 5), 3)
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = speed
        self.target_group = target_group
        self.vx = 0
        self.vy = -speed

    def update(self):
        closest_enemy = None
        closest_dist = float('inf')
        for enemy in self.target_group:
            dist = math.hypot(enemy.rect.centerx - self.rect.centerx,
                              enemy.rect.centery - self.rect.centery)
            if dist < closest_dist:
                closest_dist = dist
                closest_enemy = enemy

        if closest_enemy is not None:
            dx = closest_enemy.rect.centerx - self.rect.centerx
            dy = closest_enemy.rect.centery - self.rect.centery
            length = math.hypot(dx, dy)
            if length > 0:
                tracking_factor = 0.3
                target_vx = (dx / length) * self.speed
                target_vy = (dy / length) * self.speed
                self.vx += (target_vx - self.vx) * tracking_factor
                self.vy += (target_vy - self.vy) * tracking_factor
                current_speed = math.hypot(self.vx, self.vy)
                if current_speed > 0:
                    self.vx = (self.vx / current_speed) * self.speed
                    self.vy = (self.vy / current_speed) * self.speed

        self.rect.x += self.vx
        self.rect.y += self.vy

        if (self.rect.bottom < -20 or self.rect.top > SCREEN_HEIGHT + 20 or
                self.rect.right < -20 or self.rect.left > SCREEN_WIDTH + 20):
            self.kill()

class EnemyBullet(pygame.sprite.Sprite):
    def __init__(self, x, y, speed_y, angle=0, color=None):
        super().__init__()
        self.image = pygame.Surface((6, 6))
        self.image.fill(color if color else RED)
        self.rect = self.image.get_rect(center=(x, y))
        self.speed_y = speed_y
        self.speed_x = 0
        if angle != 0:
            rad = math.radians(angle)
            self.speed_x = speed_y * math.sin(rad)
            self.speed_y = speed_y * math.cos(rad)

    def update(self):
        self.rect.x += self.speed_x
        self.rect.y += self.speed_y
        if self.rect.top > SCREEN_HEIGHT or self.rect.bottom < 0 or \
           self.rect.left > SCREEN_WIDTH or self.rect.right < 0:
            self.kill()

class Button:
    def __init__(self, x, y, width, height, text, text_color=WHITE,
                 bg_color=(60, 60, 60), hover_color=(100, 100, 100), border_color=WHITE,
                 border_width=2):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.text_color = text_color
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.border_color = border_color
        self.border_width = border_width
        self.is_hovered = False

    def update(self, mouse_pos):
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    def draw(self, surface):
        bg = self.hover_color if self.is_hovered else self.bg_color
        pygame.draw.rect(surface, bg, self.rect, border_radius=10)
        pygame.draw.rect(surface, self.border_color, self.rect, self.border_width, border_radius=10)
        text_surf = font.render(self.text, True, self.text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

    def draw_small(self, surface, font_obj):
        bg = self.hover_color if self.is_hovered else self.bg_color
        pygame.draw.rect(surface, bg, self.rect, border_radius=10)
        pygame.draw.rect(surface, self.border_color, self.rect, self.border_width, border_radius=10)
        text_surf = font_obj.render(self.text, True, self.text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

    def is_clicked(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self.rect.collidepoint(event.pos)
        return False

class Game:
    def __init__(self):
        self.move_scheme = "wasd"
        self.current_skin = "default"
        self.highest_unlocked_level = 1
        self.max_implemented_level = 2  # 已有实际游戏内容的关卡数
        self.coupons = 0  # 点券
        self.unlocked_skins = {"default": True, "leihuo": False}  # 已解锁付费战机
        self._init_recharge_buttons()
        self._init_level_select()
        self._init_confirm_buttons()
        self._init_settings_buttons()
        self._init_fighter_select_buttons()
        self.reset()
        self._init_pause_menu()

    def _init_recharge_buttons(self):
        """初始化充值商店按钮（3列网格布局）"""
        btn_width = 190          # 按钮宽度
        btn_height = 55          # 按钮高度
        col_gap = 35             # 列间距
        row_gap = 45             # 行间距
        cols = 3                 # 每行列数
        total_width = cols * btn_width + (cols - 1) * col_gap
        start_x = (SCREEN_WIDTH - total_width) // 2
        start_y = 90
        prices = [6, 30, 68, 128, 328, 648]
        self.recharge_btns = []
        for i, price in enumerate(prices):
            row = i // cols
            col = i % cols
            btn_x = start_x + col * (btn_width + col_gap)
            btn_y = start_y + row * (btn_height + row_gap)
            btn = Button(
                btn_x, btn_y, btn_width, btn_height,
                f"{price * 10}点券",
                text_color=WHITE, bg_color=(140, 100, 20), hover_color=(200, 150, 40), border_color=YELLOW
            )
            self.recharge_btns.append(btn)
            self.recharge_btns[-1].price = price
        # 看广告按钮（网格下方居中）
        last_row_y = start_y + ((len(prices) - 1) // cols) * (btn_height + row_gap)
        ad_btn_y = last_row_y + btn_height + 20
        self.ad_btn = Button(
            SCREEN_WIDTH // 2 - 100, ad_btn_y,
            200, btn_height,
            "看广告 → 999 点券",
            text_color=WHITE, bg_color=(20, 80, 160), hover_color=(40, 120, 220), border_color=CYAN
        )
        self.recharge_shop_close_btn = Button(
            SCREEN_WIDTH // 2 - 60, ad_btn_y + btn_height + 15,
            120, 40, "关闭", text_color=WHITE, bg_color=DARK_GRAY, hover_color=GRAY, border_color=GRAY
        )
        self.show_recharge_popup = False  # 充值成功弹窗
        self.recharge_popup_img = None  # Recharge.jpg 图片

    def _init_level_select(self):
        self.level_nodes = [
            (150, 180), (350, 100), (500, 250), (650, 150),
            (500, 400), (250, 350), (100, 450), (400, 500)
        ]
        self.level_radius = 35
        self.settings_btn = Button(
            SCREEN_WIDTH - 60, 20, 45, 45, ""
        )
        # 右下角"战机"按钮
        self.fighter_btn = Button(
            SCREEN_WIDTH - 110, SCREEN_HEIGHT - 60, 100, 40, "战机",
            text_color=WHITE, bg_color=(80, 40, 140), hover_color=(130, 80, 200), border_color=CYAN
        )
        # 左上角"充值"按钮
        self.recharge_entry_btn = Button(
            10, 15, 100, 45, "充值",
            text_color=WHITE, bg_color=(180, 120, 20), hover_color=(255, 180, 40), border_color=YELLOW
        )

    def _init_confirm_buttons(self):
        btn_width = 150
        btn_height = 50
        spacing = 30
        total_width = btn_width * 2 + spacing
        start_x = (SCREEN_WIDTH - total_width) // 2
        base_y = SCREEN_HEIGHT // 2 + 60
        self.confirm_yes_btn = Button(start_x, base_y, btn_width, btn_height, "确认", GREEN, DARK_GRAY, GRAY, GREEN)
        self.confirm_no_btn = Button(start_x + btn_width + spacing, base_y, btn_width, btn_height, "取消", RED, DARK_GRAY, GRAY, RED)
        self.pending_level = None

    def _init_settings_buttons(self):
        btn_width = 200
        btn_height = 50
        center_x = SCREEN_WIDTH // 2 - btn_width // 2
        center_y = SCREEN_HEIGHT // 2 + 30
        self.settings_wasd_btn = Button(center_x, center_y - 30, btn_width, btn_height, "WASD 移动", CYAN, DARK_GRAY, GRAY, CYAN)
        self.settings_arrows_btn = Button(center_x, center_y + 40, btn_width, btn_height, "方向键移动", CYAN, DARK_GRAY, GRAY, CYAN)

    def _init_fighter_select_buttons(self):
        btn_width = 140
        btn_height = 45
        center_x = SCREEN_WIDTH // 2
        base_y = SCREEN_HEIGHT // 2 + 85
        # 确认/取消按钮
        self.fighter_ok_btn = Button(center_x - btn_width - 20, base_y, btn_width, btn_height,
                                      "确认选择", GREEN, DARK_GRAY, GRAY, GREEN)
        self.fighter_cancel_btn = Button(center_x + 20, base_y, btn_width, btn_height,
                                          "返回", RED, DARK_GRAY, GRAY, RED)

    def _init_pause_menu(self):
        btn_width = 200
        btn_height = 50
        center_x = SCREEN_WIDTH // 2 - btn_width // 2
        center_y = SCREEN_HEIGHT // 2
        self.pause_continue_btn = Button(center_x, center_y - 80, btn_width, btn_height, "继续游戏", GREEN, DARK_GRAY, GRAY, GREEN)
        self.pause_restart_btn = Button(center_x, center_y - 10, btn_width, btn_height, "重新开始", YELLOW, DARK_GRAY, GRAY, YELLOW)
        self.pause_menu_btn = Button(center_x, center_y + 60, btn_width, btn_height, "返回关卡选择", CYAN, DARK_GRAY, GRAY, CYAN)

    def reset(self):
        self.player = Player(move_scheme=self.move_scheme, skin=self.current_skin)
        self.enemies = pygame.sprite.Group()
        self.all_sprites = pygame.sprite.Group(self.player)
        self.explosions = pygame.sprite.Group()
        self.score = 0
        self.state = "LEVEL_SELECT"
        self.pre_pause_state = "PLAYING"
        self.boss_spawned = False
        self.show_coming_soon = False
        self.coming_soon_level = 0
        self.boss_video_path = resource_path("boss_appear.mp4")
        self.pending_level = None
        if Explosion._frames_cache is None:
            Explosion.load_frames(resource_path("xg_explosion.mp4"))
        self.selected_skin_preview = self.current_skin

    def start_game(self, level=1):
        self.current_level = level
        self.player = Player(move_scheme=self.move_scheme, skin=self.current_skin)
        self.enemies = pygame.sprite.Group()
        self.all_sprites = pygame.sprite.Group(self.player)
        self.explosions = pygame.sprite.Group()
        self.score = 0
        self.state = "PLAYING"
        self.pre_pause_state = "PLAYING"
        self.boss_spawned = False
        self.player.invincible = 60
        self.create_level(level)
        if Explosion._frames_cache is None:
            Explosion.load_frames(resource_path("xg_explosion.mp4"))

    def create_level(self, level):
        self.enemies.empty()
        self.explosions.empty()
        if level == 1:
            for i in range(8):
                x = random.randint(50, SCREEN_WIDTH - 50)
                y = random.randint(50, 200)
                enemy = Enemy(x, y, random.choice([-2, 2]), random.randint(1, 3))
                self.enemies.add(enemy)
            self.enemies.add(TurretEnemy(200, 150))
            self.enemies.add(TurretEnemy(600, 150))
            self.enemies.add(LaserTurretEnemy(SCREEN_WIDTH // 2, 80, self.player))
        elif level == 2:
            for i in range(12):
                x = random.randint(40, SCREEN_WIDTH - 40)
                y = random.randint(40, 220)
                speed_x = random.choice([-3, -2, 2, 3])
                speed_y = random.randint(2, 4)
                health = 2 if random.random() < 0.4 else 1
                enemy = Enemy(x, y, speed_x, speed_y, health=health, size=40)
                self.enemies.add(enemy)
            for pos in [(150, 140), (400, 100), (650, 160)]:
                self.enemies.add(TurretEnemy(*pos))
            self.enemies.add(LaserTurretEnemy(200, 60, self.player))
            self.enemies.add(LaserTurretEnemy(600, 70, self.player))

    def spawn_boss(self):
        boss = Boss()
        self.enemies.add(boss)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if self.state == "LEVEL_SELECT":
                if self.show_coming_soon:
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        self.show_coming_soon = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.settings_btn.rect.collidepoint(event.pos):
                        self.state = "SETTINGS"
                        return
                    if self.fighter_btn.rect.collidepoint(event.pos):
                        self.selected_skin_preview = self.current_skin
                        self.state = "FIGHTER_SELECT"
                        return
                    if self.recharge_entry_btn.rect.collidepoint(event.pos):
                        self.state = "RECHARGE_SHOP"
                        return
                    for i, pos in enumerate(self.level_nodes):
                        dist = math.hypot(event.pos[0] - pos[0], event.pos[1] - pos[1])
                        if dist <= self.level_radius:
                            level_num = i + 1
                            if level_num <= self.highest_unlocked_level:
                                self.pending_level = level_num
                                self.state = "CONFIRM_START"
                            else:
                                self.show_coming_soon = True
                                self.coming_soon_level = level_num
                            break

            elif self.state == "FIGHTER_SELECT":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.fighter_ok_btn.rect.collidepoint(event.pos):
                        self.current_skin = self.selected_skin_preview
                        self.state = "LEVEL_SELECT"
                    elif self.fighter_cancel_btn.rect.collidepoint(event.pos):
                        self.selected_skin_preview = self.current_skin
                        self.state = "LEVEL_SELECT"
                    else:
                        # 检测点击战机卡片
                        card_width = 170
                        card_height = 250
                        card_gap = 30
                        total_width = len(FIGHTER_SKINS) * card_width + (len(FIGHTER_SKINS) - 1) * card_gap
                        panel_x = SCREEN_WIDTH // 2 - total_width // 2
                        panel_y = SCREEN_HEIGHT // 2 - 210
                        for i, (skin_key, skin_data) in enumerate(FIGHTER_SKINS.items()):
                            cx = panel_x + i * (card_width + card_gap)
                            card_rect = pygame.Rect(cx, panel_y, card_width, card_height)
                            if card_rect.collidepoint(event.pos):
                                owned = self.unlocked_skins.get(skin_key, skin_key == "default")
                                price = skin_data.get("price", 0)
                                if not owned and price > 0:
                                    # 尝试购买
                                    if self.coupons >= price:
                                        self.coupons -= price
                                        self.unlocked_skins[skin_key] = True
                                else:
                                    self.selected_skin_preview = skin_key
                                break
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.selected_skin_preview = self.current_skin
                        self.state = "LEVEL_SELECT"

            elif self.state == "SETTINGS":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.settings_wasd_btn.rect.collidepoint(event.pos):
                        self.move_scheme = "wasd"
                        self.state = "LEVEL_SELECT"
                    elif self.settings_arrows_btn.rect.collidepoint(event.pos):
                        self.move_scheme = "arrows"
                        self.state = "LEVEL_SELECT"
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.state = "LEVEL_SELECT"

            elif self.state == "CONFIRM_START":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.confirm_yes_btn.is_clicked(event):
                        self.start_game(self.pending_level)
                        self.pending_level = None
                    elif self.confirm_no_btn.is_clicked(event):
                        self.state = "LEVEL_SELECT"
                        self.pending_level = None
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.state = "LEVEL_SELECT"
                        self.pending_level = None

            elif self.state == "RECHARGE_SHOP":
                if self.show_recharge_popup:
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        self.show_recharge_popup = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.recharge_shop_close_btn.rect.collidepoint(event.pos):
                        self.state = "LEVEL_SELECT"
                    elif self.ad_btn.rect.collidepoint(event.pos):
                        threading.Thread(target=play_ad_video, daemon=True).start()
                        self.coupons += 999
                        self.show_recharge_popup = True
                    else:
                        for btn in self.recharge_btns:
                            if btn.rect.collidepoint(event.pos):
                                self.coupons += btn.price * 10
                                self.show_recharge_popup = True
                                break
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.state = "LEVEL_SELECT"

            elif self.state == "PAUSED":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.pause_continue_btn.rect.collidepoint(event.pos):
                        self.state = self.pre_pause_state
                    elif self.pause_restart_btn.rect.collidepoint(event.pos):
                        self.reset()
                    elif self.pause_menu_btn.rect.collidepoint(event.pos):
                        self.reset()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == "PLAYING":
                        self.pre_pause_state = self.state
                        self.state = "PAUSED"
                    elif self.state == "PAUSED":
                        self.state = self.pre_pause_state
                if self.state == "GAME_OVER" or self.state == "VICTORY":
                    if event.key == pygame.K_r:
                        self.reset()

    def update(self):
        if self.state in ("LEVEL_SELECT", "PAUSED", "CONFIRM_START", "SETTINGS", "FIGHTER_SELECT"):
            return
        if self.state == "PLAYING":
            # 给雷火战机的追踪弹设置敌人引用
            if self.player.skin == "leihuo":
                self.player.set_enemy_group(self.enemies)
            self.player.update()
            self.enemies.update()
            hits = pygame.sprite.groupcollide(self.enemies, self.player.bullets, False, True)
            for enemy, bullets in hits.items():
                for bullet in bullets:
                    points = enemy.hit()
                    if points > 0:
                        self.score += points
                        exp = Explosion(enemy.rect.centerx, enemy.rect.centery)
                        self.explosions.add(exp)
                    else:
                        self.score += points
            all_enemy_bullets = pygame.sprite.Group()
            for enemy in self.enemies:
                all_enemy_bullets.add(enemy.bullets.sprites())
            if pygame.sprite.spritecollide(self.player, all_enemy_bullets, True):
                if self.player.hit():
                    self.state = "GAME_OVER"
            if pygame.sprite.spritecollide(self.player, self.enemies, False):
                if self.player.hit():
                    self.state = "GAME_OVER"
            for enemy in self.enemies:
                if isinstance(enemy, LaserTurretEnemy) and enemy.laser_active and self.player.invincible == 0:
                    if self._line_rect_collision(enemy.laser_start, enemy.laser_end, self.player.rect, 6):
                        if self.player.hit():
                            self.state = "GAME_OVER"
            self.explosions.update()
            if len(self.enemies) == 0:
                if not self.boss_spawned:
                    self.boss_spawned = True
                    self.play_boss_intro()
                    self.spawn_boss()
                    self.player.invincible = 60
                else:
                    self.state = "VICTORY"
                    if self.current_level >= self.highest_unlocked_level and self.current_level < self.max_implemented_level:
                        self.highest_unlocked_level = self.current_level + 1

    def play_boss_intro(self):
        try:
            cap = cv2.VideoCapture(self.boss_video_path)
            if not cap.isOpened():
                print(f"警告：无法打开视频文件 {self.boss_video_path}")
                return
            video_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            video_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            if fps <= 0:
                fps = 30
            scale = max(SCREEN_WIDTH / video_width, SCREEN_HEIGHT / video_height)
            new_w = int(video_width * scale)
            new_h = int(video_height * scale)
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frame_resized = cv2.resize(frame_rgb, (new_w, new_h))
                start_x = (new_w - SCREEN_WIDTH) // 2
                start_y = (new_h - SCREEN_HEIGHT) // 2
                frame_cropped = frame_resized[start_y:start_y + SCREEN_HEIGHT, start_x:start_x + SCREEN_WIDTH]
                frame_surface = pygame.surfarray.make_surface(frame_cropped.swapaxes(0, 1))
                screen.blit(frame_surface, (0, 0))
                if not hasattr(self, '_intro_text_timer'):
                    self._intro_text_timer = 120
                if self._intro_text_timer > 0:
                    warning_text = big_font.render("BOSS 即将出现！", True, RED)
                    text_rect = warning_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
                    screen.blit(warning_text, text_rect)
                    self._intro_text_timer -= 1
                pygame.display.flip()
                clock.tick(fps)
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        cap.release()
                        pygame.quit()
                        sys.exit()
                    if event.type == pygame.KEYDOWN:
                        cap.release()
                        return
            cap.release()
            if hasattr(self, '_intro_text_timer'):
                del self._intro_text_timer
        except Exception as e:
            print(f"播放视频失败: {e}")

    def _line_rect_collision(self, p1, p2, rect, thickness):
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        length = math.hypot(dx, dy)
        if length == 0:
            return False
        steps = max(1, int(length / 2))
        for i in range(steps + 1):
            t = i / steps
            cx = int(p1[0] + dx * t)
            cy = int(p1[1] + dy * t)
            test_rect = pygame.Rect(cx - thickness, cy - thickness, thickness * 2, thickness * 2)
            if test_rect.colliderect(rect):
                return True
        return False

    def draw_level_select(self):
        if menu_bg is not None:
            screen.blit(menu_bg, (0, 0))
        else:
            screen.fill(BLACK)
        for i in range(len(self.level_nodes) - 1):
            start_pos = self.level_nodes[i]
            end_pos = self.level_nodes[i + 1]
            pygame.draw.line(screen, ORANGE, start_pos, end_pos, 3)
        mouse_pos = pygame.mouse.get_pos()
        for i, pos in enumerate(self.level_nodes):
            level_num = i + 1
            unlocked = level_num <= self.highest_unlocked_level
            implemented = level_num <= self.max_implemented_level
            dist = math.hypot(mouse_pos[0] - pos[0], mouse_pos[1] - pos[1])
            hovered = dist <= self.level_radius

            if unlocked:
                circle_color = ORANGE
                border_color = WHITE
                text_color = WHITE
            elif implemented:
                # 关卡存在但被锁定 — 稍亮的暗色
                circle_color = (90, 40, 30)
                border_color = (160, 60, 60)
                text_color = (160, 140, 140)
            else:
                # 关卡未实现 — 纯暗灰色
                circle_color = (50, 50, 50)
                border_color = (80, 80, 80)
                text_color = (80, 80, 80)

            if hovered and unlocked:
                pygame.draw.circle(screen, (255, 200, 50), pos, self.level_radius + 5)

            pygame.draw.circle(screen, circle_color, pos, self.level_radius)
            pygame.draw.circle(screen, border_color, pos, self.level_radius, 2)
            num_text = font.render(str(level_num), True, text_color)
            num_rect = num_text.get_rect(center=pos)
            screen.blit(num_text, num_rect)

            # 未解锁关卡绘制锁图标
            if not unlocked:
                lock_x = pos[0]
                lock_y = pos[1] + self.level_radius + 10
                # 锁体
                lock_body = pygame.Rect(lock_x - 6, lock_y - 2, 12, 10)
                lock_color = (160, 60, 60) if implemented else (100, 100, 100)
                pygame.draw.rect(screen, lock_color, lock_body, border_radius=2)
                # 锁扣
                pygame.draw.arc(screen, lock_color,
                                (lock_x - 5, lock_y - 8, 10, 12), math.pi, 2 * math.pi, 2)
                # 钥匙孔
                pygame.draw.circle(screen, (30, 30, 30) if implemented else (50, 50, 50),
                                   (lock_x, lock_y + 3), 2)

        self.settings_btn.update(mouse_pos)
        draw_gear_button(screen, self.settings_btn.rect, self.settings_btn.is_hovered)

        # 绘制左上角"充值"按钮
        self.recharge_entry_btn.update(mouse_pos)
        self.recharge_entry_btn.draw_small(screen, small_font)

        # 点券余额（充值按钮下方）
        coupon_text = small_font.render(f"点券: {self.coupons}", True, CYAN)
        screen.blit(coupon_text, (14, 65))

        # 绘制右下角"战机"按钮
        self.fighter_btn.update(mouse_pos)
        self.fighter_btn.draw_small(screen, small_font)

        # 显示当前战机名称
        skin_info = FIGHTER_SKINS.get(self.current_skin, FIGHTER_SKINS["default"])
        skin_text = small_font.render(f"当前: {skin_info['name']}", True, CYAN)
        screen.blit(skin_text, (10, SCREEN_HEIGHT - 30))

    def draw_confirm_popup(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        popup_width = 400
        popup_height = 200
        popup_x = (SCREEN_WIDTH - popup_width) // 2
        popup_y = (SCREEN_HEIGHT - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        pygame.draw.rect(screen, DARK_GRAY, popup_rect, border_radius=15)
        pygame.draw.rect(screen, ORANGE, popup_rect, 3, border_radius=15)
        msg = f"开始第 {self.pending_level} 关"
        confirm_text = big_font.render(msg, True, WHITE)
        text_rect = confirm_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30))
        screen.blit(confirm_text, text_rect)
        mouse_pos = pygame.mouse.get_pos()
        self.confirm_yes_btn.update(mouse_pos)
        self.confirm_no_btn.update(mouse_pos)
        self.confirm_yes_btn.draw(screen)
        self.confirm_no_btn.draw(screen)

    def draw_coming_soon_popup(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))
        popup_width = 450
        popup_height = 220
        popup_x = (SCREEN_WIDTH - popup_width) // 2
        popup_y = (SCREEN_HEIGHT - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        pygame.draw.rect(screen, DARK_GRAY, popup_rect, border_radius=15)

        # 区分"关卡已锁定"和"敬请期待"
        if self.coming_soon_level <= self.max_implemented_level:
            # 关卡存在但被锁定
            pygame.draw.rect(screen, RED, popup_rect, 3, border_radius=15)
            title_text = big_font.render("关卡已锁定", True, RED)
            title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 45))
            screen.blit(title_text, title_rect)
            hint_text = small_font.render(
                f"请先通关第 {self.highest_unlocked_level} 关 才能解锁第 {self.coming_soon_level} 关",
                True, WHITE
            )
            hint_rect = hint_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 15))
            screen.blit(hint_text, hint_rect)
        else:
            # 真正的"敬请期待"
            pygame.draw.rect(screen, ORANGE, popup_rect, 3, border_radius=15)
            coming_text = big_font.render("敬请期待", True, ORANGE)
            coming_rect = coming_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 25))
            screen.blit(coming_text, coming_rect)
            hint_text = small_font.render(f"第 {self.coming_soon_level} 关 即将推出", True, WHITE)
            hint_rect = hint_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 35))
            screen.blit(hint_text, hint_rect)

        click_text = small_font.render("点击任意位置关闭", True, GRAY)
        click_rect = click_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 65))
        screen.blit(click_text, click_rect)

    def draw_settings(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        popup_width = 500
        popup_height = 300
        popup_x = (SCREEN_WIDTH - popup_width) // 2
        popup_y = (SCREEN_HEIGHT - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        pygame.draw.rect(screen, DARK_GRAY, popup_rect, border_radius=15)
        pygame.draw.rect(screen, CYAN, popup_rect, 3, border_radius=15)
        title_text = big_font.render("设置", True, CYAN)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, popup_y + 60))
        screen.blit(title_text, title_rect)
        scheme_text = small_font.render(f"当前移动方式: {'WASD' if self.move_scheme == 'wasd' else '方向键'}", True, WHITE)
        scheme_rect = scheme_text.get_rect(center=(SCREEN_WIDTH // 2, popup_y + 110))
        screen.blit(scheme_text, scheme_rect)
        mouse_pos = pygame.mouse.get_pos()
        self.settings_wasd_btn.update(mouse_pos)
        self.settings_arrows_btn.update(mouse_pos)
        self.settings_wasd_btn.draw_small(screen, small_font)
        self.settings_arrows_btn.draw_small(screen, small_font)

    def draw_fighter_select(self):
        """绘制战机选择界面"""
        # 先绘制关卡选择界面作为背景
        self.draw_level_select()
        # 再覆盖半透明遮罩
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))

        card_width = 170
        card_height = 250
        card_gap = 30
        total_width = len(FIGHTER_SKINS) * card_width + (len(FIGHTER_SKINS) - 1) * card_gap
        panel_x = SCREEN_WIDTH // 2 - total_width // 2
        panel_y = SCREEN_HEIGHT // 2 - 210

        mouse_pos = pygame.mouse.get_pos()

        for i, (skin_key, skin_data) in enumerate(FIGHTER_SKINS.items()):
            cx = panel_x + i * (card_width + card_gap)
            cy = panel_y
            card_rect = pygame.Rect(cx, cy, card_width, card_height)

            # 判断悬停、选中
            hovered = card_rect.collidepoint(mouse_pos)
            selected = (skin_key == self.selected_skin_preview)

            # 背景
            if selected:
                bg_color = (60, 80, 140)
                border_color = CYAN
            elif hovered:
                bg_color = (50, 55, 75)
                border_color = YELLOW
            else:
                bg_color = (35, 38, 55)
                border_color = GRAY

            pygame.draw.rect(screen, bg_color, card_rect, border_radius=12)
            pygame.draw.rect(screen, border_color, card_rect, 3, border_radius=12)

            # 战机预览图
            try:
                preview_img = pygame.image.load(resource_path(skin_data["image_file"])).convert_alpha()
                # 去除白色和黑色背景
                for py in range(preview_img.get_height()):
                    for px in range(preview_img.get_width()):
                        color = preview_img.get_at((px, py))
                        if len(color) >= 4 and color[3] == 0:
                            continue
                        gray = color[0] * 0.299 + color[1] * 0.587 + color[2] * 0.114
                        if gray >= 250 or gray <= 20:
                            preview_img.set_at((px, py), (0, 0, 0, 0))
                # 缩放到卡片内
                pw = preview_img.get_width()
                ph = preview_img.get_height()
                preview_scale = 100 / max(pw, ph)
                nw = max(int(pw * preview_scale), 30)
                nh = max(int(ph * preview_scale), 30)
                preview_img = pygame.transform.scale(preview_img, (nw, nh))
                img_rect = preview_img.get_rect(center=(cx + card_width // 2, cy + 55))
                screen.blit(preview_img, img_rect)
            except Exception:
                # 降级：绘制简易战机形状
                draw_x = cx + card_width // 2
                draw_y = cy + 45
                color = (100, 180, 255) if skin_key == "default" else (255, 100, 60)
                pygame.draw.polygon(screen, color, [(draw_x, draw_y - 25), (draw_x + 12, draw_y + 10), (draw_x - 12, draw_y + 10)])
                pygame.draw.polygon(screen, color, [(draw_x - 3, draw_y - 2), (draw_x - 20, draw_y + 20), (draw_x - 3, draw_y + 15)])
                pygame.draw.polygon(screen, color, [(draw_x + 3, draw_y - 2), (draw_x + 20, draw_y + 20), (draw_x + 3, draw_y + 15)])

            # 战机名称（第一行）
            name_text = small_font.render(skin_data["name"], True, WHITE)
            name_rect = name_text.get_rect(center=(cx + card_width // 2, cy + 125))
            screen.blit(name_text, name_rect)

            # 能力简述（第二行，白色）
            ability_text = small_font.render(skin_data["ability"], True, WHITE)
            ability_rect = ability_text.get_rect(center=(cx + card_width // 2, cy + 155))
            screen.blit(ability_text, ability_rect)

            # 获取价格信息
            price = skin_data.get("price", 0)
            owned = self.unlocked_skins.get(skin_key, skin_key == "default")

            # 未解锁的付费战机显示购买信息
            if not owned and price > 0:
                # 显示价格和购买按钮
                price_text = small_font.render(f"💰 {price} 点券", True, ORANGE)
                price_rect = price_text.get_rect(center=(cx + card_width // 2, cy + 195))
                screen.blit(price_text, price_rect)
                if self.coupons >= price:
                    buy_text = small_font.render("点击购买", True, GREEN)
                else:
                    buy_text = small_font.render("点券不足", True, RED)
                buy_rect = buy_text.get_rect(center=(cx + card_width // 2, cy + 218))
                screen.blit(buy_text, buy_rect)

            # 选中标记
            if selected and owned:
                check_text = small_font.render("✓ 已选择", True, CYAN)
                check_rect = check_text.get_rect(center=(cx + card_width // 2, cy + 200))
                screen.blit(check_text, check_rect)
            elif owned:
                check_text = small_font.render("已拥有", True, GREEN)
                check_rect = check_text.get_rect(center=(cx + card_width // 2, cy + 200))
                screen.blit(check_text, check_rect)

        # 显示点券余额
        coupon_text = small_font.render(f"点券: {self.coupons}", True, CYAN)
        coupon_rect = coupon_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 140))
        screen.blit(coupon_text, coupon_rect)

        # 确认/取消按钮
        self.fighter_ok_btn.update(mouse_pos)
        self.fighter_cancel_btn.update(mouse_pos)
        self.fighter_ok_btn.draw_small(screen, small_font)
        self.fighter_cancel_btn.draw_small(screen, small_font)

        # 提示
        hint_text = small_font.render("点击卡片选择战机 | 按 ESC 返回", True, GRAY)
        hint_rect = hint_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 180))
        screen.blit(hint_text, hint_rect)

    def draw_recharge_shop(self):
        """绘制充值商店界面"""
        # 背景
        if menu_bg is not None:
            screen.blit(menu_bg, (0, 0))
        else:
            screen.fill(BLACK)
        # 半透明遮罩
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))

        # 标题
        title_text = big_font.render("💰 充值商店", True, YELLOW)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 40))
        screen.blit(title_text, title_rect)

        # 点券余额
        coupon_text = font.render(f"当前点券: {self.coupons}", True, CYAN)
        coupon_rect = coupon_text.get_rect(center=(SCREEN_WIDTH // 2, 75))
        screen.blit(coupon_text, coupon_rect)

        mouse_pos = pygame.mouse.get_pos()
        for btn in self.recharge_btns:
            btn.update(mouse_pos)
            btn.draw(screen)

        self.ad_btn.update(mouse_pos)
        self.ad_btn.draw(screen)

        self.recharge_shop_close_btn.update(mouse_pos)
        self.recharge_shop_close_btn.draw(screen)

        # 加载并展示 Recharge.jpg（如果存在）
        if self.recharge_popup_img is None:
            try:
                recharge_path = resource_path("Recharge.jpg")
                if os.path.exists(recharge_path):
                    img = pygame.image.load(recharge_path).convert_alpha()
                    img = pygame.transform.scale(img, (200, 200))
                    self.recharge_popup_img = img
            except Exception:
                self.recharge_popup_img = None

        if self.show_recharge_popup and self.recharge_popup_img is not None:
            # 充值成功弹窗
            popup_w, popup_h = 280, 280
            popup_x = (SCREEN_WIDTH - popup_w) // 2
            popup_y = (SCREEN_HEIGHT - popup_h) // 2
            pygame.draw.rect(screen, DARK_GRAY, (popup_x, popup_y, popup_w, popup_h), border_radius=15)
            pygame.draw.rect(screen, YELLOW, (popup_x, popup_y, popup_w, popup_h), 3, border_radius=15)
            img_rect = self.recharge_popup_img.get_rect(center=(SCREEN_WIDTH // 2, popup_y + 110))
            screen.blit(self.recharge_popup_img, img_rect)
            success_text = font.render("充值成功！", True, GREEN)
            success_rect = success_text.get_rect(center=(SCREEN_WIDTH // 2, popup_y + 230))
            screen.blit(success_text, success_rect)
            close_text = small_font.render("点击任意位置关闭", True, GRAY)
            close_rect = close_text.get_rect(center=(SCREEN_WIDTH // 2, popup_y + 260))
            screen.blit(close_text, close_rect)

    def draw_game(self):
        if background_img is not None:
            screen.blit(background_img, (0, 0))
        else:
            screen.fill(BLACK)

        self.player.bullets.draw(screen)
        for enemy in self.enemies:
            enemy.bullets.draw(screen)

        self.enemies.draw(screen)
        screen.blit(self.player.image, self.player.rect)
        self.player.draw_health_bar(screen)

        for enemy in self.enemies:
            if isinstance(enemy, (Enemy, TurretEnemy, Boss)):
                bar_width = enemy.rect.width
                bar_height = 5
                fill = (enemy.health / enemy.max_health) * bar_width
                outline_rect = pygame.Rect(enemy.rect.x, enemy.rect.y - 8, bar_width, bar_height)
                fill_rect = pygame.Rect(enemy.rect.x, enemy.rect.y - 8, fill, bar_height)
                pygame.draw.rect(screen, RED, fill_rect)
                pygame.draw.rect(screen, WHITE, outline_rect, 1)

        for enemy in self.enemies:
            if isinstance(enemy, LaserTurretEnemy):
                if enemy.state == "tracking":
                    start, end = enemy.get_tracking_line()
                    pygame.draw.line(screen, (0, 100, 200, 100), start, end, 1)
                elif enemy.laser_active:
                    start, end = enemy.get_laser_line()
                    for thickness in range(6, 2, -1):
                        alpha = 80 - (6 - thickness) * 15
                        pygame.draw.line(screen, (255, 50, 50, alpha), start, end, thickness)
                    pygame.draw.line(screen, (255, 80, 80), start, end, 3)

        self.explosions.draw(screen)

        score_text = font.render(f"得分: {self.score}", True, WHITE)
        screen.blit(score_text, (10, 10))
        level_text = small_font.render(f"第 {self.current_level} 关", True, WHITE)
        screen.blit(level_text, (10, 50))
        skin_info = FIGHTER_SKINS.get(self.current_skin, FIGHTER_SKINS["default"])
        skin_text = small_font.render(f"战机: {skin_info['name']}", True, CYAN)
        screen.blit(skin_text, (10, 78))

    def draw_game_over(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))
        game_over_text = big_font.render("游戏结束", True, RED)
        text_rect = game_over_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 40))
        screen.blit(game_over_text, text_rect)
        score_text = font.render(f"最终得分: {self.score}", True, WHITE)
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20))
        screen.blit(score_text, score_rect)
        restart_text = small_font.render("按 R 键重新开始", True, GRAY)
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 60))
        screen.blit(restart_text, restart_rect)

    def draw_victory(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))
        victory_text = big_font.render("胜利！", True, GREEN)
        text_rect = victory_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 40))
        screen.blit(victory_text, text_rect)
        score_text = font.render(f"最终得分: {self.score}", True, WHITE)
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20))
        screen.blit(score_text, score_rect)
        restart_text = small_font.render("按 R 键重新开始", True, GRAY)
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 60))
        screen.blit(restart_text, restart_rect)

    def draw_pause(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))
        pause_text = big_font.render("暂停", True, YELLOW)
        text_rect = pause_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 120))
        screen.blit(pause_text, text_rect)
        mouse_pos = pygame.mouse.get_pos()
        self.pause_continue_btn.update(mouse_pos)
        self.pause_restart_btn.update(mouse_pos)
        self.pause_menu_btn.update(mouse_pos)
        self.pause_continue_btn.draw(screen)
        self.pause_restart_btn.draw(screen)
        self.pause_menu_btn.draw(screen)

    def draw(self):
        if self.state == "LEVEL_SELECT":
            self.draw_level_select()
        elif self.state == "CONFIRM_START":
            self.draw_confirm_popup()
        elif self.state == "SETTINGS":
            self.draw_settings()
        elif self.state == "FIGHTER_SELECT":
            self.draw_fighter_select()
        elif self.state in ("PLAYING", "PAUSED"):
            self.draw_game()
        elif self.state == "GAME_OVER":
            self.draw_game_over()
        elif self.state == "VICTORY":
            self.draw_victory()

        if self.state == "RECHARGE_SHOP":
            self.draw_recharge_shop()

        if self.show_coming_soon and self.state == "LEVEL_SELECT":
            self.draw_coming_soon_popup()
        if self.state == "PAUSED":
            self.draw_pause()

        pygame.display.flip()

def play_ad_video():
    """播放广告视频 Advertisement.mp4，必须看满 15 秒才可获得点券"""
    video_path = resource_path("Advertisement.mp4")
    print(f"[DEBUG] play_ad_video() called, path={video_path}")
    if not os.path.exists(video_path):
        print(f"警告：找不到广告视频 {video_path}")
        return False
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"警告：无法打开广告视频 {video_path}")
        return False
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 24.0
    required_seconds = 15
    total_frames = int(required_seconds * fps)
    elapsed_frames = 0
    print(f"广告视频 FPS: {fps}, 需要观看 {required_seconds} 秒 ({total_frames} 帧)")
    clock_video = pygame.time.Clock()
    try:
        while elapsed_frames < total_frames:
            ret, frame = cap.read()
            if not ret:
                # 视频播完但时间不够，重新开始
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue
            frame = cv2.resize(frame, (SCREEN_WIDTH, SCREEN_HEIGHT))
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame_surface = pygame.image.frombuffer(frame_rgb.tobytes(), frame.shape[1::-1], "RGB")
            screen.blit(frame_surface, (0, 0))
            
            remaining = required_seconds - int(elapsed_frames / fps)
            hint_surf = big_font.render(f"广告播放中... {remaining} 秒后获得 999 点券", True, CYAN)
            hint_rect = hint_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            # 绘制半透明背景
            bg_surf = pygame.Surface((hint_surf.get_width() + 40, hint_surf.get_height() + 20), pygame.SRCALPHA)
            bg_surf.fill((0, 0, 0, 160))
            bg_rect = bg_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            screen.blit(bg_surf, bg_rect)
            screen.blit(hint_surf, hint_rect)
            
            pygame.display.flip()
            # 消耗所有事件，不可跳过
            for _ in pygame.event.get():
                pass
            elapsed_frames += 1
            clock_video.tick(fps)
    except Exception as e:
        print(f"播放广告视频时出错: {e}")
        return False
    finally:
        cap.release()
    print("[DEBUG] play_ad_video() finished")
    return True

def play_opening_video():
    """播放开场视频 Log_in.mp4，不可跳过"""
    video_path = resource_path("Log_in.mp4")
    print(f"[DEBUG] play_opening_video() called, path={video_path}")
    if not os.path.exists(video_path):
        print(f"警告：找不到开场视频文件 {video_path}")
        return
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"警告：无法打开开场视频 {video_path}")
        return
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 24.0
    frame_delay = int(1000 / fps)
    print(f"开场视频 FPS: {fps}, frame_delay={frame_delay}ms")
    
    clock_video = pygame.time.Clock()
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frame = cv2.resize(frame, (SCREEN_WIDTH, SCREEN_HEIGHT))
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame_surface = pygame.image.frombuffer(frame_rgb.tobytes(), frame.shape[1::-1], "RGB")
            screen.blit(frame_surface, (0, 0))
            # 提示文字（半透明叠加）
            hint_surf = small_font.render("正在启动...", True, WHITE)
            hint_rect = hint_surf.get_rect(bottomright=(SCREEN_WIDTH - 20, SCREEN_HEIGHT - 20))
            screen.blit(hint_surf, hint_rect)
            pygame.display.flip()
            
            # 消耗所有事件但不处理，使得视频不可被跳过
            for _ in pygame.event.get():
                pass
            
            clock_video.tick(fps)
    except Exception as e:
        print(f"播放开场视频时出错: {e}")
    finally:
        cap.release()
    print("[DEBUG] play_opening_video() finished")

def main():
    play_opening_video()
    game = Game()
    running = True
    while running:
        game.handle_events()
        game.update()
        game.draw()
        clock.tick(FPS)
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()

