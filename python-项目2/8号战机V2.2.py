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

# 颜色定义
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 100, 255)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)

# ================= 字体设置（支持中文）=================
def get_font(size):
    """尝试获取支持中文的字体，失败则使用默认字体"""
    # 常见中文字体名称列表，按优先级尝试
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
    # 全部失败，使用默认字体（可能无法显示中文）
    return pygame.font.Font(None, size)

font = get_font(36)
big_font = get_font(72)
# =====================================================

class Player(pygame.sprite.Sprite):
    """玩家飞机"""
    def __init__(self):
        super().__init__()
        # 加载玩家飞机图片
        self.original_image = pygame.image.load("player_plane.jpg").convert_alpha()
        # 将灰度值 >= 250 的像素设为透明
        for y in range(self.original_image.get_height()):
            for x in range(self.original_image.get_width()):
                color = self.original_image.get_at((x, y))
                # 计算灰度值 (加权平均)
                gray = color[0] * 0.299 + color[1] * 0.587 + color[2] * 0.114
                if gray >= 250:
                    self.original_image.set_at((x, y), (0, 0, 0, 0))
        # 缩放为合适大小 (40x40)
        self.image = pygame.transform.scale(self.original_image, (40, 40))

        self.rect = self.image.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 80))
        self.speed = 5
        self.health = 5
        self.max_health = 5
        self.shoot_cooldown = 0
        self.shoot_delay = 2  # 射击间隔帧数
        self.bullets = pygame.sprite.Group()
        self.invincible = 0  # 受伤后短暂无敌帧数

    def update(self):
        keys = pygame.key.get_pressed()
        # 前后左右移动 (上下左右键)
        if keys[pygame.K_LEFT] and self.rect.left > 0:
            self.rect.x -= self.speed
        if keys[pygame.K_RIGHT] and self.rect.right < SCREEN_WIDTH:
            self.rect.x += self.speed
        if keys[pygame.K_UP] and self.rect.top > 0:
            self.rect.y -= self.speed
        if keys[pygame.K_DOWN] and self.rect.bottom < SCREEN_HEIGHT:
            self.rect.y += self.speed

        # 射击冷却
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1
        # 无敌冷却
        if self.invincible > 0:
            self.invincible -= 1

        # 玩家子弹更新
        self.bullets.update()

    def shoot(self):
        if self.shoot_cooldown == 0:
            bullet = Bullet(self.rect.centerx, self.rect.top, -8)  # 向上
            self.bullets.add(bullet)
            self.shoot_cooldown = self.shoot_delay

    def hit(self):
        if self.invincible == 0:
            self.health -= 1
            self.invincible = 60  # 1秒无敌
            if self.health <= 0:
                self.kill()
                return True  # 死亡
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
    # 类级别图片缓存，只加载一次
    _enemy_image = None

    def __init__(self, x, y, speed_x, speed_y, health=1, size=40):
        super().__init__()
        self.size = size
        # 加载敌方飞机图片（只加载一次）
        if Enemy._enemy_image is None:
            try:
                img = pygame.image.load("player_pyt.jpg").convert_alpha()
# 将灰度值 >= 250 的像素设为透明（与玩家飞机一致）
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
            # 回退方案：红色倒三角
            self.image = pygame.Surface((size, size), pygame.SRCALPHA)
            pygame.draw.polygon(self.image, RED, [(size//2, size), (0, 0), (size, 0)])

        self.rect = self.image.get_rect(center=(x, y))
        self.speed_x = speed_x
        self.speed_y = speed_y
        self.health = health
        self.max_health = health
        self.points = health * 100
        self.bullet_timer = random.randint(60, 120)  # 随机射击间隔
        self.bullets = pygame.sprite.Group()

    def update(self):
        self.rect.x += self.speed_x
        self.rect.y += self.speed_y

        # 边界反弹或移除 (简单处理: 超出屏幕则反向移动或销毁)
        if self.rect.left < 0 or self.rect.right > SCREEN_WIDTH:
            self.speed_x = -self.speed_x
        if self.rect.bottom > SCREEN_HEIGHT:
            self.rect.y = 0  # 重回顶部，或直接销毁，这里选择重回顶部
        if self.rect.top < 0:
            self.rect.y = 0

        # 射击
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
        # 加载炮塔图片（只加载一次）
        if TurretEnemy._turret_image is None:
            try:
                img = pygame.image.load("turret_enemy.jpg").convert_alpha()
                # 去除白色背景（将灰度值 >= 240 的像素设为透明）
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
        
        # 设置炮塔外观
        if TurretEnemy._turret_image is not None:
            self.image = pygame.transform.scale(TurretEnemy._turret_image, (self.size, self.size))
        else:
            # 回退方案：紫色六边形炮塔
            self.image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
            pygame.draw.polygon(self.image, (128, 0, 128), [
                (self.size//2, 0), (self.size-10, self.size//4), (self.size-10, self.size*3//4),
                (self.size//2, self.size), (10, self.size*3//4), (10, self.size//4)
            ])
        
        self.rect = self.image.get_rect(center=(x, y))
        self.health = 3  # 炮塔血量
        self.max_health = 3
        self.points = 300  # 击败炮塔得分
        self.bullet_timer = 120  # 发射间隔（2秒）
        self.bullets = pygame.sprite.Group()
        self.shoot_group_count = 0  # 当前发射的组数
        self.group_interval = 5  # 每组子弹发射间隔帧数

    def update(self):
        # 炮塔固定不动，只处理射击逻辑
        self.bullet_timer -= 1
        if self.bullet_timer <= 0:
            # 发射一组子弹
            self.shoot_group()
            self.shoot_group_count += 1
            
            # 完成5组发射后重置计时器
            if self.shoot_group_count >= 5:
                self.bullet_timer = 120  # 重置主计时器
                self.shoot_group_count = 0
            else:
                # 组间短间隔
                self.bullet_timer = self.group_interval
        
        self.bullets.update()

    def shoot_group(self):
        """发射一组5个360度分布的子弹"""
        bullet_count = 5  # 每组5个子弹
        bullet_speed = 4
        # 随机起始角度，让每组弹幕角度不同
        start_angle = random.randint(0, 360)
        
        for i in range(bullet_count):
            # 均匀分布360度计算角度
            angle = start_angle + (360 / bullet_count) * i
            rad = math.radians(angle)
            
            # 创建带角度的子弹（炮塔使用发光蓝色）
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
        # 加载激光炮塔图片
        if LaserTurretEnemy._laser_turret_image is None:
            try:
                img = pygame.image.load("laser_turret.jpg").convert_alpha()
                # 去除白色背景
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
        self.player_ref = player_ref  # 玩家引用，用于追踪
        
        # 激光攻击状态机
        self.track_timer = 0  # 追踪计时器（帧数）
        self.track_duration = 120  # 追踪2秒（120帧）
        self.hold_timer = 0  # 锁定停留计时器
        self.hold_duration = 60  # 红线停留1秒（60帧）
        self.hold_pos = (0, 0)  # 锁定时的玩家位置
        self.target_pos = (0, 0)  # 当前追踪位置
        self.laser_active = False  # 是否正在发射激光
        self.laser_timer = 0  # 激光持续计时器
        self.laser_duration = 60  # 激光持续60帧
        self.laser_start = (0, 0)  # 激光起点
        self.laser_end = (0, 0)  # 激光终点
        self.bullets = pygame.sprite.Group()  # 空子弹组（兼容现有逻辑）
        self.state = "tracking"  # 状态: tracking, holding, firing

    def update(self):
        """更新激光炮塔状态"""
        if self.player_ref is None:
            return
        
        if self.state == "tracking":
            # 追踪阶段：红线跟随玩家
            self.track_timer += 1
            self.target_pos = self.player_ref.rect.center  # 实时追踪玩家位置
            
            if self.track_timer >= self.track_duration:
                # 锁定玩家位置，进入停留阶段
                self.hold_pos = self.player_ref.rect.center
                self.target_pos = self.hold_pos
                self.state = "holding"
                self.hold_timer = self.hold_duration
        
        elif self.state == "holding":
            # 红线停留阶段（0.2秒）
            self.hold_timer -= 1
            if self.hold_timer <= 0:
                # 发射激光
                self.fire_laser()
                self.state = "firing"
        
        elif self.state == "firing":
            # 激光持续中
            self.laser_timer -= 1
            if self.laser_timer <= 0:
                self.laser_active = False
                self.state = "tracking"
                self.track_timer = 0  # 重新开始追踪

    def fire_laser(self):
        """发射粗蓝色激光，激光延伸到屏幕边缘"""
        if self.player_ref is None:
            return
        self.laser_active = True
        self.laser_timer = self.laser_duration
        self.laser_start = self.rect.center
        # 计算方向并延伸到屏幕边缘
        target = self.hold_pos  # 使用停留阶段锁定的位置
        dx = target[0] - self.laser_start[0]
        dy = target[1] - self.laser_start[1]
        length = math.hypot(dx, dy)
        if length == 0:
            # 如果重合，默认向下发射
            dx, dy = 0, 1
            length = 1
        # 归一化方向
        ux = dx / length
        uy = dy / length
        # 延伸到屏幕边缘（计算与屏幕边界的交点）
        max_dist = max(SCREEN_WIDTH, SCREEN_HEIGHT) * 2  # 足够延伸到屏幕外
        self.laser_end = (
            int(self.laser_start[0] + ux * max_dist),
            int(self.laser_start[1] + uy * max_dist)
        )

    def get_laser_line(self):
        """获取激光线段（起点和终点）"""
        return self.laser_start, self.laser_end

    def get_tracking_line(self):
        """获取追踪红线（起点和终点）"""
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
        # 加载Boss图片（只加载一次，使用已去除白色背景的图片）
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
            # 回退方案：用形状绘制Boss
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
        # ===== 新增：弹幕攻击系统 =====
        self.attack_mode = "normal"  # 攻击模式: normal, circle, spiral
        self.attack_timer = 0  # 当前攻击模式持续时间
        self.attack_duration = 180  # 每种攻击模式持续3秒（180帧）
        self.spiral_angle = 0  # 螺旋弹幕当前角度
        self.circle_burst_count = 0  # 圆形弹幕爆发计数


    def update(self):
        # Boss 移动模式
        self.pattern_timer += 1
        if self.pattern_timer < 100:
            # 左右移动
            self.rect.x += self.speed_x
            if self.rect.left < 0 or self.rect.right > SCREEN_WIDTH:
                self.speed_x = -self.speed_x
        else:
            # 小幅上下移动
            self.rect.y += self.speed_y
            if self.rect.top < 50 or self.rect.bottom > 200:
                self.speed_y = -self.speed_y
            if self.pattern_timer > 200:
                self.pattern_timer = 0

        # ===== 新增：更新攻击模式 =====
        self.attack_timer += 1
        if self.attack_timer >= self.attack_duration:
            self.attack_timer = 0
            # 随机切换攻击模式
            modes = ["normal", "circle", "spiral"]
            self.attack_mode = random.choice(modes)
            self.circle_burst_count = 0
            self.spiral_angle = 0

        # 射击（根据攻击模式调整射击频率）
        if self.attack_mode == "normal":
            self.bullet_timer -= 1
            if self.bullet_timer <= 0:
                self.shoot()
                self.bullet_timer = 20
        elif self.attack_mode == "circle":
            # 圆形弹幕：每30帧发射一次
            self.bullet_timer -= 1
            if self.bullet_timer <= 0:
                self.shoot_circle()
                self.bullet_timer = 30
                self.circle_burst_count += 1
        elif self.attack_mode == "spiral":
            # 螺旋弹幕：每3帧发射一次（快速旋转）
            self.bullet_timer -= 1
            if self.bullet_timer <= 0:
                self.shoot_spiral()
                self.bullet_timer = 3  # 快速发射

        self.bullets.update()

    def shoot(self):
        """原有的扇形攻击"""
        for angle in [-15, 0, 15]:
            bullet = EnemyBullet(self.rect.centerx, self.rect.bottom, 4, angle)
            self.bullets.add(bullet)

    def shoot_circle(self):
        """360度圆形弹幕攻击"""
        # 发射子弹数量
        bullet_count = 24  # 24颗子弹形成圆形
        bullet_speed = 3
        
        for i in range(bullet_count):
            # 计算角度（均匀分布360度）
            angle = (360 / bullet_count) * i
            # 添加一些随机偏移，让弹幕看起来更自然
            angle += random.uniform(-5, 5)
            
            # 使用EnemyBullet的角度参数来设置方向
            bullet = EnemyBullet(
                self.rect.centerx, 
                self.rect.centery,  # 从Boss中心发射
                bullet_speed, 
                angle
            )
            self.bullets.add(bullet)

    def shoot_spiral(self):
        """螺旋弹幕攻击"""
        # 每次螺旋角度递增
        self.spiral_angle += 15  # 每次旋转15度
        if self.spiral_angle >= 360:
            self.spiral_angle -= 360
        
        # 发射3颗子弹，形成旋转的弹幕
        bullet_speed = 4
        for i in range(3):
            angle = self.spiral_angle + (i * 120)  # 三束弹幕各间隔120度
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
            return 5000  # Boss 分数
        return 0

class Explosion(pygame.sprite.Sprite):
    """爆炸动画精灵 - 预加载视频帧，支持绿色背景去除"""
    _frames_cache = None  # 类级别缓存：所有帧的pygame surface列表
    _frame_delay = 2  # 每帧显示2个游戏帧（减少播放速度）

    @classmethod
    def load_frames(cls, video_path):
        """预加载并处理视频帧（去绿色背景）"""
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
            # 计算缩放因子（目标尺寸约80x80）
            target_size = 100
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                # BGR -> RGB
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w = frame_rgb.shape[:2]
                # 缩放到目标大小
                scale = target_size / max(w, h)
                new_w, new_h = int(w * scale), int(h * scale)
                frame_resized = cv2.resize(frame_rgb, (new_w, new_h))
                # 转换为pygame surface，去除绿色背景
                surf = pygame.Surface((new_w, new_h), pygame.SRCALPHA)
                for y in range(new_h):
                    for x in range(new_w):
                        r, g, b = frame_resized[y, x]
                        # 绿色背景去除：绿色通道明显高于红蓝即为绿幕
                        if g > 100 and g > r * 1.3 and g > b * 1.3:
                            # 设为透明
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
            # 如果帧未加载，创建一个简单的圆形爆炸动画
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
        """更新动画帧，返回True表示动画播放完毕"""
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

class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        """重置游戏数据，开始第一关"""
        self.player = Player()
        self.enemies = pygame.sprite.Group()
        self.all_sprites = pygame.sprite.Group(self.player)
        self.explosions = pygame.sprite.Group()  # 爆炸动画精灵组
        self.score = 0
        self.level = 1
        self.state = "PLAYING"  # 状态: PLAYING, LEVEL_COMPLETE, GAME_OVER, VICTORY
        self.level_clear_display = 0  # 过关显示计时
        self.boss_intro_played = False  # Boss出场视频是否已播放
        self.boss_video_path = r"E:/python-项目2/boss_appear.mp4"
        # 预加载爆炸视频帧（如果尚未加载）
        if Explosion._frames_cache is None:
            Explosion.load_frames(r"E:/python-项目2/xg_explosion.mp4")
        self.create_level(1)
        #上方视频播放有问题后续需要把视频放在同一个文件夹
    def create_level(self, level):
        """根据关卡生成敌人"""
        self.enemies.empty()
        self.explosions.empty()  # 清除上一关的爆炸动画残留
        if level == 1:
            # 第一关：8个普通敌机
            for i in range(8):
                x = random.randint(50, SCREEN_WIDTH - 50)
                y = random.randint(50, 200)
                enemy = Enemy(x, y, random.choice([-2, 2]), random.randint(1, 3))
                self.enemies.add(enemy)
            # 新增：添加两个360度弹幕炮塔
            turret1 = TurretEnemy(200, 150)  # 左侧炮塔
            turret2 = TurretEnemy(600, 150)  # 右侧炮塔
            self.enemies.add(turret1)
            self.enemies.add(turret2)
            # 新增：添加激光炮塔（屏幕顶部中央）
            laser_turret = LaserTurretEnemy(SCREEN_WIDTH // 2, 80, self.player)
            self.enemies.add(laser_turret)
        elif level == 2:
            # 第二关：Boss
            boss = Boss()
            self.enemies.add(boss)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and self.state == "PLAYING":
                    self.player.shoot()
                # 过关后按任意键继续
                if self.state == "LEVEL_COMPLETE":
                    self.next_level()
                if self.state == "GAME_OVER" or self.state == "VICTORY":
                    if event.key == pygame.K_r:  # 按R重新开始
                        self.reset()

    def update(self):
        if self.state == "PLAYING":
            self.player.update()
            self.enemies.update()

            # 玩家射击 (按住空格持续射击)
            keys = pygame.key.get_pressed()
            if keys[pygame.K_SPACE]:
                self.player.shoot()

            # 碰撞检测：玩家子弹 vs 敌人
            hits = pygame.sprite.groupcollide(self.enemies, self.player.bullets, False, True)
            for enemy, bullets in hits.items():
                for bullet in bullets:
                    points = enemy.hit()
                    if points > 0:
                        self.score += points
                        # 敌机被摧毁，在当前位置播放爆炸动画
                        exp = Explosion(enemy.rect.centerx, enemy.rect.centery)
                        self.explosions.add(exp)
                    else:
                        self.score += points

            # 碰撞检测：敌人子弹 vs 玩家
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

            # 激光炮塔：检测粗蓝色激光是否击中玩家
            for enemy in self.enemies:
                if isinstance(enemy, LaserTurretEnemy) and enemy.laser_active and self.player.invincible == 0:
                    # 矩形与厚线段碰撞检测（激光粗6像素）
                    if self._line_rect_collision(enemy.laser_start, enemy.laser_end, self.player.rect, 6):
                        if self.player.hit():
                            self.state = "GAME_OVER"

            # 更新爆炸动画
            self.explosions.update()

            # 检查是否通关当前关卡
            if len(self.enemies) == 0:
                if self.level == 2:
                    self.state = "VICTORY"
                else:
                    self.state = "LEVEL_COMPLETE"
                    self.level_clear_display = 120  # 显示2秒

        # 过关显示计时
        if self.state == "LEVEL_COMPLETE":
            self.level_clear_display -= 1
            if self.level_clear_display <= 0:
                self.next_level()

    def play_boss_intro(self):
        """播放Boss出场视频"""
        try:
            cap = cv2.VideoCapture(self.boss_video_path)
            if not cap.isOpened():
                print(f"警告：无法打开视频文件 {self.boss_video_path}")
                return

            # 获取视频的原始尺寸
            video_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            video_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            if fps <= 0:
                fps = 30  # 默认帧率

            # 计算缩放比例，保持宽高比填满屏幕
            scale = max(SCREEN_WIDTH / video_width, SCREEN_HEIGHT / video_height)
            new_w = int(video_width * scale)
            new_h = int(video_height * scale)

            # 播放视频
            while True:
                ret, frame = cap.read()
                if not ret:
                    break  # 视频结束

                # BGR转RGB
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                # 缩放并裁剪中心
                frame_resized = cv2.resize(frame_rgb, (new_w, new_h))
                start_x = (new_w - SCREEN_WIDTH) // 2
                start_y = (new_h - SCREEN_HEIGHT) // 2
                frame_cropped = frame_resized[start_y:start_y + SCREEN_HEIGHT, start_x:start_x + SCREEN_WIDTH]

                # 转换为pygame surface
                frame_surface = pygame.surfarray.make_surface(frame_cropped.swapaxes(0, 1))
                screen.blit(frame_surface, (0, 0))

                # 显示"Boss出现"提示文字
                if not hasattr(self, '_intro_text_timer'):
                    self._intro_text_timer = 120  # 显示2秒
                if self._intro_text_timer > 0:
                    warning_text = big_font.render("BOSS 即将出现！", True, RED)
                    text_rect = warning_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
                    screen.blit(warning_text, text_rect)
                    self._intro_text_timer -= 1

                pygame.display.flip()

                # 控制播放速度
                clock.tick(fps)

                # 允许跳过视频（按任意键或空格）
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        cap.release()
                        pygame.quit()
                        sys.exit()
                    if event.type == pygame.KEYDOWN:
                        cap.release()
                        return

            cap.release()
            # 清除文本计时器
            if hasattr(self, '_intro_text_timer'):
                del self._intro_text_timer

        except Exception as e:
            print(f"播放视频失败: {e}")

    def next_level(self):
        """进入下一关"""
        self.level += 1
        self.explosions.empty()  # 清除上一关的爆炸动画残留
        if self.level > 2:
            self.state = "VICTORY"
        elif self.level == 2 and not self.boss_intro_played:
            # 播放Boss出场视频
            self.boss_intro_played = True
            self.play_boss_intro()
            self.create_level(self.level)
            self.player.bullets.empty()
            self.player.invincible = 60
            self.state = "PLAYING"
        else:
            self.create_level(self.level)
            # 保留玩家状态，清空子弹
            self.player.bullets.empty()
            self.player.invincible = 60  # 进入新关卡短暂无敌
            self.state = "PLAYING"

    def _line_rect_collision(self, p1, p2, rect, thickness):
        """检测粗线段 (p1->p2, 半径为thickness/2) 与 rect 的碰撞"""
        # 计算线段方向
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        length = math.hypot(dx, dy)
        if length == 0:
            return rect.collidepoint(p1)
        
        # 单位方向向量
        ux = dx / length
        uy = dy / length
        
        half_thick = thickness / 2
        # 将rect视为4条边，检测是否有边与厚线段相交
        # 简化方法：检测矩形4个角点到线段的距离，以及线段端点是否在矩形内
        # 检测端点是否在矩形内
        if rect.collidepoint(p1) or rect.collidepoint(p2):
            return True
        
        # 检测矩形膨胀后的边界（用线段扫掠形状近似）
        corners = [
            rect.topleft, rect.topright,
            rect.bottomright, rect.bottomleft
        ]
        for corner in corners:
            # 点到线段距离
            vx = corner[0] - p1[0]
            vy = corner[1] - p1[1]
            proj = vx * ux + vy * uy
            proj = max(0, min(length, proj))
            closest_x = p1[0] + ux * proj
            closest_y = p1[1] + uy * proj
            dist = math.hypot(corner[0] - closest_x, corner[1] - closest_y)
            if dist <= half_thick:
                return True
        
        # 检测线段是否与矩形膨胀后的4条边相交
        inflated = rect.inflate(thickness, thickness)
        if inflated.collidepoint(p1) or inflated.collidepoint(p2):
            return True
        
        return False

    def draw(self):
        # 绘制背景地图
        if background_img is not None:
            screen.blit(background_img, (0, 0))
        else:
            screen.fill(BLACK)

        if self.state == "PLAYING" or self.state == "LEVEL_COMPLETE":
            # 绘制所有精灵（先绘制追踪线和激光）
            for enemy in self.enemies:
                if isinstance(enemy, LaserTurretEnemy):
                    # 绘制追踪红线
                    if not enemy.laser_active:
                        start, end = enemy.get_tracking_line()
                        if start != end:
                            pygame.draw.line(screen, (255, 50, 50), start, end, 2)
                    # 绘制粗蓝色激光
                    if enemy.laser_active:
                        start, end = enemy.get_laser_line()
                        if start != end:
                            pygame.draw.line(screen, (0, 100, 255), start, end, 10)
                            # 内层发光效果
                            pygame.draw.line(screen, (50, 200, 255), start, end, 4)
            
            screen.blit(self.player.image, self.player.rect)
            self.player.draw_health_bar(screen)
            for enemy in self.enemies:
                screen.blit(enemy.image, enemy.rect)
                # 敌人血条 (Boss和炮塔专属)
                if hasattr(enemy, 'max_health') and enemy.max_health > 1:
                    bar_width = enemy.rect.width
                    bar_height = 6
                    fill = (enemy.health / enemy.max_health) * bar_width
                    outline_rect = pygame.Rect(enemy.rect.x, enemy.rect.y - 10, bar_width, bar_height)
                    fill_rect = pygame.Rect(enemy.rect.x, enemy.rect.y - 10, fill, bar_height)
                    pygame.draw.rect(screen, RED, fill_rect)
                    pygame.draw.rect(screen, WHITE, outline_rect, 1)
                # 绘制敌人子弹
                enemy.bullets.draw(screen)
            # 绘制玩家子弹
            self.player.bullets.draw(screen)
            # 绘制爆炸动画
            self.explosions.draw(screen)

            # UI 文字
            level_text = font.render(f"关卡: {self.level}/2", True, WHITE)
            score_text = font.render(f"分数: {self.score}", True, WHITE)
            health_text = font.render(f"生命: {self.player.health}", True, WHITE)
            screen.blit(level_text, (10, 10))
            screen.blit(score_text, (SCREEN_WIDTH - 150, 10))
            screen.blit(health_text, (10, 50))

            if self.state == "LEVEL_COMPLETE":
                clear_text = big_font.render(f"第 {self.level} 关 通过！", True, GREEN)
                text_rect = clear_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2))
                screen.blit(clear_text, text_rect)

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

# 启动游戏
if __name__ == "__main__":
    game = Game()
    game.run()