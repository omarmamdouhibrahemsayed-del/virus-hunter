import os
import pytest

# تشغيل pygame بدون شاشة أو صوت أثناء الاختبارات (Headless Mode)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from main import (
    WIDTH,
    HEIGHT,
    Player,
    Enemy,
    Bullet,
    PowerUp,
    Particle,
    SoundGenerator,
    Game,
    HEALTH_TIPS,
)


@pytest.fixture(autouse=True, scope="module")
def init_pygame():
    pygame.init()
    yield
    pygame.quit()


class DummyKeys:
    """كلاس مساعد لمحاكاة ضغطات الأزرار في اختبار حركة اللاعب."""
    def __init__(self, pressed=()):
        self.pressed = set(pressed)

    def __getitem__(self, key):
        return key in self.pressed


# ---------------------------------------------------------
# 1. اختبارات اللاعب (Player)
# ---------------------------------------------------------
def test_player_initial_state():
    player = Player(WIDTH // 2, HEIGHT - 70)
    assert player.lives == 3
    assert player.shield is False
    assert player.triple_shot_timer == 0.0
    assert player.shoot_cooldown == 0.0


def test_player_movement_and_bounds():
    player = Player(WIDTH // 2, HEIGHT - 70)
    start_x = player.x
    player.update(0.1, DummyKeys([pygame.K_RIGHT]))
    assert player.x > start_x

    # التحقق من عدم خروج اللاعب عن الحد الأيسر للشاشة
    player.x = 0
    player.update(0.1, DummyKeys([pygame.K_LEFT]))
    assert player.x >= player.radius + 10


def test_player_shoot_normal_and_triple():
    player = Player(WIDTH // 2, HEIGHT - 70)
    bullets_normal = player.try_shoot()
    assert len(bullets_normal) == 1
    assert bullets_normal[0].is_player is True

    # اختبار الإطلاق أثناء فترة الانتظار (Cooldown)
    assert player.try_shoot() == []

    # اختبار الطلقة الثلاثية (فيتامين C)
    player.shoot_cooldown = 0.0
    player.triple_shot_timer = 5.0
    bullets_triple = player.try_shoot()
    assert len(bullets_triple) == 3


# ---------------------------------------------------------
# 2. اختبارات الأعداء (Enemy)
# ---------------------------------------------------------
def test_enemy_types_and_stats():
    bacteria = Enemy(100, 100, "bacteria", wave=1)
    virus = Enemy(200, 100, "virus", wave=1)
    boss = Enemy(400, 115, "boss", wave=3)

    assert bacteria.hp == 1 and bacteria.points == 10
    assert virus.hp == 2 and virus.points == 25
    assert boss.hp > virus.hp and boss.points == 250


def test_enemy_movement_and_drop():
    bacteria = Enemy(100, 100, "bacteria", wave=1)
    old_x, old_y = bacteria.x, bacteria.y
    bacteria.update(0.1, move_dir=1, move_speed=80, drop_down=True)
    assert bacteria.x > old_x
    assert bacteria.y > old_y


def test_boss_shooting_pattern():
    boss = Enemy(400, 115, "boss", wave=3)
    boss.shoot_timer = 0.0
    bullets = boss.try_shoot()
    assert len(bullets) == 3
    assert all(not b.is_player for b in bullets)


# ---------------------------------------------------------
# 3. اختبارات المقذوفات والتعزيزات والجزيئات
# ---------------------------------------------------------
def test_bullet_despawns_offscreen():
    b = Bullet(100, -10, 0, -500, is_player=True)
    b.update(0.1)
    assert b.alive is False


def test_powerup_movement_and_despawn():
    p = PowerUp(200, HEIGHT + 25, "vit_c")
    p.update(0.1)
    assert p.alive is False


def test_particle_lifetime():
    pt = Particle(100, 100, (255, 255, 255), life=0.2)
    pt.update(0.3)
    assert pt.life <= 0


# ---------------------------------------------------------
# 4. اختبارات الصوت ومنطق اللعبة (SoundGenerator & Game)
# ---------------------------------------------------------
def test_sound_generator_safe_play():
    sg = SoundGenerator()
    # يجب ألا يسبب أي خطأ حتى في حال عدم وجود جهاز صوت
    sg.play("shoot")
    sg.play("non_existent_sound")


def test_health_tips_count():
    assert 8 <= len(HEALTH_TIPS) <= 10


def test_game_wave_spawning_and_boss_wave():
    game = Game()
    assert game.wave == 1
    assert len(game.enemies) > 0
    assert all(e.kind != "boss" for e in game.enemies)

    # التحقق من ظهور الزعيم في المرحلة الثالثة
    game.wave = 3
    game._spawn_wave()
    assert any(e.kind == "boss" for e in game.enemies)


def test_game_shield_absorbs_damage():
    game = Game()
    game.player.shield = True
    initial_lives = game.player.lives

    game._damage_player()
    assert game.player.shield is False
    assert game.player.lives == initial_lives


def test_game_over_on_zero_lives():
    game = Game()
    game.state = "PLAYING"
    game.player.lives = 1
    game.player.shield = False
    game.player.invuln_timer = 0.0

    game._damage_player()
    assert game.player.lives == 0
    assert game.state == "GAME_OVER"