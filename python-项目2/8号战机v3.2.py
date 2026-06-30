import pygame
import random
import sys
import math
import cv2
import numpy as np

# 初始化 Pygame
pygame.init()

# 屏幕设置
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("8号战机")
clock = pygame.time.Clock()
FPS = 60
# 加载背景地图
try:
    background_img = pygame.image.load("background_map.jpg").convert()
    background_img = pygame.transform.scale(background_img, (SCREEN_WIDTH, SCREEN_HEIGHT))
except Exception as e:
    print(f"警告：无法加载背景地图 background_map.jpg: {e}")
    background_img = None

# 加载主菜单背景图
menu_bg = None
try:
    menu_bg = pygame.image.load("ditu_zjm.jpg").convert()
    menu_bg = pygame.transform.scale(menu_bg, (SCREEN_WIDTH, SCREEN_HEIGHT))
except Exception as e:
    print(f"警告：无法加载主菜单背景图: {e}")

# 颜色定义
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

# ================= 字体设置（支持中文）=================
def get_font(size):
    """尝试获取支持中文的字体，失败则使用默认字体"""
    font_names = [
        'SimHei',                # Windows 黑体
        'Microsoft YaHei',       # Windows 微软雅黑
        'WenQuanYi Micro Hei',   # Linux 文泉驿微米黑
        'Noto Sans CJK SC',      # Linux 思源黑体
        'PingFang SC',           # macOS 苹方
        'Heiti SC',              # macOS 黑体
        'Arial Unicode MS'       # Windows / macOS 通用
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
# =====================================================

class Player(pygame.sprite.Sprite):
    """玩家飞机"""
    def __init__(self):
        super().__init__()
        self.original_image = pygame.image.load("player_plane.jpg").convert_alpha()
        for y in range(self.original_image.get_height()):
            for x in range(self.original_image.get_width()):
                color = self.original_image.get_at((x, y))
                gray = color[0] * 0.299 + color[1] * 0.587 + color[2] * 0.114
                if gray >= 250:
                    self.original_image.set_at((x, y), (0, 0, 0, 0))
        self.image = pygame.transform.scale(self.original_image, (40, 40))
        self.rect = self.image.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 80))
        self.speed = 5
        self.health = 5
        self.max_health = 5
        self.shoot_cooldown = 0
        self.shoot_delay = 2          # 每2帧发射一发子弹
        self.bullets = pygame.sprite.Group()
        self.invincible = 0

    def update(self):
        # WASD 移动
        keys = pygame.key.get_pressed()
        if keys[pygame.K_a] and self.rect.left > 0:
            self.rect.x -= self.speed
        if keys[pygame.K_d] and self.rect.right < SCREEN_WIDTH:
            self.rect.x += self.speed
        if keys[pygame.K_w] and self.rect.top > 0:
            self.rect.y -= self.speed
        if keys[pygame.K_s] and self.rect.bottom < SCREEN_HEIGHT:
            self.rect.y += self.speed

        # ---------- 自动开火（无需按任何键） ----------
        self.autofire()
        # --------------------------------------------

        if self.invincible > 0:
            self.invincible -= 1

        self.bullets.update()

    def autofire(self):
        """自动射击，受射速限制"""
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1
        else:
            self.shoot()
            self.shoot_cooldown = self.shoot_delay

    def shoot(self):
        bullet = Bullet(self.rect.centerx, self.rect.top, -8)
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
    """普通敌机"""
    _enemy_image = None

    def __init__(self, x, y, speed_x, speed_y, health=1, size=40):
        super().__init__()
        self.size = size
        if Enemy._enemy_image is None:
            try:
                img = pygame.image.load("player_pyt.jpg").convert_alpha()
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
    """360度弹幕炮塔敌人"""
    _turret_image = None

    def __init__(self, x, y):
        super().__init__()
        self.size = 50
        if TurretEnemy._turret_image is None:
            try:
                img = pygame.image.load("turret_enemy.jpg").convert_alpha()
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
            rad = math.radians(angle)
            
            bullet = EnemyBullet(
                self.rect.centerx,
                self.rect.centery,
                bullet_speed,
                angle,
                color=(0, 200, 255)
            )
            self.bullets.add(bullet)

    def hit(self, damage=1):
        self.health -= damage
        if self.health <= 0:
            self.kill()
            return self.points
        return 0

class LaserTurretEnemy(pygame.sprite.Sprite):
    """激光炮塔敌人 - 红线追踪玩家2秒后发射粗蓝色激光"""
    _laser_turret_image = None

    def __init__(self, x, y, player_ref):
        super().__init__()
        self.size = 45
        if LaserTurretEnemy._laser_turret_image is None:
            try:
                img = pygame.image.load("laser_turret.jpg").convert_alpha()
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
        self.laser_end = (
            int(self.laser_start[0] + ux * max_dist),
            int(self.laser_start[1] + uy * max_dist)
        )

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
    """Boss 敌机"""
    _boss_image = None

    def __init__(self):
        super().__init__()
        self.size = 120
        if Boss._boss_image is None:
            try:
                img = pygame.image.load("boss_boss.png").convert_alpha()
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
            angle = (360 / bullet_count) * i
            angle += random.uniform(-5, 5)
            
            bullet = EnemyBullet(
                self.rect.centerx, 
                self.rect.centery,
                bullet_speed, 
                angle
            )
            self.bullets.add(bullet)

    def shoot_spiral(self):
        self.spiral_angle += 15
        if self.spiral_angle >= 360:
            self.spiral_angle -= 360
        
        bullet_speed = 4
        for i in range(3):
            angle = self.spiral_angle + (i * 120)
            bullet = EnemyBullet(
                self.rect.centerx,
                self.rect.centery,
                bullet_speed,
                angle
            )
            self.bullets.add(bullet)

    def hit(self, damage=1):
        self.health -= damage
        if self.health <= 0:
            self.kill()
            return 5000
        return 0

class Explosion(pygame.sprite.Sprite):
    """爆炸动画精灵 - 预加载视频帧，支持绿色背景去除"""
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
            self._scaled_frames = [
                pygame.transform.scale(f, (new_w, new_h)) for f in self._frames
            ]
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
    """玩家子弹"""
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

class EnemyBullet(pygame.sprite.Sprite):
    """敌人子弹"""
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
    """可鼠标点击的按钮"""
    def __init__(self, x, y, width, height, text, text_color=WHITE,
                 bg_color=(60, 60, 60), hover_color=(100, 100, 100), border_color=WHITE):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.text_color = text_color
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.border_color = border_color
        self.is_hovered = False

    def update(self, mouse_pos):
        """更新按钮悬停状态"""
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    def draw(self, surface):
        """绘制按钮"""
        bg = self.hover_color if self.is_hovered else self.bg_color
        pygame.draw.rect(surface, bg, self.rect, border_radius=10)
        pygame.draw.rect(surface, self.border_color, self.rect, 2, border_radius=10)

        text_surf = font.render(self.text, True, self.text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

    def is_clicked(self, event):
        """检查按钮是否被点击"""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self.rect.collidepoint(event.pos)
        return False

class Game:
    def __init__(self):
        self._init_level_select()
        self._init_confirm_buttons()
        self.reset()
        self._init_pause_menu()

    def _init_level_select(self):
        """初始化关卡选择界面 - 8个橙色圆形节点"""
        self.level_nodes = [
            (150, 180), (350, 100), (500, 250), (650, 150),
            (500, 400), (250, 350), (100, 450), (400, 500)
        ]
        self.level_radius = 35

    def _init_confirm_buttons(self):
        btn_width = 150
        btn_height = 50
        spacing = 30
        total_width = btn_width * 2 + spacing
        start_x = (SCREEN_WIDTH - total_width) // 2
        base_y = SCREEN_HEIGHT // 2 + 60

        self.confirm_yes_btn = Button(
            start_x, base_y, btn_width, btn_height,
            "确认", GREEN, DARK_GRAY, GRAY, GREEN
        )
        self.confirm_no_btn = Button(
            start_x + btn_width + spacing, base_y, btn_width, btn_height,
            "取消", RED, DARK_GRAY, GRAY, RED
        )
        self.pending_level = None

    def _init_pause_menu(self):
        btn_width = 200
        btn_height = 50
        center_x = SCREEN_WIDTH // 2 - btn_width // 2
        center_y = SCREEN_HEIGHT // 2

        self.pause_continue_btn = Button(
            center_x, center_y - 80, btn_width, btn_height,
            "继续游戏", GREEN, DARK_GRAY, GRAY, GREEN
        )
        self.pause_restart_btn = Button(
            center_x, center_y - 10, btn_width, btn_height,
            "重新开始", YELLOW, DARK_GRAY, GRAY, YELLOW
        )
        self.pause_menu_btn = Button(
            center_x, center_y + 60, btn_width, btn_height,
            "返回关卡选择", CYAN, DARK_GRAY, GRAY, CYAN
        )

    def reset(self):
        self.player = Player()
        self.enemies = pygame.sprite.Group()
        self.all_sprites = pygame.sprite.Group(self.player)
        self.explosions = pygame.sprite.Group()
        self.score = 0
        self.state = "LEVEL_SELECT"
        self.pre_pause_state = "PLAYING"
        self.boss_spawned = False
        self.show_coming_soon = False
        self.coming_soon_level = 0
        self.boss_video_path = r"E:/python-项目2/boss_appear.mp4"
        self.pending_level = None
        if Explosion._frames_cache is None:
            Explosion.load_frames(r"E:/python-项目2/xg_explosion.mp4")

    def start_game(self, level=1):
        self.current_level = level
        self.player = Player()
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
            Explosion.load_frames(r"E:/python-项目2/xg_explosion.mp4")

    def create_level(self, level):
        self.enemies.empty()
        self.explosions.empty()

        if level == 1:
            for i in range(8):
                x = random.randint(50, SCREEN_WIDTH - 50)
                y = random.randint(50, 200)
                enemy = Enemy(x, y, random.choice([-2, 2]), random.randint(1, 3))
                self.enemies.add(enemy)
            turret1 = TurretEnemy(200, 150)
            turret2 = TurretEnemy(600, 150)
            self.enemies.add(turret1)
            self.enemies.add(turret2)
            laser_turret = LaserTurretEnemy(SCREEN_WIDTH // 2, 80, self.player)
            self.enemies.add(laser_turret)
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
            laser1 = LaserTurretEnemy(200, 60, self.player)
            laser2 = LaserTurretEnemy(600, 70, self.player)
            self.enemies.add(laser1)
            self.enemies.add(laser2)

    def spawn_boss(self):
        boss = Boss()
        self.enemies.add(boss)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            # 关卡选择
            if self.state == "LEVEL_SELECT":
                if self.show_coming_soon:
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        self.show_coming_soon = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for i, pos in enumerate(self.level_nodes):
                        dist = math.hypot(event.pos[0] - pos[0], event.pos[1] - pos[1])
                        if dist <= self.level_radius:
                            level_num = i + 1
                            if level_num <= 2:
                                self.pending_level = level_num
                                self.state = "CONFIRM_START"
                            else:
                                self.show_coming_soon = True
                                self.coming_soon_level = level_num
                            break

            # 确认开始弹窗
            if self.state == "CONFIRM_START":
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

            # 暂停菜单
            if self.state == "PAUSED":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.pause_continue_btn.rect.collidepoint(event.pos):
                        self.state = self.pre_pause_state
                    elif self.pause_restart_btn.rect.collidepoint(event.pos):
                        self.reset()
                    elif self.pause_menu_btn.rect.collidepoint(event.pos):
                        self.reset()

            # 全局键盘事件
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == "PLAYING":
                        self.pre_pause_state = self.state
                        self.state = "PAUSED"
                    elif self.state == "PAUSED":
                        self.state = self.pre_pause_state

                # ---------- 自动开火模式下，空格键不再用于射击 ----------
                # 已移除 K_SPACE 的射击处理
                # ----------------------------------------------------

                if self.state == "GAME_OVER" or self.state == "VICTORY":
                    if event.key == pygame.K_r:
                        self.reset()

    def update(self):
        if self.state in ("LEVEL_SELECT", "PAUSED", "CONFIRM_START"):
            return

        if self.state == "PLAYING":
            self.player.update()        # 内部自动调用 autofire()
            self.enemies.update()

            # 碰撞检测：玩家子弹 vs 敌人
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

            # 敌人子弹 vs 玩家
            all_enemy_bullets = pygame.sprite.Group()
            for enemy in self.enemies:
                all_enemy_bullets.add(enemy.bullets.sprites())
            if pygame.sprite.spritecollide(self.player, all_enemy_bullets, True):
                if self.player.hit():
                    self.state = "GAME_OVER"

            # 玩家与敌机碰撞
            if pygame.sprite.spritecollide(self.player, self.enemies, False):
                if self.player.hit():
                    self.state = "GAME_OVER"

            # 激光碰撞
            for enemy in self.enemies:
                if isinstance(enemy, LaserTurretEnemy) and enemy.laser_active and self.player.invincible == 0:
                    if self._line_rect_collision(enemy.laser_start, enemy.laser_end, self.player.rect, 6):
                        if self.player.hit():
                            self.state = "GAME_OVER"

            self.explosions.update()

            # 通关/Boss
            if len(self.enemies) == 0:
                if not self.boss_spawned:
                    self.boss_spawned = True
                    self.play_boss_intro()
                    self.spawn_boss()
                    self.player.invincible = 60
                else:
                    self.state = "VICTORY"

    # 以下方法保持不变（play_boss_intro, _line_rect_collision, draw_xxx 等）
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
        title_text = big_font.render("选择关卡", True, WHITE)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 50))
        screen.blit(title_text, title_rect)
        for i in range(len(self.level_nodes) - 1):
            start_pos = self.level_nodes[i]
            end_pos = self.level_nodes[i + 1]
            pygame.draw.line(screen, ORANGE, start_pos, end_pos, 3)
        mouse_pos = pygame.mouse.get_pos()
        for i, pos in enumerate(self.level_nodes):
            level_num = i + 1
            dist = math.hypot(mouse_pos[0] - pos[0], mouse_pos[1] - pos[1])
            hovered = dist <= self.level_radius
            if hovered:
                pygame.draw.circle(screen, (255, 200, 50), pos, self.level_radius + 5)
            pygame.draw.circle(screen, ORANGE, pos, self.level_radius)
            pygame.draw.circle(screen, WHITE, pos, self.level_radius, 2)
            num_text = font.render(str(level_num), True, WHITE)
            num_rect = num_text.get_rect(center=pos)
            screen.blit(num_text, num_rect)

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
        if self.pending_level == 1:
            msg = "开始第 1 关"
        else:
            msg = "开始第 2 关"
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
        popup_width = 420
        popup_height = 200
        popup_x = (SCREEN_WIDTH - popup_width) // 2
        popup_y = (SCREEN_HEIGHT - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        pygame.draw.rect(screen, DARK_GRAY, popup_rect, border_radius=15)
        pygame.draw.rect(screen, ORANGE, popup_rect, 3, border_radius=15)
        coming_text = big_font.render("敬请期待", True, ORANGE)
        coming_rect = coming_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 25))
        screen.blit(coming_text, coming_rect)
        hint_text = small_font.render(f"第 {self.coming_soon_level} 关 即将推出", True, WHITE)
        hint_rect = hint_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 35))
        screen.blit(hint_text, hint_rect)
        click_text = small_font.render("点击任意位置关闭", True, GRAY)
        click_rect = click_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 75))
        screen.blit(click_text, click_rect)

    def draw_pause_menu(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        pause_text = big_font.render("暂停", True, WHITE)
        pause_rect = pause_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 140))
        screen.blit(pause_text, pause_rect)
        mouse_pos = pygame.mouse.get_pos()
        self.pause_continue_btn.update(mouse_pos)
        self.pause_restart_btn.update(mouse_pos)
        self.pause_menu_btn.update(mouse_pos)
        self.pause_continue_btn.draw(screen)
        self.pause_restart_btn.draw(screen)
        self.pause_menu_btn.draw(screen)
        hint_text = small_font.render("按 Esc 继续游戏", True, GRAY)
        hint_rect = hint_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 130))
        screen.blit(hint_text, hint_rect)

    def draw(self):
        if background_img is not None:
            screen.blit(background_img, (0, 0))
        else:
            screen.fill(BLACK)

        if self.state == "LEVEL_SELECT":
            self.draw_level_select()
            if self.show_coming_soon:
                self.draw_coming_soon_popup()
        elif self.state == "CONFIRM_START":
            self.draw_level_select()
            self.draw_confirm_popup()
        elif self.state in ("PLAYING", "PAUSED"):
            for enemy in self.enemies:
                if isinstance(enemy, LaserTurretEnemy):
                    if not enemy.laser_active:
                        start, end = enemy.get_tracking_line()
                        if start != end:
                            pygame.draw.line(screen, (255, 50, 50), start, end, 2)
                    if enemy.laser_active:
                        start, end = enemy.get_laser_line()
                        if start != end:
                            pygame.draw.line(screen, (0, 100, 255), start, end, 10)
                            pygame.draw.line(screen, (50, 200, 255), start, end, 4)
            screen.blit(self.player.image, self.player.rect)
            self.player.draw_health_bar(screen)
            for enemy in self.enemies:
                screen.blit(enemy.image, enemy.rect)
                if hasattr(enemy, 'max_health') and enemy.max_health > 1:
                    bar_width = enemy.rect.width
                    bar_height = 6
                    fill = (enemy.health / enemy.max_health) * bar_width
                    outline_rect = pygame.Rect(enemy.rect.x, enemy.rect.y - 10, bar_width, bar_height)
                    fill_rect = pygame.Rect(enemy.rect.x, enemy.rect.y - 10, fill, bar_height)
                    pygame.draw.rect(screen, RED, fill_rect)
                    pygame.draw.rect(screen, WHITE, outline_rect, 1)
                enemy.bullets.draw(screen)
            self.player.bullets.draw(screen)
            self.explosions.draw(screen)
            level_text = font.render("关卡: 终极之战", True, WHITE)
            score_text = font.render(f"分数: {self.score}", True, WHITE)
            health_text = font.render(f"生命: {self.player.health}", True, WHITE)
            screen.blit(level_text, (10, 10))
            screen.blit(score_text, (SCREEN_WIDTH - 150, 10))
            screen.blit(health_text, (10, 50))
            if self.state == "PAUSED":
                self.draw_pause_menu()
        elif self.state == "GAME_OVER":
            over_text = big_font.render("游戏结束", True, RED)
            retry_text = font.render("按 R 键重新开始", True, WHITE)
            screen.blit(over_text, over_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50)))
            screen.blit(retry_text, retry_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 20)))
        elif self.state == "VICTORY":
            victory_text = big_font.render("恭喜通关！", True, YELLOW)
            score_text = font.render(f"最终分数: {self.score}", True, WHITE)
            retry_text = font.render("按 R 键重新开始", True, WHITE)
            screen.blit(victory_text, victory_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 60)))
            screen.blit(score_text, score_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2)))
            screen.blit(retry_text, retry_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 50)))
        pygame.display.flip()

    def run(self):
        while True:
            self.handle_events()
            self.update()
            self.draw()
            clock.tick(FPS)

if __name__ == "__main__":
    game = Game()
    game.run()