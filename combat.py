import math
import heapq
import random
from pathlib import Path

import pygame
import oni


WIDTH = 1000
HEIGHT = 640
FPS = 60
GAME_TITLE = "러브 엑소시즘"
PLAYER_ENERGY_REGEN_PER_SECOND = 10
YOKAI_ATTACK_FRAME_DURATION = 0.24
YOKAI_FATIGUE_TRANSITION_DURATION = 1.8
YOKAI_TIRED_FRAME_DURATION = 0.5
YOKAI_CHANNEL_VOLLEY_INTERVAL = 0.72
YOKAI_RELEASE_DURATION = 0.62
YOKAI_PHASE_DAMAGE_MULTIPLIERS = {
	"first": 1.0,
	"second": 1.1,
	"third": 1.2,
	"fourth": 1.3,
}
YOKAI_TEST_PATTERN_DAMAGE = (7, 9, 11, 13)
YOKAI_MAX_HP = 160.0
YOKAI_DISPLAY_HEIGHT = 96
YOKAI_FLY_DISPLAY_HEIGHT = YOKAI_DISPLAY_HEIGHT
YOKAI_LIFT_HEIGHT = YOKAI_DISPLAY_HEIGHT // 3
YOKAI_MAGIC_BURST_DURATION = 0.55
ONI_DISPLAY_HEIGHT = 96
ONI_BOTTOM_OFFSET = 28
ONI_SPRITE_CROP = (5, 0, 149, 223)
ONI_AWAKENED_DASH_CHARGES = 3
ONI_ROAR_CHARGE_RANGE_BONUS = 0.25
ONI_ROAR_STUN_DURATION = 0.8
PLAYER_CHARGE_BOTTOM_OFFSETS = (42, 44)
CREATOR_BURST_DURATION = 0.55
CREATOR_GATHER_DURATION = 0.24
CREATOR_BURST_TOTAL_DURATION = CREATOR_BURST_DURATION + CREATOR_GATHER_DURATION
CREATOR_BURST_EDGE_WIDTH = 32
ASSET_DIR = Path(__file__).resolve().parent / "assets"
if not ASSET_DIR.is_dir():
	ASSET_DIR = Path(__file__).resolve().parent.parent / "assets"
AUDIO_DIR = ASSET_DIR / "audio"


def load_sound(filename):
	return pygame.mixer.Sound(str(AUDIO_DIR / filename))


def play_background_music(filename):
	pygame.mixer.music.load(str(AUDIO_DIR / filename))
	pygame.mixer.music.play(-1)


def stop_background_music():
	pygame.mixer.music.stop()

INK = (14, 18, 19)
PANEL = (22, 27, 28)
PAPER = (232, 229, 216)
MUTED = (140, 148, 143)
RED = (226, 55, 55)
RED_DARK = (112, 31, 35)
GREEN = (137, 183, 132)
GOLD = (218, 183, 112)

TEST_CHARACTER_PROFILES = {
	"player": {
		"name": "플레이어",
		"skills": ("Z 대쉬", "X 돌려차기", "V 시간 정지"),
	},
	"yokai": {
		"name": "연화",
		"skills": ("Z 유도 탄막", "X 원형 탄막", "C 확산 탄막", "V 나선 탄막"),
	},
	"oni": {
		"name": "오니 | 서이안",
		"skills": ("Z 대쉬", "X 내려치기", "C 포효", "V 내려찍기"),
	},
}

def clamp(value, low, high):
	return max(low, min(value, high))


def player_dash_profile(charge_ratio):
	charge_ratio = clamp(charge_ratio, 0, 1)
	return (
		8 + int(charge_ratio * 12),
		55 + charge_ratio * 85,
		12 + int(charge_ratio * 20),
		0.14 + charge_ratio * 0.12,
	)


def player_roundhouse_profile(charge_ratio):
	charge_ratio = clamp(charge_ratio, 0, 1)
	return (
		14 + int(charge_ratio * 20),
		20 + int(charge_ratio * 42),
		98 + charge_ratio * 58,
		1.6 + charge_ratio * 1.2,
		0.44 + charge_ratio * 0.18,
		0.22 + charge_ratio * 0.42,
	)


def draw_text(surface, font, text, color, position):
	surface.blit(font.render(text, True, color), position)


def make_yokai_volley(origin, target, pattern, volley_count=0):
	bullet_origin = pygame.Vector2(origin)
	toward_target = pygame.Vector2(target) - bullet_origin
	if toward_target.length_squared() == 0:
		toward_target.update(-1, 0)
	base_velocity = toward_target.normalize() * 210
	bullets = []
	if pattern == 0:
		for angle in (-42, -28, -14, 0, 14, 28, 42):
			bullets.append((pygame.Vector2(bullet_origin), base_velocity.rotate(angle), 8))
	elif pattern == 1:
		rotation = volley_count * 13
		for index in range(12):
			velocity = pygame.Vector2(0, -180).rotate(rotation + index * 30)
			radius = 13 if index % 3 == 0 else 8
			bullets.append((pygame.Vector2(bullet_origin), velocity, radius))
	elif pattern == 2:
		for angle in range(-60, 61, 10):
			bullets.append((pygame.Vector2(bullet_origin), base_velocity.rotate(angle) * 1.18, 10))
	elif pattern == 3:
		rotation = volley_count * 17
		for index in range(18):
			velocity = pygame.Vector2(0, -225).rotate(rotation + index * 20)
			bullets.append((pygame.Vector2(bullet_origin), velocity, 10 if index % 3 else 14))
		for lane in (-2, -1, 0, 1, 2):
			bullets.append((pygame.Vector2(bullet_origin), base_velocity.rotate(lane * 9) * 1.12, 12))
	else:
		raise ValueError(f"Unknown yokai bullet pattern: {pattern}")
	return bullets


def yokai_phase_damage(base_damage, phase):
	return math.ceil(base_damage * YOKAI_PHASE_DAMAGE_MULTIPLIERS[phase])


def yokai_pattern_damage(pattern):
	if not 0 <= pattern < len(YOKAI_TEST_PATTERN_DAMAGE):
		raise ValueError(f"Unknown yokai bullet pattern: {pattern}")
	return YOKAI_TEST_PATTERN_DAMAGE[pattern]


# [AI: GitHub Copilot] 시작 - 시간 정지 화면 왜곡 이펙트, 궁극기 및 제작자 설정 클래스 초안 생성 후 수정
def creator_burst_radius(center):
	return math.ceil(max(
		math.hypot(center.x - x, center.y - y)
		for x, y in ((0, 0), (WIDTH, 0), (0, HEIGHT), (WIDTH, HEIGHT))
	)) + CREATOR_BURST_EDGE_WIDTH


def advance_creator_burst(elapsed, frame_dt):
	next_elapsed = elapsed + frame_dt
	if elapsed < CREATOR_BURST_DURATION <= next_elapsed:
		return CREATOR_BURST_DURATION
	return min(CREATOR_BURST_TOTAL_DURATION, next_elapsed)


def draw_creator_time_stop_effect(screen, player_pos, burst_max_radius, burst_elapsed, burst_active):
	if burst_active:
		center = pygame.Vector2(player_pos)
		max_radius = max(burst_max_radius, creator_burst_radius(center))
		if burst_elapsed < CREATOR_BURST_DURATION:
			progress = clamp(burst_elapsed / CREATOR_BURST_DURATION, 0, 1)
			radius = round(max_radius * progress)
		else:
			progress = clamp((burst_elapsed - CREATOR_BURST_DURATION) / CREATOR_GATHER_DURATION, 0, 1)
			radius = round(max_radius * (1 - progress))
		band_size = 8
		segment_size = 24
		if radius > 0:
			max_amplitude = radius * 0.35

			def warped_offset(offset, perpendicular):
				distance = math.hypot(offset, perpendicular)
				if 0 < distance < radius:
					inner = clamp(distance / 220, 0, 1)
					outer = clamp((radius - distance) / CREATOR_BURST_EDGE_WIDTH, 0, 1)
					inner = inner * inner * (3 - 2 * inner)
					outer = outer * outer * (3 - 2 * outer)
					amplitude = min(max_amplitude, 120, distance * (0.12 + 0.2 * inner))
					shift = amplitude * outer
					return offset * (1 - shift / distance)
				return offset

			original_frame = screen.copy()
			horizontal_frame = original_frame.copy()
			# Resample both axes so objects bend instead of shifting in blocks.
			for y in range(0, HEIGHT, band_size):
				height = min(band_size, HEIGHT - y)
				dy = y + height / 2 - center.y
				left = round(center.x + warped_offset(-center.x, dy))
				for x in range(0, WIDTH, segment_size):
					width = min(segment_size, WIDTH - x)
					right = round(center.x + warped_offset(x + width - center.x, dy))
					source_left = clamp(left, 0, WIDTH - 1)
					source_right = clamp(right, source_left + 1, WIDTH)
					left = right
					if source_left == x and source_right == x + width:
						continue
					source = original_frame.subsurface((source_left, y, source_right - source_left, height))
					horizontal_frame.blit(pygame.transform.smoothscale(source, (width, height)), (x, y))
			screen.blit(horizontal_frame, (0, 0))
			for x in range(0, WIDTH, band_size):
				width = min(band_size, WIDTH - x)
				dx = x + width / 2 - center.x
				top = round(center.y + warped_offset(-center.y, dx))
				for y in range(0, HEIGHT, segment_size):
					height = min(segment_size, HEIGHT - y)
					bottom = round(center.y + warped_offset(y + height - center.y, dx))
					source_top = clamp(top, 0, HEIGHT - 1)
					source_bottom = clamp(bottom, source_top + 1, HEIGHT)
					top = bottom
					if source_top == y and source_bottom == y + height:
						continue
					source = horizontal_frame.subsurface((x, source_top, width, source_bottom - source_top))
					screen.blit(pygame.transform.smoothscale(source, (width, height)), (x, y))
		if burst_elapsed < 0.4:
			inverted = pygame.Surface((WIDTH, HEIGHT))
			inverted.fill((255, 255, 255))
			inverted.blit(screen, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
			screen.blit(pygame.transform.grayscale(screen), (0, 0))
			inverted.set_alpha(round(255 * (1 - clamp((burst_elapsed - 0.2) / 0.2, 0, 1))))
			screen.blit(inverted, (0, 0))
			return
	screen.blit(pygame.transform.grayscale(screen), (0, 0))


class TimeStopUltimate:
	MAX_CHARGE = 100.0
	DURATION = 5.0
	COOLDOWN = 20.0
	ENERGY_PER_SECOND = 6.0

	def __init__(self):
		self.unlocked = False
		self.charge = 0.0
		self.cooldown = 0.0
		self.remaining = 0.0
		self.burst_elapsed = 0.0

	def gain(self, damage):
		if self.unlocked and damage > 0:
			self.charge = min(self.MAX_CHARGE, self.charge + damage)

	def activate(self, energy):
		if not self.unlocked or self.charge < self.MAX_CHARGE or self.cooldown > 0 or self.remaining > 0 or energy <= 0:
			return False
		self.charge = 0.0
		self.cooldown = self.COOLDOWN
		self.remaining = self.DURATION
		self.burst_elapsed = 0.0
		return True

	def tick_cooldown(self, dt):
		self.cooldown = max(0.0, self.cooldown - dt)

	def advance(self, dt, energy):
		self.tick_cooldown(dt)
		if self.remaining <= 0 or dt <= 0:
			return energy, False
		used = min(dt, self.remaining, energy / self.ENERGY_PER_SECOND)
		self.burst_elapsed = advance_creator_burst(self.burst_elapsed, used)
		energy = max(0.0, energy - used * self.ENERGY_PER_SECOND)
		self.remaining = max(0.0, self.remaining - used)
		if self.remaining <= 1e-9 or energy <= 1e-9:
			self.remaining = 0.0
			return energy, True
		return energy, False


class CreatorDamageSettings:
	def __init__(self):
		self.value = None
		self.editing = False
		self.text = ""

	def open(self):
		self.editing = True
		self.text = ""

	def handle_key(self, event):
		if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
			if self.text:
				self.value = int(self.text)
			self.editing = False
		elif event.key == pygame.K_ESCAPE:
			self.editing = False
		elif event.key == pygame.K_r:
			self.value = None
			self.editing = False
		elif event.key == pygame.K_BACKSPACE:
			self.text = self.text[:-1]
		elif event.unicode in "0123456789" and event.unicode and len(self.text) < 6:
			self.text += event.unicode

	def draw(self, screen, title_font, body_font, small_font):
		overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
		overlay.fill((5, 8, 10, 178))
		screen.blit(overlay, (0, 0))
		panel = pygame.Rect(WIDTH // 2 - 210, HEIGHT // 2 - 90, 420, 180)
		pygame.draw.rect(screen, (17, 22, 24), panel, border_radius=5)
		pygame.draw.rect(screen, GOLD, panel, 1, border_radius=5)
		current = str(self.value) if self.value is not None else "기본 (대쉬 12~32 / 돌려차기 20~62)"
		for font, text, color, y in (
			(title_font, "공격력 설정", PAPER, 26),
			(small_font, f"현재 공격력: {current}", PAPER, 58),
			(body_font, f"새 공격력: {self.text or '_'}", GOLD, 92),
			(small_font, "숫자 입력 · Enter 적용 · Esc 취소", MUTED, 128),
			(small_font, "R 기본 공격력 복원", MUTED, 154),
		):
			label = font.render(text, True, color)
			screen.blit(label, label.get_rect(center=(panel.centerx, panel.y + y)))
# [AI] 끝


def draw_bar(surface, rect, value, maximum, fill, background=(51, 56, 55)):
	pygame.draw.rect(surface, background, rect, border_radius=3)
	if maximum > 0:
		fill_width = int(rect.width * clamp(value / maximum, 0, 1))
		if fill_width > 0:
			fill_rect = pygame.Rect(rect.x, rect.y, fill_width, rect.height)
			pygame.draw.rect(surface, fill, fill_rect, border_radius=3)


# [AI: GitHub Copilot] 시작 - 캐릭터 배경 제거(마스킹), 그림자 및 마법진 시각효과 초안 생성 후 수정
def make_character_surface(size, color, outline=None, is_enemy=False):
	image = pygame.Surface(size, pygame.SRCALPHA)
	width, height = size
	body = pygame.Rect(width * 0.25, height * 0.29, width * 0.5, height * 0.62)
	head_center = (width // 2, int(height * 0.23))
	head_radius = int(width * 0.19)

	if is_enemy:
		pygame.draw.polygon(
			image,
			color,
			[(width * 0.34, height * 0.17), (width * 0.13, height * 0.01), (width * 0.25, height * 0.27)],
		)
		pygame.draw.polygon(
			image,
			color,
			[(width * 0.66, height * 0.17), (width * 0.87, height * 0.01), (width * 0.75, height * 0.27)],
		)

	pygame.draw.ellipse(image, color, body)
	pygame.draw.circle(image, color, head_center, head_radius)
	pygame.draw.line(image, INK, (width * 0.39, height * 0.23), (width * 0.46, height * 0.23), 2)
	pygame.draw.line(image, INK, (width * 0.54, height * 0.23), (width * 0.61, height * 0.23), 2)

	if outline:
		pygame.draw.ellipse(image, outline, body, 3)
		pygame.draw.circle(image, outline, head_center, head_radius, 3)
		if is_enemy:
			pygame.draw.polygon(
				image,
				outline,
				[(width * 0.34, height * 0.17), (width * 0.13, height * 0.01), (width * 0.25, height * 0.27)],
				3,
			)
			pygame.draw.polygon(
				image,
				outline,
				[(width * 0.66, height * 0.17), (width * 0.87, height * 0.01), (width * 0.75, height * 0.27)],
				3,
			)
	return image


def load_character_sprites():
	asset_dir = ASSET_DIR
	player_image = pygame.image.load(str(asset_dir / "player.png")).convert_alpha()
	yokai_image = load_keyed_sprite("yokai_ver.2_ingame.png", crop_bottom=227)
	player_image = player_image.subsurface((0, 0, player_image.get_width(), min(282, player_image.get_height()))).copy()
	return player_image, yokai_image


def load_animation_sprites():
	asset_dir = ASSET_DIR
	player_run_sprites = []
	for filename, crop_bottom in (("player_run_1.png", 258), ("player_run_2.png", 240)):
		image = pygame.image.load(str(asset_dir / filename)).convert_alpha()
		cropped = image.subsurface((0, 0, image.get_width(), min(crop_bottom, image.get_height()))).copy()
		bounds = cropped.get_bounding_rect(min_alpha=16)
		player_run_sprites.append(cropped.subsurface(bounds).copy())
	player_reference = pygame.image.load(str(asset_dir / "player.png")).convert_alpha()
	player_reference = player_reference.subsurface((0, 0, player_reference.get_width(), min(282, player_reference.get_height()))).copy()
	reference_bounds = player_reference.get_bounding_rect(min_alpha=16)
	frame_size = player_reference.get_size()
	normalized_frames = []
	for sprite in player_run_sprites:
		scale = reference_bounds.height / sprite.get_height()
		scaled_sprite = pygame.transform.smoothscale(
			sprite,
			(round(sprite.get_width() * scale), reference_bounds.height),
		)
		frame = pygame.Surface(frame_size, pygame.SRCALPHA)
		frame.blit(scaled_sprite, scaled_sprite.get_rect(midbottom=reference_bounds.midbottom))
		normalized_frames.append(frame)

	return tuple(normalized_frames)


def load_yokai_attack_sprites():
	return tuple(
		load_keyed_sprite(f"yokai_ver.2_new_attack_{index}.png")
		for index in range(1, 4)
	)


def load_yokai_fly_sprite():
	sprite = load_keyed_sprite("yokai_fly.png")
	components = pygame.mask.from_surface(sprite, threshold=16).connected_components()
	if not components:
		return sprite
	main_component = max(components, key=lambda component: component.count())
	keep_mask = main_component.to_surface(
		setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)
	)
	sprite.blit(keep_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
	return sprite



def load_player_skill_sprites():
	asset_dir = ASSET_DIR

	def load_sprite(filename):
		image = pygame.image.load(str(asset_dir / filename)).convert_alpha()
		width, height = image.get_size()
		dark_pixels = pygame.mask.from_threshold(image, (0, 0, 0, 255), (8, 8, 8, 0))
		visible_pixels = pygame.mask.Mask((width, height), fill=True)
		visible_pixels.erase(dark_pixels, (0, 0))
		visible_bounds = visible_pixels.get_bounding_rects()
		if visible_bounds:
			crop_bounds = visible_bounds[0].unionall(visible_bounds[1:])
			image = image.subsurface(crop_bounds).copy()
			width, height = image.get_size()
			dark_pixels = pygame.mask.from_threshold(image, (0, 0, 0, 255), (8, 8, 8, 0))
		background = pygame.mask.Mask((width, height))
		for component in dark_pixels.connected_components():
			bounds = component.get_bounding_rects()
			if bounds and any(rect.left == 0 or rect.top == 0 or rect.right == width or rect.bottom == height for rect in bounds):
				background.draw(component, (0, 0))
		foreground = pygame.mask.Mask((width, height), fill=True)
		foreground.erase(background, (0, 0))
		alpha_surface = foreground.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
		image.blit(alpha_surface, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
		bounds = image.get_bounding_rect(min_alpha=16)
		return image.subsurface(bounds).copy()

	attack_sprites = tuple(load_sprite(f"player_attack_{index}.png") for index in range(1, 4))
	charge_sprites = (load_sprite("player_charge.png"), load_sprite("player_charge_2.png"))
	return attack_sprites, charge_sprites


def load_keyed_sprite(filename, crop_bottom=None, tolerance=14, crop_rect=None):
	image = pygame.image.load(str(ASSET_DIR / filename)).convert_alpha()
	if crop_rect is not None:
		image = image.subsurface(crop_rect).copy()
	if crop_bottom is not None:
		image = image.subsurface((0, 0, image.get_width(), min(crop_bottom, image.get_height()))).copy()
	width, height = image.get_size()
	background_pixels = pygame.mask.from_threshold(image, image.get_at((0, 0)), (tolerance, tolerance, tolerance, 255))
	background = pygame.mask.Mask((width, height))
	for component in background_pixels.connected_components():
		bounds = component.get_bounding_rects()
		if bounds and any(rect.left == 0 or rect.top == 0 or rect.right == width or rect.bottom == height for rect in bounds):
			background.draw(component, (0, 0))
	foreground = pygame.mask.Mask((width, height), fill=True)
	foreground.erase(background, (0, 0))
	image.blit(foreground.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
	return image.subsurface(image.get_bounding_rect(min_alpha=16)).copy()


def sprite_size_at_height(image, height):
	return round(image.get_width() * height / image.get_height()), height


def make_sprite_glow(image, size, color=(255, 35, 45)):
	scaled_image = pygame.transform.smoothscale(image, size)
	mask = pygame.mask.from_surface(scaled_image, threshold=20)
	padding = 8
	glow = pygame.Surface((size[0] + padding * 2, size[1] + padding * 2), pygame.SRCALPHA)
	for point in mask.outline():
		center = (point[0] + padding, point[1] + padding)
		pygame.draw.circle(glow, (*color, 24), center, 8)
		pygame.draw.circle(glow, (*color, 48), center, 5)
		pygame.draw.circle(glow, (*color, 100), center, 3)
		pygame.draw.circle(glow, (*color, 235), center, 1)
	return glow, padding


def draw_window_shadow(surface, sprite, midbottom, opacity=255):
	mask = pygame.mask.from_surface(sprite, 40)
	silhouette = mask.to_surface(setcolor=(25, 15, 55, 95), unsetcolor=(0, 0, 0, 0))
	width, height = silhouette.get_size()
	silhouette = pygame.transform.flip(silhouette, False, True)
	silhouette = pygame.transform.smoothscale(silhouette, (width, int(height * 0.8)))
	silhouette.set_alpha(opacity)
	for row in range(silhouette.get_height()):
		surface.blit(silhouette, (midbottom[0] - width // 2 + int(row * 0.7), midbottom[1] - 3 + row), (0, row, width, 1))


def draw_character_sprite(surface, image, position, size, bottom_offset=0, glow=None, glow_alpha=255, flip_x=False, shadow=False):
	scaled_image = pygame.transform.smoothscale(image, size)
	if flip_x:
		scaled_image = pygame.transform.flip(scaled_image, True, False)
	image_rect = scaled_image.get_rect(midbottom=(round(position[0]), round(position[1] + bottom_offset)))
	if shadow:
		draw_window_shadow(surface, scaled_image, image_rect.midbottom, glow_alpha)
	if glow is not None:
		glow_surface, padding = glow
		if flip_x:
			glow_surface = pygame.transform.flip(glow_surface, True, False)
		glow_surface.set_alpha(glow_alpha)
		surface.blit(glow_surface, (image_rect.x - padding, image_rect.y - padding))
		glow_surface.set_alpha(255)
		scaled_image.set_alpha(glow_alpha)
	surface.blit(scaled_image, image_rect)
	scaled_image.set_alpha(255)


def draw_yokai_magic_circle(surface, image, center, progress, angle):
	if progress <= 0:
		return
	scale = 0.18 + 0.82 * progress
	size = (max(1, round(image.get_width() * scale)), max(1, round(image.get_height() * scale)))
	circle = pygame.transform.smoothscale(image, size)
	circle = pygame.transform.rotate(circle, angle)
	circle.set_alpha(round(220 * progress))
	surface.blit(circle, circle.get_rect(center=(round(center[0]), round(center[1]))))


def draw_yokai_magic_burst(surface, center, elapsed):
	if not 0 <= elapsed < YOKAI_MAGIC_BURST_DURATION:
		return
	progress = elapsed / YOKAI_MAGIC_BURST_DURATION
	max_radius = YOKAI_DISPLAY_HEIGHT * 2
	radius = round(12 + (max_radius - 12) * (1 - (1 - progress) ** 2))
	effect = pygame.Surface((max_radius * 2 + 2, max_radius * 2 + 2), pygame.SRCALPHA)
	effect_center = (max_radius + 1, max_radius + 1)
	pygame.draw.circle(effect, (165, 65, 255, round(210 * (1 - progress))), effect_center, radius, max(2, round(10 * (1 - progress))))
	if progress < 0.35:
		pygame.draw.circle(effect, (205, 145, 255, round(100 * (1 - progress / 0.35))), effect_center, max(1, radius // 2))
	surface.blit(effect, effect.get_rect(center=(round(center[0]), round(center[1]))))
# [AI] 끝


FIELD_OBSTACLE_LAYOUT = (
	(300, 180, 118, 58),
	(470, 395, 142, 62),
	(665, 175, 82, 105),
	(180, 490, 100, 54),
)
CAMPUS_OBSTACLE_LAYOUT = (
	(0, 72, 1000, 49),
	(110, 108, 57, 51),
	(180, 105, 52, 54),
	(243, 86, 24, 66),
	(275, 103, 57, 54),
	(128, 212, 217, 106),
	(440, 121, 150, 80),
	(699, 214, 88, 16),
	(527, 283, 37, 41),
	(474, 423, 59, 17),
	(554, 405, 124, 17),
	(574, 428, 84, 45),
	(282, 500, 41, 52),
	(282, 535, 126, 19),
	(716, 503, 20, 23),
	(253, 402, 23, 176),
	(253, 555, 190, 20),
	(0, 533, 88, 6),
	(176, 533, 77, 6),
	(443, 555, 37, 6),
	(528, 555, 37, 6),
	(565, 559, 181, 17),
	(746, 402, 24, 174),
	(746, 402, 153, 22),
	(965, 402, 35, 22),
	(770, 424, 129, 90),
	(965, 424, 35, 90),
)
SHRINE_OBSTACLE_LAYOUT = (
	(365, 125, 35, 145),
	(598, 125, 35, 145),
	(260, 237, 50, 109),
	(690, 237, 50, 109),
	(0, 86, 160, 80),
	(0, 166, 190, 358),
	(0, 524, 85, 116),
	(810, 86, 190, 430),
	(930, 530, 70, 110),
)
SHRINE_ENTRANCE_OBSTACLE_LAYOUT = (
	(0, 86, 265, 554),
	(735, 86, 265, 554),
)
WISH_SHRINE_OBSTACLE_LAYOUT = (
	(405, 155, 190, 80),
	(0, 72, 200, 440),
	(0, 512, 290, 128),
	(800, 72, 200, 380),
	(790, 452, 210, 188),
	(695, 560, 95, 80),
)
WISH_ALTAR_POLYGONS = (
	((405, 140), (596, 140), (596, 178), (405, 178)),
	((445, 132), (555, 132), (555, 142), (445, 142)),
	((415, 176), (427, 176), (427, 224), (415, 224)),
	((573, 176), (585, 176), (585, 224), (573, 224)),
	((262, 72), (735, 72), (735, 98), (262, 98)),
	((418, 84), (582, 84), (582, 112), (418, 112)),
	((281, 72), (299, 72), (299, 207), (303, 212), (304, 222), (300, 228), (282, 229), (277, 224), (277, 213), (281, 207)),
	((719, 72), (701, 72), (701, 207), (697, 212), (696, 222), (700, 228), (718, 229), (723, 224), (723, 213), (719, 207)),
	((328, 96), (337, 97), (343, 102), (347, 109), (348, 119), (346, 129), (341, 136), (334, 140), (326, 140), (319, 136), (314, 130), (312, 121), (312, 112), (316, 104), (322, 99)),
	((672, 96), (663, 97), (657, 102), (653, 109), (652, 119), (654, 129), (659, 136), (666, 140), (674, 140), (681, 136), (686, 130), (688, 121), (688, 112), (684, 104), (678, 99)),
	((422, 80), (578, 80), (578, 145), (422, 145)),
)

SHRINE_GATE_BEAM_LAYOUT = (
	(344, 72, 312, 30),
	(357, 102, 286, 13),
	(370, 115, 260, 16),
)
ALLEY_OBSTACLE_LAYOUT = (
	(0, 72, 110, 490),
	(900, 72, 100, 490),
	(110, 72, 135, 145),
	(245, 72, 145, 28),
	(386, 72, 234, 44),
	(620, 72, 135, 28),
	(755, 72, 145, 179),
	(124, 217, 116, 215),
	(119, 430, 48, 110),
	(164, 450, 44, 65),
	(770, 245, 125, 217),
	(830, 470, 65, 58),
)
CLUBROOM_OBSTACLE_LAYOUT = (
	(0, 72, 80, 130),
	(80, 140, 130, 62),
	(217, 140, 29, 55),
	(905, 72, 80, 130),
	(950, 205, 50, 180),
	(213, 226, 210, 134),
	(555, 226, 210, 134),
	(342, 408, 242, 52),
	(343, 472, 287, 53),
	(785, 388, 215, 155),
	(142, 408, 73, 140),
	(190, 596, 25, 44),
	(0, 533, 20, 6),
	(110, 533, 32, 6),
)
STAFFROOM_OBSTACLE_LAYOUT = (
	(0, 72, 1000, 97),
	(0, 169, 80, 24),
	(145, 169, 102, 24),
	(252, 140, 76, 53),
	(632, 140, 130, 52),
	(829, 169, 104, 24),
	(962, 169, 38, 24),
	(242, 255, 208, 70),
	(541, 255, 208, 70),
	(373, 416, 220, 49),
	(277, 251, 27, 6), (382, 251, 27, 6),
	(577, 251, 27, 6), (682, 251, 27, 6),
	(277, 363, 27, 6), (382, 363, 27, 6),
	(577, 363, 27, 6), (682, 363, 27, 6),
	(414, 412, 27, 6), (524, 412, 27, 6),
	(414, 503, 27, 6), (524, 503, 27, 6),
	(64, 400, 77, 208),
	(141, 465, 24, 132),
	(178, 579, 110, 20),
)

STAIR_ROOM_OBSTACLE_LAYOUT = (
	(0, 72, 850, 104),
	(720, 160, 18, 206),
	(718, 360, 172, 6),
	(884, 330, 12, 140),
	(0, 381, 160, 259),
	(160, 425, 35, 147),
	(0, 572, 1000, 68),
)

STAIR_RAIL_FOREGROUND_POLYGONS = (
	(
		((721, 312), (883, 312), (883, 320), (721, 320)),
		((727, 333), (883, 333), (883, 337), (727, 337)),
		((727, 346), (883, 346), (883, 350), (727, 350)),
		((720, 306), (729, 306), (729, 356), (720, 356)),
		*(((x, 319), (x + 7, 319), (x + 7, 358), (x, 358)) for x in (743, 783, 823, 863, 877)),
		((720, 359), (884, 359), (884, 367), (720, 367)),
	),
	(
		((885, 306), (900, 306), (900, 465), (885, 465)),
	),
)

FIELD_BACKGROUND_FILES = {
	"shrine_entrance": "way_to_shirne.png",
	"shrine": "shirne.png",
	"wish_shrine": "shirne_wish.png",
	"campus": "campus.png",
	"alley": "backyard.png",
	"clubroom": "classroom.png",
	"staffroom": "classroom_2.png",
	"maintenance": "stair_room.png",
}

SHRINE_GATE_ROOF_POLYGONS = {
	"shrine": (
		((344, 72), (364, 77), (636, 77), (656, 72), (653, 96), (646, 103), (641, 106), (359, 106), (354, 103), (347, 96)),
		((380, 103), (400, 103), (400, 120), (380, 120)),
		((490, 103), (510, 103), (510, 120), (490, 120)),
		((598, 103), (620, 103), (620, 120), (598, 120)),
		((357, 119), (642, 119), (642, 133), (357, 133)),
	),
	"shrine_entrance": (
		((364, 65), (380, 69), (620, 69), (636, 65), (633, 83), (626, 89), (374, 89), (367, 83)),
		((385, 87), (404, 87), (404, 97), (385, 97)),
		((493, 87), (507, 87), (507, 97), (493, 97)),
		((596, 87), (615, 87), (615, 97), (596, 97)),
		((374, 94), (625, 94), (625, 104), (374, 104)),
	),
}

SHRINE_BLOSSOM_POLYGONS = (
	((105, 72), (280, 72), (275, 80), (264, 82), (255, 91), (240, 90), (229, 98), (210, 94), (197, 102), (183, 97), (170, 101), (157, 94), (144, 95), (134, 87), (120, 87)),
	((145, 548), (155, 557), (172, 555), (180, 562), (191, 558), (201, 572), (212, 568), (221, 580), (233, 580), (236, 590), (246, 594), (245, 608), (256, 611), (252, 622), (257, 629), (251, 639), (96, 639), (89, 628), (96, 617), (92, 609), (101, 600), (98, 594), (109, 586), (106, 578), (120, 573), (120, 565), (132, 564), (132, 553)),
)

CAMPUS_GLASS_PANELS = (
	(0, 420, 253, 118),
	(443, 490, 122, 113),
	(907, 424, 47, 91),
)

CAMPUS_FOREGROUND_POLYGONS = (
	(230, (((696, 110), (789, 110), (789, 230), (696, 230)),)),
	(324, (((527, 258), (561, 258), (562, 275), (564, 275), (564, 299), (561, 300), (560, 321), (557, 324), (531, 324), (528, 321), (527, 300), (525, 299), (525, 275), (527, 275)),)),
	(440, (((470, 393), (477, 383), (499, 375), (521, 384), (537, 399), (537, 421), (526, 433), (495, 440), (470, 425)),)),
	(423, (((550, 380), (555, 365), (675, 365), (682, 381), (682, 418), (675, 423), (555, 423), (550, 417)),)),
	(554, (((281, 444), (323, 444), (324, 505), (408, 505), (408, 554), (281, 554)),)),
	(526, (((704, 479), (713, 480), (708, 468), (717, 474), (713, 458), (722, 468), (725, 452), (730, 468), (738, 458), (735, 475), (745, 467), (739, 484), (738, 496), (735, 503), (735, 522), (730, 526), (720, 526), (716, 522), (716, 503), (711, 491), (703, 489)),)),
	(576, (((253, 402), (276, 402), (276, 576), (253, 576)),)),
	(576, (((253, 555), (443, 555), (443, 576), (253, 576)),)),
	(576, (((565, 559), (746, 559), (746, 576), (565, 576)),)),
	(576, (((746, 402), (770, 402), (770, 576), (746, 576)),)),
	(424, (((746, 402), (899, 402), (899, 424), (746, 424)),)),
	(424, (((965, 402), (999, 402), (999, 424), (965, 424)),)),
)

STAFFROOM_CHAIR_FOREGROUND_POLYGONS = (
	*((255, (((x - 14, 232), (x + 14, 232), (x + 16, 255), (x - 16, 255)),)) for x in (290, 395, 590, 695)),
	*((371, (((x - 13, 318), (x + 13, 318), (x + 18, 328), (x + 17, 347), (x + 7, 352), (x + 17, 363), (x + 17, 368), (x + 4, 364), (x + 4, 372), (x - 4, 372), (x - 4, 364), (x - 17, 368), (x - 17, 363), (x - 7, 352), (x - 17, 347), (x - 18, 328)),)) for x in (290, 395, 590, 695)),
	*((417, (((x - 14, 391), (x + 14, 391), (x + 16, 417), (x - 16, 417)),)) for x in (428, 538)),
	(514, (((412, 471), (443, 471), (445, 489), (435, 495), (445, 505), (444, 510), (431, 506), (431, 514), (424, 514), (424, 506), (411, 510), (410, 505), (421, 495), (411, 489)),)),
	(514, (((524, 460), (551, 460), (556, 470), (554, 490), (545, 495), (555, 505), (554, 510), (541, 506), (541, 514), (534, 514), (534, 506), (521, 510), (520, 505), (531, 495), (521, 490), (520, 470)),)),
)


# [AI: GitHub Copilot] 시작 - 전경 레이어 처리, 벽 충돌 방지(move_with_collisions) 및 A* 길찾기(find_path) 초안 생성 후 수정
def load_field_background(map_kind):
	image = pygame.image.load(str(ASSET_DIR / FIELD_BACKGROUND_FILES[map_kind])).convert()
	scale = max(WIDTH / image.get_width(), HEIGHT / image.get_height())
	size = (math.ceil(image.get_width() * scale), math.ceil(image.get_height() * scale))
	scaled = pygame.transform.smoothscale(image, size)
	return scaled.subsurface(((size[0] - WIDTH) // 2, (size[1] - HEIGHT) // 2, WIDTH, HEIGHT)).copy()


def make_masked_foreground(background, polygons):
	points = [point for polygon in polygons for point in polygon]
	left = min(x for x, _ in points)
	top = min(y for _, y in points)
	right = max(x for x, _ in points)
	bottom = max(y for _, y in points)
	rect = pygame.Rect(left, top, right - left + 1, bottom - top + 1)
	roof = pygame.Surface(rect.size, pygame.SRCALPHA)
	roof.blit(background, (0, 0), rect)
	mask = pygame.Surface(rect.size, pygame.SRCALPHA)
	for polygon in polygons:
		pygame.draw.polygon(mask, (255, 255, 255, 255), [(x - left, y - top) for x, y in polygon])
	roof.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
	return roof, rect


def make_shrine_gate_roof(background, map_kind):
	return make_masked_foreground(background, SHRINE_GATE_ROOF_POLYGONS[map_kind])


CLUBROOM_GLASS_PANELS = (
	(0, 428, 142, 116),
)


def make_campus_glass_panels(background, bounds_list=CAMPUS_GLASS_PANELS):
	panels = []
	for bounds in bounds_list:
		rect = pygame.Rect(bounds)
		image = background.subsurface(rect).copy()
		image.set_alpha(235)
		panels.append((image, rect))
	return panels


def make_campus_foregrounds(background, polygons=CAMPUS_FOREGROUND_POLYGONS):
	return [(make_masked_foreground(background, shapes), depth) for depth, shapes in polygons]


def draw_player_foreground(surface, roof, player_pos):
	image, rect = roof
	player_bounds = pygame.Rect(round(player_pos.x - 35), round(player_pos.y - 55), 70, 86)
	previous_clip = surface.get_clip()
	surface.set_clip(previous_clip.clip(player_bounds).clip(rect).clip(pygame.Rect(0, 72, WIDTH, HEIGHT - 72)))
	surface.blit(image, rect)
	surface.set_clip(previous_clip)


def draw_campus_foregrounds(surface, foregrounds, player_pos):
	for foreground, depth in foregrounds:
		if player_pos.y + 23 <= depth:
			draw_player_foreground(surface, foreground, player_pos)


def make_stair_rail_foregrounds(background):
	return tuple(make_masked_foreground(background, polygons) for polygons in STAIR_RAIL_FOREGROUND_POLYGONS)


def draw_stair_rail_foregrounds(surface, foregrounds, player_pos):
	horizontal, vertical = foregrounds
	if player_pos.y <= 350:
		draw_player_foreground(surface, horizontal, player_pos)
	if player_pos.x >= 899:
		draw_player_foreground(surface, vertical, player_pos)


def make_field_obstacles(map_kind="campus"):
	layouts = {
		"campus": CAMPUS_OBSTACLE_LAYOUT,
		"shrine": SHRINE_OBSTACLE_LAYOUT,
		"shrine_entrance": SHRINE_ENTRANCE_OBSTACLE_LAYOUT,
		"wish_shrine": WISH_SHRINE_OBSTACLE_LAYOUT,
		"alley": ALLEY_OBSTACLE_LAYOUT,
		"clubroom": CLUBROOM_OBSTACLE_LAYOUT,
		"staffroom": STAFFROOM_OBSTACLE_LAYOUT,
		"maintenance": STAIR_ROOM_OBSTACLE_LAYOUT,
	}
	rects = []
	for layout in layouts.get(map_kind, FIELD_OBSTACLE_LAYOUT):
		rect = pygame.Rect(*layout)
		# 더 널널한 판정: 충분히 큰 장애물은 사방으로 6px씩 줄인다.
		rect.inflate_ip(-12 if rect.width >= 40 else 0, -12 if rect.height >= 40 else 0)
		rects.append(rect)
	return rects


def draw_field_map(surface, obstacles, map_kind="campus", background=None):
	if background is not None:
		surface.blit(background, (0, 0))
	elif map_kind == "shrine":
		surface.fill((37, 54, 43))
		pygame.draw.polygon(surface, (111, 101, 75), [(390, 118), (610, 118), (710, 640), (290, 640)])
		pygame.draw.rect(surface, (111, 43, 48), (390, 150, 24, 150))
		pygame.draw.rect(surface, (111, 43, 48), (586, 150, 24, 150))
		pygame.draw.rect(surface, (76, 31, 39), (365, 135, 270, 26))
		pygame.draw.rect(surface, (111, 43, 48), (380, 161, 240, 12))
		pygame.draw.rect(surface, (76, 31, 39), (380, 173, 240, 16))
		for x, y in ((75, 135), (175, 190), (845, 145), (925, 220), (110, 475), (900, 470)):
			pygame.draw.circle(surface, (48, 77, 52), (x, y), 49)
			pygame.draw.circle(surface, (59, 91, 60), (x - 11, y - 10), 30)
		for y in range(330, 615, 82):
			pygame.draw.ellipse(surface, (167, 153, 117), (488, y, 24, 12))
	elif map_kind == "alley":
		surface.fill((34, 36, 41))
		pygame.draw.polygon(surface, (57, 57, 59), [(270, 80), (730, 80), (930, 640), (70, 640)])
		pygame.draw.polygon(surface, (46, 45, 48), [(0, 80), (270, 80), (70, 640), (0, 640)])
		pygame.draw.polygon(surface, (46, 45, 48), [(730, 80), (WIDTH, 80), (WIDTH, 640), (930, 640)])
		for y in range(130, 430, 58):
			pygame.draw.line(surface, (72, 58, 56), (0, y), (270, y), 3)
			pygame.draw.line(surface, (72, 58, 56), (730, y), (WIDTH, y), 3)
		pygame.draw.line(surface, (180, 139, 73), (500, 90), (500, 185), 5)
		pygame.draw.circle(surface, (218, 183, 112), (500, 196), 20)
	else:
		surface.fill((57, 61, 58))
		for y in range(94, HEIGHT - 25, 48):
			pygame.draw.line(surface, (73, 78, 73), (22, y), (WIDTH - 22, y), 1)
		for x in range(30, WIDTH - 20, 48):
			pygame.draw.line(surface, (73, 78, 73), (x, 84), (x, HEIGHT - 25), 1)
		pygame.draw.rect(surface, (30, 37, 34), (22, 84, WIDTH - 44, HEIGHT - 110), 2)
	if background is not None:
		return
	for index, obstacle in enumerate(obstacles):
		if map_kind == "shrine":
			if index < 2:
				pygame.draw.rect(surface, (111, 43, 48), obstacle)
				pygame.draw.rect(surface, (76, 31, 39), (obstacle.x - 5, obstacle.y - 5, obstacle.width + 10, 8))
			else:
				pygame.draw.rect(surface, (118, 112, 91), obstacle, border_radius=4)
				pygame.draw.rect(surface, (207, 176, 112), (obstacle.x + 8, obstacle.y + 12, obstacle.width - 16, 20))
				pygame.draw.rect(surface, (92, 83, 66), (obstacle.x - 5, obstacle.y - 5, obstacle.width + 10, 8))
		elif map_kind == "alley":
			pygame.draw.rect(surface, (48, 76, 67), obstacle, border_radius=5)
			pygame.draw.rect(surface, (89, 116, 100), (obstacle.x - 4, obstacle.y, obstacle.width + 8, 12), border_radius=3)
			pygame.draw.line(surface, (139, 151, 139), obstacle.midtop, (obstacle.centerx, obstacle.top - 10), 2)
		else:
			pygame.draw.rect(surface, (54, 60, 55), obstacle, border_radius=5)
			pygame.draw.rect(surface, (83, 91, 82), obstacle, 2, border_radius=5)
			pygame.draw.line(surface, (68, 75, 67), obstacle.topleft, obstacle.bottomright, 2)
			if index % 2 == 0:
				pygame.draw.line(surface, (68, 75, 67), obstacle.topright, obstacle.bottomleft, 2)


def draw_shrine_gate_transition_outline(surface, alpha=255):
	if alpha <= 0:
		return
	outline = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
	for layout in SHRINE_GATE_BEAM_LAYOUT:
		rect = pygame.Rect(*layout)
		pygame.draw.rect(outline, (*RED, alpha), rect, 2)
	surface.blit(outline, (0, 0))


def move_with_collisions(position, velocity, radius, dt, obstacles):
	position.x = clamp(position.x + velocity.x * dt, radius + 24, WIDTH - radius - 24)
	for obstacle in obstacles:
		nearest_x = clamp(position.x, obstacle.left, obstacle.right)
		nearest_y = clamp(position.y, obstacle.top, obstacle.bottom)
		dx = position.x - nearest_x
		dy = position.y - nearest_y
		if dx * dx + dy * dy < radius * radius:
			if velocity.x > 0:
				position.x = obstacle.left - radius
			elif velocity.x < 0:
				position.x = obstacle.right + radius

	position.y = clamp(position.y + velocity.y * dt, radius + 86, HEIGHT - radius - 34)
	for obstacle in obstacles:
		nearest_x = clamp(position.x, obstacle.left, obstacle.right)
		nearest_y = clamp(position.y, obstacle.top, obstacle.bottom)
		dx = position.x - nearest_x
		dy = position.y - nearest_y
		if dx * dx + dy * dy < radius * radius:
			if velocity.y > 0:
				position.y = obstacle.top - radius
			elif velocity.y < 0:
				position.y = obstacle.bottom + radius


def find_path(start, target, radius, obstacles, step=32):
	min_x, max_x = radius + 24, WIDTH - radius - 24
	min_y, max_y = radius + 86, HEIGHT - radius - 34
	columns = int((max_x - min_x) // step) + 1
	rows = int((max_y - min_y) // step) + 1
	blocked_rects = [obstacle.inflate(radius * 2 + 8, radius * 2 + 8) for obstacle in obstacles]
	walkable = set()
	for column in range(columns):
		for row in range(rows):
			point = (round(min_x + column * step), round(min_y + row * step))
			if not any(rect.collidepoint(point) for rect in blocked_rects):
				walkable.add((column, row))
	if not walkable:
		return []

	def nearest_node(position):
		return min(
			walkable,
			key=lambda node: (min_x + node[0] * step - position.x) ** 2
			+ (min_y + node[1] * step - position.y) ** 2,
		)

	start_node = nearest_node(start)
	goal_node = nearest_node(target)
	frontier = [(0, start_node)]
	previous = {}
	costs = {start_node: 0}
	while frontier:
		_, current = heapq.heappop(frontier)
		if current == goal_node:
			break
		for offset in ((1, 0), (-1, 0), (0, 1), (0, -1)):
			neighbor = (current[0] + offset[0], current[1] + offset[1])
			if neighbor not in walkable:
				continue
			new_cost = costs[current] + 1
			if new_cost >= costs.get(neighbor, float("inf")):
				continue
			costs[neighbor] = new_cost
			priority = new_cost + abs(goal_node[0] - neighbor[0]) + abs(goal_node[1] - neighbor[1])
			heapq.heappush(frontier, (priority, neighbor))
			previous[neighbor] = current
	if goal_node not in costs:
		return []

	path = []
	node = goal_node
	while node != start_node:
		path.append(pygame.Vector2(min_x + node[0] * step, min_y + node[1] * step))
		node = previous[node]
	path.reverse()
	return path
# [AI] 끝


def main(
	max_frames=None,
	embedded=False,
	start_in_battle=False,
	mode="standard",
	opponent_name="플레이어",
	arena="campus",
	player_start=None,
	enemy_start=None,
	creator_mode=False,
	creator_damage_settings=None,
	time_ultimate=None,
	test_character=None,
):
	if test_character is not None and test_character not in TEST_CHARACTER_PROFILES:
		raise ValueError(f"Unknown test character: {test_character}")
	opponent_is_test_player = test_character is not None and opponent_name == "플레이어"
	if creator_damage_settings is None:
		creator_damage_settings = CreatorDamageSettings()
	if time_ultimate is None:
		time_ultimate = TimeStopUltimate()
	enemy_time_ultimate = TimeStopUltimate()
	if test_character == "player":
		time_ultimate.unlocked = True
		time_ultimate.charge = time_ultimate.MAX_CHARGE
	if opponent_is_test_player:
		enemy_time_ultimate.unlocked = True
		enemy_time_ultimate.charge = enemy_time_ultimate.MAX_CHARGE
	# [AI: GitHub Copilot] 시작 - 전투 리소스·스프라이트·전경 레이어 초기화 로직 초안 생성 후 수정
	pygame.init()
	if mode == "oni":
		play_background_music("oni_bgm.ogg")
	elif mode == "yokai":
		play_background_music("yokai_bgm.mp3")
	pygame.mixer.set_reserved(4)
	battle_sounds = {
		"hit": load_sound("hit_sound.ogg"),
		"energy_ball": load_sound("energy_ball_sound.ogg"),
		"fire": load_sound("fire_sound.mp3"),
		"roar": load_sound("roar_sound.mp3"),
		"smash": load_sound("smash_sound.flac"),
		"time_stop": load_sound("time_stop_sound_ver.2.mp3"),
	}
	roar_channel = pygame.mixer.Channel(0)
	roar_boost_channel = pygame.mixer.Channel(1)
	roar_smash_channel = pygame.mixer.Channel(2)
	roar_smash_boost_channel = pygame.mixer.Channel(3)
	roar_sfx_active = False

	def play_battle_sound(name, maxtime=0, boosted=False):
		sound = battle_sounds[name]
		sound.play(maxtime=maxtime)
		if boosted:
			sound.play(maxtime=maxtime)

	screen = pygame.display.get_surface() if embedded else None
	if screen is None:
		screen = pygame.display.set_mode((WIDTH, HEIGHT))
	player_sprite, yokai_sprite = load_character_sprites()
	player_run_sprites = load_animation_sprites()
	yokai_attack_sprites = load_yokai_attack_sprites() if mode == "yokai" or test_character == "yokai" else ()
	yokai_fly_sprite = load_yokai_fly_sprite() if test_character == "yokai" else None
	magic_circle_sprite = None
	if mode == "yokai" or test_character == "yokai":
		magic_circle_image = pygame.image.load(str(ASSET_DIR / "magic_circle.png")).convert_alpha()
		magic_circle_size = YOKAI_DISPLAY_HEIGHT * 3
		magic_circle_sprite = pygame.transform.smoothscale(magic_circle_image, (magic_circle_size, magic_circle_size))
	player_attack_sprites, player_charge_sprites = load_player_skill_sprites()
	oni_sprite = load_keyed_sprite("oni.png", crop_rect=ONI_SPRITE_CROP) if mode == "oni" or test_character == "oni" else None
	if oni_sprite is not None:
		oni_size = sprite_size_at_height(oni_sprite, ONI_DISPLAY_HEIGHT)
		oni_glow = make_sprite_glow(oni_sprite, oni_size)
	def load_oni_sprite(filename):
		return pygame.image.load(str(ASSET_DIR / "oni_prepared" / filename)).convert_alpha()

	oni_encounter = oni.OniEncounter(load_oni_sprite, sprite_size_at_height, make_sprite_glow, oni_sprite) if mode == "oni" else None
	oni_audio_state = (
		(oni_encounter.kind, oni_encounter.state) if oni_encounter is not None else None
	)
	player_oni_encounter = (
		oni.OniEncounter(load_oni_sprite, sprite_size_at_height, make_sprite_glow, oni_sprite)
		if test_character == "oni" else None
	)
	yokai_talk_sprite = load_keyed_sprite("yokai_ver.2_intalk.png") if mode == "yokai" else None
	if yokai_talk_sprite is not None:
		yokai_talk_sprite = yokai_talk_sprite.subsurface(yokai_talk_sprite.get_bounding_rect(min_alpha=16)).copy()
		yokai_talk_size = sprite_size_at_height(yokai_talk_sprite, 430)
	player_battle_glow = make_sprite_glow(player_sprite, (54, 70))
	yokai_size = sprite_size_at_height(yokai_sprite, YOKAI_DISPLAY_HEIGHT)
	yokai_battle_glow = make_sprite_glow(yokai_sprite, yokai_size)
	yokai_attack_sizes = tuple(sprite_size_at_height(sprite, YOKAI_DISPLAY_HEIGHT) for sprite in yokai_attack_sprites)
	yokai_attack_glows = tuple(
		make_sprite_glow(sprite, size)
		for sprite, size in zip(yokai_attack_sprites, yokai_attack_sizes)
	)
	yokai_fly_size = sprite_size_at_height(yokai_fly_sprite, YOKAI_FLY_DISPLAY_HEIGHT) if yokai_fly_sprite is not None else None
	yokai_fly_glow = make_sprite_glow(yokai_fly_sprite, yokai_fly_size) if yokai_fly_sprite is not None else None
	yokai_tired_sprites = tuple(load_keyed_sprite(f"yokai_ver.2_tired_{index}.png") for index in range(1, 4)) if mode == "yokai" else ()
	yokai_tired_sizes = tuple(
		sprite_size_at_height(sprite, round(YOKAI_DISPLAY_HEIGHT * sprite.get_height() / yokai_tired_sprites[0].get_height()))
		for sprite in yokai_tired_sprites
	)
	yokai_tired_glows = tuple(make_sprite_glow(sprite, size) for sprite, size in zip(yokai_tired_sprites, yokai_tired_sizes))
	player_run_battle_glows = tuple(make_sprite_glow(sprite, (54, 70)) for sprite in player_run_sprites)
	player_world_run_glows = tuple(make_sprite_glow(sprite, (54, 70)) for sprite in player_run_sprites)
	player_attack_sizes = tuple(sprite_size_at_height(sprite, 70) for sprite in player_attack_sprites)
	player_attack_glows = tuple(make_sprite_glow(sprite, size) for sprite, size in zip(player_attack_sprites, player_attack_sizes))
	player_charge_sizes = tuple(sprite_size_at_height(sprite, 84) for sprite in player_charge_sprites)
	player_charge_glows = tuple(make_sprite_glow(sprite, size) for sprite, size in zip(player_charge_sprites, player_charge_sizes))
	if test_character is not None:
		pygame.display.set_caption(f"{TEST_CHARACTER_PROFILES[test_character]['name']} 테스트 | {GAME_TITLE}")
	else:
		pygame.display.set_caption(f"원귀 탄막전 | {GAME_TITLE}" if mode == "yokai" else f"범인 추격전 | {GAME_TITLE}" if opponent_name == "살인범" else GAME_TITLE)
	clock = pygame.time.Clock()

	title_font = pygame.font.SysFont("malgungothic", 18, bold=True)
	body_font = pygame.font.SysFont("malgungothic", 16)
	small_font = pygame.font.SysFont("malgungothic", 12, bold=True)
	number_font = pygame.font.SysFont("malgungothic", 14, bold=True)

	start_in_battle = start_in_battle or test_character is not None
	default_player_start = (340, 355) if mode == "yokai" else (420, 355) if start_in_battle else (145, 355)
	default_enemy_start = (660, 340) if mode == "yokai" else (580, 340) if start_in_battle else (815, 340)
	player_pos = pygame.Vector2(player_start or default_player_start)
	enemy_pos = pygame.Vector2(enemy_start or default_enemy_start)
	player_facing_left = False
	initial_player_pos = pygame.Vector2(player_pos)
	initial_enemy_pos = pygame.Vector2(enemy_pos)
	intro_player_lock = pygame.Vector2(player_pos)
	intro_enemy_lock = pygame.Vector2(enemy_pos)
	player_radius = 11
	player_hitbox_radius = 9
	enemy_radius = 24
	obstacles = make_field_obstacles(arena)
	field_background = load_field_background(arena) if arena in FIELD_BACKGROUND_FILES else None
	gate_roof = make_shrine_gate_roof(field_background, arena) if arena in SHRINE_GATE_ROOF_POLYGONS else None
	dark_gate_roof = None
	if gate_roof is not None:
		dark_roof_image = gate_roof[0].copy()
		dark_roof_image.fill((161, 161, 161, 255), special_flags=pygame.BLEND_RGBA_MULT)
		dark_gate_roof = (dark_roof_image, gate_roof[1])
	dark_blossoms = None
	if arena == "shrine":
		blossoms, blossom_rect = make_masked_foreground(field_background, SHRINE_BLOSSOM_POLYGONS)
		blossoms.fill((161, 161, 161, 255), special_flags=pygame.BLEND_RGBA_MULT)
		dark_blossoms = (blossoms, blossom_rect)
	dark_campus_foregrounds = []
	if arena == "campus":
		dark_campus_foregrounds = make_campus_foregrounds(field_background)
		for (image, _), _ in dark_campus_foregrounds:
			image.fill((161, 161, 161, 255), special_flags=pygame.BLEND_RGBA_MULT)
	stair_rail_foregrounds = make_stair_rail_foregrounds(field_background) if arena == "maintenance" else None
	dark_stair_rail_foregrounds = None
	if stair_rail_foregrounds is not None:
		dark_stair_rail_foregrounds = tuple((image.copy(), rect) for image, rect in stair_rail_foregrounds)
		for image, _ in dark_stair_rail_foregrounds:
			image.fill((161, 161, 161, 255), special_flags=pygame.BLEND_RGBA_MULT)

	# [AI] 끝
	player_max_hp = (
		999.0 if creator_mode else 400.0 if test_character == "oni"
		else YOKAI_MAX_HP if test_character == "yokai" else 85.0
	)
	enemy_max_hp = YOKAI_MAX_HP if mode == "yokai" else 400.0 if mode == "oni" else 230.0
	player_hp = player_max_hp
	player_energy_max = 160.0 if test_character == "yokai" else 100.0
	player_energy = player_energy_max
	enemy_hp = enemy_max_hp
	enemy_energy_max = 100.0 if opponent_is_test_player else 160.0
	enemy_energy = enemy_energy_max
	yokai_bullets = []
	player_yokai_bullets = []
	yokai_shot_timer = 0.45
	yokai_volley_count = 0
	player_yokai_volley_count = 0
	player_yokai_attack_elapsed = -1.0
	player_yokai_channel_key = None
	player_yokai_release_elapsed = -1.0
	player_yokai_release_progress = 0.0
	yokai_burst_stage = "first"
	yokai_burst_volley = 0
	yokai_rest_timer = 0.0
	yokai_attack_elapsed = 0.0
	enemy_projectiles = []
	player_bullet_invulnerability = 0.0
	enemy_bullet_invulnerability = 0.0
	player_test_skill_slots = {}
	if test_character == "yokai":
		player_test_skill_slots = {
			pygame.K_z: ("유도 탄막", 20, 0.72, 0),
			pygame.K_x: ("원형 탄막", 20, 0.72, 1),
			pygame.K_c: ("확산 탄막", 20, 0.72, 2),
			pygame.K_v: ("나선 탄막", 20, 0.72, 3),
		}
	elif test_character == "oni":
		player_test_skill_slots = {
			pygame.K_z: ("대쉬", 20, 2.0, "dash"),
			pygame.K_x: ("내려치기", 20, 4.0, "smash"),
			pygame.K_c: ("포효", 20, 3.0, "roar"),
			pygame.K_v: ("내려찍기", 20, 5.0, "downcut"),
		}
	player_test_skill_cooldowns = {key: 0.0 for key in player_test_skill_slots}
	player_oni_charging_key = None
	player_oni_charge_elapsed = 0.0
	player_oni_charge_max = 1.0
	player_oni_charge_ratio = 0.0
	player_oni_damage_multiplier = 1.0
	player_oni_charge_range_scaled = False
	player_oni_charge_direction = pygame.Vector2(1, 0)
	player_oni_aiming = False
	player_oni_aim_timer = 0.0
	player_oni_aim_elapsed = 0.0
	player_oni_aim_timeout = 3.0
	player_oni_dash_charges = ONI_AWAKENED_DASH_CHARGES
	dash_charging = False
	dash_charge_time = 0.0
	dash_max_charge = 0.85
	roundhouse_charging = False
	roundhouse_charge_time = 0.0
	roundhouse_max_charge = 1.0
	dash_cooldown = 0.0
	dash_active = False
	dash_duration = 0.0
	dash_timer = 0.0
	dash_start = pygame.Vector2()
	dash_vector = pygame.Vector2()
	dash_hit = False
	dash_damage = 0
	dash_charge_ratio = 0.0
	dash_impact_timer = 0.0
	dash_impact_position = pygame.Vector2()
	dash_impact_particles = []
	roundhouse_damage = 0
	roundhouse_charge_ratio = 0.0
	roundhouse_range = 0
	state = "intro" if mode == "yokai" or start_in_battle else "world"
	intro_time = 0.0
	intro_blackout = 0.14
	intro_reveal_duration = 1.55
	intro_red_fade_duration = 0.36
	return_transition_duration = 1.8
	return_transition_time = 0.0
	return_result = None
	test_return_to_world = False
	enemy_cooldown = 0.0
	hit_flash = 0.0
	bleed_timer = 0.0
	bleed_tick_timer = 0.0
	elapsed = 0.0
	running = True
	paused = False
	frame_count = 0
	player_frame_count = 0
	creator_burst_elapsed = 0.0
	creator_burst_max_radius = 0.0
	ultimate_burst_max_radius = 0.0
	creator_burst_active = False
	creator_time_stopped = False
	creator_enemy_facing_left = False
	pending_player_damage = 0
	collapse_start_frame = 0
	result = None
	skills = {
		pygame.K_z: {"name": "대쉬", "cost": 8, "damage": 0, "range": 0, "cooldown": 2.0, "duration": 0.22},
		pygame.K_x: {"name": "돌려차기", "cost": 14, "damage": 20, "range": 98, "cooldown": 1.6, "duration": 0.44},
	}
	skill_cooldowns = {key: 0.0 for key in skills}
	active_skill_key = None
	skill_animation_timer = 0.0
	enemy_stun_timer = 0.0
	guard_timer = 0.0
	enemy_skill_state = "player_idle" if opponent_is_test_player else "idle"
	enemy_skill_kind = "player_dash" if opponent_is_test_player else "charge"
	enemy_skill_timer = 0.0
	enemy_skill_cooldown = 0.45
	enemy_skill_count = 0
	enemy_skill_direction = pygame.Vector2(1, 0)
	enemy_skill_hit = False
	enemy_skill_charge_ratio = 0.0
	enemy_dash_vector = pygame.Vector2()
	enemy_dash_timer = 0.0
	enemy_dash_duration = 0.0
	enemy_dash_damage = 0
	enemy_time_stop_max_radius = 0.0
	player_stun_timer = 0.0
	enemy_rush_after_throw = False
	enemy_path = []
	enemy_path_timer = 0.0

	# [AI: GitHub Copilot] 시작 - 전투 피해 판정, 차징 스킬 및 테스트 상대 AI 제어 로직 초안 생성 후 수정
	def player_oni_is_airborne():
		return player_oni_aiming or (
			player_oni_encounter is not None
			and player_oni_encounter.is_invulnerable()
		)

	def apply_enemy_damage(amount, status_damage=False):
		nonlocal player_hp, guard_timer, hit_flash
		if player_oni_is_airborne():
			return
		if oni_encounter is not None and oni_encounter.awakened and not status_damage:
			amount *= 1.1
		if player_oni_encounter is not None and player_oni_encounter.awakened and not status_damage:
			amount /= 1.1
		if player_oni_encounter is not None:
			amount = player_oni_encounter.mitigate_damage(amount)
		if guard_timer > 0 and not status_damage:
			amount = max(1, int(amount * 0.25))
		previous_hp = player_hp
		player_hp = max(0, player_hp - amount)
		time_ultimate.gain(previous_hp - player_hp)
		enemy_time_ultimate.gain(previous_hp - player_hp)
		if not status_damage:
			guard_timer = 0.0
		hit_flash = 0.22

	def oni_awakening_roar_active():
		return (
			oni_encounter is not None
			and oni_encounter.kind == "awakening"
			and oni_encounter.state in ("windup", "active")
		)

	def enemy_oni_is_invulnerable():
		return oni_awakening_roar_active() or (
			oni_encounter is not None and oni_encounter.is_invulnerable()
		)

	def damage_enemy(amount):
		nonlocal enemy_hp
		if enemy_oni_is_invulnerable():
			return
		previous_hp = enemy_hp
		enemy_hp = max(0, enemy_hp - amount)
		if oni_encounter is not None and not oni_encounter.awakened and enemy_hp <= enemy_max_hp / 2:
			enemy_hp = enemy_max_hp / 2
			oni_encounter.awakened = True
			oni_encounter.start_skill("awakening", enemy_pos, player_pos)
		time_ultimate.gain(previous_hp - enemy_hp)
		enemy_time_ultimate.gain(previous_hp - enemy_hp)

	def apply_player_damage(amount):
		nonlocal enemy_hp, pending_player_damage
		if enemy_oni_is_invulnerable():
			return
		play_battle_sound("hit")
		if oni_encounter is not None and oni_encounter.awakened:
			amount /= 1.1
		if oni_encounter is not None:
			amount = oni_encounter.mitigate_damage(amount)
		if creator_burst_active or creator_time_stopped or time_ultimate.remaining > 0:
			pending_player_damage += amount
		else:
			damage_enemy(amount)

	def stun_enemy(duration):
		nonlocal enemy_stun_timer
		if not enemy_oni_is_invulnerable():
			enemy_stun_timer = max(enemy_stun_timer, duration)

	def apply_test_oni_damage(amount, status_damage=False):
		if not status_damage:
			if player_oni_encounter.awakened:
				amount *= 1.1
			amount *= player_oni_damage_multiplier
		apply_player_damage(amount)

	def fire_test_yokai_volley(key):
		nonlocal player_energy, player_yokai_volley_count
		if player_energy < player_test_skill_slots[key][1]:
			return False
		_, energy_cost, cooldown, skill = player_test_skill_slots[key]
		origin = player_pos + pygame.Vector2(0, 28 - YOKAI_DISPLAY_HEIGHT / 2)
		damage = yokai_pattern_damage(skill)
		player_yokai_bullets.extend(
			(position, velocity, radius, damage)
			for position, velocity, radius in make_yokai_volley(
				origin, enemy_pos, skill, player_yokai_volley_count
			)
		)
		play_battle_sound("energy_ball")
		player_yokai_volley_count += 1
		player_energy -= energy_cost
		player_test_skill_cooldowns[key] = cooldown
		return True

	def begin_test_yokai_channel(key):
		nonlocal player_yokai_channel_key, player_yokai_attack_elapsed
		nonlocal player_yokai_release_elapsed, player_yokai_release_progress
		if state != "battle" or key not in player_test_skill_slots:
			return
		if (
			player_yokai_channel_key is not None
			or player_yokai_release_elapsed >= 0
			or player_test_skill_cooldowns[key] > 0
			or player_energy < player_test_skill_slots[key][1]
		):
			return
		player_yokai_channel_key = key
		player_yokai_attack_elapsed = 0.0
		player_yokai_release_elapsed = -1.0
		player_yokai_release_progress = 0.0
		if not fire_test_yokai_volley(key):
			player_yokai_channel_key = None

	def end_test_yokai_channel(key):
		nonlocal player_yokai_channel_key, player_yokai_attack_elapsed
		nonlocal player_yokai_release_elapsed, player_yokai_release_progress
		if key != player_yokai_channel_key:
			return
		player_yokai_channel_key = None
		attack_duration = YOKAI_ATTACK_FRAME_DURATION * len(yokai_attack_sprites)
		player_yokai_release_progress = max(
			0.2, clamp(player_yokai_attack_elapsed / attack_duration, 0, 1)
		)
		player_yokai_release_elapsed = 0.0

	def begin_test_oni_charge(key):
		nonlocal player_oni_charging_key, player_oni_charge_elapsed, player_oni_charge_direction
		if (
			test_character != "oni"
			or state != "battle"
			or player_oni_aiming
			or player_oni_charging_key is not None
			or player_oni_encounter.state != "idle"
		):
			return
		if (
			key == pygame.K_z
			and player_oni_encounter.awakened
			and player_oni_dash_charges <= 0
		):
			return
		_, energy_cost, _, _ = player_test_skill_slots[key]
		if player_test_skill_cooldowns[key] > 0 or player_energy < energy_cost:
			return
		aim_direction = pygame.Vector2(
			float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT]),
			float(keys[pygame.K_s] or keys[pygame.K_DOWN]) - float(keys[pygame.K_w] or keys[pygame.K_UP]),
		)
		if aim_direction.length_squared() == 0:
			aim_direction = enemy_pos - player_pos
		if aim_direction.length_squared() > 0:
			player_oni_charge_direction = aim_direction.normalize()
		player_oni_charging_key = key
		player_oni_charge_elapsed = 0.0

	def release_test_oni_charge(key):
		nonlocal player_energy, player_oni_charging_key, player_oni_charge_elapsed
		nonlocal player_oni_charge_direction
		nonlocal player_oni_charge_ratio, player_oni_damage_multiplier, player_oni_charge_range_scaled
		nonlocal player_oni_dash_charges
		if key != player_oni_charging_key:
			return
		_, energy_cost, cooldown, skill = player_test_skill_slots[key]
		player_oni_charging_key = None
		if state != "battle" or player_energy < energy_cost or player_oni_encounter.state != "idle":
			player_oni_charge_elapsed = 0.0
			return
		player_oni_charge_ratio = clamp(player_oni_charge_elapsed / player_oni_charge_max, 0, 1)
		player_oni_damage_multiplier = 1 + player_oni_charge_ratio * 0.5
		player_oni_charge_range_scaled = False
		player_energy -= energy_cost
		if skill == "dash" and player_oni_encounter.awakened:
			player_oni_dash_charges -= 1
			player_test_skill_cooldowns[key] = cooldown if player_oni_dash_charges == 0 else 0.0
		else:
			player_test_skill_cooldowns[key] = cooldown
		player_oni_encounter.start_skill(skill, player_pos, enemy_pos)
		windup_duration = {
			"dash": player_oni_encounter.DASH_WINDUP,
			"smash": player_oni_encounter.SMASH_WINDUP,
			"roar": player_oni_encounter.ROAR_WINDUP,
		}.get(skill)
		if windup_duration is not None:
			player_oni_encounter.timer = windup_duration
		if skill in ("dash", "smash"):
			if skill == "dash":
				player_oni_encounter.dashes_left = 1
			aim_direction = pygame.Vector2(
				float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT]),
				float(keys[pygame.K_s] or keys[pygame.K_DOWN]) - float(keys[pygame.K_w] or keys[pygame.K_UP]),
			)
			if aim_direction.length_squared() > 0:
				player_oni_charge_direction = aim_direction.normalize()
			player_oni_encounter.direction.update(player_oni_charge_direction)
		player_oni_charge_elapsed = 0.0

	def release_test_oni_downcut():
		nonlocal player_oni_aiming, player_oni_aim_timer
		target = player_oni_encounter.landing_position(
			player_oni_encounter.downcut_target, player_radius, obstacles, (WIDTH, HEIGHT)
		)
		if target is None:
			return
		player_oni_encounter.downcut_target = target
		player_oni_encounter.state = "windup"
		player_oni_encounter.timer = (
			player_oni_encounter.FULL_POWER_DOWNCUT_WINDUP
			if player_oni_encounter.full_power_downcut
			else player_oni_encounter.DOWNCUT_WINDUP
		)
		player_oni_aiming = False
		player_oni_aim_timer = 0.0

	def toggle_test_oni_downcut_aim():
		nonlocal player_energy, player_oni_aiming, player_oni_aim_timer
		nonlocal player_oni_aim_elapsed, player_oni_damage_multiplier
		nonlocal player_oni_charge_ratio, player_oni_charge_range_scaled
		if player_oni_aiming:
			release_test_oni_downcut()
			return
		key = pygame.K_v
		_, energy_cost, cooldown, _ = player_test_skill_slots[key]
		if (
			state != "battle"
			or player_oni_charging_key is not None
			or player_oni_encounter.state != "idle"
			or player_test_skill_cooldowns[key] > 0
			or player_energy < energy_cost
		):
			return
		target = player_oni_encounter.landing_position(
			enemy_pos, player_radius, obstacles, (WIDTH, HEIGHT)
		)
		if target is None:
			return
		player_energy -= energy_cost
		player_test_skill_cooldowns[key] = cooldown
		full_power_downcut = (
			player_hp > 0
			and player_hp <= player_max_hp * 0.25
			and not player_oni_encounter.full_power_downcut_used
		)
		player_oni_encounter.start_skill(
			"downcut", player_pos, target, full_power_downcut=full_power_downcut
		)
		if full_power_downcut:
			player_oni_encounter.full_power_downcut_used = True
		player_oni_encounter.downcut_target = target
		player_oni_encounter.downcut_cooldown = player_oni_encounter.DOWNCUT_COOLDOWN
		player_oni_encounter.timer = 0.0
		player_oni_charge_ratio = 0.0
		player_oni_damage_multiplier = 1.0
		player_oni_charge_range_scaled = False
		player_oni_aiming = True
		player_oni_aim_timer = player_oni_aim_timeout
		player_oni_aim_elapsed = 0.0

	def release_pending_damage():
		nonlocal enemy_hp, pending_player_damage
		if pending_player_damage > 0:
			damage_enemy(pending_player_damage)
		pending_player_damage = 0

	def begin_player_dash():
		nonlocal dash_charging, dash_charge_time
		if player_stun_timer > 0 or state not in ("battle", "wall") or dash_charging or roundhouse_charging or dash_active or dash_cooldown > 0 or player_energy < 8:
			return
		dash_charging = True
		dash_charge_time = 0.0

	def begin_roundhouse():
		nonlocal roundhouse_charging, roundhouse_charge_time
		if player_stun_timer > 0 or state not in ("battle", "wall") or roundhouse_charging or dash_charging or dash_active:
			return
		if skill_cooldowns[pygame.K_x] > 0 or player_energy < skills[pygame.K_x]["cost"]:
			return
		roundhouse_charging = True
		roundhouse_charge_time = 0.0

	def release_roundhouse():
		nonlocal roundhouse_charging, roundhouse_charge_time, roundhouse_damage, roundhouse_range, roundhouse_charge_ratio
		nonlocal player_energy, active_skill_key, skill_animation_timer, enemy_hp, enemy_stun_timer
		if not roundhouse_charging:
			return
		roundhouse_charging = False
		charge_ratio = clamp(roundhouse_charge_time / roundhouse_max_charge, 0, 1)
		roundhouse_charge_ratio = charge_ratio
		energy_cost, roundhouse_damage, roundhouse_range, cooldown, duration, stun_duration = player_roundhouse_profile(charge_ratio)
		if player_energy < energy_cost:
			return
		player_energy -= energy_cost
		skill_cooldowns[pygame.K_x] = cooldown
		active_skill_key = pygame.K_x
		if creator_mode and creator_damage_settings.value is not None:
			roundhouse_damage = creator_damage_settings.value
		skill_animation_timer = duration
		if enemy_hp > 0 and player_pos.distance_to(enemy_pos) <= roundhouse_range:
			apply_player_damage(roundhouse_damage)
			stun_enemy(stun_duration)

	def release_player_dash():
		nonlocal dash_charging, dash_active, dash_duration, dash_timer, dash_start
		nonlocal dash_vector, dash_hit, dash_cooldown, dash_charge_ratio, dash_damage, player_energy, player_facing_left
		if not dash_charging:
			return
		dash_charging = False
		charge_ratio = clamp(dash_charge_time / dash_max_charge, 0, 1)
		energy_cost, dash_distance, dash_damage, dash_duration = player_dash_profile(charge_ratio)
		if player_energy < energy_cost:
			return

		direction = pygame.Vector2(
			float(pygame.key.get_pressed()[pygame.K_d] or pygame.key.get_pressed()[pygame.K_RIGHT])
			- float(pygame.key.get_pressed()[pygame.K_a] or pygame.key.get_pressed()[pygame.K_LEFT]),
			float(pygame.key.get_pressed()[pygame.K_s] or pygame.key.get_pressed()[pygame.K_DOWN])
			- float(pygame.key.get_pressed()[pygame.K_w] or pygame.key.get_pressed()[pygame.K_UP]),
		)
		if direction.length_squared() == 0:
			direction = enemy_pos - player_pos
		if direction.length_squared() == 0:
			direction.update(1, 0)
		direction = direction.normalize()
		if direction.x != 0:
			player_facing_left = direction.x < 0
		player_energy -= energy_cost
		dash_cooldown = skills[pygame.K_z]["cooldown"]
		dash_start = pygame.Vector2(player_pos)
		dash_vector = direction * dash_distance
		dash_charge_ratio = charge_ratio
		dash_damage = creator_damage_settings.value if creator_mode and creator_damage_settings.value is not None else dash_damage
		dash_timer = dash_duration
		dash_hit = False
		dash_active = True

	def draw_dash_effect():
		center = pygame.Vector2(player_pos.x, player_pos.y - 5)
		if dash_charging:
			ratio = clamp(dash_charge_time / dash_max_charge, 0, 1)
			for index in range(14):
				angle = index * math.tau / 14 + elapsed * (1.2 + ratio * 2.4)
				radius = 66 * (1 - 0.68 * ratio) + 5 * math.sin(elapsed * 8 + index)
				position = center + pygame.Vector2(math.cos(angle), math.sin(angle)) * radius
				size = 2 + int(ratio * 3)
				pygame.draw.circle(screen, GOLD if index % 2 else PAPER, (int(position.x), int(position.y)), size)
			pygame.draw.circle(screen, GOLD, center, int(22 + ratio * 24), 1)
		if roundhouse_charging:
			ratio = clamp(roundhouse_charge_time / roundhouse_max_charge, 0, 1)
			for index in range(18):
				angle = index * math.tau / 18 - elapsed * (1.4 + ratio * 2.8)
				radius = 72 * (1 - 0.58 * ratio) + 4 * math.sin(elapsed * 9 + index)
				position = center + pygame.Vector2(math.cos(angle), math.sin(angle)) * radius
				pygame.draw.circle(screen, GOLD, (int(position.x), int(position.y)), 2 + int(ratio * 3))
		if dash_active:
			progress = 1 - dash_timer / dash_duration if dash_duration else 1
			trail_end = dash_start + dash_vector * progress
			pygame.draw.line(screen, (255, 227, 155), dash_start, trail_end, 5)
		for position, velocity, lifetime in dash_impact_particles:
			length = max(3, int(8 * lifetime / 0.34))
			trail = position - velocity.normalize() * length if velocity.length_squared() else position
			pygame.draw.line(screen, (255, 224, 112), (int(trail.x), int(trail.y)), (int(position.x), int(position.y)), 3)

	def draw_enemy_projectiles():
		for position, _, radius, _ in enemy_projectiles:
			pygame.draw.line(screen, (190, 45, 50), (int(position.x - radius), int(position.y + radius)), (int(position.x + radius), int(position.y - radius)), 5)
			pygame.draw.line(screen, (255, 218, 198), (int(position.x - radius + 3), int(position.y + radius - 3)), (int(position.x + radius - 3), int(position.y - radius + 3)), 2)

	def distance_to_segment(point, start, end):
		segment = end - start
		length_squared = segment.length_squared()
		if length_squared == 0:
			return point.distance_to(start)
		fraction = clamp((point - start).dot(segment) / length_squared, 0, 1)
		return point.distance_to(start + segment * fraction)

	def player_hitbox_center():
		return player_pos + pygame.Vector2(0, -15)

	def update_test_player_opponent(dt, toward_player, distance):
		nonlocal enemy_skill_state, enemy_skill_kind, enemy_skill_timer, enemy_skill_cooldown
		nonlocal enemy_skill_direction, enemy_skill_hit, enemy_skill_charge_ratio
		nonlocal enemy_dash_vector, enemy_dash_timer, enemy_dash_duration, enemy_dash_damage
		nonlocal enemy_energy, enemy_time_stop_max_radius, player_stun_timer
		nonlocal dash_charging, dash_charge_time, roundhouse_charging, roundhouse_charge_time

		if enemy_stun_timer > 0 and enemy_skill_state in ("player_charge", "player_active"):
			enemy_skill_state = "player_recover"
			enemy_skill_timer = 0.22
			enemy_skill_cooldown = max(enemy_skill_cooldown, 1.0)

		if enemy_skill_state == "player_idle":
			if (
				distance <= 300
				and not dash_charging and not roundhouse_charging and not dash_active
				and enemy_time_ultimate.activate(enemy_energy)
			):
				enemy_time_stop_max_radius = creator_burst_radius(enemy_pos)
			if enemy_stun_timer <= 0 and enemy_skill_cooldown <= 0:
				if distance <= 156 and enemy_energy >= 14:
					enemy_skill_kind = "player_roundhouse"
				elif distance <= 280 and enemy_energy >= 8:
					enemy_skill_kind = "player_dash"
				else:
					enemy_skill_kind = None
				if enemy_skill_kind is not None:
					enemy_skill_direction = toward_player.normalize() if distance > 0 else pygame.Vector2(1, 0)
					enemy_skill_state = "player_charge"
					enemy_skill_timer = 0.0
					enemy_skill_hit = False
					enemy_skill_charge_ratio = 0.0
			if enemy_skill_state == "player_idle" and enemy_stun_timer <= 0 and distance > 57:
				move_with_collisions(
					enemy_pos, toward_player.normalize() * 205, enemy_radius, dt, obstacles
				)
		elif enemy_skill_state == "player_charge":
			if distance > 0:
				enemy_skill_direction = toward_player.normalize()
			charge_duration = 0.85 if enemy_skill_kind == "player_dash" else 1.0
			enemy_skill_timer = min(charge_duration, enemy_skill_timer + dt)
			enemy_skill_charge_ratio = clamp(enemy_skill_timer / charge_duration, 0, 1)
			if enemy_skill_timer >= charge_duration:
				enemy_skill_charge_ratio = 1.0
				if enemy_skill_kind == "player_dash":
					energy_cost, dash_distance, enemy_dash_damage, enemy_dash_duration = player_dash_profile(1.0)
					if enemy_energy < energy_cost:
						enemy_skill_state = "player_idle"
						enemy_skill_cooldown = 0.4
						return
					enemy_energy -= energy_cost
					enemy_skill_cooldown = 2.0
					enemy_dash_vector = enemy_skill_direction * dash_distance
					enemy_dash_timer = enemy_dash_duration
					enemy_skill_timer = enemy_dash_duration
				else:
					energy_cost, damage, attack_range, cooldown, duration, stun_duration = player_roundhouse_profile(1.0)
					if enemy_energy < energy_cost:
						enemy_skill_state = "player_idle"
						enemy_skill_cooldown = 0.4
						return
					enemy_energy -= energy_cost
					enemy_skill_cooldown = cooldown
					enemy_skill_timer = duration
					if distance <= attack_range:
						apply_enemy_damage(damage)
						player_stun_timer = max(player_stun_timer, stun_duration)
						dash_charging = roundhouse_charging = False
						dash_charge_time = roundhouse_charge_time = 0.0
						enemy_skill_hit = True
				enemy_skill_state = "player_active"
		elif enemy_skill_state == "player_active":
			if enemy_skill_kind == "player_dash":
				previous_position = pygame.Vector2(enemy_pos)
				move_with_collisions(
					enemy_pos, enemy_dash_vector / enemy_dash_duration,
					enemy_radius, dt, obstacles,
				)
				if (
					not enemy_skill_hit
					and distance_to_segment(
						player_hitbox_center(),
						previous_position + pygame.Vector2(0, -15),
						enemy_pos + pygame.Vector2(0, -15),
					) <= enemy_radius + player_hitbox_radius + 7
				):
					apply_enemy_damage(enemy_dash_damage)
					enemy_skill_hit = True
			enemy_skill_timer -= dt
			if enemy_skill_timer <= 0:
				enemy_skill_state = "player_recover"
				enemy_skill_timer = 0.18
		elif enemy_skill_state == "player_recover":
			enemy_skill_timer -= dt
			if enemy_skill_timer <= 0:
				enemy_skill_state = "player_idle"

	def restart_encounter():
		nonlocal state, intro_time, intro_player_lock, intro_enemy_lock, player_hp, player_energy, enemy_hp, enemy_energy
		nonlocal enemy_cooldown, bleed_timer, bleed_tick_timer
		nonlocal player_bullet_invulnerability, enemy_bullet_invulnerability, dash_charging, dash_charge_time, dash_cooldown
		nonlocal dash_active, dash_timer, dash_hit, dash_impact_timer, enemy_stun_timer
		nonlocal enemy_skill_state, enemy_skill_kind, enemy_skill_timer, enemy_skill_cooldown
		nonlocal enemy_skill_count, enemy_skill_hit, enemy_skill_charge_ratio
		nonlocal enemy_dash_vector, enemy_dash_timer, enemy_dash_duration, enemy_dash_damage
		nonlocal enemy_time_stop_max_radius, player_stun_timer, guard_timer, hit_flash
		nonlocal enemy_rush_after_throw, enemy_path, enemy_path_timer
		nonlocal active_skill_key, skill_animation_timer, dash_damage, dash_charge_ratio
		nonlocal yokai_burst_stage, yokai_burst_volley, yokai_rest_timer, yokai_attack_elapsed
		nonlocal player_yokai_attack_elapsed, player_yokai_volley_count, player_yokai_channel_key
		nonlocal player_yokai_release_elapsed, player_yokai_release_progress
		nonlocal player_oni_charging_key, player_oni_charge_elapsed, player_oni_charge_ratio
		nonlocal player_oni_damage_multiplier, player_oni_charge_range_scaled, player_oni_charge_direction
		nonlocal player_oni_aiming, player_oni_aim_timer, player_oni_aim_elapsed
		nonlocal player_oni_dash_charges
		nonlocal pending_player_damage
		if time_ultimate.remaining > 0:
			time_ultimate.remaining = 0.0
			pending_player_damage = 0
		player_pos.update(initial_player_pos)
		enemy_pos.update(initial_enemy_pos)
		intro_player_lock = pygame.Vector2(player_pos)
		intro_enemy_lock = pygame.Vector2(enemy_pos)
		player_hp = player_max_hp
		player_energy = player_energy_max
		enemy_hp = enemy_max_hp
		enemy_energy = enemy_energy_max
		enemy_time_ultimate.remaining = 0.0
		enemy_time_ultimate.cooldown = 0.0
		enemy_time_ultimate.charge = enemy_time_ultimate.MAX_CHARGE if opponent_is_test_player else 0.0
		enemy_time_ultimate.burst_elapsed = 0.0
		enemy_time_stop_max_radius = 0.0
		enemy_cooldown = 0.0
		bleed_timer = bleed_tick_timer = 0.0
		player_bullet_invulnerability = 0.0
		enemy_bullet_invulnerability = 0.0
		dash_charging = dash_active = dash_hit = False
		dash_charge_time = dash_cooldown = dash_timer = dash_impact_timer = 0.0
		dash_damage = dash_charge_ratio = 0
		roundhouse_charging = False
		roundhouse_charge_time = 0.0
		roundhouse_damage = roundhouse_range = 0
		dash_impact_particles.clear()
		enemy_stun_timer = guard_timer = hit_flash = 0.0
		player_stun_timer = 0.0
		active_skill_key = None
		skill_animation_timer = 0.0
		enemy_skill_state = "player_idle" if opponent_is_test_player else "idle"
		enemy_skill_kind = "player_dash" if opponent_is_test_player else "charge"
		enemy_skill_timer = 0.0
		enemy_skill_cooldown = 0.45
		enemy_skill_count = 0
		enemy_skill_hit = False
		enemy_skill_charge_ratio = 0.0
		enemy_dash_vector.update(0, 0)
		enemy_dash_timer = enemy_dash_duration = enemy_dash_damage = 0.0
		enemy_rush_after_throw = False
		enemy_path.clear()
		enemy_path_timer = 0.0
		skill_cooldowns.update({key: 0.0 for key in skills})
		yokai_bullets.clear()
		player_yokai_bullets.clear()
		enemy_projectiles.clear()
		if oni_encounter is not None:
			oni_encounter.reset()
		if player_oni_encounter is not None:
			player_oni_encounter.reset()
		player_oni_charging_key = None
		player_oni_charge_elapsed = 0.0
		player_oni_charge_ratio = 0.0
		player_oni_damage_multiplier = 1.0
		player_oni_charge_range_scaled = False
		player_oni_charge_direction.update(1, 0)
		player_oni_aiming = False
		player_oni_aim_timer = 0.0
		player_oni_aim_elapsed = 0.0
		player_oni_dash_charges = ONI_AWAKENED_DASH_CHARGES
		for key in player_test_skill_cooldowns:
			player_test_skill_cooldowns[key] = 0.0
		player_yokai_volley_count = 0
		player_yokai_attack_elapsed = -1.0
		player_yokai_channel_key = None
		player_yokai_release_elapsed = -1.0
		player_yokai_release_progress = 0.0
		yokai_shot_timer = 0.45
		yokai_volley_count = 0
		yokai_burst_stage = "first"
		yokai_burst_volley = 0
		yokai_rest_timer = 0.0
		yokai_attack_elapsed = 0.0
		state = "intro"
		intro_time = 0.0

	def choose_another_character():
		nonlocal state, return_result, return_transition_time, pending_player_damage
		nonlocal creator_burst_active, creator_time_stopped
		time_ultimate.remaining = 0.0
		enemy_time_ultimate.remaining = 0.0
		pending_player_damage = 0
		creator_burst_active = False
		creator_time_stopped = False
		return_result = "select_character"
		state = "return_transition"
		return_transition_time = 0.0

	def postgame_buttons():
		y = HEIGHT // 2 + 37
		return (
			(pygame.Rect(WIDTH // 2 - 216, y, 240, 44), "1. 다른 캐릭터로 플레이"),
			(pygame.Rect(WIDTH // 2 + 36, y, 180, 44), "2. 다시하기"),
		)

	def draw_world_background():
		draw_field_map(screen, obstacles, arena, background=field_background)
		pygame.draw.rect(screen, INK, (0, 0, WIDTH, 72))
		draw_text(screen, small_font, "LOVE EXORCISM   /   FIELD 01", MUTED, (30, 19))
		draw_text(screen, title_font, GAME_TITLE, PAPER, (30, 36))
		draw_text(screen, small_font, "W A S D  이동     가까이 다가가 조우", MUTED, (WIDTH - 330, 29))
		if not embedded and test_character is None:
			draw_text(screen, small_font, "V  강제 전투 진입", GOLD, (WIDTH - 190, 51))

		if state in ("battle", "victory", "defeat", "game_over", "wall", "retired"):
			return
		if mode == "yokai":
			draw_character_sprite(screen, yokai_sprite, enemy_pos, yokai_size, bottom_offset=28, flip_x=player_pos.x < enemy_pos.x, shadow=True)
		elif oni_encounter is not None:
			draw_character_sprite(screen, oni_sprite, enemy_pos, oni_size, bottom_offset=ONI_BOTTOM_OFFSET, flip_x=player_pos.x < enemy_pos.x, shadow=True)
		else:
			enemy_image = make_character_surface((52, 64), (125, 80, 72), is_enemy=True)
			draw_window_shadow(screen, enemy_image, (round(enemy_pos.x), round(enemy_pos.y + 27)))
			screen.blit(enemy_image, (int(enemy_pos.x - 26), int(enemy_pos.y - 37)))
		horizontal_direction = float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT])
		if test_character in ("yokai", "oni"):
			draw_test_player_character()
		elif state == "world" and any(keys[key] for key in (pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d, pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT)):
			frame_index = (player_frame_count // 8) % len(player_run_sprites)
			draw_character_sprite(screen, player_run_sprites[frame_index], player_pos, (54, 70), bottom_offset=23, flip_x=player_facing_left, shadow=True)
		else:
			draw_character_sprite(screen, player_sprite, player_pos, (54, 70), bottom_offset=23, flip_x=player_facing_left, shadow=True)

		if stair_rail_foregrounds is not None:
			draw_stair_rail_foregrounds(screen, stair_rail_foregrounds, player_pos)

		distance = player_pos.distance_to(enemy_pos)
		if distance < 190:
			prompt = "적의 기척이 가까워진다"
			prompt_surface = body_font.render(prompt, True, PAPER)
			screen.blit(prompt_surface, (WIDTH // 2 - prompt_surface.get_width() // 2, HEIGHT - 62))
			pygame.draw.line(screen, RED_DARK, (WIDTH // 2 - 80, HEIGHT - 35), (WIDTH // 2 + 80, HEIGHT - 35), 2)
	# [AI] 끝

	def draw_battle_hud():
		pygame.draw.rect(screen, (18, 20, 21), (26, 22, 300, 91), border_radius=5)
		pygame.draw.rect(screen, RED_DARK, (26, 22, 300, 91), 1, border_radius=5)
		player_label = (
			f"{TEST_CHARACTER_PROFILES[test_character]['name']}   /   PLAYER"
			if test_character is not None else "나 | 조사자   /   PLAYER"
		)
		draw_text(screen, small_font, player_label, MUTED, (42, 34))
		draw_text(screen, number_font, f"{int(max(0, player_hp)):03d}", PAPER, (278, 31))
		draw_bar(screen, pygame.Rect(42, 57, 266, 10), player_hp, player_max_hp, RED)
		draw_text(screen, small_font, "ENERGY", MUTED, (42, 77))
		draw_bar(screen, pygame.Rect(111, 81, 197, 7), player_energy, player_energy_max, GOLD)
		if player_stun_timer > 0:
			draw_text(screen, small_font, f"기절 {player_stun_timer:.1f}s", (255, 220, 122), (42, 94))

		pygame.draw.rect(screen, (18, 20, 21), (WIDTH - 326, 22, 300, 72), border_radius=5)
		pygame.draw.rect(screen, RED_DARK, (WIDTH - 326, 22, 300, 72), 1, border_radius=5)
		opponent_label = opponent_name if mode == "oni" else f"{opponent_name}   /   FOE"
		draw_text(screen, small_font, opponent_label, MUTED, (WIDTH - 308, 34))
		draw_text(screen, number_font, f"{int(max(0, enemy_hp)):03d}", PAPER, (WIDTH - 72, 31))
		draw_bar(screen, pygame.Rect(WIDTH - 308, 60, 266, 11), enemy_hp, enemy_max_hp, RED)
		if mode == "yokai" or opponent_is_test_player:
			draw_text(screen, small_font, "ENERGY", MUTED, (WIDTH - 308, 78))
			draw_bar(screen, pygame.Rect(WIDTH - 225, 82, 183, 7), enemy_energy, enemy_energy_max, GOLD)
		opponent_statuses = []
		if enemy_stun_timer > 0:
			opponent_statuses.append((f"기절 {enemy_stun_timer:.1f}s", (255, 220, 122)))
		if player_oni_encounter is not None:
			if player_oni_encounter.curse_timer > 0:
				opponent_statuses.append((f"저주 {player_oni_encounter.curse_timer:.1f}s", (192, 120, 255)))
			if player_oni_encounter.fire_timer > 0:
				opponent_statuses.append((f"화염 {player_oni_encounter.fire_timer:.1f}s", (255, 148, 105)))
			if player_oni_encounter.slowed or player_oni_encounter.triple_dash_slowed:
				opponent_statuses.append(("둔화", (255, 148, 105)))
		status_x = WIDTH - 308
		for text, color in opponent_statuses:
			label = small_font.render(text, True, color)
			screen.blit(label, (status_x, 98))
			status_x += label.get_width() + 10
		if bleed_timer > 0:
			draw_text(screen, small_font, f"출혈  {bleed_timer:.1f}s", (255, 104, 104), (42, 94))
		if oni_encounter is not None:
			statuses = []
			if oni_encounter.curse_timer > 0:
				statuses.append((f"저주 {oni_encounter.curse_timer:.1f}s", (192, 120, 255)))
			if oni_encounter.fire_timer > 0:
				statuses.append((f"화염 {oni_encounter.fire_timer:.1f}s", (255, 148, 105)))
			if oni_encounter.slowed:
				slow_percent = round((1 - oni_encounter.awakening_slow_multiplier()) * 100)
				statuses.append((f"이동속도 -{slow_percent}%", (255, 148, 105)))
			status_x = 42
			for text, color in statuses:
				label = small_font.render(text, True, color)
				screen.blit(label, (status_x, 94))
				status_x += label.get_width() + 10
		if creator_mode:
			draw_text(screen, small_font, "제작자 모드", GOLD, (WIDTH // 2 - 46, 18))
			damage_label = creator_damage_settings.value if creator_damage_settings.value is not None else "기본"
			draw_text(screen, small_font, f"M 공격력 {damage_label}", GOLD, (42, 112))
		elif time_ultimate.unlocked:
			draw_text(screen, small_font, f"궁극기 {int(time_ultimate.charge)}%", (194, 150, 255), (42, 115))
			draw_bar(screen, pygame.Rect(155, 119, 153, 7), time_ultimate.charge, time_ultimate.MAX_CHARGE, (160, 105, 235))

		if test_character in ("yokai", "oni"):
			for index, (key, (name, energy_cost, _, _)) in enumerate(player_test_skill_slots.items()):
				x = 345 + index * 166
				cooldown = player_test_skill_cooldowns[key]
				ready = cooldown <= 0 and player_energy >= energy_cost
				if test_character == "oni":
					ready = ready and player_oni_encounter.state == "idle" and player_oni_charging_key is None
					if key == pygame.K_z and player_oni_encounter.awakened:
						ready = ready and player_oni_dash_charges > 0
					if key == pygame.K_v and player_oni_aiming:
						ready = True
				is_charging = (
					test_character == "oni" and key == player_oni_charging_key
					or test_character == "yokai" and key == player_yokai_channel_key
				)
				is_aiming = test_character == "oni" and key == pygame.K_v and player_oni_aiming
				pygame.draw.rect(screen, (18, 20, 21), (x, HEIGHT - 53, 144, 23), border_radius=3)
				draw_text(screen, small_font, pygame.key.name(key).upper(), GOLD if ready or is_charging or is_aiming else MUTED, (x + 8, HEIGHT - 49))
				if is_aiming:
					label = f"조준 {player_oni_aim_timer:.1f}s"
				elif is_charging:
					if test_character == "yokai":
						label = "연속 발사 중"
					else:
						charge_percent = round(100 * clamp(player_oni_charge_elapsed / player_oni_charge_max, 0, 1))
						label = f"차징 {charge_percent}%"
				elif test_character == "yokai" and player_yokai_release_elapsed >= 0:
					label = "하강 중"
				elif (
					test_character == "oni"
					and key == pygame.K_z
					and player_oni_encounter.awakened
					and player_oni_dash_charges > 0
				):
					label = f"{name} {player_oni_dash_charges}/{ONI_AWAKENED_DASH_CHARGES}"
				elif cooldown > 0:
					label = f"{name} {cooldown:.1f}s"
				elif player_energy < energy_cost:
					label = f"{name} 기력 부족"
				elif not ready:
					label = f"{name} 시전 중"
				else:
					label = name
				draw_text(screen, small_font, label, GOLD if is_charging or is_aiming else PAPER if ready else MUTED, (x + 30, HEIGHT - 49))
		else:
			skill_entries = [(pygame.K_z, "Z", "대쉬"), (pygame.K_x, "X", "돌려차기")]
			if mode == "yokai":
				skill_entries.append((pygame.K_c, "C", "손 내밀기"))
			if creator_mode:
				skill_entries.append((pygame.K_v, "V", "시간 정지"))
			elif time_ultimate.unlocked:
				skill_entries.append((pygame.K_v, "V", "시간 정지"))
			elif not embedded:
				skill_entries.append((pygame.K_v, "V", "전투 종료"))
			for index, (key, key_label, name) in enumerate(skill_entries):
				x = 345 + index * 166
				is_hand_skill = key == pygame.K_c
				is_test_end = key == pygame.K_v
				is_ultimate = is_test_end and not creator_mode and time_ultimate.unlocked
				cooldown = dash_cooldown if key == pygame.K_z else skill_cooldowns.get(key, 0.0)
				if is_hand_skill:
					ready = (
						creator_mode and mode == "yokai" and state in ("intro", "battle", "wall")
						or state == "wall" and player_pos.distance_to(enemy_pos) <= 96
					)
				elif is_ultimate:
					ready = state in ("battle", "wall") and time_ultimate.charge >= time_ultimate.MAX_CHARGE and time_ultimate.cooldown <= 0 and player_energy > 0
				elif is_test_end:
					ready = state in ("battle", "wall") if creator_mode else state in ("intro", "battle", "wall")
				else:
					ready = cooldown <= 0 and player_energy >= skills[key]["cost"]
				label_color = PAPER if ready else MUTED
				pygame.draw.rect(screen, (18, 20, 21), (x, HEIGHT - 53, 144, 23), border_radius=3)
				draw_text(screen, small_font, key_label, GOLD if ready else MUTED, (x + 8, HEIGHT - 49))
				if is_hand_skill:
					label = "바로 손 내밀기" if creator_mode and mode == "yokai" and ready else name if ready else "가까이 다가가기" if state == "wall" else "쓰러진 뒤 사용"
				elif is_ultimate:
					if time_ultimate.remaining > 0:
						label = f"정지 {time_ultimate.remaining:.1f}s"
					elif time_ultimate.cooldown > 0:
						label = f"정지 {time_ultimate.cooldown:.1f}s"
					elif player_energy <= 0:
						label = "기력 부족"
					else:
						label = name if ready else f"충전 {int(time_ultimate.charge)}%"
				elif is_test_end:
					label = "시간 재개" if creator_time_stopped else name if ready else "테스트 전용"
				elif key == pygame.K_z and dash_charging:
					label = f"대쉬 충전 {int(100 * clamp(dash_charge_time / dash_max_charge, 0, 1))}%"
				elif key == pygame.K_x and roundhouse_charging:
					label = f"돌려차기 충전 {int(100 * clamp(roundhouse_charge_time / roundhouse_max_charge, 0, 1))}%"
				elif cooldown > 0:
					label = f"{name} {cooldown:.1f}s"
				elif player_energy < skills[key]["cost"]:
					label = f"{name} 기력 부족"
				else:
					label = f"{name} {skills[key]['cost']}"
				draw_text(screen, small_font, label, label_color, (x + 30, HEIGHT - 49))

		draw_text(screen, small_font, "WASD 이동", (174, 178, 170), (WIDTH // 2 - 35, HEIGHT - 24))

	# [AI: GitHub Copilot] 시작 - 전투 외곽선·스킬 이펙트 렌더링 및 메인 전투 루프 초안 생성 후 수정
	def draw_creator_time_stop():
		draw_creator_time_stop_effect(screen, player_pos, creator_burst_max_radius, creator_burst_elapsed, creator_burst_active)
		if not creator_burst_active:
			draw_text(screen, small_font, "V  시간 재개", (148, 148, 148), (WIDTH - 110, HEIGHT - 24))

	def yokai_rise_progress():
		return clamp(yokai_attack_elapsed / (YOKAI_ATTACK_FRAME_DURATION * len(yokai_attack_sprites)), 0, 1)

	def yokai_attack_position():
		return enemy_pos + pygame.Vector2(0, -round(YOKAI_LIFT_HEIGHT * yokai_rise_progress()))

	def player_yokai_flight_progress():
		attack_duration = YOKAI_ATTACK_FRAME_DURATION * len(yokai_attack_sprites)
		if player_yokai_release_elapsed >= 0:
			release_progress = clamp(player_yokai_release_elapsed / YOKAI_RELEASE_DURATION, 0, 1)
			return player_yokai_release_progress * (1 - release_progress)
		if player_yokai_channel_key is not None:
			return clamp(player_yokai_attack_elapsed / attack_duration, 0, 1)
		return 0.0

	def draw_test_player_character(glow_alpha=255):
		if test_character == "yokai":
			is_moving = player_dt > 0 and any(keys[key] for key in (
				pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d,
				pygame.K_UP, pygame.K_LEFT, pygame.K_DOWN, pygame.K_RIGHT,
			))
			is_flying = player_yokai_channel_key is not None or player_yokai_release_elapsed >= 0
			bob_offset = round(math.sin(player_frame_count * 0.1) * 2) if is_moving and not is_flying else 0
			if is_flying:
				progress = player_yokai_flight_progress()
				attack_position = player_pos + pygame.Vector2(
					0, -round(YOKAI_LIFT_HEIGHT * progress) - bob_offset
				)
				circle_center = attack_position + pygame.Vector2(0, 28 - YOKAI_DISPLAY_HEIGHT / 2)
				if player_yokai_channel_key is not None:
					attack_frame = int(player_yokai_attack_elapsed / YOKAI_ATTACK_FRAME_DURATION) % len(yokai_attack_sprites)
					burst_elapsed = (
						YOKAI_CHANNEL_VOLLEY_INTERVAL
						- player_test_skill_cooldowns[player_yokai_channel_key]
					)
					draw_yokai_magic_burst(screen, circle_center, burst_elapsed)
				draw_yokai_magic_circle(screen, magic_circle_sprite, circle_center, progress, player_frame_count * 1.2)
				sprite = yokai_fly_sprite if player_yokai_release_elapsed >= 0 or is_moving else yokai_attack_sprites[attack_frame]
				size = yokai_fly_size if player_yokai_release_elapsed >= 0 or is_moving else yokai_attack_sizes[attack_frame]
				glow = yokai_fly_glow if player_yokai_release_elapsed >= 0 or is_moving else yokai_attack_glows[attack_frame]
				draw_character_sprite(
					screen, sprite, attack_position, size,
					bottom_offset=28, glow=glow, glow_alpha=glow_alpha,
					flip_x=player_facing_left, shadow=True,
				)
			elif is_moving:
				draw_character_sprite(
					screen, yokai_fly_sprite, player_pos + pygame.Vector2(0, -bob_offset),
					yokai_fly_size, bottom_offset=28,
					glow=yokai_fly_glow, glow_alpha=glow_alpha, flip_x=player_facing_left, shadow=True,
				)
			else:
				draw_character_sprite(
					screen, yokai_sprite, player_pos, yokai_size, bottom_offset=28,
					glow=yokai_battle_glow, glow_alpha=glow_alpha,
					flip_x=player_facing_left, shadow=True,
				)
		elif test_character == "oni":
			charge_skill = None
			if player_oni_charging_key is not None:
				charge_skill = player_test_skill_slots[player_oni_charging_key][3]
				current_sprite, current_size, current_glow = player_oni_encounter.charge_pose(charge_skill)
			else:
				current_sprite, current_size, current_glow = player_oni_encounter.sprite()
			bottom_offset = player_oni_encounter.sprite_bottom_offset(ONI_BOTTOM_OFFSET)
			sprite_position = player_oni_encounter.sprite_position(player_pos, player_facing_left)
			afterimages = () if player_oni_aiming else player_oni_encounter.downcut_afterimages(sprite_position)
			for ghost_position, alpha in afterimages:
				ghost = current_sprite.copy()
				ghost.set_alpha(alpha)
				draw_character_sprite(screen, ghost, ghost_position, current_size, bottom_offset=bottom_offset, flip_x=player_facing_left)
			if player_oni_encounter.sprite_visible():
				airborne = player_oni_encounter.kind == "downcut" and player_oni_encounter.state in ("windup", "active")
				player_oni_encounter.draw_awakening_flames(
					screen, current_sprite, sprite_position, current_size, bottom_offset, player_facing_left
				)
				draw_character_sprite(
					screen, current_sprite, sprite_position, current_size, bottom_offset=bottom_offset,
					glow=current_glow, glow_alpha=glow_alpha, flip_x=player_facing_left, shadow=not airborne,
				)
			if state == "battle":
				charge_progress = (
					clamp(player_oni_charge_elapsed / player_oni_charge_max, 0, 1)
					if charge_skill == "roar" else None
				)
				player_oni_encounter.draw_roar_charge(
					screen, player_pos, current_size, ONI_BOTTOM_OFFSET, charge_progress=charge_progress
				)
		else:
			draw_character_sprite(
				screen, player_sprite, player_pos, (54, 70), bottom_offset=23,
				glow=player_battle_glow, glow_alpha=glow_alpha, flip_x=player_facing_left, shadow=True,
			)

	def draw_test_oni_dash_aim():
		direction = player_oni_charge_direction
		padding = player_oni_encounter.TILE_RADIUS + 8
		distance = 500 * player_oni_encounter.dash_duration()
		if player_oni_encounter.awakened:
			distance *= 1.5
		perpendicular = pygame.Vector2(-direction.y, direction.x)
		start = player_pos - direction * padding
		end = player_pos + direction * (distance + padding)
		points = (
			start + perpendicular * padding,
			start - perpendicular * padding,
			end - perpendicular * padding,
			end + perpendicular * padding,
		)
		overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
		pygame.draw.polygon(overlay, (230, 35, 35, 85), points)
		pygame.draw.polygon(overlay, (255, 74, 64, 210), points, 2)
		screen.blit(overlay, (0, 0))

	def draw_test_oni_smash_aim():
		direction = player_oni_charge_direction
		perpendicular = pygame.Vector2(-direction.y, direction.x)
		width_scale = (
			player_oni_encounter.AWAKENED_SMASH_WIDTH_SCALE
			if player_oni_encounter.awakened else 1
		)
		start_padding = player_oni_encounter.SMASH_START_PADDING * width_scale
		end_padding = player_oni_encounter.SMASH_END_PADDING * width_scale
		start = player_pos - direction * start_padding
		end = player_pos + direction * (player_oni_encounter.smash_range() + end_padding)
		points = (
			start + perpendicular * start_padding,
			start - perpendicular * start_padding,
			end - perpendicular * end_padding,
			end + perpendicular * end_padding,
		)
		overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
		pygame.draw.polygon(overlay, (230, 35, 35, 85), points)
		pygame.draw.polygon(overlay, (255, 74, 64, 210), points, 2)
		screen.blit(overlay, (0, 0))

	def draw_test_oni_target_plate(target, radius):
		center = (round(target.x), round(target.y))
		overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
		pygame.draw.circle(overlay, (245, 35, 35, 48), center, round(radius))
		pygame.draw.circle(overlay, (255, 74, 64, 230), center, round(radius), 3)
		pygame.draw.circle(overlay, (255, 225, 210, 240), center, 8, 2)
		pygame.draw.line(overlay, (255, 225, 210, 220), (center[0] - 18, center[1]), (center[0] - 8, center[1]), 2)
		pygame.draw.line(overlay, (255, 225, 210, 220), (center[0] + 8, center[1]), (center[0] + 18, center[1]), 2)
		pygame.draw.line(overlay, (255, 225, 210, 220), (center[0], center[1] - 18), (center[0], center[1] - 8), 2)
		pygame.draw.line(overlay, (255, 225, 210, 220), (center[0], center[1] + 8), (center[0], center[1] + 18), 2)
		screen.blit(overlay, (0, 0))

	def draw_test_oni_aim_marker():
		if not player_oni_encounter.full_power_downcut:
			draw_test_oni_target_plate(
				player_oni_encounter.downcut_target, player_oni_encounter.DOWNCUT_RADIUS
			)
		draw_text(
			screen, small_font,
			f"WASD/방향키 조준 · V 내려찍기 · {player_oni_aim_timer:.1f}s",
			GOLD, (WIDTH // 2 - 102, 42),
		)

	def draw_battle_outlines():
		enemy_facing_left = (
			creator_enemy_facing_left if creator_burst_active or creator_time_stopped or time_ultimate.remaining > 0
			else player_pos.x < enemy_pos.x
		)
		for obstacle in obstacles:
			pygame.draw.rect(screen, RED, obstacle.inflate(4, 4), 2, border_radius=5)
		horizontal_direction = float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT])
		if horizontal_direction == 0 and dash_active:
			horizontal_direction = dash_vector.x
		player_is_moving = player_dt > 0 and state in ("battle", "wall") and (state == "wall" or not (dash_charging or roundhouse_charging)) and (dash_active or any(keys[key] for key in (pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d, pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT)))
		if test_character in ("yokai", "oni"):
			draw_test_player_character()
		elif state in ("battle", "wall") and (dash_charging or roundhouse_charging):
			charge_time = dash_charge_time if dash_charging else roundhouse_charge_time
			charge_frame = min(len(player_charge_sprites) - 1, int(charge_time / 0.2))
			draw_character_sprite(screen, player_charge_sprites[charge_frame], player_pos, player_charge_sizes[charge_frame], bottom_offset=PLAYER_CHARGE_BOTTOM_OFFSETS[charge_frame], glow=player_charge_glows[charge_frame], flip_x=player_facing_left, shadow=True)
		elif state in ("battle", "wall") and active_skill_key == pygame.K_x and skill_animation_timer > 0:
			animation_duration = skills[pygame.K_x]["duration"] + roundhouse_charge_ratio * 0.18
			animation_progress = clamp(1 - skill_animation_timer / animation_duration, 0, 1)
			attack_frame = min(len(player_attack_sprites) - 1, int(animation_progress * len(player_attack_sprites)))
			draw_character_sprite(screen, player_attack_sprites[attack_frame], player_pos, player_attack_sizes[attack_frame], bottom_offset=23, glow=player_attack_glows[attack_frame], flip_x=player_facing_left, shadow=True)
		elif player_is_moving:
			animation_frame = player_frame_count
			frame_index = (animation_frame // 8) % len(player_run_sprites)
			draw_character_sprite(screen, player_run_sprites[frame_index], player_pos, (54, 70), bottom_offset=23, glow=player_run_battle_glows[frame_index], flip_x=player_facing_left, shadow=True)
		else:
			draw_character_sprite(screen, player_sprite, player_pos, (54, 70), bottom_offset=23, glow=player_battle_glow, flip_x=player_facing_left, shadow=True)
		if mode == "yokai":
			tired_elapsed = None
			if state == "battle" and yokai_burst_stage in ("rest", "rest2", "rest3"):
				rest_duration = {"rest": 3.0, "rest2": 4.5, "rest3": 6.0}[yokai_burst_stage]
				tired_elapsed = rest_duration - yokai_rest_timer
			elif state == "wall":
				tired_elapsed = (frame_count - collapse_start_frame) / FPS
			if tired_elapsed is not None and tired_elapsed < YOKAI_FATIGUE_TRANSITION_DURATION:
				reverse_frame = max(
					0,
					len(yokai_attack_sprites) - 1
					- int(tired_elapsed / (YOKAI_FATIGUE_TRANSITION_DURATION / len(yokai_attack_sprites))),
				)
				fall_progress = clamp(tired_elapsed / YOKAI_FATIGUE_TRANSITION_DURATION, 0, 1)
				fall_offset = -YOKAI_LIFT_HEIGHT + round(YOKAI_LIFT_HEIGHT * fall_progress * fall_progress)
				draw_yokai_magic_circle(
					screen,
					magic_circle_sprite,
					(enemy_pos.x, enemy_pos.y - 20 + fall_offset),
					1 - fall_progress,
					frame_count * 1.2,
				)
				draw_character_sprite(
					screen,
					yokai_attack_sprites[reverse_frame],
					enemy_pos + pygame.Vector2(0, fall_offset),
					yokai_attack_sizes[reverse_frame],
					bottom_offset=28,
					glow=yokai_attack_glows[reverse_frame],
					flip_x=enemy_facing_left,
					shadow=True,
				)
			elif tired_elapsed is not None and state == "wall":
				tired_frame = min(
					len(yokai_tired_sprites) - 1,
					int((tired_elapsed - YOKAI_FATIGUE_TRANSITION_DURATION) / YOKAI_TIRED_FRAME_DURATION),
				)
				draw_character_sprite(
					screen,
					yokai_tired_sprites[tired_frame],
					enemy_pos,
					yokai_tired_sizes[tired_frame],
					bottom_offset=28,
					glow=yokai_tired_glows[tired_frame],
					flip_x=enemy_facing_left,
					shadow=True,
				)
			elif tired_elapsed is not None:
				draw_character_sprite(
					screen,
					yokai_sprite,
					enemy_pos,
					yokai_size,
					bottom_offset=28,
					glow=yokai_battle_glow,
					flip_x=enemy_facing_left,
					shadow=True,
				)
			elif state == "battle" and yokai_burst_volley > 0 and yokai_burst_stage in ("first", "second", "third", "fourth", "done"):
				attack_frame = min(len(yokai_attack_sprites) - 1, int(yokai_attack_elapsed / YOKAI_ATTACK_FRAME_DURATION))
				rise_progress = yokai_rise_progress()
				attack_position = yokai_attack_position()
				circle_center = attack_position + pygame.Vector2(0, 28 - YOKAI_DISPLAY_HEIGHT / 2)
				draw_yokai_magic_burst(screen, circle_center, yokai_attack_elapsed)
				draw_yokai_magic_circle(
					screen,
					magic_circle_sprite,
					circle_center,
					rise_progress,
					frame_count * 1.2,
				)
				draw_character_sprite(
					screen,
					yokai_attack_sprites[attack_frame],
					attack_position,
					yokai_attack_sizes[attack_frame],
					bottom_offset=28,
					glow=yokai_attack_glows[attack_frame],
					flip_x=enemy_facing_left,
					shadow=True,
				)
			else:
				draw_character_sprite(screen, yokai_sprite, enemy_pos, yokai_size, bottom_offset=28, glow=yokai_battle_glow, flip_x=enemy_facing_left, shadow=True)
		elif oni_encounter is not None:
			current_sprite, current_size, current_glow = oni_encounter.sprite()
			bottom_offset = oni_encounter.sprite_bottom_offset(ONI_BOTTOM_OFFSET)
			sprite_position = oni_encounter.sprite_position(enemy_pos, enemy_facing_left)
			for ghost_position, alpha in oni_encounter.downcut_afterimages(sprite_position):
				ghost = current_sprite.copy()
				ghost.set_alpha(alpha)
				draw_character_sprite(screen, ghost, ghost_position, current_size, bottom_offset=bottom_offset, flip_x=enemy_facing_left)
			if oni_encounter.sprite_visible():
				airborne = oni_encounter.kind == "downcut" and oni_encounter.state in ("windup", "active")
				oni_encounter.draw_awakening_flames(screen, current_sprite, sprite_position, current_size, bottom_offset, enemy_facing_left)
				draw_character_sprite(screen, current_sprite, sprite_position, current_size, bottom_offset=bottom_offset, glow=current_glow, flip_x=enemy_facing_left, shadow=not airborne)
			if state == "battle":
				oni_encounter.draw_roar_charge(screen, enemy_pos, current_size, ONI_BOTTOM_OFFSET)
		elif opponent_is_test_player:
			bottom_offset = 23
			if enemy_skill_state == "player_charge":
				charge_frame = min(len(player_charge_sprites) - 1, int(enemy_skill_timer / 0.2))
				sprite = player_charge_sprites[charge_frame]
				size = player_charge_sizes[charge_frame]
				glow = player_charge_glows[charge_frame]
				bottom_offset = PLAYER_CHARGE_BOTTOM_OFFSETS[charge_frame]
			elif enemy_skill_state == "player_active" and enemy_skill_kind == "player_roundhouse":
				_, _, _, _, duration, _ = player_roundhouse_profile(enemy_skill_charge_ratio)
				progress = clamp(1 - enemy_skill_timer / duration, 0, 1)
				attack_frame = min(len(player_attack_sprites) - 1, int(progress * len(player_attack_sprites)))
				sprite = player_attack_sprites[attack_frame]
				size = player_attack_sizes[attack_frame]
				glow = player_attack_glows[attack_frame]
			elif enemy_skill_state in ("player_idle", "player_active", "player_recover") and player_pos.distance_to(enemy_pos) > 57:
				frame_index = (frame_count // 8) % len(player_run_sprites)
				sprite = player_run_sprites[frame_index]
				size = (54, 70)
				glow = player_run_battle_glows[frame_index]
			else:
				sprite = player_sprite
				size = (54, 70)
				glow = player_battle_glow
			draw_character_sprite(
				screen, sprite, enemy_pos, size, bottom_offset=bottom_offset,
				glow=glow, flip_x=enemy_facing_left, shadow=True,
			)
		else:
			enemy_outline = make_character_surface((60, 72), (144, 81, 72), RED, is_enemy=True)
			draw_window_shadow(screen, enemy_outline, (round(enemy_pos.x), round(enemy_pos.y + 30)))
			screen.blit(enemy_outline, (int(enemy_pos.x - 30), int(enemy_pos.y - 42)))

	def draw_transition_obstacle_outlines(alpha=255):
		if alpha <= 0:
			return
		outline = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
		for obstacle in obstacles:
			pygame.draw.rect(outline, (*RED, alpha), obstacle.inflate(4, 4), 2, border_radius=5)
		screen.blit(outline, (0, 0))

	def draw_transition_actor_outlines(alpha):
		if alpha <= 0:
			return
		if test_character is None:
			draw_character_sprite(screen, player_sprite, player_pos, (54, 70), bottom_offset=23, glow=player_battle_glow, glow_alpha=alpha)
		else:
			draw_test_player_character(glow_alpha=alpha)
		if opponent_is_test_player:
			draw_character_sprite(
				screen, player_sprite, enemy_pos, (54, 70), bottom_offset=23,
				glow=player_battle_glow, glow_alpha=alpha,
				flip_x=player_pos.x < enemy_pos.x,
			)
		elif mode == "yokai":
			draw_character_sprite(screen, yokai_sprite, enemy_pos, yokai_size, bottom_offset=28, glow=yokai_battle_glow, glow_alpha=alpha, flip_x=player_pos.x < enemy_pos.x)
		elif oni_encounter is not None:
			draw_character_sprite(screen, oni_sprite, enemy_pos, oni_size, bottom_offset=ONI_BOTTOM_OFFSET, glow=oni_glow, glow_alpha=alpha, flip_x=player_pos.x < enemy_pos.x)
		else:
			enemy_outline = make_character_surface((60, 72), (0, 0, 0, 0), RED, is_enemy=True)
			enemy_outline.set_alpha(alpha)
			screen.blit(enemy_outline, (int(enemy_pos.x - 30), int(enemy_pos.y - 42)))

	def draw_skill_effect():
		if active_skill_key is None or skill_animation_timer <= 0:
			return
		animation_duration = skills[active_skill_key]["duration"] + roundhouse_charge_ratio * 0.18
		progress = 1 - skill_animation_timer / animation_duration
		direction = enemy_pos - player_pos
		if direction.length_squared() == 0:
			direction.update(1, 0)
		direction = direction.normalize()
		perpendicular = pygame.Vector2(-direction.y, direction.x)
		center = (int(player_pos.x), int(player_pos.y - 5))

		if active_skill_key == pygame.K_x:
			charge_ratio = roundhouse_charge_ratio
			radius = 58 + charge_ratio * 40
			sweep = pygame.Rect(center[0] - radius, center[1] - radius, radius * 2, radius * 2)
			start_angle = progress * math.pi * 1.6
			pygame.draw.arc(screen, GOLD, sweep, start_angle, start_angle + math.pi * 0.9, 7 + int(charge_ratio * 5))

	def draw_enemy_skill_effect():
		if opponent_is_test_player and enemy_skill_state in ("player_charge", "player_active"):
			center = (int(enemy_pos.x), int(enemy_pos.y - 5))
			if enemy_skill_state == "player_charge":
				ratio = enemy_skill_charge_ratio
				for index in range(14):
					angle = index * math.tau / 14 + elapsed * (1.2 + ratio * 2.4)
					radius = 66 * (1 - 0.68 * ratio) + 5 * math.sin(elapsed * 8 + index)
					position = enemy_pos + pygame.Vector2(math.cos(angle), math.sin(angle)) * radius
					pygame.draw.circle(screen, GOLD if index % 2 else PAPER, (round(position.x), round(position.y)), 2)
				pygame.draw.circle(screen, GOLD, center, round(22 + ratio * 24), 1)
			elif enemy_skill_kind == "player_roundhouse":
				_, _, _, _, duration, _ = player_roundhouse_profile(enemy_skill_charge_ratio)
				progress = clamp(1 - enemy_skill_timer / duration, 0, 1)
				radius = 58 + enemy_skill_charge_ratio * 40
				sweep = pygame.Rect(center[0] - radius, center[1] - radius, radius * 2, radius * 2)
				start_angle = progress * math.pi * 1.6
				pygame.draw.arc(
					screen, GOLD, sweep, start_angle, start_angle + math.pi * 0.9,
					7 + int(enemy_skill_charge_ratio * 5),
				)
			else:
				trail_start = enemy_pos - enemy_skill_direction * 42
				trail_end = enemy_pos + enemy_skill_direction * 22
				pygame.draw.line(screen, GOLD, trail_start, trail_end, 12)
			return
		if enemy_skill_state not in ("telegraph", "active"):
			return
		center = (int(enemy_pos.x), int(enemy_pos.y - 5))
		if enemy_skill_state == "telegraph":
			if enemy_skill_kind == "charge":
				target = enemy_pos + enemy_skill_direction * 185
				pygame.draw.line(screen, RED, enemy_pos, target, 3)
				pygame.draw.circle(screen, RED, (int(target.x), int(target.y)), 28, 2)
				label = "균열 돌진 준비"
			elif enemy_skill_kind == "knife":
				target = enemy_pos + enemy_skill_direction * 105
				pygame.draw.line(screen, RED, enemy_pos, target, 4)
				pygame.draw.circle(screen, RED, (int(target.x), int(target.y)), 22, 2)
				label = "칼날 공격 준비"
			elif enemy_skill_kind == "throw":
				target = enemy_pos + enemy_skill_direction * 240
				pygame.draw.line(screen, RED, enemy_pos, target, 2)
				for angle in (-18, 18):
					pygame.draw.line(screen, RED, enemy_pos, enemy_pos + enemy_skill_direction.rotate(angle) * 210, 1)
				pygame.draw.circle(screen, RED, (int(target.x), int(target.y)), 18, 2)
				label = "확산 단검 조준"
			elif enemy_skill_kind == "great_slash":
				pygame.draw.circle(screen, RED, center, 190, 2)
				pygame.draw.circle(screen, RED, center, 178, 1)
				label = "원형 크게 베기 준비"
			else:
				pygame.draw.circle(screen, RED, center, 118, 2)
				pygame.draw.circle(screen, RED, center, 124, 1)
				label = "회전 발차기 준비"
			label_surface = small_font.render(label, True, (255, 112, 91))
			screen.blit(label_surface, (center[0] - label_surface.get_width() // 2, center[1] - 68))
		elif enemy_skill_kind == "charge":
			trail_start = enemy_pos - enemy_skill_direction * 42
			trail_end = enemy_pos + enemy_skill_direction * 22
			pygame.draw.line(screen, (255, 108, 65), trail_start, trail_end, 12)
		elif enemy_skill_kind == "knife":
			blade_start = enemy_pos + enemy_skill_direction.rotate(-58) * 18
			blade_end = enemy_pos + enemy_skill_direction.rotate(32) * 88
			pygame.draw.line(screen, (255, 222, 203), blade_start, blade_end, 8)
			pygame.draw.line(screen, (205, 48, 57), blade_start, blade_end, 3)
		elif enemy_skill_kind == "great_slash":
			sweep = pygame.Rect(center[0] - 190, center[1] - 190, 380, 380)
			progress = clamp(1 - enemy_skill_timer / 0.42, 0, 1)
			start_angle = progress * math.tau
			pygame.draw.arc(screen, (255, 108, 65), sweep, start_angle, start_angle + math.tau * 0.86, 15)
			blade_angle = progress * math.tau
			blade_end = pygame.Vector2(center) + pygame.Vector2(math.cos(blade_angle), math.sin(blade_angle)) * 190
			pygame.draw.line(screen, (255, 224, 201), center, blade_end, 8)
		elif enemy_skill_kind == "spin":
			sweep = pygame.Rect(center[0] - 120, center[1] - 120, 240, 240)
			progress = 1 - enemy_skill_timer / 0.28
			start_angle = progress * math.pi * 1.8
			pygame.draw.arc(screen, (255, 108, 65), sweep, start_angle, start_angle + math.pi * 1.25, 9)

	def draw_yokai_bullets():
		for bullet_position, _, radius, _ in yokai_bullets:
			pygame.draw.circle(screen, (155, 65, 230), (int(bullet_position.x), int(bullet_position.y)), radius)
			pygame.draw.circle(screen, (226, 190, 255), (int(bullet_position.x), int(bullet_position.y)), max(3, radius // 3))

	def draw_player_yokai_bullets():
		for bullet_position, _, radius, _ in player_yokai_bullets:
			pygame.draw.circle(screen, (155, 65, 230), (int(bullet_position.x), int(bullet_position.y)), radius)
			pygame.draw.circle(screen, (226, 190, 255), (int(bullet_position.x), int(bullet_position.y)), max(3, radius // 3))

	def fire_yokai_volley():
		nonlocal enemy_energy, yokai_volley_count
		nonlocal yokai_burst_stage, yokai_burst_volley, yokai_rest_timer, yokai_attack_elapsed
		if yokai_burst_volley == 0:
			yokai_attack_elapsed = 0.0
		bullet_origin = yokai_attack_position() + pygame.Vector2(0, 28 - YOKAI_DISPLAY_HEIGHT / 2)
		stage_patterns = {"first": 0, "second": 1, "third": 2, "fourth": 3}
		pattern = stage_patterns[yokai_burst_stage]
		yokai_bullets.extend(
			(position, velocity, radius, yokai_burst_stage)
			for position, velocity, radius in make_yokai_volley(
				bullet_origin, player_pos, pattern, yokai_volley_count
			)
		)
		play_battle_sound("energy_ball")

		enemy_energy = max(0, enemy_energy - 20)
		yokai_volley_count += 1
		yokai_burst_volley += 1
		if enemy_energy <= 0:
			if yokai_burst_stage == "first":
				yokai_burst_stage = "rest"
				yokai_rest_timer = 3.0
			elif yokai_burst_stage == "second":
				yokai_burst_stage = "rest2"
				yokai_rest_timer = 4.5
			elif yokai_burst_stage == "third":
				yokai_burst_stage = "rest3"
				yokai_rest_timer = 6.0
			else:
				yokai_burst_stage = "done"

	def draw_encounter_reveal(progress, red_progress, flash_on):
		center = ((player_pos.x + enemy_pos.x) // 2, (player_pos.y + enemy_pos.y) // 2)
		reveal_radius = int(math.hypot(WIDTH, HEIGHT) * progress)
		edge_width = 150
		overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
		overlay.fill((0, 0, 0, 255))
		for step in range(24, -1, -1):
			radius = reveal_radius + int(edge_width * step / 24)
			alpha = int(94 + 161 * step / 24)
			pygame.draw.circle(overlay, (0, 0, 0, alpha), center, radius)
		screen.blit(overlay, (0, 0))

		grid_alpha = int(185 * (1 - progress))
		if grid_alpha > 0:
			grid = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
			grid_color = (*RED, grid_alpha)
			for y in range(94, HEIGHT - 25, 48):
				pygame.draw.line(grid, grid_color, (22, y), (WIDTH - 22, y), 1)
			for x in range(30, WIDTH - 20, 48):
				pygame.draw.line(grid, grid_color, (x, 84), (x, HEIGHT - 25), 1)
			pygame.draw.rect(grid, grid_color, (22, 84, WIDTH - 44, HEIGHT - 110), 1)
			screen.blit(grid, (0, 0))

		if flash_on and red_progress < 1:
			red_alpha = int(255 * (1 - red_progress))
			glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
			for position, radius in ((player_pos, 20), (enemy_pos, 25)):
				glow_center = (int(position.x), int(position.y - 7))
				for glow_radius, alpha in ((radius * 3, 16), (radius * 2, 34), (radius, 62)):
					glow_alpha = int(alpha * red_alpha / 255)
					pygame.draw.circle(glow, (255, 25, 22, glow_alpha), glow_center, glow_radius)
			screen.blit(glow, (0, 0))

			if test_character in ("yokai", "oni"):
				draw_test_player_character(glow_alpha=red_alpha)
			else:
				player_glow = make_character_surface((54, 68), (255, 43, 35), (255, 110, 82))
				player_glow.set_alpha(red_alpha)
				screen.blit(player_glow, (int(player_pos.x - 27), int(player_pos.y - 39)))
			if oni_encounter is not None:
				draw_character_sprite(screen, oni_sprite, enemy_pos, oni_size, bottom_offset=ONI_BOTTOM_OFFSET, glow=oni_glow, glow_alpha=red_alpha, flip_x=player_pos.x < enemy_pos.x)
			else:
				enemy_glow = make_character_surface((60, 72), (255, 43, 35), (255, 110, 82), is_enemy=True)
				enemy_glow.set_alpha(red_alpha)
				screen.blit(enemy_glow, (int(enemy_pos.x - 30), int(enemy_pos.y - 42)))

	loop_count = 0
	while running:
		loop_count += 1
		frame_dt = min(clock.tick(FPS) / 1000, 0.04)
		ultimate_stopped_for = 0.0
		if not paused and not creator_damage_settings.editing:
			ultimate_stopped_for = min(frame_dt, time_ultimate.remaining, player_energy / time_ultimate.ENERGY_PER_SECOND)
			player_energy, ultimate_finished = time_ultimate.advance(frame_dt, player_energy)
			if ultimate_finished:
				release_pending_damage()
		if creator_burst_active and not paused and not creator_damage_settings.editing:
			creator_burst_elapsed = advance_creator_burst(creator_burst_elapsed, frame_dt)
			if creator_burst_elapsed >= CREATOR_BURST_TOTAL_DURATION:
				creator_burst_active = False
				creator_time_stopped = True
		player_time_control = creator_burst_active or creator_time_stopped or time_ultimate.remaining > 0
		enemy_time_stopped = (
			enemy_time_ultimate.remaining > 0
			and not player_time_control
			and not paused
			and not creator_damage_settings.editing
		)
		enemy_ultimate_dt = 0.0 if (
			paused or creator_damage_settings.editing or creator_burst_active
			or creator_time_stopped
		) else max(0.0, frame_dt - ultimate_stopped_for)
		enemy_energy, _ = enemy_time_ultimate.advance(enemy_ultimate_dt, enemy_energy)
		dt = 0.0 if paused or creator_damage_settings.editing or creator_burst_active or creator_time_stopped or time_ultimate.remaining > 0 else frame_dt - ultimate_stopped_for
		if roar_sfx_active and not roar_channel.get_busy():
			roar_smash_channel.stop()
			roar_sfx_active = False
		if dt > 0:
			elapsed += dt
			frame_count += 1
		keys = pygame.key.get_pressed()
		if (
			state in ("world", "battle", "wall")
			and not enemy_time_stopped
			and player_stun_timer <= 0
			and not paused
			and not creator_damage_settings.editing
		) and (
			state == "wall"
			or not (dash_charging or roundhouse_charging or player_oni_charging_key is not None or player_oni_aiming)
		):
			if keys[pygame.K_a] or keys[pygame.K_LEFT]:
				player_facing_left = True
			elif keys[pygame.K_d] or keys[pygame.K_RIGHT]:
				player_facing_left = False

		for event in pygame.event.get():
			if event.type == pygame.QUIT:
				if embedded:
					result = "quit"
				running = False
			elif (
				(enemy_time_stopped or player_stun_timer > 0)
				and state not in ("victory", "defeat", "game_over", "retired")
				and event.type in (pygame.KEYDOWN, pygame.KEYUP)
				and event.key not in (pygame.K_ESCAPE, pygame.K_p)
			):
				continue
			elif event.type == pygame.KEYDOWN:
				if creator_damage_settings.editing:
					creator_damage_settings.handle_key(event)
					dt = 0.0
					continue
				if creator_mode and event.key == pygame.K_m:
					creator_damage_settings.open()
					dash_charging = False
					roundhouse_charging = False
					dt = 0.0
					continue
				if event.key == pygame.K_v and (creator_burst_active or creator_time_stopped):
					if creator_time_stopped:
						creator_time_stopped = False
						creator_burst_elapsed = 0.0
						release_pending_damage()
					continue
				if event.key == pygame.K_p:
					paused = not paused
					dt = 0.0
					continue
				if paused:
					continue
				if state in ("world", "battle", "wall") and (
					state == "wall"
					or not (dash_charging or roundhouse_charging or player_oni_charging_key is not None or player_oni_aiming)
				):
					if event.key in (pygame.K_a, pygame.K_LEFT):
						player_facing_left = True
					elif event.key in (pygame.K_d, pygame.K_RIGHT):
						player_facing_left = False
				if event.key == pygame.K_ESCAPE:
					if embedded:
						result = "quit"
					running = False
				elif creator_mode and event.key == pygame.K_v and state in ("battle", "wall"):
					creator_enemy_facing_left = player_pos.x < enemy_pos.x
					creator_burst_max_radius = creator_burst_radius(player_pos)
					creator_burst_elapsed = 0.0
					creator_burst_active = True
					creator_time_stopped = False
					play_battle_sound("time_stop", boosted=True)
					dt = 0.0
					if dash_charging or roundhouse_charging:
						dash_charging = False
						roundhouse_charging = False
				elif (
					not creator_mode
					and test_character not in ("yokai", "oni")
					and time_ultimate.unlocked
					and event.key == pygame.K_v
				):
					if state in ("battle", "wall") and time_ultimate.activate(player_energy):
						creator_enemy_facing_left = player_pos.x < enemy_pos.x
						ultimate_burst_max_radius = creator_burst_radius(player_pos)
						dash_charging = False
						roundhouse_charging = False
						play_battle_sound("time_stop", boosted=True)
						dt = 0.0
				elif test_character in ("yokai", "oni") and event.key in player_test_skill_slots:
					if test_character == "oni":
						if event.key == pygame.K_v:
							toggle_test_oni_downcut_aim()
						else:
							begin_test_oni_charge(event.key)
					else:
						begin_test_yokai_channel(event.key)
				elif creator_mode and mode == "yokai" and event.key == pygame.K_c and state in ("intro", "battle", "wall"):
					release_pending_damage()
					if enemy_hp <= 0:
						state = "retired"
					else:
						return_result = ("wall", tuple(player_pos), tuple(enemy_pos))
						state = "return_transition"
						return_transition_time = 0.0
					creator_burst_active = False
					creator_time_stopped = False
					dt = 0.0
				elif not embedded and event.key == pygame.K_v:
					if state == "world":
						state = "intro"
						intro_time = 0.0
						intro_player_lock = pygame.Vector2(player_pos)
						intro_enemy_lock = pygame.Vector2(enemy_pos)
					elif state in ("intro", "battle", "wall"):
						saved_player_pos = pygame.Vector2(player_pos)
						saved_enemy_pos = pygame.Vector2(enemy_pos)
						restart_encounter()
						player_pos.update(saved_player_pos)
						enemy_pos.update(saved_enemy_pos)
						intro_player_lock.update(saved_player_pos)
						intro_enemy_lock.update(saved_enemy_pos)
						return_result = None
						test_return_to_world = True
						state = "return_transition"
						return_transition_time = 0.0
						dt = 0.0
				elif (
					state in ("victory", "defeat", "game_over", "retired")
					and not embedded
					and event.key in (pygame.K_1, pygame.K_KP1)
				):
					choose_another_character()
				elif (
					state in ("victory", "defeat", "game_over", "retired")
					and not embedded
					and event.key in (pygame.K_2, pygame.K_KP2, pygame.K_RETURN, pygame.K_SPACE, pygame.K_r)
				):
					restart_encounter()
				elif state == "game_over" and event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_r):
					restart_encounter()
				elif state == "game_over" and event.key in (pygame.K_q, pygame.K_x):
					if embedded:
						result = "quit"
					running = False
				elif state == "wall" and event.key == pygame.K_c and player_pos.distance_to(enemy_pos) <= 96:
					return_result = ("wall", tuple(player_pos), tuple(enemy_pos))
					state = "return_transition"
					return_transition_time = 0.0
				elif state in ("victory", "defeat", "wall", "retired") and event.key in (pygame.K_RETURN, pygame.K_SPACE):
					if state != "wall":
						return_result = state
						state = "return_transition"
						return_transition_time = 0.0
				elif state in ("battle", "wall") and event.key == pygame.K_z:
					begin_player_dash()
				elif state in ("battle", "wall") and event.key == pygame.K_x:
					begin_roundhouse()
				elif state in ("victory", "defeat", "wall", "retired") and event.key == pygame.K_r and not embedded:
					player_pos.update(initial_player_pos if test_character is not None else (145, 355))
					enemy_pos.update(initial_enemy_pos if test_character is not None else (815, 340))
					player_hp = player_max_hp
					player_energy = player_energy_max
					enemy_hp = enemy_max_hp
					skill_cooldowns = {key: 0.0 for key in skills}
					guard_timer = 0.0
					enemy_stun_timer = 0.0
					skill_animation_timer = 0.0
					active_skill_key = None
					enemy_skill_state = "player_idle" if opponent_is_test_player else "idle"
					enemy_skill_kind = "player_dash" if opponent_is_test_player else "charge"
					enemy_skill_timer = 0.0
					enemy_skill_cooldown = 0.45
					enemy_skill_direction.update(1, 0)
					enemy_skill_hit = False
					enemy_skill_charge_ratio = 0.0
					enemy_dash_vector.update(0, 0)
					enemy_dash_timer = enemy_dash_duration = enemy_dash_damage = 0.0
					enemy_time_stop_max_radius = 0.0
					enemy_time_ultimate.remaining = 0.0
					enemy_time_ultimate.cooldown = 0.0
					enemy_time_ultimate.charge = enemy_time_ultimate.MAX_CHARGE if opponent_is_test_player else 0.0
					enemy_time_ultimate.burst_elapsed = 0.0
					enemy_energy = enemy_energy_max
					player_stun_timer = 0.0
					yokai_bullets.clear()
					player_yokai_bullets.clear()
					yokai_shot_timer = 0.45
					yokai_volley_count = 0
					yokai_burst_stage = "first"
					yokai_burst_volley = 0
					yokai_rest_timer = 0.0
					player_bullet_invulnerability = 0.0
					enemy_bullet_invulnerability = 0.0
					player_yokai_attack_elapsed = -1.0
					player_yokai_channel_key = None
					player_yokai_release_elapsed = -1.0
					player_yokai_release_progress = 0.0
					player_oni_charging_key = None
					player_oni_charge_elapsed = 0.0
					player_oni_charge_ratio = 0.0
					player_oni_damage_multiplier = 1.0
					player_oni_charge_range_scaled = False
					player_oni_aiming = False
					player_oni_aim_timer = 0.0
					player_oni_aim_elapsed = 0.0
					player_oni_dash_charges = ONI_AWAKENED_DASH_CHARGES
					for key in player_test_skill_cooldowns:
						player_test_skill_cooldowns[key] = 0.0
					dash_charging = False
					dash_charge_time = 0.0
					dash_cooldown = 0.0
					dash_active = False
					dash_impact_timer = 0.0
					dash_impact_particles.clear()
					roundhouse_charging = False
					roundhouse_charge_time = 0.0
					roundhouse_damage = roundhouse_range = 0
					enemy_projectiles.clear()
					bleed_timer = 0.0
					if oni_encounter is not None:
						oni_encounter.reset()
					if player_oni_encounter is not None:
						player_oni_encounter.reset()
					state = "intro" if test_character is not None else "world"
			elif (
				event.type == pygame.KEYUP
				and test_character == "yokai"
				and event.key in player_test_skill_slots
				and not creator_damage_settings.editing
			):
				end_test_yokai_channel(event.key)
			elif (
				event.type == pygame.KEYUP
				and test_character == "oni"
				and event.key in (pygame.K_z, pygame.K_x, pygame.K_c)
				and not creator_damage_settings.editing
			):
				release_test_oni_charge(event.key)
			elif event.type == pygame.KEYUP and event.key == pygame.K_z and not creator_damage_settings.editing:
				if test_character in (None, "player"):
					release_player_dash()
			elif event.type == pygame.KEYUP and event.key == pygame.K_x and not creator_damage_settings.editing:
				if test_character in (None, "player"):
					release_roundhouse()
			elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
				if not embedded and state in ("victory", "defeat", "game_over", "retired"):
					first_button, second_button = (button for button, _ in postgame_buttons())
					if first_button.collidepoint(event.pos):
						choose_another_character()
					elif second_button.collidepoint(event.pos):
						restart_encounter()
				elif state == "game_over":
					restart_button = pygame.Rect(WIDTH // 2 - 126, HEIGHT // 2 + 37, 116, 44)
					exit_button = pygame.Rect(WIDTH // 2 + 10, HEIGHT // 2 + 37, 116, 44)
					if restart_button.collidepoint(event.pos):
						restart_encounter()
					elif exit_button.collidepoint(event.pos):
						if embedded:
							result = "quit"
						running = False

		player_time_control = creator_burst_active or creator_time_stopped or time_ultimate.remaining > 0
		enemy_time_stopped = (
			enemy_time_ultimate.remaining > 0
			and not player_time_control
			and not paused
			and not creator_damage_settings.editing
		)
		player_dt = 0.0 if enemy_time_stopped or player_stun_timer > 0 else (
			frame_dt if (player_time_control or ultimate_stopped_for > 0) and not paused and not creator_damage_settings.editing else dt
		)
		if player_dt > 0:
			player_frame_count += 1
		hostile_attacks_paused = paused or creator_damage_settings.editing or player_time_control

		if state == "world":
			direction = pygame.Vector2(
				float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT]),
				float(keys[pygame.K_s] or keys[pygame.K_DOWN]) - float(keys[pygame.K_w] or keys[pygame.K_UP]),
			)
			if direction.length_squared() > 0:
				direction = direction.normalize()
				move_with_collisions(player_pos, direction * 225, player_radius, dt, obstacles)
			if player_pos.distance_to(enemy_pos) < 70:
				state = "intro"
				intro_time = 0.0
				intro_player_lock = pygame.Vector2(player_pos)
				intro_enemy_lock = pygame.Vector2(enemy_pos)

		elif state == "intro":
			player_pos.update(intro_player_lock)
			enemy_pos.update(intro_enemy_lock)
			intro_time += dt
			if intro_time >= intro_blackout + intro_reveal_duration:
				state = "battle"

		elif state == "battle":
			direction = pygame.Vector2(
				float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT]),
				float(keys[pygame.K_s] or keys[pygame.K_DOWN]) - float(keys[pygame.K_w] or keys[pygame.K_UP]),
			)
			player_oni_busy = player_oni_encounter is not None and (
				player_oni_charging_key is not None
				or player_oni_aiming
				or player_oni_encounter.state != "idle"
			)
			if direction.x != 0 and player_dt > 0 and not (dash_charging or roundhouse_charging or player_oni_busy):
				player_facing_left = direction.x < 0
			if player_oni_aiming and direction.length_squared() > 0:
				aim_direction = direction.normalize()
				target = player_oni_encounter.downcut_target
				target += aim_direction * 300 * player_dt
				target.x = clamp(target.x, player_radius + 24, WIDTH - player_radius - 24)
				target.y = clamp(target.y, player_radius + 86, HEIGHT - player_radius - 34)
			elif direction.length_squared() > 0:
				if player_time_control or not (dash_charging or dash_active or roundhouse_charging):
					if not player_oni_busy:
						speed = 205 * (oni_encounter.player_speed_multiplier() if oni_encounter is not None else 1)
						move_with_collisions(player_pos, direction.normalize() * speed, player_radius, player_dt, obstacles)

			enemy_cooldown = max(0, enemy_cooldown - dt)
			enemy_skill_cooldown = max(0, enemy_skill_cooldown - dt)
			if not enemy_time_stopped:
				player_stun_timer = max(0, player_stun_timer - dt)
			if opponent_is_test_player and enemy_time_ultimate.remaining <= 0:
				enemy_energy = min(enemy_energy_max, enemy_energy + PLAYER_ENERGY_REGEN_PER_SECOND * dt)
			dash_cooldown = max(0, dash_cooldown - player_dt)
			dash_impact_timer = max(0, dash_impact_timer - player_dt)
			enemy_bullet_invulnerability = max(0, enemy_bullet_invulnerability - dt)
			for key in player_test_skill_cooldowns:
				player_test_skill_cooldowns[key] = max(0, player_test_skill_cooldowns[key] - player_dt)
			if (
				test_character == "oni"
				and player_oni_encounter.awakened
				and player_oni_dash_charges == 0
				and player_test_skill_cooldowns[pygame.K_z] <= 0
			):
				player_oni_dash_charges = ONI_AWAKENED_DASH_CHARGES
			if player_oni_charging_key is not None:
				player_oni_charge_elapsed = min(player_oni_charge_max, player_oni_charge_elapsed + player_dt)
				if player_oni_charging_key in (pygame.K_z, pygame.K_x) and direction.length_squared() > 0:
					player_oni_charge_direction = direction.normalize()
			if player_oni_aiming:
				player_oni_aim_timer = max(0, player_oni_aim_timer - dt)
				aim_duration = (
					player_oni_encounter.FULL_POWER_DOWNCUT_WINDUP
					if player_oni_encounter.full_power_downcut
					else player_oni_encounter.DOWNCUT_ASCENT
				)
				player_oni_aim_elapsed = min(
					aim_duration, player_oni_aim_elapsed + player_dt
				)
				player_oni_encounter.timer = player_oni_aim_elapsed
				if player_oni_aim_timer <= 0:
					release_test_oni_downcut()
			if player_yokai_channel_key is not None:
				player_yokai_attack_elapsed += player_dt
				if player_test_skill_cooldowns[player_yokai_channel_key] <= 0:
					fire_test_yokai_volley(player_yokai_channel_key)
			elif player_yokai_release_elapsed >= 0:
				player_yokai_release_elapsed += player_dt
				if player_yokai_release_elapsed >= YOKAI_RELEASE_DURATION:
					player_yokai_attack_elapsed = -1.0
					player_yokai_release_elapsed = -1.0
					player_yokai_release_progress = 0.0
			if dash_charging:
				dash_charge_time = min(dash_max_charge, dash_charge_time + player_dt)
			if roundhouse_charging:
				roundhouse_charge_time = min(roundhouse_max_charge, roundhouse_charge_time + player_dt)
			hit_flash = max(0, hit_flash - dt)
			bleed_timer = max(0, bleed_timer - dt)
			if bleed_timer > 0 and not hostile_attacks_paused:
				bleed_tick_timer -= dt
				if bleed_tick_timer <= 0:
					previous_hp = player_hp
					bleed_damage = player_oni_encounter.mitigate_damage(3) if player_oni_encounter else 3
					player_hp = max(0, player_hp - bleed_damage)
					time_ultimate.gain(previous_hp - player_hp)
					hit_flash = max(hit_flash, 0.14)
					bleed_tick_timer = 0.7
			player_bullet_invulnerability = max(0, player_bullet_invulnerability - dt)
			skill_animation_timer = max(0, skill_animation_timer - player_dt)
			enemy_stun_timer = max(0, enemy_stun_timer - dt)
			guard_timer = max(0, guard_timer - dt)
			for key in skill_cooldowns:
				skill_cooldowns[key] = max(0, skill_cooldowns[key] - player_dt)
			regen = 0.5 if oni_encounter is not None and oni_encounter.curse_timer > 0 else 1.0
			if time_ultimate.remaining <= 0:
				regen_dt = dt if ultimate_stopped_for > 0 else player_dt
				player_energy = min(player_energy_max, player_energy + PLAYER_ENERGY_REGEN_PER_SECOND * regen * regen_dt)

			if dash_active:
				previous_position = pygame.Vector2(player_pos)
				dash_timer = max(0, dash_timer - player_dt)
				move_with_collisions(player_pos, dash_vector / dash_duration, player_radius, player_dt, obstacles)
				if not dash_hit and distance_to_segment(enemy_pos, previous_position + pygame.Vector2(0, -15), player_hitbox_center()) <= enemy_radius + player_hitbox_radius + 7:
					apply_player_damage(dash_damage)
					dash_hit = True
					dash_impact_position = pygame.Vector2(enemy_pos)
					dash_impact_timer = 0.28
					for _ in range(18):
						angle = random.uniform(0, math.tau)
						speed = random.uniform(95, 250)
						dash_impact_particles.append((pygame.Vector2(enemy_pos), pygame.Vector2(math.cos(angle), math.sin(angle)) * speed, 0.34))
					stun_enemy(0.18)
				if dash_timer <= 0:
					dash_active = False

			if dash_impact_particles:
				updated_particles = []
				for particle_position, particle_velocity, lifetime in dash_impact_particles:
					lifetime -= player_dt
					if lifetime > 0:
						particle_position += particle_velocity * player_dt
						particle_velocity *= 0.92
						updated_particles.append((particle_position, particle_velocity, lifetime))
				dash_impact_particles = updated_particles

			if mode == "yokai":
				if yokai_burst_stage in ("rest", "rest2", "rest3"):
					recovery_stage = {"rest": "second", "rest2": "third", "rest3": "fourth"}[yokai_burst_stage]
					yokai_rest_timer = max(0, yokai_rest_timer - dt)
					recovery_duration = {"rest": 3.0, "rest2": 4.5, "rest3": 6.0}[yokai_burst_stage]
					enemy_energy = min(160.0, enemy_energy + 160.0 / recovery_duration * dt)
					if yokai_rest_timer <= 0:
						enemy_energy = 160.0
						yokai_burst_stage = recovery_stage
						yokai_burst_volley = 0
						yokai_attack_elapsed = 0.0
						yokai_shot_timer = 0.24
				elif yokai_burst_stage in ("first", "second", "third", "fourth"):
					if yokai_burst_volley > 0:
						yokai_attack_elapsed += dt
					yokai_shot_timer -= dt
					if enemy_energy > 0 and yokai_shot_timer <= 0:
						fire_yokai_volley()
						yokai_shot_timer = 0.72

				remaining_bullets = []
				for bullet_position, bullet_velocity, bullet_radius, bullet_phase in yokai_bullets:
					bullet_position += bullet_velocity * dt
					if not screen.get_rect().collidepoint(bullet_position):
						continue
					if not hostile_attacks_paused and player_bullet_invulnerability <= 0 and bullet_position.distance_to(player_hitbox_center()) <= player_hitbox_radius + bullet_radius:
						base_damage = 12 if bullet_radius >= 12 else 7
						apply_enemy_damage(yokai_phase_damage(base_damage, bullet_phase))
						player_bullet_invulnerability = 0.42
						continue
					remaining_bullets.append((bullet_position, bullet_velocity, bullet_radius, bullet_phase))
				yokai_bullets = remaining_bullets

			if oni_encounter is not None and enemy_hp > 0 and not hostile_attacks_paused:
				roar_was_hit = oni_encounter.wave_hit
				oni_encounter.update(
					dt, enemy_pos, player_pos, enemy_radius, player_radius, obstacles,
					move_with_collisions, distance_to_segment, apply_enemy_damage,
					enemy_stun_timer > 0, enemy_hp, enemy_max_hp, (WIDTH, HEIGHT),
				)
				current_oni_audio_state = (oni_encounter.kind, oni_encounter.state)
				if current_oni_audio_state != oni_audio_state:
					if (
						oni_encounter.state == "active"
						and oni_encounter.kind in ("roar", "awakening", "dash_roar")
					):
						roar_channel.play(battle_sounds["roar"])
						roar_boost_channel.play(battle_sounds["roar"])
						roar_smash_channel.play(
							battle_sounds["smash"],
							maxtime=round(battle_sounds["roar"].get_length() * 1000),
						)
						roar_smash_boost_channel.play(
							battle_sounds["smash"],
							maxtime=round(battle_sounds["roar"].get_length() * 1000),
						)
						roar_sfx_active = True
					elif oni_encounter.state == "active" and oni_encounter.kind in ("smash", "downcut"):
						play_battle_sound("smash", maxtime=1500, boosted=True)
					elif oni_encounter.state == "windup" and oni_encounter.kind == "dash":
						play_battle_sound("fire", maxtime=1000)
				oni_audio_state = current_oni_audio_state
				if (
					not roar_was_hit
					and oni_encounter.wave_hit
					and oni_encounter.kind in ("roar", "awakening", "dash_roar")
				):
					player_stun_timer = max(player_stun_timer, ONI_ROAR_STUN_DURATION)

			if player_oni_encounter is not None and enemy_hp > 0 and not hostile_attacks_paused and not player_oni_aiming:
				was_awakened = player_oni_encounter.awakened
				roar_was_hit = player_oni_encounter.wave_hit
				player_oni_encounter.update(
					player_dt, player_pos, enemy_pos, player_radius, enemy_radius, obstacles,
					move_with_collisions, distance_to_segment, apply_test_oni_damage,
					False, player_hp, player_max_hp, (WIDTH, HEIGHT), auto_control=False,
				)
				if (
					not roar_was_hit
					and player_oni_encounter.wave_hit
					and player_oni_encounter.kind in ("roar", "awakening", "dash_roar")
				):
					stun_enemy(ONI_ROAR_STUN_DURATION)
				if not was_awakened and player_oni_encounter.awakened:
					player_oni_dash_charges = ONI_AWAKENED_DASH_CHARGES
					player_test_skill_cooldowns[pygame.K_z] = 0.0
				if (
					player_dt > 0
					and direction.length_squared() > 0
					and player_oni_charging_key is None
					and player_oni_encounter.state == "idle"
				):
					player_oni_encounter.moving = True
					player_oni_encounter.move_time += player_dt
				if (
					not player_oni_charge_range_scaled
					and player_oni_encounter.state == "active"
					and player_oni_encounter.kind == "roar"
					and player_oni_encounter.awakened
				):
					player_oni_encounter.wave_max = max(
						player_oni_encounter.origin.distance_to(corner)
						for corner in ((0, 0), (WIDTH, 0), (0, HEIGHT), (WIDTH, HEIGHT))
					) + enemy_radius
					player_oni_charge_range_scaled = True
				elif (
					not player_oni_charge_range_scaled
					and player_oni_charge_ratio > 0
					and player_oni_encounter.state == "active"
					and player_oni_encounter.kind == "roar"
				):
					player_oni_encounter.wave_max = min(
						player_oni_encounter.roar_range()
						* (1 + player_oni_charge_ratio * ONI_ROAR_CHARGE_RANGE_BONUS),
						max(
							player_oni_encounter.origin.distance_to(corner)
							for corner in ((0, 0), (WIDTH, 0), (0, HEIGHT), (WIDTH, HEIGHT))
						) + enemy_radius,
					)
					player_oni_charge_range_scaled = True
				if player_oni_encounter.state == "idle":
					player_oni_charge_ratio = 0.0
					player_oni_damage_multiplier = 1.0
					player_oni_charge_range_scaled = False

			if mode not in ("yokai", "oni") and enemy_hp > 0 and not hostile_attacks_paused:
				toward_player = player_pos - enemy_pos
				distance = toward_player.length()
				if opponent_is_test_player:
					update_test_player_opponent(dt, toward_player, distance)
				if enemy_stun_timer > 0 and enemy_skill_state in ("telegraph", "active"):
					enemy_skill_state = "recover"
					enemy_skill_timer = 0.22
					enemy_skill_cooldown = max(enemy_skill_cooldown, 1.0)

				if enemy_skill_state == "idle":
					if opponent_name == "살인범" and enemy_rush_after_throw and distance <= 72:
						enemy_rush_after_throw = False
						enemy_path.clear()
					if enemy_stun_timer <= 0 and enemy_skill_cooldown <= 0 and distance < (300 if opponent_name == "살인범" else 250):
						if opponent_name == "살인범":
							if distance <= 190:
								enemy_skill_kind = "knife" if distance <= 112 and enemy_skill_count % 2 == 0 else "great_slash"
							elif enemy_skill_count % 2 == 0:
								enemy_skill_kind = "throw"
							else:
								enemy_skill_kind = "charge"
						else:
							enemy_skill_kind = "charge" if distance > 135 else "spin"
						enemy_skill_count += 1
						enemy_skill_direction = toward_player.normalize() if distance > 0 else pygame.Vector2(1, 0)
						enemy_skill_state = "telegraph"
						enemy_skill_timer = 0.30 if opponent_name == "살인범" else 0.55
						enemy_skill_hit = False
					elif enemy_stun_timer <= 0 and enemy_rush_after_throw and distance > 57:
						enemy_path_timer -= dt
						if enemy_path_timer <= 0 or not enemy_path:
							enemy_path = find_path(enemy_pos, player_pos, enemy_radius, obstacles)
							enemy_path_timer = 0.3
						while enemy_path and enemy_pos.distance_to(enemy_path[0]) < 18:
							enemy_path.pop(0)
						pursuit_target = enemy_path[0] if enemy_path else player_pos
						pursuit_direction = pursuit_target - enemy_pos
						if pursuit_direction.length_squared() > 0:
							move_with_collisions(enemy_pos, pursuit_direction.normalize() * 205, enemy_radius, dt, obstacles)
					elif enemy_stun_timer <= 0 and distance > 57:
						move_with_collisions(enemy_pos, toward_player.normalize() * (150 if opponent_name == "살인범" else 88), enemy_radius, dt, obstacles)
					elif enemy_stun_timer <= 0 and enemy_cooldown <= 0:
						apply_enemy_damage(9)
						enemy_cooldown = 0.95
				elif enemy_skill_state == "telegraph":
					enemy_skill_timer -= dt
					if enemy_skill_timer <= 0:
						enemy_skill_state = "active"
						enemy_skill_timer = 0.32 if enemy_skill_kind == "charge" else 0.38 if enemy_skill_kind == "knife" else 0.42 if enemy_skill_kind == "great_slash" else 0.28
						if enemy_skill_kind == "spin" and distance <= 132:
							apply_enemy_damage(18)
							enemy_skill_hit = True
						elif enemy_skill_kind == "great_slash" and distance <= 190:
							apply_enemy_damage(22)
							bleed_timer = max(bleed_timer, 3.5)
							bleed_tick_timer = min(bleed_tick_timer or 0.6, 0.6)
							enemy_skill_hit = True
						elif enemy_skill_kind == "knife" and distance <= 112:
							apply_enemy_damage(9)
							bleed_timer = 4.5
							bleed_tick_timer = 0.7
							enemy_skill_hit = True
						elif enemy_skill_kind == "throw":
							projectile_direction = player_pos - enemy_pos
							if projectile_direction.length_squared() == 0:
								projectile_direction.update(-1, 0)
							for angle in (-18, 0, 18):
								enemy_projectiles.append((pygame.Vector2(enemy_pos), projectile_direction.normalize().rotate(angle) * 350, 10, 3.5))
							if opponent_name == "살인범":
								enemy_rush_after_throw = True
								enemy_path.clear()
								enemy_path_timer = 0.0
							enemy_skill_timer = 0.18
				elif enemy_skill_state == "active":
					if enemy_skill_kind == "charge":
						move_with_collisions(enemy_pos, enemy_skill_direction * 500, enemy_radius, dt, obstacles)
						if not enemy_skill_hit and player_hitbox_center().distance_to(enemy_pos) <= enemy_radius + player_hitbox_radius + 7:
							apply_enemy_damage(22)
							enemy_skill_hit = True
					elif enemy_skill_kind == "throw":
						pass
					enemy_skill_timer -= dt
					if enemy_skill_timer <= 0:
						enemy_skill_state = "recover"
						enemy_skill_timer = 0.3 if opponent_name == "살인범" else 0.38
						enemy_skill_cooldown = 1.15 if opponent_name == "살인범" else 2.45
				elif enemy_skill_state == "recover":
					enemy_skill_timer -= dt
					if enemy_skill_timer <= 0:
						enemy_skill_state = "idle"

			if enemy_projectiles:
				remaining_projectiles = []
				for projectile_position, projectile_velocity, projectile_radius, bleed_duration in enemy_projectiles:
					projectile_position += projectile_velocity * dt
					if not screen.get_rect().collidepoint(projectile_position):
						continue
					if not hostile_attacks_paused and projectile_position.distance_to(player_hitbox_center()) <= player_hitbox_radius + projectile_radius:
						apply_enemy_damage(11)
						bleed_timer = max(bleed_timer, bleed_duration)
						bleed_tick_timer = min(bleed_tick_timer or 0.6, 0.6)
						continue
					remaining_projectiles.append((projectile_position, projectile_velocity, projectile_radius, bleed_duration))
				enemy_projectiles = remaining_projectiles

			if player_yokai_bullets:
				remaining_bullets = []
				for bullet_position, bullet_velocity, bullet_radius, bullet_damage in player_yokai_bullets:
					bullet_position += bullet_velocity * dt
					if not screen.get_rect().collidepoint(bullet_position):
						continue
					if (
						not hostile_attacks_paused
						and enemy_bullet_invulnerability <= 0
						and enemy_hp > 0
						and bullet_position.distance_to(enemy_pos) <= enemy_radius + bullet_radius
					):
						apply_player_damage(bullet_damage)
						enemy_bullet_invulnerability = 0.24
						continue
					remaining_bullets.append(
						(bullet_position, bullet_velocity, bullet_radius, bullet_damage)
					)
				player_yokai_bullets = remaining_bullets

			if mode == "yokai" and enemy_hp <= 0:
				state = "retired"
			elif mode == "yokai" and yokai_burst_stage == "done" and enemy_energy <= 0 and not yokai_bullets:
				state = "wall"
				collapse_start_frame = frame_count
			elif enemy_hp <= 0:
				if embedded and (opponent_name == "살인범" or mode == "oni"):
					result = ("victory", tuple(player_pos), tuple(enemy_pos))
					running = False
				else:
					state = "victory"
			elif player_hp <= 0:
				state = "game_over"

		elif state == "wall":
			direction = pygame.Vector2(
				float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT]),
				float(keys[pygame.K_s] or keys[pygame.K_DOWN]) - float(keys[pygame.K_w] or keys[pygame.K_UP]),
			)
			if direction.length_squared() > 0 and (player_time_control or not (dash_charging or dash_active or roundhouse_charging)):
				move_with_collisions(player_pos, direction.normalize() * 165, player_radius, player_dt, obstacles)
			dash_cooldown = max(0, dash_cooldown - player_dt)
			dash_impact_timer = max(0, dash_impact_timer - player_dt)
			skill_animation_timer = max(0, skill_animation_timer - player_dt)
			if dash_charging:
				dash_charge_time = min(dash_max_charge, dash_charge_time + player_dt)
			if roundhouse_charging:
				roundhouse_charge_time = min(roundhouse_max_charge, roundhouse_charge_time + player_dt)
			for key in skill_cooldowns:
				skill_cooldowns[key] = max(0, skill_cooldowns[key] - player_dt)
			if time_ultimate.remaining <= 0:
				regen_dt = dt if ultimate_stopped_for > 0 else player_dt
				player_energy = min(player_energy_max, player_energy + PLAYER_ENERGY_REGEN_PER_SECOND * regen_dt)

			if dash_active:
				previous_position = pygame.Vector2(player_pos)
				dash_timer = max(0, dash_timer - player_dt)
				move_with_collisions(player_pos, dash_vector / dash_duration, player_radius, player_dt, obstacles)
				if not dash_hit and enemy_hp > 0 and distance_to_segment(enemy_pos, previous_position + pygame.Vector2(0, -15), player_hitbox_center()) <= enemy_radius + player_hitbox_radius + 7:
					apply_player_damage(dash_damage)
					dash_hit = True
					dash_impact_position = pygame.Vector2(enemy_pos)
					dash_impact_timer = 0.28
				if dash_timer <= 0:
					dash_active = False

			if dash_impact_particles:
				updated_particles = []
				for particle_position, particle_velocity, lifetime in dash_impact_particles:
					lifetime -= player_dt
					if lifetime > 0:
						particle_position += particle_velocity * player_dt
						particle_velocity *= 0.92
						updated_particles.append((particle_position, particle_velocity, lifetime))
				dash_impact_particles = updated_particles

			if enemy_hp <= 0:
				if mode == "yokai":
					state = "retired"
				else:
					return_result = ("wall", tuple(player_pos), tuple(enemy_pos))
					state = "return_transition"
					return_transition_time = 0.0

		elif state == "return_transition":
			return_transition_time += dt
			if return_transition_time >= return_transition_duration:
				if test_return_to_world:
					test_return_to_world = False
					state = "world"
				else:
					if return_result == "victory" and (opponent_name == "살인범" or embedded and mode == "oni"):
						result = ("victory", tuple(player_pos), tuple(enemy_pos))
					else:
						result = return_result
					running = False

		draw_world_background()

		if state == "return_transition":
			progress = clamp(return_transition_time / return_transition_duration, 0, 1)
			progress = progress * progress * progress * (progress * (progress * 6 - 15) + 10)
			center = ((player_pos.x + enemy_pos.x) // 2, (player_pos.y + enemy_pos.y) // 2)
			max_radius = int(math.hypot(WIDTH, HEIGHT) * progress)
			overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
			overlay.fill((0, 0, 0, 220))
			for step in range(120, -1, -1):
				softness = step / 120
				radius = max_radius + int(460 * softness)
				alpha = int(220 * softness * softness * softness * (softness * (softness * 6 - 15) + 10))
				pygame.draw.circle(overlay, (0, 0, 0, alpha), center, radius)
			screen.blit(overlay, (0, 0))
			outline_alpha = round(255 * (1 - progress))
			draw_transition_obstacle_outlines(outline_alpha)
			draw_transition_actor_outlines(outline_alpha)
			if arena == "shrine":
				draw_shrine_gate_transition_outline(screen, outline_alpha)
		elif state == "intro":
			reveal_progress = clamp((intro_time - intro_blackout) / intro_reveal_duration, 0, 1)
			reveal_progress = reveal_progress * reveal_progress * (3 - 2 * reveal_progress)
			red_progress = clamp((intro_time - intro_blackout) / intro_red_fade_duration, 0, 1)
			red_progress = red_progress * red_progress * (3 - 2 * red_progress)
			flash_on = intro_time >= 0.14 or (intro_time % 0.07 < 0.035)
			draw_encounter_reveal(reveal_progress, red_progress, flash_on)
			if intro_time >= intro_blackout:
				draw_transition_obstacle_outlines()
			draw_transition_actor_outlines(int(255 * red_progress))
			if arena == "shrine":
				if intro_time >= intro_blackout:
					draw_shrine_gate_transition_outline(screen)
			if intro_time >= 0.7:
				draw_battle_hud()

		elif state in ("battle", "victory", "defeat", "game_over", "wall", "retired"):
			darkness = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
			darkness.fill((0, 0, 0, 94))
			screen.blit(darkness, (0, 0))
			if oni_encounter is not None:
				oni_encounter.draw_ground(screen)
			if player_oni_encounter is not None:
				player_oni_encounter.draw_ground(screen)
			draw_battle_outlines()
			if dark_gate_roof is not None:
				draw_player_foreground(screen, dark_gate_roof, player_pos)
			if dark_blossoms is not None:
				draw_player_foreground(screen, dark_blossoms, player_pos)
			if dark_campus_foregrounds:
				draw_campus_foregrounds(screen, dark_campus_foregrounds, player_pos)
			if dark_stair_rail_foregrounds is not None:
				draw_stair_rail_foregrounds(screen, dark_stair_rail_foregrounds, player_pos)
			if arena == "shrine":
				draw_shrine_gate_transition_outline(screen)
			if state == "battle" and oni_encounter is not None:
				oni_encounter.draw_effect(screen, enemy_pos)
			if state == "battle" and player_oni_encounter is not None:
				charge_warning_radius = None
				if player_oni_charging_key == pygame.K_c:
					charge_progress = clamp(
						player_oni_charge_elapsed / player_oni_charge_max, 0, 1
					)
					full_map_radius = max(
						pygame.Vector2(player_pos).distance_to(corner)
						for corner in ((0, 0), (WIDTH, 0), (0, HEIGHT), (WIDTH, HEIGHT))
					) + player_radius
					if player_oni_encounter.awakened and charge_progress >= 1:
						charge_warning_radius = full_map_radius
					else:
						charge_warning_radius = min(
							player_oni_encounter.roar_range()
							* (1 + charge_progress * ONI_ROAR_CHARGE_RANGE_BONUS),
							full_map_radius,
						)
				player_oni_encounter.draw_effect(
					screen, player_pos, charge_warning_radius=charge_warning_radius
				)
			if state == "battle" and test_character == "oni":
				if player_oni_aiming:
					draw_test_oni_aim_marker()
				elif player_oni_charging_key is not None:
					if player_oni_charging_key == pygame.K_z:
						draw_test_oni_dash_aim()
					elif player_oni_charging_key == pygame.K_x:
						draw_test_oni_smash_aim()
					if player_oni_charging_key in (pygame.K_z, pygame.K_x):
						draw_text(screen, small_font, "차징 중 · 방향키 조준 · 키를 놓으면 발동", GOLD, (WIDTH // 2 - 139, 18))
					else:
						draw_text(screen, small_font, "차징 중 · 키를 놓으면 발동", GOLD, (WIDTH // 2 - 79, 18))
				else:
					draw_text(screen, small_font, "Z 대쉬 · X 내려치기 · C 포효 · V 조준 후 다시 V", GOLD, (WIDTH // 2 - 155, 18))
			elif state == "battle" and test_character == "yokai":
				draw_text(screen, small_font, "Z/X/C/V 홀드: 연속 시전 · 놓으면 마법진과 함께 착지", GOLD, (WIDTH // 2 - 155, 18))
			if state != "battle" or oni_encounter is None:
				draw_battle_hud()
			if state in ("battle", "wall"):
				draw_skill_effect()
				draw_dash_effect()
			if state == "battle":
				draw_enemy_projectiles()
				draw_player_yokai_bullets()
				if mode == "yokai":
					draw_yokai_bullets()
					draw_text(screen, small_font, "공격하면 체력 감소  ·  피하면 기력 소진", GOLD, (WIDTH // 2 - 144, 18))
					if yokai_burst_stage in ("rest", "rest2", "rest3"):
						recovery_number = {"rest": 1, "rest2": 2, "rest3": 3}[yokai_burst_stage]
						recovery_label = small_font.render(f"??? 기력을 회복하고 있다... {recovery_number}/3 · {int(enemy_energy / 160 * 100)}%", True, PAPER)
						screen.blit(recovery_label, (WIDTH // 2 - recovery_label.get_width() // 2, 40))
				elif oni_encounter is None:
					draw_enemy_skill_effect()
			elif state == "wall":
				draw_text(screen, small_font, "??? 체력 회복을 못 하고 있다...", GOLD, (WIDTH // 2 - 115, 18))

			if hit_flash > 0 and state == "battle":
				pygame.draw.circle(screen, RED, (int(player_pos.x), int(player_pos.y)), 34, 3)

			if state == "battle" and oni_encounter is not None:
				oni_encounter.draw_wobble(screen)
				if oni_encounter.curse_darkness > 0:
					curse_shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
					curse_shade.fill((0, 0, 0, round(255 * oni_encounter.curse_darkness)))
					screen.blit(curse_shade, (0, 0))
				draw_battle_hud()

			if not embedded and state in ("victory", "defeat", "game_over", "retired"):
				overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
				overlay.fill((8, 10, 14, 215))
				screen.blit(overlay, (0, 0))
				message = {
					"victory": "범인을 제압했다",
					"defeat": "쓰러졌다",
					"game_over": "Game Over",
					"retired": "전투 종료",
				}[state]
				title = title_font.render(message, True, PAPER)
				screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 54))
				for button, label in postgame_buttons():
					pygame.draw.rect(screen, (45, 50, 56), button, border_radius=4)
					pygame.draw.rect(screen, GOLD, button, 1, border_radius=4)
					text = body_font.render(label, True, PAPER)
					screen.blit(text, (button.centerx - text.get_width() // 2, button.centery - text.get_height() // 2))
				draw_text(screen, small_font, "1 / 2 선택 · 버튼 클릭", MUTED, (WIDTH // 2 - 74, HEIGHT // 2 + 96))
			elif state == "game_over":
				overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
				overlay.fill((8, 10, 14, 215))
				screen.blit(overlay, (0, 0))
				title = title_font.render("Game Over", True, PAPER)
				screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 54))
				buttons = ((pygame.Rect(WIDTH // 2 - 126, HEIGHT // 2 + 37, 116, 44), "다시 시작"), (pygame.Rect(WIDTH // 2 + 10, HEIGHT // 2 + 37, 116, 44), "나가기"))
				for button, label in buttons:
					pygame.draw.rect(screen, (45, 50, 56), button, border_radius=4)
					pygame.draw.rect(screen, GOLD, button, 1, border_radius=4)
					text = body_font.render(label, True, PAPER)
					screen.blit(text, (button.centerx - text.get_width() // 2, button.centery - text.get_height() // 2))
			elif state == "retired" and mode == "yokai" and yokai_talk_sprite is not None:
				draw_character_sprite(screen, yokai_talk_sprite, (160, HEIGHT - 24), yokai_talk_size)
				panel = pygame.Rect(300, 390, WIDTH - 332, 218)
				pygame.draw.rect(screen, (15, 20, 22), panel, border_radius=5)
				pygame.draw.rect(screen, (93, 52, 61), panel, 1, border_radius=5)
				draw_text(screen, small_font, "???", (225, 125, 144), (322, 412))
				draw_text(screen, body_font, "네가 감히...", PAPER, (322, 446))
				draw_text(screen, small_font, "Enter  다음" if embedded else "Enter  계속", MUTED, (322, 572))
			elif state in ("victory", "defeat", "retired"):
				message = {
					"victory": "범인을 제압했다",
					"defeat": "쓰러졌다",
					"retired": "???: 네가 감히..",
				}[state]
				label = "Enter  본편으로 돌아가기" if embedded else "R  다시 시작"
				message_surface = title_font.render(message, True, PAPER)
				screen.blit(message_surface, (WIDTH // 2 - message_surface.get_width() // 2, HEIGHT // 2 - 16))
				label_surface = body_font.render(label, True, MUTED)
				screen.blit(label_surface, (WIDTH // 2 - label_surface.get_width() // 2, HEIGHT // 2 + 18))
		draw_text(screen, small_font, "P를 눌러 일시정지", MUTED, (WIDTH - 150, HEIGHT - 20))
		if paused:
			pause_shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
			pause_shade.fill((5, 9, 12, 150))
			screen.blit(pause_shade, (0, 0))
			pause_title = title_font.render("일시정지", True, PAPER)
			pause_hint = small_font.render("P를 눌러 계속", True, MUTED)
			screen.blit(pause_title, pause_title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 8)))
			screen.blit(pause_hint, pause_hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 24)))
		if creator_burst_active or creator_time_stopped:
			draw_creator_time_stop()
		elif time_ultimate.remaining > 0:
			draw_creator_time_stop_effect(
				screen, player_pos, ultimate_burst_max_radius, time_ultimate.burst_elapsed,
				time_ultimate.burst_elapsed < CREATOR_BURST_TOTAL_DURATION,
			)
		elif enemy_time_ultimate.remaining > 0:
			draw_creator_time_stop_effect(
				screen, enemy_pos, enemy_time_stop_max_radius, enemy_time_ultimate.burst_elapsed,
				enemy_time_ultimate.burst_elapsed < CREATOR_BURST_TOTAL_DURATION,
			)
		if creator_damage_settings.editing:
			creator_damage_settings.draw(screen, title_font, body_font, small_font)
		pygame.display.flip()
		if max_frames is not None and loop_count >= max_frames:
			running = False
	# [AI] 끝

	time_ultimate.remaining = 0.0
	roar_channel.stop()
	roar_smash_channel.stop()
	if embedded:
		stop_background_music()
	if not embedded:
		pygame.quit()
	return result


