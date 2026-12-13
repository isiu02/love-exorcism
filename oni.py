import math
from dataclasses import dataclass

import pygame


@dataclass
class FireTile:
	position: pygame.Vector2
	remaining: float
	lifetime: float
	frame: int
	shock: float
	radius: float
	is_smash: bool
	is_impact: bool
	persistent: bool = False


class OniEncounter:
	ROAR_WINDUP = 0.9
	ROAR_DURATION = 0.55
	AWAKEN_DURATION = 1.4
	ROAR_VISUAL_SCALE = 1.4
	ROAR_AFTERGLOW_DURATION = 0.28
	DASH_WINDUP = 0.6
	DASH_DURATION = 0.32
	AWAKENED_DASH_DURATION = 0.24
	TRIPLE_DASH_INTERVAL = 0.4
	DASH_ROAR_APPROACH_SPEED = 180
	DASH_ROAR_APPROACH_DISTANCE = 150
	SMASH_WINDUP = 0.75
	SMASH_DURATION = 0.6
	SMASH_BOTTOM_OFFSET = 6
	SMASH_STRIKE_BOTTOM_OFFSET = 22
	ROAR_RADIUS = 240
	AWAKENED_ROAR_RADIUS = 350
	SMASH_LENGTH = 352
	AWAKENED_SMASH_LENGTH = 320
	AWAKENED_SMASH_WIDTH_SCALE = 1.6
	TILE_RADIUS = 42
	TILE_SPACING = 44
	TILE_LIFETIME = 7.0
	SMASH_TILE_SPACING = 72
	SMASH_TILE_LIFETIME = 4.5
	SMASH_TILE_MIN_SCALE = 0.7
	SMASH_TILE_MAX_SCALE = 1.8
	SMASH_START_PADDING = TILE_RADIUS * SMASH_TILE_MIN_SCALE + 8
	SMASH_END_PADDING = TILE_RADIUS * SMASH_TILE_MAX_SCALE + 20
	SMASH_SHOCK_DURATION = 0.3
	DOWNCUT_WINDUP = 0.6
	DOWNCUT_ASCENT = 0.2
	DOWNCUT_TRAIL_FADE = 0.14
	DOWNCUT_DURATION = 0.22
	DOWNCUT_EFFECT_DURATION = 0.48
	DOWNCUT_RADIUS = 92
	FULL_POWER_DOWNCUT_RADIUS = 96
	FULL_POWER_DOWNCUT_WINDUP = 1.8
	FULL_POWER_DOWNCUT_PAUSE = 0.14
	FULL_POWER_DOWNCUT_DURATION = 0.5
	FULL_POWER_CROSS_SPREAD_DURATION = 0.6
	FULL_POWER_DOWNCUT_FLASH_START_HZ = 1.5
	FULL_POWER_DOWNCUT_FLASH_END_HZ = 9.0
	FULL_POWER_DOWNCUT_FLASH_DURATION = 0.18
	FULL_POWER_DOWNCUT_DAMAGE_REDUCTION = 0.5
	DOWNCUT_COOLDOWN = 4.0
	DOWNCUT_SKILL_INTERVAL = 4
	DASH_DAMAGE = 22
	WALL_NOTICE_DELAY = 0.25
	CURSE_DURATION = 5.0
	CURSE_FADE_DURATION = 1.25
	CURSE_BLACK_DURATION = 0.12
	CURSE_END_FADE_DURATION = 0.25
	CURSE_SPEED_MULTIPLIER = 0.75
	AWAKEN_SLOW_MULTIPLIER = 0.9
	DASH_SLOW_MULTIPLIER = 0.6
	FIRE_DURATION = 4.0
	FIRE_DAMAGE = 4

	# [AI: GitHub Copilot] 시작 - 오니 스프라이트 스케일링·붉은 색조 변환 초기화 초안 생성 후 수정
	def __init__(self, load_sprite, sprite_size, make_glow, base_sprite):
		self.frames = {
			"idle": (base_sprite,),
			"move": tuple(load_sprite(f"oni_move_{i}.png") for i in range(1, 4)),
			"roar": tuple(load_sprite(f"oni_roar_{i}.png") for i in range(1, 5)),
			"dash": (load_sprite("oni_roar_2.png"), load_sprite("oni_roar_3.png"), load_sprite("oni_dash.png")),
			"smash": tuple(load_sprite(f"oni_smash_{i}.png") for i in range(1, 4)),
			"downcut": (load_sprite("oni_downcut.png"),),
		}
		self.awakened_frames = {}
		self.sizes = {}
		self.glows = {}
		# Reference heights describe the body, not the larger flames around each pose.
		body_heights = {
			"move": (982, 955, 1091),
			"roar": (440, 440, 440, 440),
			"dash": (440, 440, 1070),
			"smash": (390, 390, 390),
			"downcut": (966,),
		}
		for kind, frames in self.frames.items():
			self.awakened_frames[kind] = tuple(self.red_tint(frame) for frame in frames)
			if kind == "idle":
				self.sizes[kind] = (sprite_size(base_sprite, 96),)
			else:
				self.sizes[kind] = tuple(
					(round(frame.get_width() * 96 / height), round(frame.get_height() * 96 / height))
					for frame, height in zip(frames, body_heights[kind])
				)
			self.glows[kind] = tuple(make_glow(frame, size) for frame, size in zip(frames, self.sizes[kind]))
		tile_frames = tuple(load_sprite(f"broken_tile_{i}.png") for i in (1, 2))
		self.tiles_images = tuple(
			pygame.transform.smoothscale(image, (108, round(image.get_height() * 108 / image.get_width())))
			for image in tile_frames
		)
		self.roar_images = tuple(load_sprite(f"roar_effect_{i}.png") for i in range(1, 5))
		self.roaring_images = tuple(load_sprite(f"roaring_{i}.png") for i in range(1, 5))
		self.flame_masks = {}
		self.reset()

	@staticmethod
	def red_tint(sprite):
		tinted = sprite.copy()
		tinted.fill((255, 190, 190, 255), special_flags=pygame.BLEND_RGBA_MULT)
		return tinted
	# [AI] 끝

	def reset(self):
		self.awakened = False
		self.slowed = False
		self.triple_dash_slowed = False
		self.state = "idle"
		self.kind = "roar"
		self.timer = 0.0
		self.cooldown = 0.45
		self.skill_count = 0
		self.direction = pygame.Vector2(1, 0)
		self.origin = pygame.Vector2()
		self.wave_radius = 0.0
		self.wave_max = 0.0
		self.wave_hit = False
		self.roar_afterglow = 0.0
		self.roar_afterglow_origin = pygame.Vector2()
		self.roar_afterglow_radius = 0.0
		self.tiles = []
		self.tile_index = 0
		self.trail_distance = 0.0
		self.smash_count = 0
		self.smash_hit = False
		self.dashes_left = 0
		self.dash_hit = False
		self.curse_timer = 0.0
		self.curse_darkness = 0.0
		self.curse_elapsed = 0.0
		self.wobble_timer = 0.0
		self.fire_timer = 0.0
		self.fire_tick = 1.0
		self.moving = False
		self.move_time = 0.0
		self.flame_time = 0.0
		self.downcut_target = pygame.Vector2()
		self.downcut_impact = pygame.Vector2()
		self.downcut_effect = 0.0
		self.downcut_hit = False
		self.downcut_cooldown = 0.0
		self.full_power_downcut = False
		self.full_power_downcut_used = False
		self.full_power_downcut_defense = False
		self.full_power_flash_timer = 0.0
		self.full_power_cross_positions = []
		self.full_power_cross_count = 0
		self.full_power_cross_timer = 0.0
		self.wall_blocked_time = 0.0
		self.pending_triple_downcut = False
		self.resume_triple_dash = False

	@staticmethod
	# [AI: GitHub Copilot] 시작 - 보스 착지 위치 탐색, 십자 화염 확산 및 공격 패턴 상태 머신(update) 초안 생성 후 수정
	def landing_position(target, radius, obstacles, bounds, clear_to=None):
		min_x, max_x = radius + 24, bounds[0] - radius - 24
		min_y, max_y = radius + 86, bounds[1] - radius - 34
		if min_x > max_x or min_y > max_y:
			return None

		def clear(point):
			for obstacle in obstacles:
				x = max(obstacle.left, min(point.x, obstacle.right))
				y = max(obstacle.top, min(point.y, obstacle.bottom))
				if point.distance_squared_to((x, y)) < radius * radius:
					return False
				if clear_to is not None and obstacle.clipline(point, clear_to):
					return False
			return True

		target = pygame.Vector2(max(min_x, min(target.x, max_x)), max(min_y, min(target.y, max_y)))
		if clear(target):
			return target
		best, best_distance = None, float("inf")
		for x in range(math.ceil(min_x), math.floor(max_x) + 1, 8):
			for y in range(math.ceil(min_y), math.floor(max_y) + 1, 8):
				point = pygame.Vector2(x, y)
				distance = point.distance_squared_to(target)
				if distance < best_distance and clear(point):
					best, best_distance = point, distance
		return best

	def add_tile(self, position, smash_progress=None, persistent=False):
		is_smash = smash_progress is not None
		lifetime = self.SMASH_TILE_LIFETIME if is_smash else self.TILE_LIFETIME
		scale = (self.SMASH_TILE_MIN_SCALE + (self.SMASH_TILE_MAX_SCALE - self.SMASH_TILE_MIN_SCALE) * smash_progress
				 if smash_progress is not None else 1)
		if is_smash and self.awakened:
			scale *= self.AWAKENED_SMASH_WIDTH_SCALE
		shock = self.SMASH_SHOCK_DURATION if is_smash or persistent else 0.0
		self.tiles.append(FireTile(
			pygame.Vector2(position), lifetime, lifetime, self.tile_index % 2,
			shock, self.TILE_RADIUS * scale, is_smash,
			is_smash and smash_progress == 0, persistent,
		))
		self.tile_index += 1

	def full_power_cross_tiles(self, center, bounds):
		center = pygame.Vector2(center)
		directions = (
			(pygame.Vector2(1, 0), bounds[0] - center.x),
			(pygame.Vector2(-1, 0), center.x),
			(pygame.Vector2(0, 1), bounds[1] - center.y),
			(pygame.Vector2(0, -1), center.y),
		)
		positions = [center]
		max_steps = max(math.floor(limit / self.TILE_SPACING) for _, limit in directions)
		for step in range(1, max_steps + 1):
			for direction, limit in directions:
				distance = step * self.TILE_SPACING
				if distance <= limit:
					positions.append(center + direction * distance)
		return positions

	def full_power_warning_pulse(self):
		start_hz = self.FULL_POWER_DOWNCUT_FLASH_START_HZ
		end_hz = self.FULL_POWER_DOWNCUT_FLASH_END_HZ
		if self.state == "full_power_pause":
			phase_cycles = (start_hz + end_hz) * self.FULL_POWER_DOWNCUT_WINDUP / 2
			phase_cycles += end_hz * self.timer
		else:
			timer = min(self.timer, self.FULL_POWER_DOWNCUT_WINDUP)
			phase_cycles = start_hz * timer + (
				(end_hz - start_hz) * timer * timer / (2 * self.FULL_POWER_DOWNCUT_WINDUP)
			)
		return (1 + math.sin(math.tau * phase_cycles)) / 2

	def draw_full_power_cross_warning(self, surface, bounds, pulse):
		fill_alpha = round(20 + 65 * pulse)
		outline_alpha = round(80 + 130 * pulse)
		for position in self.full_power_cross_tiles(self.downcut_target, bounds):
			rect = pygame.Rect(0, 0, self.TILE_RADIUS * 2, self.TILE_RADIUS * 2)
			rect.center = (round(position.x), round(position.y))
			pygame.draw.rect(surface, (230, 35, 35, fill_alpha), rect)
			pygame.draw.rect(surface, (255, 74, 64, outline_alpha), rect, 2)

	def start_full_power_cross(self, center, bounds):
		self.full_power_cross_positions = self.full_power_cross_tiles(center, bounds)
		self.full_power_cross_count = 0
		self.full_power_cross_timer = 0.0
		self.update_full_power_cross(0.0)

	def update_full_power_cross(self, dt):
		count = len(self.full_power_cross_positions)
		if self.full_power_cross_count >= count:
			return
		self.full_power_cross_timer += dt
		progress = min(1.0, self.full_power_cross_timer / self.FULL_POWER_CROSS_SPREAD_DURATION)
		reached = min(count, 1 + int((count - 1) * progress))
		while self.full_power_cross_count < reached:
			position = self.full_power_cross_positions[self.full_power_cross_count]
			self.add_tile(position, persistent=True)
			self.full_power_cross_count += 1

	def start_skill(self, kind, enemy_pos, player_pos, full_power_downcut=False):
		self.pending_triple_downcut = False
		self.resume_triple_dash = False
		self.full_power_downcut = full_power_downcut
		self.kind = kind
		self.state = "windup"
		self.timer = 0.0
		self.origin = pygame.Vector2(enemy_pos)
		direction = player_pos - enemy_pos
		self.direction = direction.normalize() if direction.length_squared() else pygame.Vector2(1, 0)
		self.wave_hit = False
		self.smash_count = 0
		self.smash_hit = False
		self.trail_distance = 0.0
		self.dash_hit = False
		self.downcut_hit = False
		if kind == "dash":
			self.dashes_left = 3 if self.awakened else 1

	def update(self, dt, enemy_pos, player_pos, enemy_radius, player_radius, obstacles,
			   move_with_collisions, distance_to_segment, apply_damage, stunned, hp, max_hp, bounds,
			   auto_control=True):
		if dt <= 0:
			return
		self.roar_afterglow = max(0.0, self.roar_afterglow - dt)
		self.downcut_effect = max(0.0, self.downcut_effect - dt)
		self.downcut_cooldown = max(0.0, self.downcut_cooldown - dt)
		self.full_power_flash_timer = max(0.0, self.full_power_flash_timer - dt)
		blocked = any(obstacle.clipline(enemy_pos, player_pos) for obstacle in obstacles)
		self.wall_blocked_time = min(self.WALL_NOTICE_DELAY, self.wall_blocked_time + dt) if blocked else 0.0
		if self.curse_timer > 0:
			self.curse_elapsed += min(dt, self.curse_timer)
			self.curse_timer = max(0.0, self.curse_timer - dt)
			if self.curse_timer > 1e-9:
				cycle = 2 * self.CURSE_FADE_DURATION + self.CURSE_BLACK_DURATION
				progress = self.curse_elapsed % cycle
				self.curse_darkness = min(
					1.0, progress / self.CURSE_FADE_DURATION,
					(cycle - progress) / self.CURSE_FADE_DURATION,
					self.curse_timer / self.CURSE_END_FADE_DURATION,
				)
			else:
				self.curse_timer = 0.0
				self.curse_darkness = 0.0
				self.curse_elapsed = 0.0
		self.wobble_timer = max(0.0, self.wobble_timer - dt)
		self.update_full_power_cross(dt)
		if self.fire_timer > 0:
			self.fire_tick -= min(dt, self.fire_timer)
			if self.fire_tick <= 1e-9:
				apply_damage(self.FIRE_DAMAGE, status_damage=True)
				self.fire_tick += 1.0
			self.fire_timer = max(0.0, self.fire_timer - dt)
		for tile in self.tiles:
			if not tile.persistent:
				tile.remaining -= dt
			tile.shock = max(0.0, tile.shock - dt)
		self.tiles = [tile for tile in self.tiles if tile.persistent or tile.remaining > 0]
		if any(player_pos.distance_to(tile.position) <= tile.radius + player_radius for tile in self.tiles):
			self.ignite()

		if not self.awakened and 0 < hp <= max_hp / 2:
			self.awakened = True
			self.start_skill("awakening", enemy_pos, player_pos)
		if self.awakened:
			self.flame_time += dt
		self.moving = False
		self.cooldown = max(0.0, self.cooldown - dt)
		triple_dash = self.awakened and (
			self.kind == "dash" and (self.dashes_left > 0 or self.pending_triple_downcut)
			or self.kind == "downcut" and self.resume_triple_dash)
		if (stunned and self.kind not in ("awakening", "dash_roar")
				and not self.is_invulnerable() and not triple_dash and self.state in ("windup", "active")):
			self.state = "recover"
			self.timer = 0.3
			self.cooldown = 1.0
			self.triple_dash_slowed = False

		if auto_control and self.full_power_downcut and self.kind == "downcut" and self.state == "windup":
			target = self.landing_position(player_pos, enemy_radius, obstacles, bounds)
			if target is not None:
				self.downcut_target = target

		if self.pending_triple_downcut:
			if not blocked:
				self.pending_triple_downcut = False
				if not self.dashes_left:
					self.finish_skill()
			elif self.wall_blocked_time >= self.WALL_NOTICE_DELAY:
				target = self.landing_position(player_pos, enemy_radius, obstacles, bounds, clear_to=player_pos)
				self.pending_triple_downcut = False
				if target is not None:
					self.downcut_target = target
					self.downcut_cooldown = self.DOWNCUT_COOLDOWN
					self.start_skill("downcut", enemy_pos, player_pos)
					self.resume_triple_dash = True
				elif not self.dashes_left:
					self.finish_skill()

		if self.state == "idle":
			if auto_control:
				toward = player_pos - enemy_pos
				distance = toward.length()
				if not stunned and hp > 0 and hp <= max_hp * 0.25 and not self.full_power_downcut_used:
					target = self.landing_position(player_pos, enemy_radius, obstacles, bounds)
					if target is not None:
						self.downcut_target = target
						self.downcut_cooldown = self.DOWNCUT_COOLDOWN
						self.start_skill("downcut", enemy_pos, player_pos, full_power_downcut=True)
						self.full_power_downcut_used = True
				elif (not stunned and self.cooldown <= 0 and self.downcut_cooldown <= 0
						and blocked and self.wall_blocked_time >= self.WALL_NOTICE_DELAY):
					target = self.landing_position(player_pos, enemy_radius, obstacles, bounds)
					self.downcut_cooldown = self.DOWNCUT_COOLDOWN
					if target is not None:
						self.downcut_target = target
						self.start_skill("downcut", enemy_pos, player_pos)
				elif (not stunned and self.cooldown <= 0 and distance < 300
						and (not blocked or self.downcut_cooldown > 0)):
					downcut_due = (
						not self.awakened and self.skill_count > 0
						and self.skill_count % self.DOWNCUT_SKILL_INTERVAL == self.DOWNCUT_SKILL_INTERVAL - 1
						and self.downcut_cooldown <= 0
					)
					target = (
						self.landing_position(player_pos, enemy_radius, obstacles, bounds)
						if downcut_due else None
					)
					if target is not None:
						self.skill_count += 1
						self.downcut_target = target
						self.downcut_cooldown = self.DOWNCUT_COOLDOWN
						self.start_skill("downcut", enemy_pos, player_pos)
					else:
						skill_order = (
							("roar", "downcut", "dash", "smash")
							if self.awakened else ("roar", "dash", "smash")
						)
						kind = skill_order[self.skill_count % len(skill_order)]
						self.skill_count += 1
						if kind == "downcut":
							target = self.landing_position(player_pos, enemy_radius, obstacles, bounds)
							if target is not None:
								self.downcut_target = target
								self.downcut_cooldown = self.DOWNCUT_COOLDOWN
								self.start_skill("downcut", enemy_pos, player_pos)
							else:
								self.start_skill("smash", enemy_pos, player_pos)
						else:
							if kind == "dash" and self.awakened:
								kind = "dash_roar"
							self.start_skill(kind, enemy_pos, player_pos)
				elif not stunned and distance > 57:
					before = pygame.Vector2(enemy_pos)
					move_with_collisions(enemy_pos, toward.normalize() * 88 * (1.5 if self.awakened else 1), enemy_radius, dt, obstacles)
					self.moving = enemy_pos.distance_squared_to(before) > 0.01
					if self.moving:
						self.move_time += dt
		elif self.state == "windup":
			self.timer += dt
			duration = (
				self.FULL_POWER_DOWNCUT_WINDUP
				if self.kind == "downcut" and self.full_power_downcut
				else {"roar": self.ROAR_WINDUP, "awakening": self.ROAR_WINDUP, "dash_roar": self.ROAR_WINDUP,
					  "dash": self.DASH_WINDUP, "smash": self.SMASH_WINDUP,
					  "downcut": self.DOWNCUT_WINDUP}[self.kind]
			)
			if self.timer >= duration:
				if self.kind == "downcut" and self.full_power_downcut:
					self.state = "full_power_pause"
					self.timer = 0.0
				else:
					self.state = "active"
					self.timer = 0.0
					self.origin = pygame.Vector2(enemy_pos)
					if self.kind in ("roar", "awakening", "dash_roar"):
						self.wave_radius = 0.0
						self.wave_max = (max(self.origin.distance_to(corner) for corner in
							((0, 0), (bounds[0], 0), (0, bounds[1]), bounds)) + player_radius
							if self.kind in ("awakening", "dash_roar") else self.roar_range())
					elif self.kind == "dash":
						self.add_tile(enemy_pos)
					elif self.kind == "downcut":
						enemy_pos.update(self.downcut_target)
		elif self.state == "full_power_pause":
			self.timer += dt
			if self.timer >= self.FULL_POWER_DOWNCUT_PAUSE:
				self.state = "active"
				self.timer = 0.0
				self.origin = pygame.Vector2(enemy_pos)
				enemy_pos.update(self.downcut_target)
		elif self.state == "approach":
			toward = player_pos - enemy_pos
			distance = toward.length()
			if blocked and self.wall_blocked_time >= self.WALL_NOTICE_DELAY:
				target = self.landing_position(
					player_pos, enemy_radius, obstacles, bounds, clear_to=player_pos
				)
				if target is not None:
					self.downcut_target = target
					self.downcut_cooldown = self.DOWNCUT_COOLDOWN
					self.start_skill("downcut", enemy_pos, player_pos)
					self.dashes_left = 3
					self.resume_triple_dash = True
			elif distance <= self.DASH_ROAR_APPROACH_DISTANCE:
				self.start_skill("dash", enemy_pos, player_pos)
			else:
				before = pygame.Vector2(enemy_pos)
				move_with_collisions(
					enemy_pos, toward.normalize() * self.DASH_ROAR_APPROACH_SPEED,
					enemy_radius, dt, obstacles,
				)
				self.moving = enemy_pos.distance_squared_to(before) > 0.01
				if self.moving:
					self.move_time += dt
					if enemy_pos.distance_to(player_pos) <= self.DASH_ROAR_APPROACH_DISTANCE:
						self.start_skill("dash", enemy_pos, player_pos)
				else:
					self.start_skill("dash", enemy_pos, player_pos)
		elif self.state == "active":
			self.timer += dt
			if self.kind in ("roar", "awakening", "dash_roar"):
				duration = self.AWAKEN_DURATION if self.kind in ("awakening", "dash_roar") else self.ROAR_DURATION
				self.wave_radius = self.wave_max * min(1.0, self.timer / duration)
				if not self.wave_hit and player_pos.distance_to(self.origin) <= self.wave_radius + player_radius:
					if self.kind in ("awakening", "dash_roar"):
						self.slowed = True
						self.triple_dash_slowed = True
					else:
						self.curse_timer = self.CURSE_DURATION
						if self.awakened:
							self.wobble_timer = self.CURSE_DURATION
					self.wave_hit = True
				if self.timer >= duration:
					self.roar_afterglow = self.ROAR_AFTERGLOW_DURATION
					self.roar_afterglow_origin = self.origin.copy()
					self.roar_afterglow_radius = self.wave_max
					if self.kind == "dash_roar":
						self.state = "approach"
						self.timer = 0.0
					elif self.kind == "awakening":
						self.finish_skill(preserve_dash_slow=True)
					else:
						self.finish_skill()
			elif self.kind == "dash":
				before = pygame.Vector2(enemy_pos)
				duration = self.dash_duration()
				move_dt = min(dt, max(0.0, duration - (self.timer - dt)))
				move_with_collisions(enemy_pos, self.direction * 500 * (1.5 if self.awakened else 1), enemy_radius, move_dt, obstacles)
				movement = enemy_pos - before
				distance = movement.length()
				if distance:
					offset = self.TILE_SPACING - self.trail_distance
					while offset <= distance:
						self.add_tile(before + movement * (offset / distance))
						offset += self.TILE_SPACING
					self.trail_distance = (self.trail_distance + distance) % self.TILE_SPACING
				if not self.dash_hit and distance_to_segment(player_pos, before, enemy_pos) <= enemy_radius + player_radius + 7:
					apply_damage(self.DASH_DAMAGE)
					self.ignite()
					self.dash_hit = True
				if self.timer >= duration:
					self.dashes_left -= 1
					self.pending_triple_downcut = auto_control and self.awakened and any(
						obstacle.clipline(enemy_pos, player_pos) for obstacle in obstacles)
					if self.dashes_left and auto_control:
						direction = player_pos - enemy_pos
						self.direction = direction.normalize() if direction.length_squared() else self.direction
						self.state = "windup"
						self.timer = self.DASH_WINDUP - self.TRIPLE_DASH_INTERVAL
						self.dash_hit = False
						self.trail_distance = 0.0
					elif self.pending_triple_downcut:
						self.state = "recover"
						self.timer = 0.35
					else:
						self.finish_skill()
			elif self.kind == "smash":
				length = self.smash_range()
				count = max(1, math.ceil(length / self.SMASH_TILE_SPACING))
				reached = min(count, int(count * self.timer / self.SMASH_DURATION))
				while self.smash_count < reached:
					self.smash_count += 1
					progress = (self.smash_count - 1) / max(1, count - 1)
					position = self.origin + self.direction * (length * self.smash_count / count)
					if 0 <= position.x < bounds[0] and 0 <= position.y < bounds[1]:
						self.add_tile(position, progress)
						if (not self.smash_hit
								and player_pos.distance_to(position) <= self.tiles[-1].radius + player_radius):
							apply_damage(self.DASH_DAMAGE)
							self.smash_hit = True
				if self.timer >= self.SMASH_DURATION:
					self.finish_skill()
			elif self.kind == "downcut" and self.timer >= self.downcut_duration():
				if not self.downcut_hit:
					self.downcut_hit = True
					if player_pos.distance_to(self.downcut_target) <= self.downcut_radius() + player_radius:
						apply_damage(self.DASH_DAMAGE)
					if self.full_power_downcut:
						self.full_power_downcut_defense = True
						self.start_full_power_cross(self.downcut_target, bounds)
						self.full_power_flash_timer = self.FULL_POWER_DOWNCUT_FLASH_DURATION
				enemy_pos.update(self.downcut_target)
				self.downcut_impact = self.downcut_target.copy()
				self.downcut_effect = self.DOWNCUT_EFFECT_DURATION
				if self.resume_triple_dash:
					if self.dashes_left:
						self.state = "recover"
						self.timer = 0.35
					else:
						self.resume_triple_dash = False
						self.finish_skill()
				else:
					self.finish_skill()
		elif self.state == "recover":
			self.timer -= dt
			if self.timer <= 0:
				if self.kind == "downcut" and self.resume_triple_dash:
					dashes_left = self.dashes_left
					self.start_skill("dash", enemy_pos, player_pos)
					self.dashes_left = dashes_left
					self.timer = self.DASH_WINDUP - self.TRIPLE_DASH_INTERVAL
				elif self.pending_triple_downcut:
					self.timer = 0.0
				else:
					self.state = "idle"
	# [AI] 끝

	def ignite(self):
		if self.fire_timer <= 0:
			self.fire_tick = 1.0
		self.fire_timer = self.FIRE_DURATION

	def awakening_slow_multiplier(self):
		if self.triple_dash_slowed:
			return self.DASH_SLOW_MULTIPLIER
		return self.AWAKEN_SLOW_MULTIPLIER if self.slowed else 1.0

	def player_speed_multiplier(self):
		return self.awakening_slow_multiplier() * (self.CURSE_SPEED_MULTIPLIER if self.curse_timer > 0 else 1.0)

	# [AI: GitHub Copilot] 시작 - 저주 상태 화면 흔들림(draw_wobble) 연출 초안 생성 후 수정
	def draw_wobble(self, screen):
		if self.wobble_timer <= 0:
			return
		elapsed = self.CURSE_DURATION - self.wobble_timer
		strength = min(1.0, elapsed / 0.5, self.wobble_timer / 0.5)
		original = screen.copy()
		width, height = screen.get_size()
		for y in range(height):
			offset = round(strength * (5 * math.sin(elapsed * 3 + y * 0.012)
									   + math.sin(elapsed * 1.7 + y * 0.006)))
			screen.blit(original, (offset, y), (0, y, width, 1))
			if offset > 0:
				pygame.draw.line(screen, original.get_at((0, y)), (0, y), (offset - 1, y))
			elif offset < 0:
				pygame.draw.line(screen, original.get_at((width - 1, y)), (width + offset, y), (width - 1, y))
	# [AI] 끝

	def roar_range(self):
		return self.AWAKENED_ROAR_RADIUS if self.awakened else self.ROAR_RADIUS

	def dash_duration(self):
		return self.AWAKENED_DASH_DURATION if self.awakened else self.DASH_DURATION

	def downcut_duration(self):
		return self.FULL_POWER_DOWNCUT_DURATION if self.full_power_downcut else self.DOWNCUT_DURATION

	def downcut_radius(self):
		return self.FULL_POWER_DOWNCUT_RADIUS if self.full_power_downcut else self.DOWNCUT_RADIUS

	def mitigate_damage(self, amount):
		if self.full_power_downcut_defense:
			return amount * (1 - self.FULL_POWER_DOWNCUT_DAMAGE_REDUCTION)
		return amount

	def smash_range(self):
		return self.AWAKENED_SMASH_LENGTH if self.awakened else self.SMASH_LENGTH

	def sprite_bottom_offset(self, bottom_offset):
		if self.kind == "smash":
			if self.state == "active":
				return bottom_offset + self.SMASH_STRIKE_BOTTOM_OFFSET
			if self.state == "windup":
				return bottom_offset + self.SMASH_BOTTOM_OFFSET
		return bottom_offset

	def sprite_position(self, position, facing_left):
		if self.kind == "downcut":
			if self.state == "windup":
				return position + pygame.Vector2(0, -180 * min(1.0, self.timer / self.DOWNCUT_ASCENT))
			if self.state == "active":
				return self.downcut_target + pygame.Vector2(
					-12 if facing_left else 12,
					-220 * (1 - min(1.0, self.timer / self.downcut_duration())),
				)
			if self.state == "recover" and self.downcut_effect > 0:
				return position + pygame.Vector2(-12 if facing_left else 12, 0)
		if self.kind == "smash" and self.state == "active":
			return position + pygame.Vector2(-8 if facing_left else 8, 0)
		return position

	def sprite_visible(self):
		return not self.is_invulnerable()

	def is_invulnerable(self):
		return self.kind == "downcut" and (
			self.state == "windup" and self.timer >= self.DOWNCUT_ASCENT
			or self.full_power_downcut and self.state == "full_power_pause"
		)

	def downcut_afterimages(self, position):
		if self.kind != "downcut":
			return ()
		if self.state == "windup" and self.timer < self.DOWNCUT_ASCENT + self.DOWNCUT_TRAIL_FADE:
			progress = min(1.0, self.timer / self.DOWNCUT_ASCENT)
			fade = min(1.0, (self.DOWNCUT_ASCENT + self.DOWNCUT_TRAIL_FADE - self.timer) / self.DOWNCUT_TRAIL_FADE)
			return tuple((position + pygame.Vector2(0, 28 * offset - 36 * (1 - fade)),
						  round(160 * progress * fade / offset)) for offset in (1, 2, 3, 4))
		if self.state == "active":
			return tuple((position - pygame.Vector2(0, 22 * offset), round(120 / offset))
						 for offset in (1, 2, 3))
		return ()

	def finish_skill(self, preserve_dash_slow=False):
		self.state = "recover"
		self.timer = 0.35
		self.cooldown = 1.3
		if not preserve_dash_slow:
			self.triple_dash_slowed = False

	def sprite(self):
		kind, index = "idle", 0
		if self.state == "approach":
			kind = "move"
			index = int(self.move_time / 0.16) % 3
		elif self.state in ("windup", "active"):
			if self.kind in ("roar", "awakening", "dash_roar"):
				kind = "roar"
				index = min(2, int(self.timer / self.ROAR_WINDUP * 3)) if self.state == "windup" else 3
			elif self.kind == "dash":
				kind = "dash"
				index = min(1, int(self.timer / self.DASH_WINDUP * 2)) if self.state == "windup" else 2
			elif self.kind == "smash":
				kind = "smash"
				index = min(1, int(self.timer / self.SMASH_WINDUP * 2)) if self.state == "windup" else 2
			elif self.kind == "downcut" and self.state == "active":
				kind = "downcut"
		elif self.kind == "downcut" and self.state == "recover" and self.downcut_effect > 0:
			kind = "downcut"
		elif self.moving:
			kind = "move"
			index = int(self.move_time / 0.16) % 3
		frames = self.awakened_frames if self.awakened else self.frames
		return frames[kind][index], self.sizes[kind][index], self.glows[kind][index]

	def charge_pose(self, kind):
		frames = self.awakened_frames if self.awakened else self.frames
		index = max(0, len(frames[kind]) - 2)
		return frames[kind][index], self.sizes[kind][index], self.glows[kind][index]

	# [AI: GitHub Copilot] 시작 - 각성 화염, 화염 타일 장판, 포효 파동 및 공격 예고 이펙트 렌더링 초안 생성 후 수정
	def draw_awakening_flames(self, screen, sprite, position, size, bottom_offset, facing_left=False):
		if (not self.awakened or not self.sprite_visible()
				or self.kind == "awakening" and self.state == "windup"):
			return
		key = (sprite, size, facing_left)
		if key not in self.flame_masks:
			scaled = pygame.transform.smoothscale(sprite, size)
			if facing_left:
				scaled = pygame.transform.flip(scaled, True, False)
			mask = pygame.mask.from_surface(scaled, threshold=30)
			self.flame_masks[key] = mask.to_surface(
				setcolor=(255, 72, 22, 105), unsetcolor=(0, 0, 0, 0))
		silhouette = self.flame_masks[key]
		padding = 20
		flames = pygame.Surface((size[0] + padding * 2, size[1] + padding * 2), pygame.SRCALPHA)
		for layer in range(3):
			phase = self.flame_time * 5 + layer * 2.1
			for y in range(size[1]):
				wave = math.sin(y * 0.09 + phase) * (3 + layer * 1.5)
				wave += math.sin(y * 0.16 - phase * 1.4) * 2
				rise = (1 - y / size[1]) * (4 + layer * 5)
				flames.blit(silhouette, (round(padding + wave), round(padding + y - rise)),
							(0, y, size[0], 1))
		blurred = pygame.transform.smoothscale(flames, (max(1, flames.get_width() // 3),
														 max(1, flames.get_height() // 3)))
		blurred = pygame.transform.smoothscale(blurred, flames.get_size())
		blurred.set_alpha(165)
		screen.blit(blurred, blurred.get_rect(midbottom=(
			round(position.x), round(position.y + bottom_offset + padding))))

	def draw_ground(self, screen):
		if self.awakened and (self.kind != "awakening" or self.state != "windup"):
			if self.kind == "awakening" and self.state == "active":
				width, height = screen.get_size()
				scale = 4
				overlay = pygame.Surface(((width + scale - 1) // scale, (height + scale - 1) // scale), pygame.SRCALPHA)
				feather = 72
				progress = min(1.0, self.wave_radius / self.wave_max) if self.wave_max > 0 else 0.0
				radius = self.wave_radius + feather * progress
				center = (round(self.origin.x / scale), round(self.origin.y / scale))
				for step in range(25):
					fraction = step / 24
					circle_radius = radius - feather * fraction
					if circle_radius <= 0:
						break
					opacity = round(65 * fraction * fraction * (3 - 2 * fraction))
					pygame.draw.circle(overlay, (130, 12, 12, opacity), center, round(circle_radius / scale))
				overlay = pygame.transform.smoothscale(overlay, (width, height))
			else:
				overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
				overlay.fill((130, 12, 12, 65))
			screen.blit(overlay, (0, 0))
		for tile in self.tiles:
			elapsed = self.flame_time if tile.persistent else tile.lifetime - tile.remaining
			frame = (tile.frame + int(elapsed / 0.24)) % len(self.tiles_images)
			image = self.tiles_images[frame]
			scale = tile.radius / self.TILE_RADIUS
			if scale != 1:
				image = pygame.transform.smoothscale(image, (round(image.get_width() * scale),
															  round(image.get_height() * scale)))
			screen.blit(image, image.get_rect(midbottom=(round(tile.position.x), round(tile.position.y + 18 * scale))))
			if tile.shock > 0:
				progress = 1 - tile.shock / self.SMASH_SHOCK_DURATION
				shock_radius = (tile.radius * self.SMASH_TILE_MAX_SCALE / self.SMASH_TILE_MIN_SCALE * 2.35
								if tile.is_impact else tile.radius * 1.6)
				expansion = 1 - (1 - progress) ** 2
				radius = round(shock_radius * (0.55 + 1.55 * expansion))
				burst = pygame.Surface((radius * 2 + 2, radius + 2), pygame.SRCALPHA)
				for step in range(64, 0, -1):
					fraction = step / 64
					intensity = (1 - fraction * fraction) ** 2
					opacity = round(220 * (1 - progress) ** 1.25 * intensity)
					color = (255, round(100 + 145 * intensity), round(25 + 175 * intensity), opacity)
					shape = pygame.Rect(0, 0, max(1, round(radius * 2 * fraction)), max(1, round(radius * fraction)))
					shape.center = burst.get_rect().center
					pygame.draw.ellipse(burst, color, shape)
				screen.blit(burst, burst.get_rect(center=tile.position))
				extent = math.ceil(tile.radius * 2.3) + 12
				sparks = pygame.Surface((extent * 2 + 1, extent * 2 + 1), pygame.SRCALPHA)
				travel_x = tile.radius * (0.22 + 0.9 * expansion)
				travel_y = tile.radius * (0.35 + 1.05 * expansion)
				spark_size = max(1, round(2 + tile.radius * 0.045 * (1 - progress)))
				for angle in (20, 45, 70, 110, 135, 160):
					radians = math.radians(angle)
					x = round(extent + math.cos(radians) * travel_x)
					y = round(extent - math.sin(radians) * travel_y - 4)
					pygame.draw.polygon(sparks, (255, 230, 150, round(240 * (1 - progress))), (
						(x, y - spark_size * 2), (x + spark_size, y),
						(x, y + spark_size * 2), (x - spark_size, y),
					))
				screen.blit(sparks, sparks.get_rect(center=tile.position))

	def draw_roar_charge(self, screen, enemy_pos, sprite_size, bottom_offset, charge_progress=None):
		if charge_progress is None and (
			self.state != "windup" or self.kind not in ("roar", "awakening", "dash_roar")
		):
			return
		animation_duration = self.ROAR_WINDUP * 0.45
		if charge_progress is None:
			progress = max(0.0, min(1.0, self.timer / animation_duration))
			fade = min(1.0, max(0.0, (self.ROAR_WINDUP - self.timer) / (self.ROAR_WINDUP - animation_duration)))
		else:
			progress = max(0.0, min(1.0, charge_progress))
			fade = 1.0
		frame_progress = progress * len(self.roar_images)
		index = min(len(self.roar_images) - 1, int(frame_progress))
		blend = max(0.0, min(1.0, (frame_progress - index - 0.7) / 0.3))
		reference = self.roar_images[0]
		width = round(sprite_size[0] * 2)
		height = max(1, round(width * reference.get_height() / reference.get_width()))
		center = (round(enemy_pos.x), round(enemy_pos.y + bottom_offset - sprite_size[1] / 2 + 12))
		effect = pygame.transform.smoothscale(self.roar_images[index], (width, height))
		effect.set_alpha(round(255 * fade))
		screen.blit(effect, effect.get_rect(center=center))
		if index < len(self.roar_images) - 1 and blend:
			next_effect = pygame.transform.smoothscale(self.roar_images[index + 1], (width, height))
			next_effect.set_alpha(round(255 * blend * fade))
			screen.blit(next_effect, next_effect.get_rect(center=center))

	def draw_roar_wave(self, screen, image, origin, width, opacity):
		rect = pygame.Rect(0, 0, width, width)
		rect.center = origin
		position = rect.topleft
		size = (width, width)
		if width > max(screen.get_size()):
			visible = rect.clip(screen.get_clip())
			if not visible:
				return
			image_width, image_height = image.get_size()
			left = (visible.left - rect.left) * image_width // width
			top = (visible.top - rect.top) * image_height // width
			right = math.ceil((visible.right - rect.left) * image_width / width)
			bottom = math.ceil((visible.bottom - rect.top) * image_height / width)
			image = image.subsurface((left, top, right - left, bottom - top))
			x1, y1 = round(left * width / image_width), round(top * width / image_height)
			x2, y2 = round(right * width / image_width), round(bottom * width / image_height)
			position = (rect.left + x1, rect.top + y1)
			size = (x2 - x1, y2 - y1)
		effect = pygame.transform.smoothscale(image, size)
		effect.set_alpha(opacity)
		screen.blit(effect, position)

	def draw_effect(self, screen, enemy_pos, charge_warning_radius=None):
		if charge_warning_radius is not None:
			overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
			pygame.draw.circle(
				overlay, (230, 35, 35, 85), enemy_pos, round(charge_warning_radius)
			)
			screen.blit(overlay, (0, 0))
		if self.state == "windup" and self.kind not in ("awakening", "dash_roar"):
			overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
			progress = 1.0
			if self.kind == "roar":
				progress = min(1.0, self.timer / self.ROAR_WINDUP * 3)
				pygame.draw.circle(overlay, (230, 35, 35, 85), enemy_pos,
								   round(self.roar_range() * progress))
			elif self.kind == "downcut":
				if self.full_power_downcut:
					progress = min(1.0, self.timer / self.FULL_POWER_DOWNCUT_WINDUP)
					pulse = self.full_power_warning_pulse()
					center = (round(self.downcut_target.x), round(self.downcut_target.y))
					radius = round(self.downcut_radius() * (0.9 + 0.1 * progress))
					pygame.draw.circle(overlay, (230, 35, 35, round(20 + 40 * pulse)), center, radius)
					pygame.draw.circle(overlay, (255, 74, 64, round(55 + 200 * pulse)), center, radius, 3)
					self.draw_full_power_cross_warning(overlay, screen.get_size(), pulse)
				else:
					progress = min(1.0, self.timer / self.DOWNCUT_WINDUP * 2)
					pygame.draw.circle(overlay, (230, 35, 35, 85), self.downcut_target,
									   round(self.downcut_radius() * progress))
			elif self.kind in ("dash", "smash"):
				length = (500 * self.dash_duration() * (1.5 if self.awakened else 1)
						  if self.kind == "dash" else self.smash_range())
				smash_width_scale = self.AWAKENED_SMASH_WIDTH_SCALE if self.awakened else 1
				start_padding = (
					self.SMASH_START_PADDING * smash_width_scale
					if self.kind == "smash" else self.TILE_RADIUS + 8
				)
				end_padding = (
					self.SMASH_END_PADDING * smash_width_scale
					if self.kind == "smash" else self.TILE_RADIUS + 8
				)
				end_width = end_padding
				if self.kind == "smash":
					progress = min(1.0, self.timer / self.SMASH_WINDUP * 2)
					length *= progress
					end_width = start_padding + (end_padding - start_padding) * progress
					end_padding *= progress
				perpendicular = pygame.Vector2(-self.direction.y, self.direction.x)
				start = enemy_pos - self.direction * start_padding
				end = enemy_pos + self.direction * (length + end_padding)
				pygame.draw.polygon(overlay, (230, 35, 35, 85), (
					start + perpendicular * start_padding, start - perpendicular * start_padding,
					end - perpendicular * end_width, end + perpendicular * end_width,
				))
			screen.blit(overlay, (0, 0))
		if (self.kind == "downcut" and self.full_power_downcut
				and self.state == "full_power_pause"):
			overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
			self.draw_full_power_cross_warning(
				overlay, screen.get_size(), self.full_power_warning_pulse()
			)
			screen.blit(overlay, (0, 0))
		if self.state == "active" and self.kind == "downcut":
			overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
			pygame.draw.circle(overlay, (230, 35, 35, 85), self.downcut_target, self.downcut_radius())
			screen.blit(overlay, (0, 0))
		if self.downcut_effect > 0:
			progress = 1 - self.downcut_effect / self.DOWNCUT_EFFECT_DURATION
			index = min(3, int(progress * 4))
			image = self.roar_images[index]
			width = round(self.downcut_radius() * 2 * 1.8)
			effect = pygame.transform.smoothscale(image, (width, width))
			screen.blit(effect, effect.get_rect(center=self.downcut_impact + pygame.Vector2(0, -24)))
		active_roar = self.state == "active" and self.kind in ("roar", "awakening", "dash_roar")
		if active_roar or self.roar_afterglow > 0:
			if active_roar:
				duration = self.AWAKEN_DURATION if self.kind in ("awakening", "dash_roar") else self.ROAR_DURATION
				progress = min(1.0, max(0.0, self.timer / duration))
				wave_radius, wave_max, origin = self.wave_radius, self.wave_max, self.origin
				fade = 1.0
			else:
				progress = 1.0
				wave_radius = wave_max = self.roar_afterglow_radius
				origin = self.roar_afterglow_origin
				fade = self.roar_afterglow / self.ROAR_AFTERGLOW_DURATION
			for delay, opacity in ((0.18, 75), (0.0, 150)):
				wave_progress = progress - delay
				radius = (wave_radius - wave_max * delay) * self.ROAR_VISUAL_SCALE
				if not active_roar:
					radius *= 1 + 0.18 * (1 - fade)
				if wave_progress <= 0 or radius <= 0:
					continue
				frame = min(3, int(wave_progress * 4))
				width = min(max(1, round(radius)) * 2, max(screen.get_size()) * 4)
				alpha = round(opacity * fade * min(1.0, wave_progress / 0.1))
				self.draw_roar_wave(screen, self.roaring_images[frame], origin, width, alpha)
		if self.full_power_flash_timer > 0:
			overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
			alpha = round(190 * self.full_power_flash_timer / self.FULL_POWER_DOWNCUT_FLASH_DURATION)
			overlay.fill((255, 20, 20, alpha))
			screen.blit(overlay, (0, 0))
	# [AI] 끝
