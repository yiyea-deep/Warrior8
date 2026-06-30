import pygame
import random
import sys
import math

# 初始化 Pygame
pygame.init()

# 屏幕设置
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("飞机闯关 - 两关制")
clock = pygame.time.Clock()
FPS = 60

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
        self.image = pygame.Surface((40, 40), pygame.SRCALPHA)
        # 用三角形绘制飞机
        pygame.draw.polygon(self.image, BLUE, [(20, 0), (0, 40), (40, 40)])
        self.rect = self.image.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 80))
        self.speed = 5
        self.health = 5
        self.max_health = 5
        self.shoot_cooldown = 0
        self.shoot_delay = 20  # 射击间隔帧数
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
    def __init__(self, x, y, speed_x, speed_y, health=1, size=30):
        super().__init__()
        self.size = size
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        # 倒三角表示敌机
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

class Boss(pygame.sprite.Sprite):
    """Boss 敌机"""
    def __init__(self):
        super().__init__()
        self.size = 80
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

        # 射击
        self.bullet_timer -= 1
        if self.bullet_timer <= 0:
            self.shoot()
            self.bullet_timer = 20  # Boss 射击更快
        self.bullets.update()

    def shoot(self):
        # 扇形子弹
        for angle in [-15, 0, 15]:
            bullet = EnemyBullet(self.rect.centerx, self.rect.bottom, 4, angle)
            self.bullets.add(bullet)

    def hit(self, damage=1):
        self.health -= damage
        if self.health <= 0:
            self.kill()
            return 5000  # Boss 分数
        return 0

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
    def __init__(self, x, y, speed_y, angle=0):
        super().__init__()
        self.image = pygame.Surface((6, 6))
        self.image.fill(RED)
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
        self.score = 0
        self.level = 1
        self.state = "PLAYING"  # 状态: PLAYING, LEVEL_COMPLETE, GAME_OVER, VICTORY
        self.level_clear_display = 0  # 过关显示计时
        self.create_level(1)

    def create_level(self, level):
        """根据关卡生成敌人"""
        self.enemies.empty()
        if level == 1:
            # 第一关：8个普通敌机
            for i in range(8):
                x = random.randint(50, SCREEN_WIDTH - 50)
                y = random.randint(50, 200)
                enemy = Enemy(x, y, random.choice([-2, 2]), random.randint(1, 3))
                self.enemies.add(enemy)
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

    def next_level(self):
        """进入下一关"""
        self.level += 1
        if self.level > 2:
            self.state = "VICTORY"
        else:
            self.create_level(self.level)
            # 保留玩家状态，清空子弹
            self.player.bullets.empty()
            self.player.invincible = 60  # 进入新关卡短暂无敌
            self.state = "PLAYING"

    def draw(self):
        screen.fill(BLACK)

        if self.state == "PLAYING" or self.state == "LEVEL_COMPLETE":
            # 绘制所有精灵
            screen.blit(self.player.image, self.player.rect)
            self.player.draw_health_bar(screen)
            for enemy in self.enemies:
                screen.blit(enemy.image, enemy.rect)
                # 敌人血条 (Boss 专属)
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