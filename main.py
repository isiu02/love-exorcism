import math
import random
import pygame
import combat

WIDTH = combat.WIDTH
HEIGHT = combat.HEIGHT
FPS = 60
INK = (14, 18, 19)
PAPER = (232, 229, 216)
MUTED = (140, 148, 143)
RED = (226, 55, 55)
RED_DARK = (112, 31, 35)
GOLD = (218, 183, 112)
INTERACTION_COLOR = (255, 222, 125)
BASE_WISH_OPTIONS = (
    "여자친구가 생기게 해주세요.",
    "이번 학기 올 A+ 나오게 해주세요.",
)
CLOCK_WISH_OPTION = "로비에 있는 시계가 갖고 싶어요."
CLOCK_INTERACTION_LINES = (
    "그저 시계다.",
    "미세하게 째깍거린다.",
    "꽤 탐나게 생긴 시계다.",
    "자세히 보니 숫자를 입력하는 곳이 있다.",
)
LEFT_ALLEY_BIN_LINES = (
    "쓰레기들이 있다.",
    "악취가 난다.",
    "쓰레기통 밑에 굴러다니던 동전을 획득했다.",
)
RECEPTIONIST_OPTIONS = (
    "잠긴 문에 대하여",
    "저기 있는 시계에 대하여",
)
RECEPTIONIST_INTRO_LINES = (
    ("안내원", "안녕하세요. 늦은 시간인데, 무엇을 도와드릴까요?"),
    ("나", "혹시 실종된 여학생에 대해 알고 계신가요?"),
    ("안내원", "실종자요? 아, 여학생 한 명이 실종되긴 했죠."),
    ("안내원", "저희 학교 측에서도 신고는 했고 찾아보는 상태라..."),
)
RECEPTIONIST_LOCKED_DOOR_LINES = (
    ("안내원", "최근에 뒷문 열쇠가 분실이 됐어요."),
    ("안내원", "CCTV에 수상한 사람이 찍힌 이후로 분실이 됐는데..."),
    ("안내원", "그 사람이 흙에 철제 조각을 넣는 모습이 CCTV에 찍혔거든요."),
    ("안내원", "당일에 그 쪽을 확인해봤지만 없어졌더라고요."),
    ("안내원", "아마 환경미화원이나 다른 분이 위치를 옮긴 것 같아요."),
    ("안내원", "게시판에도 비슷한 내용이 있으니 확인해보세요"),
)
RECEPTIONIST_CLOCK_LINES = (
    ("안내원", "제가 여기서 일하기 전부터 있던 시계인데 분실품인가봐요."),
    ("안내원", "상태도 꽤 안 좋고..."),
    ("안내원", "어디에서 나왔고 누구의 물건인지는 저도 모르겠네요."),
)
RECEPTIONIST_FRAGMENT_BEFORE_DOOR_LINES = (
    ("안내원", "무언가 필요하신게 있나요?"),
    ("안내원", "그 조각에 맞는 다른 조각이요?"),
    ("안내원", "비상 계단에 있는 게시판에서 본 듯 한데..."),
    ("안내원", "확인해보시겠어요?"),
)
RECEPTIONIST_FRAGMENT_AFTER_DOOR_LINES = (
    ("안내원", "화분에서 무언가를 찾으셨다고요?"),
    ("안내원", "열쇠 조각 같아보이네요."),
    ("안내원", "나머지 조각이요? 저도 잘은 모르는데 전에 말한 비상 계단 게시판에 분실품으로 올라가있을 수도 있어요."),
)
RECEPTIONIST_ALL_FRAGMENTS_BEFORE_DOOR_LINES = (
    ("안내원", "집 가고 싶다..."),
)
RECEPTIONIST_ALL_FRAGMENTS_AFTER_DOOR_LINES = (
    ("안내원", "열쇠를 찾으셨군요."),
    ("안내원", "골목에서 찾으시던건 찾으셨나요?"),
    ("안내원", "도움이 되었다니 다행이네요."),
    ("안내원", "더 필요하신 것 있으신가요?"),
)


def inspect_left_alley_bin(interaction_count, coin_found):
    if coin_found:
        return "쓰레기통을 살펴봤지만 더는 동전이 보이지 않는다.", interaction_count, True
    if interaction_count >= len(LEFT_ALLEY_BIN_LINES):
        return "쓰레기통을 살펴봤지만 더는 동전이 보이지 않는다.", interaction_count, False
    index = interaction_count
    next_count = interaction_count + 1
    return LEFT_ALLEY_BIN_LINES[index], next_count, next_count == len(LEFT_ALLEY_BIN_LINES)


def wish_options_for(clock_desire_seen):
    if clock_desire_seen:
        return BASE_WISH_OPTIONS + (CLOCK_WISH_OPTION,)
    return BASE_WISH_OPTIONS


def wish_response_lines(choice_index, clock_desire_seen):
    options = wish_options_for(clock_desire_seen)
    if not 0 <= choice_index < len(options):
        raise ValueError(f"Unknown wish choice: {choice_index}")
    if options[choice_index] == CLOCK_WISH_OPTION:
        return (
            "소원터를 자세히 살펴보니 종이가 껴있다.",
            "종이에는 '1204'라고 적혀있다.",
        )
    return ("동전을 올려두고 소원을 빌었다.",)


def receptionist_fragment_followup(locked_door_info_heard):
    if locked_door_info_heard:
        return RECEPTIONIST_FRAGMENT_AFTER_DOOR_LINES
    return RECEPTIONIST_FRAGMENT_BEFORE_DOOR_LINES


def receptionist_all_fragments_followup(locked_door_info_heard):
    if locked_door_info_heard:
        return RECEPTIONIST_ALL_FRAGMENTS_AFTER_DOOR_LINES
    return RECEPTIONIST_ALL_FRAGMENTS_BEFORE_DOOR_LINES


def receptionist_should_skip_intro(intro_completed, found_fragment_ids):
    return intro_completed and not found_fragment_ids


def draw_text(surface, font, text, color, position):
    surface.blit(font.render(text, True, color), position)


def draw_centered(surface, font, text, color, center):
    rendered = font.render(text, True, color)
    surface.blit(rendered, rendered.get_rect(center=center))


def draw_interaction_prompt(surface, font, label, center):
    draw_centered(surface, font, f"E  {label}", INTERACTION_COLOR, center)


def draw_wrapped(surface, font, text, color, rect, line_gap=7):
    words = text.split()
    lines = []
    line = ""
    for word in words:
        candidate = word if not line else f"{line} {word}"
        if font.size(candidate)[0] <= rect.width:
            line = candidate
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)

    y = rect.y
    for line in lines:
        surface.blit(font.render(line, True, color), (rect.x, y))
        y += font.get_linesize() + line_gap
    return y


def draw_character(surface, position, color, size=(50, 62), is_enemy=False, outline=None):
    image = combat.make_character_surface(size, color, outline, is_enemy=is_enemy)
    surface.blit(image, (int(position[0] - size[0] / 2), int(position[1] - size[1] / 2)))


# [AI: GitHub Copilot] 시작 - 변신 파편, 오니 소멸 파티클, 붉은 파동 및 창문 빛 등 특수 시각효과 초안 생성 후 수정
def make_transform_fragments(sprite, size, flip_x):
    image = pygame.transform.smoothscale(sprite, size)
    if flip_x:
        image = pygame.transform.flip(image, True, False)
    silhouette = pygame.mask.from_surface(image, 16).to_surface(
        setcolor=(255, 247, 215, 255), unsetcolor=(0, 0, 0, 0)
    )
    rng = random.Random(24)
    fragments = []
    for y in range(0, size[1], 6):
        for x in range(0, size[0], 6):
            tile = silhouette.subsurface((x, y, min(6, size[0] - x), min(6, size[1] - y))).copy()
            if not tile.get_bounding_rect(min_alpha=16):
                continue
            center = pygame.Vector2(x + tile.get_width() / 2, y + tile.get_height() / 2)
            velocity = (center - pygame.Vector2(size[0] / 2, size[1] / 2)) * 1.1
            velocity += pygame.Vector2(rng.uniform(-22, 22), rng.uniform(-35, -8))
            fragments.append((tile, center, velocity, rng.uniform(-110, 110)))
    return fragments


def draw_transform_burst(surface, position, yokai_size, human_image, human_bottom_offset, fragments, progress):
    progress = combat.clamp(progress, 0, 1)
    human_alpha = round(255 * combat.clamp((progress - 0.1) / 0.65, 0, 1))
    human_image.set_alpha(human_alpha)
    surface.blit(human_image, human_image.get_rect(midbottom=(round(position.x), round(position.y + human_bottom_offset))))
    human_image.set_alpha(255)

    top_left = pygame.Vector2(position.x - yokai_size[0] / 2, position.y + 28 - yokai_size[1])
    travel = 1 - (1 - progress) ** 2
    alpha = round(255 * (1 - progress) ** 1.2)
    if alpha == 0:
        return
    for tile, center, velocity, rotation in fragments:
        fragment = pygame.transform.rotate(tile, rotation * progress)
        fragment.set_alpha(alpha)
        point = top_left + center + velocity * travel
        surface.blit(fragment, fragment.get_rect(center=(round(point.x), round(point.y))))


def make_oni_dissolve_particles(sprite):
    rng = random.Random(31)
    particles = []
    for y in range(0, sprite.get_height(), 3):
        for x in range(0, sprite.get_width(), 3):
            rect = pygame.Rect(x, y, min(3, sprite.get_width() - x), min(3, sprite.get_height() - y))
            if not sprite.subsurface(rect).get_bounding_rect(min_alpha=16):
                continue
            start = 0.08 + 0.66 * (1 - y / sprite.get_height()) + rng.uniform(0, 0.16)
            velocity = pygame.Vector2(rng.uniform(-24, 24), rng.uniform(-52, -18))
            shade = rng.randint(115, 190)
            particles.append((rect, start, velocity, (shade, round(shade * 0.88), round(shade * 0.84))))
    return particles


def draw_oni_dissolve(surface, sprite, particles, position, bottom_offset, progress):
    progress = combat.clamp(progress, 0, 1)
    remaining = sprite.copy()
    dust = pygame.Surface((sprite.get_width() + 160, sprite.get_height() + 200), pygame.SRCALPHA)
    for rect, start, velocity, color in particles:
        if progress < start:
            continue
        remaining.fill((0, 0, 0, 0), rect)
        age = (progress - start) * 2.3
        alpha = round(210 * min(1, age / 0.08) * min(1, (1 - progress) / 0.18))
        if alpha > 0:
            point = pygame.Vector2(rect.center) + pygame.Vector2(80, 120) + velocity * age
            pygame.draw.circle(dust, (*color, alpha), (round(point.x), round(point.y)), 1)
    bottom = (round(position.x), round(position.y + bottom_offset))
    if progress < 1:
        combat.draw_window_shadow(surface, remaining, bottom, round(255 * (1 - progress)))
        surface.blit(remaining, remaining.get_rect(midbottom=bottom))
        surface.blit(dust, (bottom[0] - sprite.get_width() // 2 - 80,
                            bottom[1] - sprite.get_height() - 120))


def draw_oni_return_background(surface, progress):
    progress = combat.clamp(progress, 0, 1)
    fade = 1 - progress * progress * (3 - 2 * progress)
    overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, round(94 * fade)))
    surface.blit(overlay, (0, 0))
    overlay.fill((130, 12, 12, round(65 * fade)))
    surface.blit(overlay, (0, 0))


def draw_ex_change_burst(surface, center, progress):
    progress = combat.clamp(progress, 0, 1)
    expansion = min(progress / 0.78, 1)
    radius = (combat.creator_burst_radius(pygame.Vector2(center)) + 130) * (1 - (1 - expansion) ** 2)
    if radius <= 0:
        return

    def smoothstep(value):
        value = combat.clamp(value, 0, 1)
        return value * value * (3 - 2 * value)

    fade = smoothstep(progress / 0.08) * (1 - smoothstep((progress - 0.75) / 0.25))
    center_clear = 0.95 * smoothstep(progress / 0.75)
    feather = min(150, radius * 0.45)
    scale = 4
    effect = pygame.Surface(((surface.get_width() + scale - 1) // scale, (surface.get_height() + scale - 1) // scale), pygame.SRCALPHA)
    effect_center = (round(center[0] / scale), round(center[1] / scale))
    for step in range(128, -1, -1):
        distance = radius * step / 128
        edge = smoothstep((radius - distance) / feather)
        inner = 1 - center_clear * (1 - smoothstep(distance / (radius * 0.78)))
        alpha = round(190 * fade * edge * inner)
        pygame.draw.circle(effect, (220, 20, 30, alpha), effect_center, round(distance / scale))
    surface.blit(pygame.transform.smoothscale(effect, surface.get_size()), (0, 0))


def make_stair_reflected_light(background):
    reflection = pygame.Surface(background.get_size(), pygame.SRCALPHA)
    for y in range(190, 300):
        for x in range(185, 610):
            red, green, blue = background.get_at((x, y))[:3]
            brightness = (red + green + blue) / 3
            if brightness > 145:
                alpha = min(90, round((brightness - 145) * 0.65))
                reflection.set_at((x, y), (255, 35, 25, alpha))
    return reflection


def draw_stair_window_red_light(surface, progress, reflected_light=None):
    progress = combat.clamp(progress, 0, 1)
    fade_in = combat.clamp(progress / 0.10, 0, 1)
    fade_out = 1 - combat.clamp((progress - 0.68) / 0.32, 0, 1)
    intensity = fade_in * fade_out
    if intensity <= 0:
        return

    window_panes = (
        (203, 48, 69, 19), (203, 74, 69, 50),
        (279, 48, 82, 19), (279, 74, 82, 50),
        (368, 48, 81, 19), (368, 74, 81, 50),
        (457, 48, 81, 19), (457, 74, 81, 50),
    )

    light = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    for pane in window_panes:
        pygame.draw.rect(light, (220, 20, 30, round(170 * intensity)), pane)
    surface.blit(light, (0, 0))

    beam_surface = pygame.Surface(((surface.get_width() + 3) // 4, (surface.get_height() + 3) // 4), pygame.SRCALPHA)
    beams = (
        (203, 272, 198, 282),
        (279, 361, 272, 378),
        (368, 449, 363, 478),
        (457, 538, 450, 566),
    )
    for left_top, right_top, left_bottom, right_bottom in beams:
        for segment in range(16):
            start = segment / 16
            end = (segment + 1) / 16
            middle_y = 138 + (280 - 138) * (start + end) / 2
            fade_in = combat.clamp((middle_y - 150) / 75, 0, 1)
            fade_out = 1 - combat.clamp((middle_y - 245) / 55, 0, 1)
            alpha = round(60 * intensity * fade_in * fade_out)
            if alpha == 0:
                continue
            start_y = round((138 + (280 - 138) * start) / 4)
            end_y = round((138 + (280 - 138) * end) / 4)
            start_left = left_top + (left_bottom - left_top) * start
            end_left = left_top + (left_bottom - left_top) * end
            start_right = right_top + (right_bottom - right_top) * start
            end_right = right_top + (right_bottom - right_top) * end
            points = (
                (round(start_left / 4), start_y),
                (round(start_right / 4), start_y),
                (round(end_right / 4), end_y),
                (round(end_left / 4), end_y),
            )
            pygame.draw.polygon(beam_surface, (220, 20, 30, alpha), points)
    beam_surface = pygame.transform.smoothscale(beam_surface, surface.get_size())
    surface.blit(beam_surface, (0, 0))
    if reflected_light is not None:
        reflected_light.set_alpha(round(255 * intensity))
        surface.blit(reflected_light, (0, 0))
        reflected_light.set_alpha(255)
# [AI] 끝


def main(max_frames=None):
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    sound_effects = {
        "changing": combat.load_sound("changing_sound.wav"),
        "item": combat.load_sound("item_sound.mp3"),
        "time_stop": combat.load_sound("time_stop_sound_ver.2.mp3"),
    }

    def play_effect(name):
        sound_effects[name].play()

    field_backgrounds = {
        area: combat.load_field_background(area)
        for area in combat.FIELD_BACKGROUND_FILES
    }
    stair_reflected_light = make_stair_reflected_light(field_backgrounds["maintenance"])
    gate_roofs = {
        area: combat.make_shrine_gate_roof(field_backgrounds[area], area)
        for area in combat.SHRINE_GATE_ROOF_POLYGONS
    }
    shrine_blossoms = combat.make_masked_foreground(field_backgrounds["shrine"], combat.SHRINE_BLOSSOM_POLYGONS)
    campus_glass_panels = combat.make_campus_glass_panels(field_backgrounds["campus"])
    wish_altar_foreground = combat.make_masked_foreground(field_backgrounds["wish_shrine"], combat.WISH_ALTAR_POLYGONS)
    clubroom_glass_panels = combat.make_campus_glass_panels(field_backgrounds["clubroom"], combat.CLUBROOM_GLASS_PANELS)
    campus_foregrounds = combat.make_campus_foregrounds(field_backgrounds["campus"])
    staffroom_chairs = combat.make_campus_foregrounds(field_backgrounds["staffroom"], combat.STAFFROOM_CHAIR_FOREGROUND_POLYGONS)
    stair_rail_foregrounds = combat.make_stair_rail_foregrounds(field_backgrounds["maintenance"])
    receptionist_computer = combat.make_masked_foreground(
        field_backgrounds["campus"],
        (((443, 143), (465, 149), (469, 151), (469, 169), (465, 171), (462, 170), (462, 175), (453, 175), (453, 170), (443, 166)),),
    )
    asset_dir = combat.ASSET_DIR
    clock_image = pygame.image.load(str(asset_dir / "suspicious_clock.png")).convert_alpha()
    clock_scale = 260 / max(clock_image.get_size())
    clock_portrait = pygame.transform.smoothscale(
        clock_image, (round(clock_image.get_width() * clock_scale), round(clock_image.get_height() * clock_scale))
    )
    title_image = pygame.image.load(str(asset_dir / "start_screen_ver.3.png")).convert()
    title_scale = min(WIDTH / title_image.get_width(), HEIGHT / title_image.get_height())
    title_image = pygame.transform.smoothscale(
        title_image, (round(title_image.get_width() * title_scale), round(title_image.get_height() * title_scale))
    )
    receptionist_images = [
        combat.load_keyed_sprite(filename, crop_bottom=crop_bottom)
        for filename, crop_bottom in (
            ("information_desk.png", 298),
            ("information_desk_think.png", 263),
            ("information_desk_show.png", 298),
        )
    ]
    receptionist_sprites = [
        pygame.transform.flip(
            pygame.transform.smoothscale(image, combat.sprite_size_at_height(image, 70)), True, False
        )
        for image in receptionist_images
    ]
    receptionist_talk_image = combat.load_keyed_sprite("information_desk_talk.png")
    receptionist_portrait = pygame.transform.smoothscale(
        receptionist_talk_image, combat.sprite_size_at_height(receptionist_talk_image, 430)
    )
    ex_talk_sprite = pygame.image.load(str(asset_dir / "ex_bf_talk.png")).convert_alpha()
    ex_talk_sprite = pygame.transform.smoothscale(
        ex_talk_sprite, (round(ex_talk_sprite.get_width() * 430 / ex_talk_sprite.get_height()), 430)
    )
    ex_mad_sprites = tuple(
        pygame.transform.smoothscale(
            pygame.image.load(str(asset_dir / filename)).convert_alpha(), ex_talk_sprite.get_size())
        for filename in ("ex_bf_mad.png", "ex_bf_mad_2.png")
    )
    ex_stand_image = pygame.image.load(str(asset_dir / "ex_bf_ver.2.png")).convert_alpha()
    ex_stand_sprite = pygame.transform.smoothscale(ex_stand_image, (round(ex_stand_image.get_width() * 64 / ex_stand_image.get_height()), 64))
    ex_oni_image = combat.load_keyed_sprite("oni.png", crop_rect=combat.ONI_SPRITE_CROP)
    ex_oni_sprite = pygame.transform.smoothscale(ex_oni_image, combat.sprite_size_at_height(ex_oni_image, combat.ONI_DISPLAY_HEIGHT))
    ex_oni_talk_image = combat.load_keyed_sprite("oni_talk.png")
    ex_oni_talk_sprite = pygame.transform.smoothscale(ex_oni_talk_image, combat.sprite_size_at_height(ex_oni_talk_image, 430))
    ex_oni_defeat_talk_sprite = ex_oni_talk_sprite.copy()
    ex_oni_defeat_talk_sprite.fill((255, 190, 190, 255), special_flags=pygame.BLEND_RGBA_MULT)
    ex_change_crops = (
        (30, 30, 146, 193), (15, 30, 147, 193), (21, 30, 146, 193),
        (21, 30, 146, 193), (21, 30, 146, 193), (30, 21, 146, 183),
        (11, 17, 147, 183),
    )
    ex_change_sprites = []
    for index, crop in enumerate(ex_change_crops, start=1):
        image = combat.load_keyed_sprite(f"change_{index}.png", crop_rect=crop)
        height = round(64 + (combat.ONI_DISPLAY_HEIGHT - 64) * (index - 1) / (len(ex_change_crops) - 1))
        if index >= len(ex_change_crops) - 1:
            height = combat.ONI_DISPLAY_HEIGHT
        ex_change_sprites.append(pygame.transform.smoothscale(image, combat.sprite_size_at_height(image, height)))
    ex_change_frame_duration = 0.15
    ex_change_burst_duration = 0.6
    evidence_sprites = {}
    evidence_portraits = {}
    for index, evidence_id in enumerate(("recorder", "motel_receipt", "photo_strip"), start=1):
        image = pygame.image.load(str(asset_dir / f"evidence_{index}.png")).convert_alpha()
        scale = 40 / max(image.get_size())
        evidence_sprites[evidence_id] = pygame.transform.smoothscale(
            image, (round(image.get_width() * scale), round(image.get_height() * scale))
        )
        portrait_scale = 230 / max(image.get_size())
        evidence_portraits[evidence_id] = pygame.transform.smoothscale(
            image, (round(image.get_width() * portrait_scale), round(image.get_height() * portrait_scale))
        )
    player_sprite, yokai_sprite = combat.load_character_sprites()
    player_run_sprites = combat.load_animation_sprites()
    player_size = (54, 70)

    yokai_talk_sprite = combat.load_keyed_sprite("yokai_ver.2_intalk.png")
    yokai_talk_bounds = yokai_talk_sprite.get_bounding_rect(min_alpha=16)
    yokai_talk_sprite = yokai_talk_sprite.subsurface(yokai_talk_bounds).copy()
    yokai_talk_size = combat.sprite_size_at_height(yokai_talk_sprite, 430)
    yokai_size = combat.sprite_size_at_height(yokai_sprite, combat.YOKAI_DISPLAY_HEIGHT)
    human_sprite = pygame.image.load(str(asset_dir / "gf_ingame_ver.2_clean.png")).convert_alpha()
    human_talk_sprite = pygame.image.load(str(asset_dir / "yokai_human_ver.2_transparent.png")).convert_alpha()
    human_talk_size = combat.sprite_size_at_height(human_talk_sprite, 500)
    human_talk_expressions = {
        expression: pygame.image.load(str(asset_dir / filename)).convert_alpha()
        for expression, filename in (
            ("smile", "gf_smile_transparent.png"),
            ("flutter", "gf_heart_flutter_transparent.png"),
            ("flutter_2", "gf_heart_flutter_2_transparent.png"),
        )
    }
    human_talk_expressions["mad"] = pygame.image.load(
        str(asset_dir / "yokai_human_mad.png")
    ).convert_alpha()
    yokai_bounds = yokai_sprite.get_bounding_rect(min_alpha=16)
    player_visible_height = pygame.transform.smoothscale(player_sprite, player_size).get_bounding_rect(min_alpha=16).height
    human_size = combat.sprite_size_at_height(human_sprite, player_visible_height)
    human_bottom_offset = 28 - round(72 * (yokai_sprite.get_height() - yokai_bounds.bottom) / yokai_sprite.get_height()) - 4
    transform_human = pygame.transform.smoothscale(human_sprite, human_size)
    transform_fragments = (
        make_transform_fragments(yokai_sprite, yokai_size, False),
        make_transform_fragments(yokai_sprite, yokai_size, True),
    )
    pygame.display.set_caption(combat.GAME_TITLE)
    clock = pygame.time.Clock()

    title_font = pygame.font.SysFont("malgungothic", 34, bold=True)
    heading_font = pygame.font.SysFont("malgungothic", 22, bold=True)
    body_font = pygame.font.SysFont("malgungothic", 18)
    small_font = pygame.font.SysFont("malgungothic", 13, bold=True)
    prompt_font = pygame.font.SysFont("malgungothic", 14, bold=True)

    phase = "title"
    player_name = ""
    area = "shrine_entrance"
    facing_left = False

    def facing_left_state():
        return facing_left

    player_pos = pygame.Vector2(500, 545)
    player_radius = 14
    receptionist_pos = pygame.Vector2(470, 160)
    receptionist_dialogue_index = 0
    receptionist_choice_after_dialogue = False
    receptionist_intro_completed = False
    locked_door_info_heard = False
    wish_altar_pos = pygame.Vector2(500, 200)
    wish_prayed = False
    wish_coin_found = False
    alley_left_bin_interactions = 0
    alley_left_bin_pos = pygame.Vector2(182, 325)
    alley_right_bin_pos = pygame.Vector2(832, 354)
    field_dialogue_lines = []
    field_dialogue_index = 0
    area_obstacles = {
        "shrine_entrance": combat.make_field_obstacles("shrine_entrance"),
        "shrine": combat.make_field_obstacles("shrine"),
        "wish_shrine": combat.make_field_obstacles("wish_shrine"),
        "campus": combat.make_field_obstacles(),
        "clubroom": combat.make_field_obstacles("clubroom"),
        "staffroom": combat.make_field_obstacles("staffroom"),
        "maintenance": combat.make_field_obstacles("maintenance"),
        "alley": combat.make_field_obstacles("alley"),
    }
    spirit_pos = pygame.Vector2(500, 340)
    ex_pos = pygame.Vector2(420, 195)
    spirit_awake = True
    spirit_tired = False
    spirit_defeated = False
    human_yunhwa = False
    yunhwa_transformed = False
    transform_line_index = 0
    transform_timer = 0.0
    first_meeting_index = 0
    shrine_intro_complete = False
    shrine_intro_timer = 0.0
    shrine_reveal_progress = 0.0
    shrine_omen_index = 0
    ex_revealed = False
    ex_defeated = False
    ex_defeat_dialogue_index = 0
    ex_dissolve_timer = 0.0
    ex_dissolve_duration = 2.3
    ex_dissolve_sprite = ex_oni_sprite
    ex_dissolve_particles = []
    ex_change_elapsed = 0.0
    ex_confession_index = 0
    ex_name = "서이안"
    return_to_spirit = False
    confrontation_open = False
    battle_return_outline_duration = 1.2
    battle_return_outline_timer = 0.0
    behaviors_active = False
    behaviors_found = set()
    key_fragments_found = set()
    evidence_view_id = None
    presented_evidence_ids = set()
    support_feedback = ""
    selected_support_index = None
    hand_dialogue_index = 0
    romance_index = 0
    romance_choices = []
    romance_waiting = False
    romance_response = ""
    romance_expression = "neutral"
    romance_affection = 0
    current_bgm = None
    ending_fade_elapsed = 0.0
    ending_cutscene_index = 0
    ending_cutscene_lines = [
        ("연화", "무슨 소원을 그렇게 오래 빌어?"),
        ("나", "...별거 아냐."),
        ("연화", "뭐야~ 그만 멍때리고 가자!")
    ]
    notice = ""
    notice_timer = 0.0
    result_text = ""
    frame_count = 0
    world_frame_count = 0
    creator_mode = False
    creator_damage_settings = combat.CreatorDamageSettings()
    time_ultimate = combat.TimeStopUltimate()
    clock_pos = pygame.Vector2(545, 300)
    clock_interactions = 0
    clock_desire_seen = False
    clock_pin = ""
    clock_error = ""
    creator_field_burst_active = False
    creator_field_time_stopped = False
    creator_field_burst_elapsed = 0.0
    creator_field_burst_max_radius = 0
    creator_field_spirit_facing_left = False
    creator_field_ex_facing_left = False
    paused = False
    running = True

    prologue_text = (
        "나는 대학교 1학년, 스무 살 남자다. 연애 경험은 아직 없다.\n\n"
        "요즘따라 유난히 외롭다. 여자친구가 생기면 좋겠다는 소원을 빌기 위해, "
        "나는 늦은 밤 신사를 찾아왔다."
    )
    hand_dialogue_lines = [
        ("???", "난 널 해하려 했는데..."),
        ("???", "어째서 내게 손을 건내는 거야..?"),
        ("플레이어", "너의 이야기를 듣고 싶어"),
        ("???", "알겠어"),
        ("???", "나는 이곳에 묶여 있는 원귀야. 사랑했던 전 애인이\n바람 펴놓고 오히려 적반하장하며, 내 마음과 정신을 모두 망쳤어."),
        ("???", "그래서 난 인간의 모습도 잃고, 이런 상태가 돼버렸어."),
        ("플레이어", "내가 도와줄게."),
        ("???", "고마워.. 학교 안으로 가면 그 녀석을 만날 수 있을지도 몰라."),
    ]
    receptionist_dialogue_lines = RECEPTIONIST_INTRO_LINES
    receptionist_active_lines = receptionist_dialogue_lines
    notice_board_pos = pygame.Vector2(610, 125)
    notice_board_posts = [
        ("여학생 실종사건", "최근 여학생 실종 신고가 접수되었습니다. 목격하신 분은 안내 데스크에 알려 주세요."),
        ("분리수거 안내", "캔류 분리수거 쓰레기통(푸른색)에서 깨진 철제 물건이 많이 발견되고 있습니다. 쓰레기 치우시는 분들이 다칠 위험이 있으니 그런 행동은 자제해주시기 바랍니다."),
        ("야간 안전 안내", "늦은 밤에는 혼자 다니지 말고 밝은 길로 귀가해 주세요. 수상한 상황을 발견하면 즉시 신고해 주세요."),
    ]
    key_fragment_locations = [
        {"id": "plant", "area": "clubroom", "position": pygame.Vector2(230, 185), "label": "화분", "radius": 85},
        {"id": "bin", "area": "staffroom", "position": pygame.Vector2(645, 170), "label": "쓰레기통", "radius": 90},
    ]
    investigation_locations = [
        {"area": "campus", "position": pygame.Vector2(235, 260), "label": "책상", "radius": 85,
         "description": "책상 위에는 오래된 안내 책자와 필기구가 놓여 있다."},
        {"area": "campus", "position": pygame.Vector2(742, 165), "label": "책장", "radius": 85,
         "description": "책장에는 교내 자료집과 낡은 잡지들이 꽂혀 있다."},
        {"area": "campus", "position": pygame.Vector2(615, 390), "label": "소파", "radius": 85,
         "description": "소파 틈을 살펴봤지만 먼지만 묻어 나왔다."},
        {"area": "campus", "position": pygame.Vector2(728, 480), "label": "화분", "radius": 75,
         "description": "화분 흙을 살펴봤지만 특별한 것은 보이지 않는다."},
        {"area": "clubroom", "position": pygame.Vector2(777, 175), "label": "쓰레기통", "radius": 85,
         "description": "쓰레기통 안에는 구겨진 종이와 빈 컵이 보인다."},
    ]
    for room, label, positions, description in (
        ("campus", "분리수거함", ((284, 130), (303, 130), (323, 130)),
         "분리수거함을 살펴봤지만 특별한 것은 보이지 않는다."),
        ("clubroom", "책장", ((40, 160), (945, 160), (380, 495), (480, 495), (590, 495)),
         "책장에는 오래된 책과 수업 자료가 꽂혀 있다."),
        ("clubroom", "책상", ((115, 165), (170, 165), (285, 285), (390, 285),
                            (590, 285), (690, 285), (985, 250), (985, 340)),
         "책상 위에는 수업 자료와 필기구가 놓여 있다."),
        ("staffroom", "책장", ((38, 160), (195, 160), (290, 160), (880, 160), (980, 160)),
         "책장에는 서류와 낡은 책들이 정리되어 있다."),
        ("staffroom", "책상", ((290, 260), (390, 260), (290, 310), (390, 310),
                              (590, 260), (690, 260), (590, 310), (690, 310),
                              (430, 435), (550, 435)),
         "책상에는 서류와 필기구만 놓여 있다."),
    ):
        investigation_locations.extend(
            {"area": room, "position": pygame.Vector2(position), "label": label,
             "radius": 85, "description": description}
            for position in positions
        )
    behavior_items = [
        {
            "id": "recorder",
            "name": "녹음기",
            "area": "staffroom",
            "position": pygame.Vector2(480, 345),
            "description": "남자가 여친에게 알바가 있다고 말하는 녹음 파일과 몰아붙이는 남자의 목소리가 담긴 녹음 파일이 담겨 있다. 남자의 목소리는 서이안과 동일하다. 끝에 서이안의 이름이 녹음된 것도 들린다.",
            "color": (126, 181, 194),
        },
        {
            "id": "motel_receipt",
            "name": "모텔 영수증",
            "area": "clubroom",
            "position": pygame.Vector2(748, 210),
            "description": "서이안의 카드로 결제된 2인실 모텔 영수증이다. 투숙 시간은 서이안이 알바 중이라고 말한 밤과 같다.",
            "color": (218, 183, 112),
        },
        {
            "id": "photo_strip",
            "name": "인생네컷",
            "area": "alley",
            "position": pygame.Vector2(748, 465),
            "description": "서이안과 여친이 아닌 다른 여자 동기와 찍은 인생네컷이다. 찍힌 날짜는 모텔 영수증 당일이며, 시간은 모텔 입실 바로 전이다.",
            "color": (220, 112, 99),
        },
    ]
    supporting_claims = [
        "들리는 남자 목소리는 서이안, 너라는게 확실시된 것 같네. 왜 그렇게 여친을 몰아붙였어?",
        "여친을 속이고 모텔을 간건 어떻게 봐도 바람을 폈다고 밖에 의심이 되지 않아.",
        "사진을 봤을 때 이 남자는 인상, 의상, 체격 모두 서이안 너 같은데 맞지? 이 사진이 나온 시간대도 여기 있는 영수증이랑 맞아떨어져.",
    ]
    supporting_claim_indices = {
        "recorder": 0,
        "motel_receipt": 1,
        "photo_strip": 2,
    }
    evidence_denials = {
        "recorder": "오해가 있었던 것 같네. 어쩌다가 이걸 나한테 주게 됐는지는 모르겠지만 내 여친이 오해를 해서 사소하게 싸운거야.",
        "motel_receipt": "내가 급히 혼자 투숙할 일이 생겨서 그런거야. 다른 사람이랑 갔다는 증거도 없잖아.",
        "photo_strip": "사진 속 사람이 나인지는 확실하지 않아. 찍힌 날짜나 시간만으로는 뭘 증명할 수 없잖아.",
    }
    area_names = {
        "shrine_entrance": "뭔가 으스스한 신사 입구",
        "shrine": "오래된 신사",
        "wish_shrine": "신사 뒤편 소원터",
        "campus": "로비",
        "clubroom": "강의실01",
        "staffroom": "강의실02",
        "maintenance": "비상구 계단",
        "alley": "후문 골목",
    }
    area_portals = {
        "shrine_entrance": [(pygame.Vector2(500, 115), "shrine", pygame.Vector2(500, 535), "신사")],
        "shrine": [
            (pygame.Vector2(850, 565), "campus", pygame.Vector2(135, 565), "로비"),
            (pygame.Vector2(500, 590), "shrine_entrance", pygame.Vector2(500, 185), "신사 입구"),
            (pygame.Vector2(500, 118), "wish_shrine", pygame.Vector2(500, 535), "소원터"),
        ],
        "wish_shrine": [(pygame.Vector2(500, 590), "shrine", pygame.Vector2(500, 205), "신사로 돌아가기")],
        "campus": [
            (pygame.Vector2(135, 565), "shrine", pygame.Vector2(800, 560), "신사"),
            (pygame.Vector2(870, 155),             "clubroom", pygame.Vector2(100, 555), "강의실01"),
            (pygame.Vector2(930, 510), "staffroom", pygame.Vector2(160, 380), "강의실02"),
            (pygame.Vector2(130, 155), "maintenance", pygame.Vector2(110, 240), "비상구 계단"),
            (pygame.Vector2(500, 565), "alley", pygame.Vector2(500, 150), "후문 골목"),
        ],
        "clubroom": [(pygame.Vector2(65, 565), "campus", pygame.Vector2(820, 180), "로비")],
        "staffroom": [(pygame.Vector2(55, 510), "campus", pygame.Vector2(930, 540), "로비")],
        "maintenance": [(pygame.Vector2(65, 205), "campus", pygame.Vector2(180, 180), "로비")],
        "alley": [(pygame.Vector2(500, 140), "campus", pygame.Vector2(500, 520), "로비")],
    }
    first_meeting_lines = [
        "다가오지 말라고 경고했어.",
        "더 다가온다면 심장을 멎게 해주지.",
    ]
    ex_confession_lines = [
        "용케도 알아챘구나... 그래, 전부 사실이야.",
        "이렇게 된 거... 네놈도 없애면 아무도 모를 거야.",
    ]
    ex_defeat_dialogue_lines = ["말도 안돼..", "내가...."]
    shrine_omen_lines = [
        "거기 멈춰.",
        "...누구야? 이 밤중에 신사에는 무슨 일이지?",
        "더 다가오지 마.",
    ]
    transform_lines = [
        ("나", "잠깐... 왜 그렇게 다친 거야? 상처가 너무 심하잖아."),
        ("???", "그래도 네 덕분에 한이 풀렸어...이제 편히 눈 감을 수 있을 것 같아...."),
        ("???", "정말 고마워. 이 은혜는 잊지 못할거야."),
        ("???", "..."),
        ("???", "...어?"),
    ]
    ex_first_lines = [
        (ex_name, "어, 너도 이 시간에 학교에 있었네. 비상계단은 조용해서 가끔 와."),
        ("나", "요즘 많이 바빠 보이던데."),
        (ex_name, "과제가 좀 밀려서. 별일 아니야. 너도 너무 늦게까지 돌아다니지 마."),
    ]
    ex_casual_lines = ex_first_lines
    ex_casual_index = 0
    ex_talk_count = 0
    ex_repeat_lines = [
        [(ex_name, "아직 안 갔네."), (ex_name, "난 여기에 좀 더 있으려고.")],
        [(ex_name, "나한테 더 할 말 있어?")],
    ]
    romance_scenes = [
        (
            "연화는 손바닥을 천천히 펴 보며 웃었다. \"따뜻해... 나 돌아온거야...?\"",
            [
                ("응. 이제 네가 하고 싶은 일을 하나씩 해보자.", 2, "연화는 내 말을 듣고 안도한 듯 미소 지었다.", "smile"),
                ("우선 다친 곳은 없는지 확인하자.", 1, "연화는 고개를 끄덕이며 내 곁에 섰다.", "smile"),
                ("뭐야 너 여자였어?", 0, "당연히 여자겠지!!", None),
            ],
        ),
        (
            "연화가 조금 머뭇거리다 물었다. \"나...해보고 싶은 게 있어.\"",
            [
                ("좋아. 같이 해보자!", 2, "연화는 기대하는 얼굴로 고개를 끄덕였다.", "smile"),
                ("단양 패러글라이딩?", 1, "연화가 정색한다.", "mad"),
                ("오늘은 쉬고, 내일 천천히 생각해보자.", 0, "연화는 아쉬워하면서도 내 말에 고개를 끄덕였다.", None),
            ],
        ),
        (
            "오랜만에 인간의 몸으로 돌아온 연화는 휘청거리다 넘어진다. \"앗!\"",
            [
                ("손목을 잡아준다.", 2, "연화는 내 손을 살며시 잡고 미소 지었다.", "flutter"),
                ("안아서 받아준다.", 1, "연화는 내 곁에 있으면 어디든 괜찮을 것 같다고 말했다.", "flutter_2"),
                ("피한다.", 0, "너 이러면 나 한 번 더 변해?", "mad"),
            ],
        ),
    ]

    # [AI: GitHub Copilot] 시작 - 필드 상호작용, 전투 연계 및 맵·오브젝트 렌더링 로직 초안 생성 후 수정
    def set_notice(text, duration=3.0):
        nonlocal notice, notice_timer
        notice = text
        notice_timer = duration

    def update_background_music():
        nonlocal current_bgm
        if phase in ("ending", "romance", "romance_end", "ending_fade_out",
                     "ending_fade_in", "ending_cutscene", "game_ended"):
            track = "happy_ending_bgm.mp3"
        elif phase in ("title", "name_entry", "prologue"):
            track = None
        elif area in ("shrine_entrance", "shrine", "wish_shrine"):
            track = "shirne_bgm.ogg"
        elif area in ("campus", "clubroom", "staffroom"):
            track = "campus_bgm.mp3"
        else:
            track = None
        if track == current_bgm:
            return
        if track is None:
            combat.stop_background_music()
        else:
            combat.play_background_music(track)
        current_bgm = track

    def begin_field_dialogue(lines):
        nonlocal field_dialogue_lines, field_dialogue_index, phase
        field_dialogue_lines = list(lines)
        field_dialogue_index = 0
        phase = "field_dialogue"

    def wish_choice_rect(index):
        return pygame.Rect(322, 450 + index * 44, WIDTH - 376, 36)

    def receptionist_choice_rect(index):
        return pygame.Rect(322, 450 + index * 44, WIDTH - 376, 36)

    def clock_pin_exit_rect():
        return pygame.Rect(WIDTH - 195, 568, 150, 26)

    def choose_wish(index):
        nonlocal wish_coin_found, wish_prayed
        response = wish_response_lines(index, clock_desire_seen)
        wish_coin_found = False
        wish_prayed = True
        begin_field_dialogue(response)

    def choose_receptionist_topic(index):
        nonlocal receptionist_active_lines, receptionist_dialogue_index
        nonlocal receptionist_choice_after_dialogue, locked_door_info_heard, phase
        if index == 0:
            receptionist_active_lines = RECEPTIONIST_LOCKED_DOOR_LINES
            locked_door_info_heard = True
        elif index == 1:
            receptionist_active_lines = RECEPTIONIST_CLOCK_LINES
        else:
            raise ValueError(f"Unknown receptionist topic: {index}")
        receptionist_dialogue_index = 0
        receptionist_choice_after_dialogue = False
        phase = "receptionist_talk"

    def prepare_romance_choices():
        nonlocal romance_choices
        romance_choices = list(enumerate(romance_scenes[romance_index][1]))
        random.shuffle(romance_choices)

    def choose_romance_answer(index):
        nonlocal romance_waiting, romance_response, romance_expression, romance_affection
        if romance_waiting or index >= len(romance_choices):
            return
        _, (_, affection, response, expression) = romance_choices[index]
        romance_affection += affection
        romance_response = response
        if expression is not None:
            romance_expression = expression
        romance_waiting = True

    def unlock_creator_progress():
        nonlocal behaviors_active, confrontation_open
        behaviors_found.update(item["id"] for item in behavior_items)
        key_fragments_found.update(item["id"] for item in key_fragment_locations)
        behaviors_active = False
        confrontation_open = True
        ex_pos.update(420, 195)

    def collect_behavior(index):
        nonlocal behaviors_active, confrontation_open, phase, evidence_view_id
        if index >= len(behavior_items):
            return
        behavior = behavior_items[index]
        if behavior["id"] in behaviors_found:
            return
        behaviors_found.add(behavior["id"])
        play_effect("item")
        evidence_view_id = behavior["id"]
        phase = "evidence_view"
        if len(behaviors_found) == len(behavior_items):
            behaviors_active = False
            confrontation_open = True
            ex_pos.update(420, 195)

    def nearby_behavior_index():
        if not behaviors_active:
            return None
        nearby = [
            index for index, behavior in enumerate(behavior_items)
            if behavior["area"] == area and behavior["id"] not in behaviors_found
            and player_pos.distance_to(behavior["position"]) < 90
        ]
        return min(nearby, key=lambda index: player_pos.distance_to(behavior_items[index]["position"]), default=None)

    def nearby_investigation():
        nearby = [
            location for location in key_fragment_locations + investigation_locations
            if location["area"] == area and player_pos.distance_to(location["position"]) < location["radius"]
        ]
        return min(nearby, key=lambda location: player_pos.distance_to(location["position"]), default=None)

    def interact_with_field():
        nonlocal area, player_pos, phase, hand_dialogue_index
        nonlocal human_yunhwa, return_to_spirit, transform_line_index
        nonlocal shrine_intro_timer, shrine_omen_index
        nonlocal wish_prayed, wish_coin_found, alley_left_bin_interactions
        nonlocal receptionist_dialogue_index, receptionist_active_lines
        nonlocal receptionist_choice_after_dialogue
        nonlocal ex_casual_index, ex_casual_lines, ex_talk_count
        nonlocal clock_interactions, clock_desire_seen
        if area == "alley":
            if player_pos.distance_to(alley_left_bin_pos) < 112:
                had_coin = wish_coin_found
                line, alley_left_bin_interactions, wish_coin_found = inspect_left_alley_bin(
                    alley_left_bin_interactions, wish_coin_found,
                )
                if wish_coin_found and not had_coin:
                    play_effect("item")
                begin_field_dialogue([line])
                return
            if player_pos.distance_to(alley_right_bin_pos) < 112:
                begin_field_dialogue(["쓰레기통 안에는 아무것도 없는 것 같다."])
                return

        behavior_index = nearby_behavior_index()
        if behavior_index is not None:
            collect_behavior(behavior_index)
            return

        if area == "maintenance" and player_pos.distance_to(notice_board_pos) < 100:
            phase = "notice_board"
            return

        if area == "campus" and player_pos.distance_to(clock_pos) < 80:
            if time_ultimate.unlocked:
                set_notice("시계에서 받은 시간 정지 능력을 사용할 수 있다.", 3.5)
            else:
                clock_interactions = min(len(CLOCK_INTERACTION_LINES), clock_interactions + 1)
                if clock_interactions == 3:
                    clock_desire_seen = True
                phase = "clock_dialogue"
            return

        location = nearby_investigation()
        if location is not None and "id" in location:
            if location["id"] in key_fragments_found:
                set_notice(f"{location['label']}을 다시 살펴봤지만 더는 아무것도 없다.", 3.5)
            else:
                key_fragments_found.add(location["id"])
                play_effect("item")
                set_notice(f"{location['label']}에서 깨진 열쇠 조각을 찾았다! ({len(key_fragments_found)}/2)", 4.5)
            return

        if area == "campus" and player_pos.distance_to(receptionist_pos) < 110:
            receptionist_dialogue_index = 0
            all_key_fragments_found = all(
                item["id"] in key_fragments_found for item in key_fragment_locations
            )
            if all_key_fragments_found:
                receptionist_active_lines = receptionist_all_fragments_followup(
                    locked_door_info_heard
                )
                receptionist_choice_after_dialogue = False
            elif "plant" in key_fragments_found:
                receptionist_active_lines = receptionist_fragment_followup(locked_door_info_heard)
                receptionist_choice_after_dialogue = False
            elif receptionist_should_skip_intro(
                receptionist_intro_completed, key_fragments_found
            ):
                phase = "receptionist_choice"
                return
            else:
                receptionist_active_lines = receptionist_dialogue_lines
                receptionist_choice_after_dialogue = True
            phase = "receptionist_talk"
            return

        if area == "wish_shrine" and player_pos.distance_to(wish_altar_pos) < 105:
            if wish_prayed:
                begin_field_dialogue(["이미 동전을 바쳐 소원을 빌었다."])
            elif not wish_coin_found:
                begin_field_dialogue(["소원을 빌 동전이 없다.."])
            else:
                phase = "wish_choice"
            return

        if area == "shrine" and human_yunhwa and player_pos.distance_to(spirit_pos) < 112:
            if yunhwa_transformed:
                phase = "ending"
            else:
                transform_line_index = 0
                phase = "transform_talk"
            return

        if (area == "shrine" and spirit_awake and shrine_intro_complete
            and shrine_reveal_progress >= 1.0 and player_pos.distance_to(spirit_pos) < 112):
            if spirit_tired:
                hand_dialogue_index = 0
                phase = "hand_dialogue"
            elif shrine_intro_complete:
                begin_first_meeting()
            return

        if (area == "maintenance" and not ex_revealed and not confrontation_open
                and player_pos.distance_to(ex_pos) < 110):
            ex_casual_index = 0
            if ex_talk_count == 0:
                ex_casual_lines = ex_first_lines
            else:
                ex_casual_lines = ex_repeat_lines[ex_talk_count - 1] if ex_talk_count <= len(ex_repeat_lines) else [(ex_name, "...")]
            ex_talk_count += 1
            phase = "ex_casual"
            return

        if (area == "maintenance" and confrontation_open and not ex_revealed
                and player_pos.distance_to(ex_pos) < 110):
            presented_evidence_ids.clear()
            phase = "evidence_select"
            return

        if area == "maintenance" and ex_revealed and not ex_defeated and player_pos.distance_to(ex_pos) < 120:
            begin_ex_confrontation()
            return

        nearby_portals = [portal for portal in area_portals[area] if player_pos.distance_to(portal[0]) < 82]
        if nearby_portals:
            _, target_area, spawn_position, _ = min(
                nearby_portals,
                key=lambda portal: player_pos.distance_to(portal[0]),
            )
            if target_area == "campus" and area == "shrine" and spirit_awake:
                if not shrine_intro_complete:
                    phase = "quiet_ending"
                else:
                    set_notice("???와의 만남을 마치기 전에는 신사를 떠날 수 없다.", 3.0)
                return
            if (area == "campus" and target_area == "alley" and not creator_mode
                    and len(key_fragments_found) < len(key_fragment_locations)):
                set_notice(f"후문 골목이 잠겨 있다. 깨진 열쇠 두 조각이 필요하다. ({len(key_fragments_found)}/2)", 4.5)
                return
            unlocked_alley = area == "campus" and target_area == "alley"
            area = target_area
            player_pos.update(spawn_position)
            if target_area == "campus" and spirit_defeated:
                phase = "retired"
            elif target_area == "shrine" and return_to_spirit:
                human_yunhwa = True
                return_to_spirit = False
                set_notice("요괴 소녀가 신사에서 기다리고 있다.", 3.0)
            else:
                if target_area == "shrine" and spirit_awake and not shrine_intro_complete:
                    shrine_intro_timer = 0.0
                    shrine_omen_index = 0
                if unlocked_alley:
                    if creator_mode and len(key_fragments_found) < len(key_fragment_locations):
                        set_notice("제작자 모드로 잠긴 문을 통과했다.", 3.5)
                    else:
                        set_notice("깨진 열쇠 두 조각을 맞춰 후문 골목 문을 열었다.", 3.5)
                else:
                    set_notice(f"{area_names[target_area]}에 들어왔다.", 2.5)
            return

        if location is not None:
            set_notice(location["description"], 4.0)

    def begin_ex_confrontation():
        nonlocal phase, spirit_awake, spirit_tired, ex_revealed, ex_dissolve_timer, running
        nonlocal ex_dissolve_sprite, ex_dissolve_particles, ex_defeat_dialogue_index
        nonlocal battle_return_outline_timer, current_bgm
        result = combat.main(
            embedded=True,
            start_in_battle=True,
            mode="oni",
            opponent_name=ex_name,
            arena="maintenance",
            player_start=player_pos,
            enemy_start=ex_pos,
            creator_mode=creator_mode,
            creator_damage_settings=creator_damage_settings,
            time_ultimate=time_ultimate,
        )
        current_bgm = None
        pygame.display.set_caption(f"대치 | {combat.GAME_TITLE}")
        if isinstance(result, tuple) and result and result[0] == "victory":
            _, player_location, ex_location = result
            player_pos.update(player_location)
            ex_pos.update(ex_location)
            result = "victory"
        if result in ("victory", "defeat"):
            battle_return_outline_timer = battle_return_outline_duration
        if result == "victory":
            spirit_awake = False
            spirit_tired = False
            ex_revealed = True
            ex_defeat_dialogue_index = 0
            ex_dissolve_timer = 0.0
            ex_dissolve_sprite = pygame.transform.flip(ex_oni_sprite, True, False) if player_pos.x < ex_pos.x else ex_oni_sprite.copy()
            ex_dissolve_sprite.fill((255, 190, 190, 255), special_flags=pygame.BLEND_RGBA_MULT)
            ex_dissolve_particles = make_oni_dissolve_particles(ex_dissolve_sprite)
            phase = "ex_defeat_dialogue"
        elif result == "defeat":
            phase = "field"
            set_notice("서이안에게 다가가 다시 대치하자.", 4.0)
        elif result == "quit":
            running = False

    def ex_facing_left():
        return player_pos.x < ex_pos.x if confrontation_open or ex_revealed else True

    def draw_ex(position, facing_left=False):
        if phase == "ex_dissolve":
            draw_oni_dissolve(screen, ex_dissolve_sprite, ex_dissolve_particles, position,
                              combat.ONI_BOTTOM_OFFSET, ex_dissolve_timer / ex_dissolve_duration)
            return
        elif phase == "ex_change":
            index = min(int(ex_change_elapsed / ex_change_frame_duration), len(ex_change_sprites) - 1)
            image = ex_change_sprites[index]
            sprite = pygame.transform.flip(image, True, False) if facing_left else image
            bottom_offset = combat.ONI_BOTTOM_OFFSET
            if index == len(ex_change_sprites) - 1:
                # Align the final transformation frame's feet with the Oni sprite.
                position = position + pygame.Vector2(-1 if facing_left else 1, -1)
        elif phase == "ex_defeat_dialogue":
            sprite = ex_dissolve_sprite
            bottom_offset = combat.ONI_BOTTOM_OFFSET
        elif phase == "ex_oni_dialogue":
            sprite = pygame.transform.flip(ex_oni_sprite, True, False) if facing_left else ex_oni_sprite
            bottom_offset = combat.ONI_BOTTOM_OFFSET
        else:
            sprite = pygame.transform.flip(ex_stand_sprite, True, False) if facing_left else ex_stand_sprite
            bottom_offset = 26
        if area == "maintenance":
            combat.draw_window_shadow(screen, sprite, (round(position.x), round(position.y + bottom_offset)), sprite.get_alpha())
        screen.blit(sprite, sprite.get_rect(midbottom=(round(position.x), round(position.y + bottom_offset))))

    def draw_location_map():
        if area in field_backgrounds:
            combat.draw_field_map(screen, area_obstacles[area], area, background=field_backgrounds[area])
            return
        screen.fill((37, 45, 40))

    def begin_first_meeting():
        nonlocal phase, first_meeting_index
        first_meeting_index = 0
        phase = "first_meeting"

    def start_spirit_battle():
        nonlocal phase, spirit_awake, spirit_tired, spirit_defeated, hand_dialogue_index, running
        nonlocal battle_return_outline_timer, current_bgm
        result = combat.main(
            embedded=True,
            start_in_battle=True,
            mode="yokai",
            opponent_name="???",
            arena="shrine",
            player_start=player_pos,
            enemy_start=spirit_pos,
            creator_mode=creator_mode,
            creator_damage_settings=creator_damage_settings,
            time_ultimate=time_ultimate,
        )
        current_bgm = None
        pygame.display.set_caption(combat.GAME_TITLE)
        if isinstance(result, tuple) and result and result[0] == "wall":
            _, player_location, spirit_location = result
            player_pos.update(player_location)
            spirit_pos.update(spirit_location)
            result = "wall"
        if result in ("wall", "retired", "defeat"):
            battle_return_outline_timer = battle_return_outline_duration
        if result == "quit":
            running = False
        elif result == "wall":
            spirit_tired = True
            hand_dialogue_index = 0
            phase = "hand_dialogue"
        elif result == "retired":
            spirit_awake = False
            spirit_tired = False
            spirit_defeated = True
            phase = "retired"
        elif result == "defeat":
            phase = "field"
            set_notice("탄막에 쓰러졌다. 요괴 소녀에게 다시 다가가면 전투가 시작된다.", 4.0)

    def draw_battle_return_outline():
        if battle_return_outline_timer <= 0:
            return
        alpha = round(255 * battle_return_outline_timer / battle_return_outline_duration)
        outline = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        outline_color = (*RED, alpha)
        for obstacle in area_obstacles[area]:
            pygame.draw.rect(outline, outline_color, obstacle.inflate(4, 4), 2, border_radius=4)

        player_rect = pygame.Rect(round(player_pos.x - 28), round(player_pos.y - 47), 56, 70)
        pygame.draw.rect(outline, outline_color, player_rect, 2, border_radius=4)
        if area == "shrine" and (spirit_awake or human_yunhwa):
            spirit_size = human_size if yunhwa_transformed else yokai_size
            spirit_bottom_offset = human_bottom_offset if yunhwa_transformed else 28
            spirit_rect = pygame.Rect(
                round(spirit_pos.x - spirit_size[0] / 2),
                round(spirit_pos.y + spirit_bottom_offset - spirit_size[1]),
                spirit_size[0],
                spirit_size[1],
            )
            pygame.draw.rect(outline, outline_color, spirit_rect, 2, border_radius=4)
            for layout in combat.SHRINE_GATE_BEAM_LAYOUT:
                gate_rect = pygame.Rect(*layout)
                pygame.draw.rect(outline, outline_color, gate_rect, 2)
        elif area == "maintenance" and ex_revealed and not ex_defeated:
            ex_rect = pygame.Rect(round(ex_pos.x - 28), round(ex_pos.y - 26), 56, 52)
            pygame.draw.rect(outline, outline_color, ex_rect, 2, border_radius=4)
        screen.blit(outline, (0, 0))

    def draw_field(player_is_moving=False, facing_left=None):
        if facing_left is None:
            facing_left = facing_left_state()
        draw_location_map()
        if area == "maintenance":
            if phase == "ex_change":
                burst_start = ex_change_frame_duration * (len(ex_change_sprites) - 2)
                burst_end = burst_start + ex_change_burst_duration
                if burst_start <= ex_change_elapsed < burst_end:
                    progress = combat.clamp((ex_change_elapsed - burst_start) / ex_change_burst_duration, 0, 1)
                    draw_stair_window_red_light(screen, progress, stair_reflected_light)
        if phase in ("ex_defeat_dialogue", "ex_dissolve"):
            draw_oni_return_background(screen, ex_dissolve_timer / ex_dissolve_duration)
        interaction_prompts = []
        if area == "campus":
            if phase == "receptionist_talk":
                receptionist_sprite = receptionist_sprites[2]
            else:
                receptionist_sprite = receptionist_sprites[1] if world_frame_count % (FPS * 8) >= FPS * 6 else receptionist_sprites[0]
            receptionist_rect = receptionist_sprite.get_rect(midbottom=(round(receptionist_pos.x), round(receptionist_pos.y + 25)))
            screen.blit(receptionist_sprite, receptionist_rect)
            screen.blit(*receptionist_computer)
            desk_rect = pygame.Rect(receptionist_rect.left, 160, receptionist_rect.width, receptionist_rect.bottom - 160)
            screen.blit(field_backgrounds["campus"], desk_rect.topleft, desk_rect)
        reveal_fade = 1.0 - shrine_reveal_progress if shrine_intro_complete else 1.0
        if area == "shrine" and spirit_awake and reveal_fade > 0:
            gloom = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            gloom_alpha = round((30 + 18 * (1 + math.sin(shrine_intro_timer * 2.2))) * reveal_fade)
            gloom.fill((4, 9, 12, gloom_alpha))
            screen.blit(gloom, (0, 0))
            fog = pygame.Surface((WIDTH // 4, HEIGHT // 4), pygame.SRCALPHA)
            for index in range(12):
                fog_x = (index * 83 + round(math.sin(shrine_intro_timer * 0.45 + index) * 38)) % fog.get_width()
                fog_y = (index * 47 + (index % 3) * 19) % fog.get_height()
                fog_width = 88 + (index % 4) * 24
                fog_height = 22 + (index % 3) * 12
                alpha = round((34 + (index % 4) * 7) * reveal_fade)
                pygame.draw.ellipse(fog, (137, 151, 145, alpha), (fog_x - fog_width // 2, fog_y - fog_height // 2, fog_width, fog_height))
            screen.blit(pygame.transform.smoothscale(fog, (WIDTH, HEIGHT)), (0, 0))
        pygame.draw.rect(screen, INK, (0, 0, WIDTH, 72))
        draw_text(screen, small_font, "LOVE EXORCISM   /   러브 엑소시즘", MUTED, (30, 14))
        draw_text(screen, heading_font, area_names[area], PAPER, (30, 31))
        draw_text(screen, small_font, "WASD / 방향키 이동   ·   E 조사 / 상호작용", MUTED, (WIDTH - 345, 31))
        if creator_mode:
            draw_text(screen, small_font, "제작자 모드 [N]", GOLD, (WIDTH - 116, 14))

        near_clock = area == "campus" and player_pos.distance_to(clock_pos) < 80
        if area == "campus" and phase == "field" and not near_clock and player_pos.distance_to(receptionist_pos) < 110:
            interaction_prompts.append(("안내원과 대화", (receptionist_pos.x, receptionist_pos.y - 65)))

        if phase == "field":
            if near_clock:
                interaction_prompts.append(("시계 조사", (clock_pos.x, clock_pos.y - 55)))
            if area == "alley":
                if player_pos.distance_to(alley_left_bin_pos) < 112:
                    interaction_prompts.append(("큰 쓰레기통 조사", (alley_left_bin_pos.x, alley_left_bin_pos.y - 92)))
                if player_pos.distance_to(alley_right_bin_pos) < 112:
                    interaction_prompts.append(("큰 쓰레기통 조사", (alley_right_bin_pos.x, alley_right_bin_pos.y - 92)))
            if area == "maintenance" and player_pos.distance_to(notice_board_pos) < 100:
                interaction_prompts.append(("게시판 조사", (notice_board_pos.x, notice_board_pos.y + 25)))
            investigation = nearby_investigation()
            if (investigation is not None and not near_clock and nearby_behavior_index() is None
                    and ("id" in investigation or (
                        not (area == "campus" and player_pos.distance_to(receptionist_pos) < 110)
                        and not any(player_pos.distance_to(portal[0]) < 82 for portal in area_portals[area])
                    ))):
                position = investigation["position"]
                interaction_prompts.append(("조사하기", (position.x, position.y - 30)))

        if area == "shrine" and spirit_awake and shrine_intro_complete:
            spirit_image = yokai_sprite
            if shrine_reveal_progress < 1.0:
                spirit_image = yokai_sprite.copy()
                spirit_image.set_alpha(round(255 * shrine_reveal_progress))
            spirit_facing_left = creator_field_spirit_facing_left if creator_field_burst_active or creator_field_time_stopped else player_pos.x < spirit_pos.x
            combat.draw_character_sprite(screen, spirit_image, spirit_pos, yokai_size, bottom_offset=28, flip_x=spirit_facing_left)
            spirit_label = "???"
            if shrine_reveal_progress >= 1.0:
                draw_centered(screen, small_font, spirit_label, PAPER, (spirit_pos.x, spirit_pos.y + 47))
            if shrine_reveal_progress >= 1.0 and spirit_tired and player_pos.distance_to(spirit_pos) < 112:
                interaction_prompts.append(("???와 대화", (spirit_pos.x, spirit_pos.y - 66)))
        if area == "shrine" and human_yunhwa:
            if phase == "transform_glow":
                tint = transform_timer / 1.6 if transform_timer < 1.6 else max(0.0, 1 - (transform_timer - 1.6) / 1.6)
                halo = pygame.Surface((240, 240), pygame.SRCALPHA)
                for radius in range(110, 10, -10):
                    pygame.draw.circle(halo, (255, 240, 90, int(90 * tint * (1 - radius / 120))), (120, 120), radius)
                screen.blit(halo, (spirit_pos.x - 120, spirit_pos.y - 8 - 120))
            else:
                tint = 0.0
            flip_spirit = creator_field_spirit_facing_left if creator_field_burst_active or creator_field_time_stopped else player_pos.x < spirit_pos.x
            if phase == "transform_glow" and transform_timer >= 1.6:
                human_image = pygame.transform.flip(transform_human, True, False) if flip_spirit else transform_human
                draw_transform_burst(
                    screen, spirit_pos, yokai_size, human_image, human_bottom_offset,
                    transform_fragments[flip_spirit], (transform_timer - 2.05) / 1.0,
                )
            else:
                body = human_sprite if yunhwa_transformed else yokai_sprite
                body_size = human_size if yunhwa_transformed else yokai_size
                if tint > 0:
                    body = body.copy()
                    body.fill((int(255 * tint), int(235 * tint), int(90 * tint), 0), special_flags=pygame.BLEND_RGB_ADD)
                combat.draw_character_sprite(screen, body, spirit_pos, body_size, bottom_offset=human_bottom_offset if yunhwa_transformed else 28, flip_x=flip_spirit)
            if phase != "transform_glow":
                draw_centered(screen, small_font, "연화" if yunhwa_transformed else "???", PAPER, (spirit_pos.x, spirit_pos.y + 47))
                if player_pos.distance_to(spirit_pos) < 112:
                    label = "연화와 대화" if yunhwa_transformed else "???와 대화"
                    interaction_prompts.append((label, (spirit_pos.x, spirit_pos.y - 66)))

        if area in ("campus", "alley", "clubroom", "staffroom") and behaviors_active:
            for behavior in behavior_items:
                if behavior["area"] != area or behavior["id"] in behaviors_found:
                    continue
                position = behavior["position"]
                marker = (int(position.x), int(position.y))
                icon = evidence_sprites[behavior["id"]]
                bob = round(math.sin(world_frame_count * 0.08 + marker[0]) * 3)
                pygame.draw.ellipse(screen, (20, 24, 26), (marker[0] - 16, marker[1] + 14, 32, 8))
                screen.blit(icon, icon.get_rect(center=(marker[0], marker[1] + bob)))
                draw_centered(screen, small_font, behavior["name"], PAPER, (marker[0], marker[1] + 32))
                if player_pos.distance_to(position) < 90:
                    interaction_prompts.append(("기록 수집", (marker[0], marker[1] - 30)))
            draw_text(screen, small_font, f"행적 {len(behaviors_found)} / {len(behavior_items)}", GOLD, (WIDTH - 150, 88))

        if area == "maintenance" and not ex_defeated:
            facing_left_ex = creator_field_ex_facing_left if creator_field_burst_active or creator_field_time_stopped else ex_facing_left()
            draw_ex(ex_pos, facing_left=facing_left_ex)
            if phase != "ex_dissolve":
                draw_centered(screen, small_font, ex_name, PAPER, (ex_pos.x, ex_pos.y + 46))
            if phase == "field" and player_pos.distance_to(ex_pos) < 110:
                if ex_revealed:
                    interaction_prompts.append(("대치한다", (ex_pos.x, ex_pos.y - 66)))
                elif not ex_revealed:
                    prompt = "증거품 제시" if confrontation_open else "말을 건다"
                    interaction_prompts.append((prompt, (ex_pos.x, ex_pos.y - 48)))

        if area == "maintenance":
            shadow_source = player_run_sprites[(frame_count // 8) % len(player_run_sprites)] if player_is_moving else player_sprite
            shadow_source = pygame.transform.smoothscale(shadow_source, player_size)
            if facing_left:
                shadow_source = pygame.transform.flip(shadow_source, True, False)
            combat.draw_window_shadow(screen, shadow_source, (round(player_pos.x), round(player_pos.y + 23)))
        if player_is_moving:
            run_frame = (frame_count // 8) % len(player_run_sprites)
            combat.draw_character_sprite(screen, player_run_sprites[run_frame],             player_pos, player_size, bottom_offset=23, flip_x=facing_left)
        else:
            combat.draw_character_sprite(screen, player_sprite, player_pos, player_size, bottom_offset=23, flip_x=facing_left)
        if area in gate_roofs:
            combat.draw_player_foreground(screen, gate_roofs[area], player_pos)
        if area == "shrine":
            combat.draw_player_foreground(screen, shrine_blossoms, player_pos)
        elif area == "wish_shrine" and player_pos.y + 23 <= 232:
            combat.draw_player_foreground(screen, wish_altar_foreground, player_pos)
        elif area == "campus":
            combat.draw_campus_foregrounds(screen, campus_foregrounds, player_pos)
            for panel in campus_glass_panels:
                if player_pos.y + 23 <= panel[1].bottom - 5:
                    combat.draw_player_foreground(screen, panel, player_pos)
        elif area == "clubroom":
            for panel in clubroom_glass_panels:
                if player_pos.y + 23 <= panel[1].bottom - 5:
                    combat.draw_player_foreground(screen, panel, player_pos)
        elif area == "staffroom":
            combat.draw_campus_foregrounds(screen, staffroom_chairs, player_pos)
        elif area == "maintenance":
            combat.draw_stair_rail_foregrounds(screen, stair_rail_foregrounds, player_pos)
        draw_centered(screen, small_font, player_name or "플레이어", PAPER, (player_pos.x, player_pos.y - 45))
        draw_battle_return_outline()
        pygame.draw.rect(screen, (18, 23, 24), (24, HEIGHT - 50, WIDTH - 48, 28), border_radius=3)
        field_hint = (
            "전남친의 행적을 찾아 E로 모으자." if behaviors_active
            else "비상구 계단에서 증거품과 뒷받침 근거를 제시하자." if confrontation_open and not ex_revealed
            else "제단 앞에서 E로 소원을 빌자." if area == "wish_shrine" and not wish_prayed
            else "소원을 빌었다. 신사로 돌아갈 수 있다." if area == "wish_shrine" and wish_prayed
            else             "요괴 소녀가 기다리고 있다. 가까이 가서 말을 걸자." if area == "shrine" and human_yunhwa
                        else "신사 안쪽에서 요괴 소녀를 찾아보자." if area == "shrine" and return_to_spirit
            else "로비 출입구를 통해 신사로 돌아가자." if return_to_spirit
            else "출입구 표식을 찾아 다른 장소로 이동하자."
        )
        if creator_mode:
            draw_text(screen, small_font, "제작자 모드", GOLD, (36, HEIGHT - 44))
        else:
            draw_text(screen, small_font, notice or field_hint, PAPER if notice else MUTED, (36, HEIGHT - 44))

        for portal_position, target_area, _, portal_label in area_portals[area]:
            marker = (int(portal_position.x), int(portal_position.y))
            locked = (
                not creator_mode and area == "campus" and target_area == "alley"
                and len(key_fragments_found) < len(key_fragment_locations)
            )
            pygame.draw.rect(screen, (194, 187, 155), (marker[0] - 16, marker[1] - 25, 32, 50), 2)
            label_y = marker[1] + 38
            if label_y > HEIGHT - 80:
                label_y = HEIGHT - 12
            draw_centered(screen, small_font, f"{portal_label} (잠김)" if locked else portal_label, PAPER, (marker[0], label_y))
            if player_pos.distance_to(portal_position) < 82:
                label = "잠긴 문 확인" if locked else "이동"
                interaction_prompts.append((label, (marker[0], marker[1] - 34)))
        if area == "wish_shrine" and player_pos.distance_to(wish_altar_pos) < 105:
            interaction_prompts.append(("소원 빌기", (wish_altar_pos.x, wish_altar_pos.y - 32)))
        if not (creator_field_burst_active or creator_field_time_stopped):
            for label, position in interaction_prompts:
                draw_interaction_prompt(screen, prompt_font, label, position)
    # [AI] 끝

    def draw_yokai_portrait():
        if yunhwa_transformed:
            combat.draw_character_sprite(screen, human_talk_sprite, (160, HEIGHT - 24), human_talk_size)
            return
        combat.draw_character_sprite(screen, yokai_talk_sprite, (160, HEIGHT - 24), yokai_talk_size)

    def draw_ex_portrait():
        count = len(presented_evidence_ids)
        portrait = ex_talk_sprite if count < 2 else ex_mad_sprites[min(count - 2, len(ex_mad_sprites) - 1)]
        combat.draw_character_sprite(screen, portrait, (160, HEIGHT - 24), portrait.get_size())

    def draw_evidence_view():
        draw_field()
        behavior = next(item for item in behavior_items if item["id"] == evidence_view_id)
        portrait = evidence_portraits[evidence_view_id]
        screen.blit(portrait, portrait.get_rect(midbottom=(160, HEIGHT - 40)))
        pygame.draw.rect(screen, (15, 20, 22), (300, 390, WIDTH - 332, 218), border_radius=5)
        pygame.draw.rect(screen, (93, 52, 61), (300, 390, WIDTH - 332, 218), 1, border_radius=5)
        draw_text(screen, small_font, f"증거품 | {behavior['name']}", GOLD, (322, 412))
        draw_wrapped(screen, body_font, behavior["description"], PAPER, pygame.Rect(322, 454, WIDTH - 376, 100))
        draw_text(screen, small_font, "Enter  계속", MUTED, (322, 572))

    def draw_evidence_selection():
        draw_field()
        draw_ex_portrait()
        panel = pygame.Rect(300, 370, WIDTH - 332, 250)
        pygame.draw.rect(screen, (16, 20, 23), panel, border_radius=5)
        pygame.draw.rect(screen, (125, 68, 61), panel, 1, border_radius=5)
        draw_text(screen, small_font, f"증거 제시 | {ex_name}", GOLD, (panel.x + 22, panel.y + 18))
        draw_text(screen, body_font, "어떤 증거품을 보여줄까?", PAPER, (panel.x + 22, panel.y + 52))
        for index, behavior in enumerate(behavior_items):
            presented = behavior["id"] in presented_evidence_ids
            color = MUTED if presented else INTERACTION_COLOR
            draw_text(screen, body_font, f"{index + 1}  {behavior['name']}", color, (panel.x + 24, panel.y + 94 + index * 36))
            if presented:
                draw_text(screen, small_font, "제시 완료", MUTED, (panel.right - 100, panel.y + 102 + index * 36))
        draw_text(screen, small_font, "1~3  증거품 선택", GOLD, (panel.x + 22, panel.bottom - 26))

    def draw_evidence_presentation():
        draw_field()
        behavior = next(item for item in behavior_items if item["id"] == evidence_view_id)
        portrait = evidence_portraits[evidence_view_id]
        screen.blit(portrait, portrait.get_rect(midbottom=(160, HEIGHT - 40)))
        panel = pygame.Rect(300, 390, WIDTH - 332, 218)
        pygame.draw.rect(screen, (16, 20, 23), panel, border_radius=5)
        pygame.draw.rect(screen, (125, 68, 61), panel, 1, border_radius=5)
        draw_text(screen, small_font, f"제시한 증거품 | {behavior['name']}", GOLD, (panel.x + 22, panel.y + 22))
        draw_wrapped(screen, body_font, behavior["description"], PAPER, pygame.Rect(panel.x + 22, panel.y + 64, panel.width - 44, 100))
        draw_text(screen, small_font, "Enter  뒷받침 근거 선택", MUTED, (panel.x + 22, panel.bottom - 30))

    def draw_support_selection():
        draw_field()
        behavior = next(item for item in behavior_items if item["id"] == evidence_view_id)
        draw_ex_portrait()
        panel = pygame.Rect(300, 370, WIDTH - 332, 250)
        pygame.draw.rect(screen, (16, 20, 23), panel, border_radius=5)
        pygame.draw.rect(screen, (125, 68, 61), panel, 1, border_radius=5)
        draw_text(screen, small_font, f"뒷받침 근거 | {behavior['name']}", GOLD, (panel.x + 22, panel.y + 18))
        draw_text(screen, body_font, "어떤 사실이 이 증거를 뒷받침할까?", PAPER, (panel.x + 22, panel.y + 50))
        for index, claim in enumerate(supporting_claims):
            y = panel.y + 88 + index * 44
            draw_text(screen, small_font, str(index + 1), GOLD, (panel.x + 22, y + 3))
            draw_wrapped(
                screen, body_font, claim, PAPER,
                pygame.Rect(panel.x + 48, y, panel.width - 70, 42), line_gap=0,
            )
        if support_feedback:
            draw_text(screen, small_font, support_feedback, RED, (panel.x + 22, panel.bottom - 28))
        else:
            draw_text(screen, small_font, "1~3  근거 선택", MUTED, (panel.x + 22, panel.bottom - 28))

    def draw_support_claim():
        draw_field()
        draw_ex_portrait()
        panel = pygame.Rect(300, 390, WIDTH - 332, 218)
        pygame.draw.rect(screen, (16, 20, 23), panel, border_radius=5)
        pygame.draw.rect(screen, (125, 68, 61), panel, 1, border_radius=5)
        draw_text(screen, small_font, f"{player_name} | 근거를 말한다", GOLD, (panel.x + 22, panel.y + 16))
        claim = supporting_claims[supporting_claim_indices[evidence_view_id]]
        draw_wrapped(
            screen, body_font, claim, PAPER,
            pygame.Rect(panel.x + 22, panel.y + 50, panel.width - 44, 118),
        )
        draw_text(screen, small_font, "Enter  계속", MUTED, (panel.x + 22, panel.bottom - 26))

    def draw_evidence_response():
        draw_field()
        draw_ex_portrait()
        panel = pygame.Rect(300, 390, WIDTH - 332, 218)
        pygame.draw.rect(screen, (16, 20, 23), panel, border_radius=5)
        pygame.draw.rect(screen, (125, 68, 61), panel, 1, border_radius=5)
        draw_text(screen, small_font, ex_name, (221, 110, 100), (panel.x + 22, panel.y + 16))
        draw_wrapped(
            screen, body_font, evidence_denials[evidence_view_id], PAPER,
            pygame.Rect(panel.x + 22, panel.y + 50, panel.width - 44, 118),
        )
        draw_text(screen, small_font, "Enter  계속", MUTED, (panel.x + 22, panel.bottom - 26))

    def draw_transform_talk():
        draw_field()
        draw_yokai_portrait()
        pygame.draw.rect(screen, (15, 20, 22), (300, 390, WIDTH - 332, 218), border_radius=5)
        pygame.draw.rect(screen, (93, 52, 61), (300, 390, WIDTH - 332, 218), 1, border_radius=5)
        speaker, line = transform_lines[transform_line_index]
        draw_text(
            screen, small_font, player_name if speaker == "나" else speaker,
            GOLD if speaker == "나" else (225, 125, 144), (322, 412),
        )
        draw_wrapped(screen, body_font, line, PAPER, pygame.Rect(322, 454, WIDTH - 376, 72))
        draw_text(screen, small_font, "Enter  다음", MUTED, (322, 572))

    def draw_hand_dialogue():
        draw_field()
        draw_yokai_portrait()
        pygame.draw.rect(screen, (15, 20, 22), (300, 390, WIDTH - 332, 218), border_radius=5)
        pygame.draw.rect(screen, (93, 52, 61), (300, 390, WIDTH - 332, 218), 1, border_radius=5)
        speaker, line = hand_dialogue_lines[hand_dialogue_index]
        speaker_color = (225, 125, 144) if speaker == "???" else GOLD
        draw_text(screen, small_font, player_name if speaker == "플레이어" else speaker, speaker_color, (322, 412))
        y = 454
        for paragraph in line.split("\n"):
            y = draw_wrapped(screen, body_font, paragraph, PAPER, pygame.Rect(322, y, WIDTH - 376, 72))
        draw_text(screen, small_font, "Enter  다음", MUTED, (322, 572))

    def draw_first_meeting_panel():
        draw_field()
        draw_yokai_portrait()
        pygame.draw.rect(screen, (15, 20, 22), (300, 390, WIDTH - 332, 218), border_radius=5)
        pygame.draw.rect(screen, RED_DARK, (300, 390, WIDTH - 332, 218), 1, border_radius=5)
        draw_text(screen, small_font, "???", (225, 125, 144), (322, 412))
        draw_wrapped(screen, body_font, first_meeting_lines[first_meeting_index], PAPER, pygame.Rect(322, 454, WIDTH - 376, 72))
        draw_text(screen, small_font, "Enter  다음", MUTED, (322, 572))

    def draw_shrine_omen_panel():
        draw_field()
        panel = pygame.Rect(300, 390, WIDTH - 332, 218)
        pygame.draw.rect(screen, (9, 15, 18), panel, border_radius=5)
        pygame.draw.rect(screen, (72, 91, 87), panel, 1, border_radius=5)
        draw_text(screen, small_font, "???", MUTED, (322, 412))
        draw_wrapped(screen, heading_font, shrine_omen_lines[shrine_omen_index], PAPER, pygame.Rect(322, 454, WIDTH - 376, 72))
        draw_text(screen, small_font, "Enter  계속", MUTED, (322, 572))

    def draw_ex_dialogue(speaker, line, hint="Enter  다음"):
        draw_field()
        draw_ex_portrait()
        pygame.draw.rect(screen, (16, 20, 23), (300, 390, WIDTH - 332, 218), border_radius=5)
        pygame.draw.rect(screen, (125, 68, 61), (300, 390, WIDTH - 332, 218), 1, border_radius=5)
        draw_text(screen, small_font, player_name if speaker == "나" else speaker, (221, 110, 100) if speaker != "나" else GOLD, (322, 412))
        draw_wrapped(screen, body_font, line, PAPER, pygame.Rect(322, 454, WIDTH - 376, 72))
        draw_text(screen, small_font, hint, MUTED, (322, 572))

    def draw_receptionist_dialogue():
        draw_field()
        combat.draw_character_sprite(screen, receptionist_portrait, (160, HEIGHT - 24), receptionist_portrait.get_size())
        pygame.draw.rect(screen, (16, 20, 23), (300, 390, WIDTH - 332, 218), border_radius=5)
        pygame.draw.rect(screen, (83, 96, 88), (300, 390, WIDTH - 332, 218), 1, border_radius=5)
        speaker, line = receptionist_active_lines[receptionist_dialogue_index]
        draw_text(screen, small_font, player_name if speaker == "나" else speaker, GOLD if speaker == "나" else PAPER, (322, 412))
        draw_wrapped(screen, body_font, line, PAPER, pygame.Rect(322, 454, WIDTH - 376, 72))
        draw_text(screen, small_font, "Enter  다음" if receptionist_dialogue_index < len(receptionist_active_lines) - 1 else "Enter  닫기", MUTED, (322, 572))

    def draw_receptionist_choice():
        draw_field()
        combat.draw_character_sprite(screen, receptionist_portrait, (160, HEIGHT - 24), receptionist_portrait.get_size())
        panel = pygame.Rect(300, 370, WIDTH - 332, 250)
        pygame.draw.rect(screen, (16, 20, 23), panel, border_radius=5)
        pygame.draw.rect(screen, (83, 96, 88), panel, 1, border_radius=5)
        draw_text(screen, small_font, "안내 데스크", GOLD, (panel.x + 22, panel.y + 18))
        draw_text(screen, body_font, "더 필요하신게 있으신가요?", PAPER, (panel.x + 22, panel.y + 52))
        for index, option in enumerate(RECEPTIONIST_OPTIONS):
            button = receptionist_choice_rect(index)
            pygame.draw.rect(screen, (29, 39, 39), button, border_radius=3)
            draw_text(screen, small_font, f"{index + 1}  {option}", PAPER, (button.x + 10, button.y + 10))
        draw_text(screen, small_font, "1~2 선택 · 마우스로 선택 가능", MUTED, (panel.x + 22, panel.bottom - 26))

    def draw_field_dialogue():
        draw_field()
        panel = pygame.Rect(300, 390, WIDTH - 332, 218)
        pygame.draw.rect(screen, (15, 20, 22), panel, border_radius=5)
        pygame.draw.rect(screen, (83, 96, 88), panel, 1, border_radius=5)
        draw_text(screen, small_font, player_name or "나", GOLD, (322, 412))
        draw_wrapped(
            screen, body_font, field_dialogue_lines[field_dialogue_index], PAPER,
            pygame.Rect(322, 454, WIDTH - 376, 72),
        )
        hint = "Enter  다음" if field_dialogue_index < len(field_dialogue_lines) - 1 else "Enter  닫기"
        draw_text(screen, small_font, hint, MUTED, (322, 572))

    def draw_wish_choice():
        draw_field()
        options = wish_options_for(clock_desire_seen)
        panel = pygame.Rect(300, 370, WIDTH - 332, 250)
        pygame.draw.rect(screen, (15, 20, 22), panel, border_radius=5)
        pygame.draw.rect(screen, (122, 105, 78), panel, 1, border_radius=5)
        draw_text(screen, small_font, "소원터", GOLD, (panel.x + 22, panel.y + 18))
        draw_text(screen, body_font, "어떤 소원을 빌까?", PAPER, (panel.x + 22, panel.y + 52))
        for index, option in enumerate(options):
            button = wish_choice_rect(index)
            pygame.draw.rect(screen, (29, 39, 39), button, border_radius=3)
            draw_text(screen, small_font, f"{index + 1}  {option}", PAPER, (button.x + 10, button.y + 10))
        draw_text(
            screen, small_font,
            f"1~{len(options)} 선택 · 마우스로 선택 가능",
            MUTED, (panel.x + 22, panel.bottom - 26),
        )

    def draw_notice_board():
        draw_field()
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((5, 9, 12, 180))
        screen.blit(shade, (0, 0))
        panel = pygame.Rect(120, 110, WIDTH - 240, 420)
        pygame.draw.rect(screen, (22, 27, 27), panel, border_radius=6)
        pygame.draw.rect(screen, (122, 105, 78), panel, 2, border_radius=6)
        draw_text(screen, heading_font, "비상계단 게시판", PAPER, (panel.x + 26, panel.y + 20))
        y = panel.y + 66
        for title, text in notice_board_posts:
            draw_text(screen, small_font, title, GOLD, (panel.x + 26, y))
            y = draw_wrapped(screen, body_font, text, PAPER, pygame.Rect(panel.x + 26, y + 22, panel.width - 52, 90))
            y += 14
        draw_text(screen, small_font, "Enter / E  닫기", MUTED, (panel.x + 26, panel.bottom - 30))

    def draw_end(title, message, hint):
        draw_field()
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((5, 7, 9, 190))
        screen.blit(shade, (0, 0))
        pygame.draw.rect(screen, (19, 25, 27), (140, 190, 720, 260), border_radius=7)
        pygame.draw.rect(screen, RED_DARK, (140, 190, 720, 260), 1, border_radius=7)
        draw_text(screen, small_font, "AFTER MIDNIGHT", (221, 110, 125), (182, 224))
        draw_text(screen, title_font, title, PAPER, (182, 254))
        draw_wrapped(screen, body_font, message, MUTED, pygame.Rect(184, 318, 650, 66))
        draw_text(screen, small_font, hint, GOLD, (184, 404))

    def draw_human_yunhwa(romance=False):
        draw_field()
        dawn = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dawn.fill((184, 160, 112, 42))
        screen.blit(dawn, (0, 0))
        if romance:
            expression = romance_expression
        else:
            expression = "neutral"
        if expression == "neutral":
            draw_yokai_portrait()
        else:
            portrait = human_talk_expressions[expression]
            combat.draw_character_sprite(screen, portrait, (160, HEIGHT - 24), combat.sprite_size_at_height(portrait, human_talk_size[1]))

        if not romance:
            panel = pygame.Rect(300, 190, WIDTH - 332, 260)
            pygame.draw.rect(screen, (17, 24, 25), panel, border_radius=6)
            pygame.draw.rect(screen, (122, 91, 83), panel, 1, border_radius=6)
            draw_text(screen, small_font, "AFTER MIDNIGHT   /   새벽", GOLD, (panel.x + 22, panel.y + 24))
            draw_text(screen, heading_font, "한이 풀려 인간이 된 연화", PAPER, (panel.x + 22, panel.y + 62))
            draw_wrapped(
                screen,
                body_font,
                "내 이름은 연화야. 네가 내 이름을 기억해주고 여기까지 와줘서 고마워. 괜찮다면 조금 더 같이 이야기하고 싶어.",
                MUTED,
                pygame.Rect(panel.x + 22, panel.y + 108, panel.width - 44, 82),
            )
            draw_text(screen, small_font, "Enter  연화와 이야기하기", GOLD, (panel.x + 22, panel.bottom - 34))
            return

        panel = pygame.Rect(300, 370, WIDTH - 332, 242)
        pygame.draw.rect(screen, (17, 24, 25), panel, border_radius=6)
        pygame.draw.rect(screen, (122, 91, 83), panel, 1, border_radius=6)
        scene_label = (
            "연화와의 이야기   /   첫 약속"
            if romance_index >= len(romance_scenes)
            else f"연화와의 이야기   /   {romance_index + 1} - {len(romance_scenes)}"
        )
        draw_text(screen, small_font, scene_label, GOLD, (panel.x + 22, panel.y + 16))
        if romance_index >= len(romance_scenes):
            ending = "연화는 네 손을 잡으며 다음 날도 함께 걷자고 약속했다." if romance_affection >= 4 else "두 사람은 천천히 서로를 알아가기로 하고 첫 약속을 정했다."
            draw_text(screen, heading_font, "두 사람의 첫 약속", PAPER, (panel.x + 22, panel.y + 76))
            draw_wrapped(screen, body_font, ending, MUTED, pygame.Rect(panel.x + 22, panel.y + 120, panel.width - 44, 48))
            draw_text(screen, small_font, "Enter  끝내기", GOLD, (panel.x + 22, panel.bottom - 27))
            return
        if romance_waiting:
            draw_text(screen, small_font, "연화", PAPER, (panel.x + 22, panel.y + 49))
            draw_wrapped(
                screen, body_font, romance_response, PAPER,
                pygame.Rect(panel.x + 22, panel.y + 76, panel.width - 44, 82),
            )
            draw_text(screen, small_font, "Enter  다음 대화", GOLD, (panel.x + 22, panel.bottom - 27))
        else:
            scene_text, _ = romance_scenes[romance_index]
            draw_wrapped(screen, body_font, scene_text, PAPER, pygame.Rect(panel.x + 22, panel.y + 44, panel.width - 44, 48))
            for index, (_, (answer, _, _, _)) in enumerate(romance_choices):
                button = pygame.Rect(panel.x + 20, panel.y + 101 + index * 39, panel.width - 40, 33)
                pygame.draw.rect(screen, (29, 39, 39), button, border_radius=3)
                draw_text(screen, small_font, f"{index + 1}  {answer}", PAPER, (button.x + 10, button.y + 8))

    def draw_ending_cutscene():
        draw_location_map()
        pygame.draw.rect(screen, (8, 13, 16), (0, 0, WIDTH, 72))
        draw_text(screen, small_font, "AFTER MIDNIGHT   /   소원터", GOLD, (30, 25))
        combat.draw_character_sprite(
            screen, player_sprite, player_pos, player_size, bottom_offset=23,
        )
        combat.draw_character_sprite(
            screen, human_sprite, spirit_pos, human_size, bottom_offset=23, flip_x=True,
        )
        draw_centered(screen, small_font, player_name or "나", PAPER, (player_pos.x, player_pos.y + 40))
        draw_centered(screen, small_font, "연화", PAPER, (spirit_pos.x, spirit_pos.y + 47))
        if phase == "ending_fade_in":
            draw_centered(screen, body_font, "천천히 눈을 뜬다...", PAPER, (WIDTH // 2, HEIGHT - 100))
        elif phase == "ending_cutscene":
            panel = pygame.Rect(300, 450, WIDTH - 332, 158)
            pygame.draw.rect(screen, (15, 20, 22), panel, border_radius=5)
            pygame.draw.rect(screen, (122, 91, 83), panel, 1, border_radius=5)
            speaker, line = ending_cutscene_lines[ending_cutscene_index]
            draw_text(
                screen, small_font, player_name if speaker == "나" else speaker,
                GOLD if speaker == "나" else PAPER, (panel.x + 22, panel.y + 18),
            )
            draw_wrapped(
                screen, body_font, line, PAPER,
                pygame.Rect(panel.x + 22, panel.y + 52, panel.width - 44, 66),
            )
            draw_text(screen, small_font, "Enter  다음", MUTED, (panel.x + 22, panel.bottom - 24))

    def draw_game_ended():
        draw_location_map()
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((4, 7, 9, 190))
        screen.blit(shade, (0, 0))
        draw_text(screen, small_font, "AFTER MIDNIGHT", (221, 110, 125), (182, 224))
        draw_text(screen, title_font, "끝", PAPER, (182, 254))
        draw_wrapped(
            screen, body_font, "연화와 함께 빌었던 소원은 오래도록 마음에 남았다.",
            MUTED, pygame.Rect(184, 318, 650, 66),
        )
        draw_text(screen, small_font, "Enter  종료", GOLD, (184, 404))

    # [AI: GitHub Copilot] 시작 - 메인 게임 루프 및 이벤트·상태 전환 처리 로직 초안 생성 후 수정
    while running:
        frame_dt = min(clock.tick(FPS) / 1000, 0.04)
        if not paused and not creator_damage_settings.editing:
            time_ultimate.tick_cooldown(frame_dt)
            frame_count += 1
            if not (creator_field_burst_active or creator_field_time_stopped):
                world_frame_count += 1
            if creator_field_burst_active:
                creator_field_burst_elapsed = combat.advance_creator_burst(creator_field_burst_elapsed, frame_dt)
                if creator_field_burst_elapsed >= combat.CREATOR_BURST_TOTAL_DURATION:
                    creator_field_burst_active = False
                    creator_field_time_stopped = True
        dt = 0.0 if paused or creator_damage_settings.editing or creator_field_burst_active or creator_field_time_stopped else frame_dt
        battle_return_outline_timer = max(0.0, battle_return_outline_timer - dt)
        keys = pygame.key.get_pressed()
        if notice_timer > 0:
            notice_timer = max(0, notice_timer - dt)
            if notice_timer == 0:
                notice = ""

        title_started_this_frame = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if phase == "title":
                    key_fragments_found.clear()
                    wish_prayed = False
                    wish_coin_found = False
                    alley_left_bin_interactions = 0
                    receptionist_intro_completed = False
                    locked_door_info_heard = False
                    time_ultimate = combat.TimeStopUltimate()
                    clock_interactions = 0
                    clock_desire_seen = False
                    clock_pin = ""
                    clock_error = ""
                    player_name = ""
                    phase = "name_entry"
                    title_started_this_frame = True
                    pygame.key.start_text_input()
                    continue
                if creator_damage_settings.editing:
                    creator_damage_settings.handle_key(event)
                    dt = 0.0
                    continue
                if creator_mode and event.key == pygame.K_m and phase not in ("title", "name_entry"):
                    creator_damage_settings.open()
                    dt = 0.0
                    continue
                if event.key == pygame.K_v and (creator_field_burst_active or creator_field_time_stopped):
                    if creator_field_time_stopped:
                        creator_field_time_stopped = False
                        creator_field_burst_elapsed = 0.0
                    continue
                if event.key == pygame.K_p and phase not in ("title", "name_entry", "prologue"):
                    paused = not paused
                    dt = 0.0
                    continue
                if paused:
                    continue
                if event.key in (pygame.K_a, pygame.K_LEFT):
                    facing_left = True
                elif event.key in (pygame.K_d, pygame.K_RIGHT):
                    facing_left = False
                if event.key == pygame.K_ESCAPE:
                    if phase in ("clock_dialogue", "clock_pin", "clock_reward"):
                        phase = "field"
                    else:
                        running = False
                elif event.key == pygame.K_n and phase not in ("title", "name_entry"):
                    creator_mode = not creator_mode
                    if creator_mode:
                        unlock_creator_progress()
                    else:
                        creator_field_burst_active = False
                        creator_field_time_stopped = False
                        creator_field_burst_elapsed = 0.0
                    set_notice(
                        "제작자 모드 활성화 · 모든 증거품과 열쇠 조각 확보" if creator_mode
                        else "제작자 모드 비활성화",
                        3.0,
                    )
                elif creator_mode and event.key == pygame.K_v and phase == "field":
                    creator_field_burst_max_radius = combat.creator_burst_radius(player_pos)
                    creator_field_burst_elapsed = 0.0
                    creator_field_ex_facing_left = ex_facing_left()
                    creator_field_burst_active = True
                    creator_field_spirit_facing_left = player_pos.x < spirit_pos.x
                    play_effect("time_stop")
                    dt = 0.0
                elif phase == "name_entry" and event.key == pygame.K_BACKSPACE:
                    player_name = player_name[:-1]
                elif phase == "name_entry" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if player_name.strip():
                        player_name = player_name.strip()
                        pygame.key.stop_text_input()
                        phase = "prologue"
                elif phase == "prologue" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    phase = "field"
                elif phase == "field" and event.key == pygame.K_e and not (creator_field_burst_active or creator_field_time_stopped):
                    interact_with_field()
                elif phase == "field_dialogue" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    field_dialogue_index += 1
                    if field_dialogue_index >= len(field_dialogue_lines):
                        phase = "field"
                elif phase == "wish_choice" and event.key in (
                    pygame.K_1, pygame.K_2, pygame.K_3,
                )[:len(wish_options_for(clock_desire_seen))]:
                    choose_wish(event.key - pygame.K_1)
                elif phase == "clock_dialogue" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if clock_interactions >= len(CLOCK_INTERACTION_LINES):
                        clock_pin = ""
                        clock_error = ""
                        phase = "clock_pin"
                    else:
                        phase = "field"
                elif phase == "clock_pin":
                    if event.key == pygame.K_BACKSPACE:
                        clock_pin = clock_pin[:-1]
                        clock_error = ""
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        if clock_pin == "1204":
                            time_ultimate.unlocked = True
                            play_effect("item")
                            phase = "clock_reward"
                        else:
                            clock_pin = ""
                            clock_error = "비밀번호가 맞지 않는다. 다시 입력하자."
                    elif len(clock_pin) < 4:
                        digit_keys = (
                            pygame.K_0, pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4,
                            pygame.K_5, pygame.K_6, pygame.K_7, pygame.K_8, pygame.K_9,
                            pygame.K_KP0, pygame.K_KP1, pygame.K_KP2, pygame.K_KP3, pygame.K_KP4,
                            pygame.K_KP5, pygame.K_KP6, pygame.K_KP7, pygame.K_KP8, pygame.K_KP9,
                        )
                        if event.key in digit_keys:
                            clock_pin += str(digit_keys.index(event.key) % 10)
                            clock_error = ""
                elif phase == "clock_reward" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    phase = "field"
                    set_notice("궁극기 시간 정지 획득 · 전투 중 V 사용", 5.0)
                elif phase == "evidence_view" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    phase = "field"
                    if not behaviors_active:
                        set_notice("전남친에게 증거품을 제시하고 뒷받침할 근거를 골라보자.", 6.0)
                elif phase == "evidence_select" and event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    evidence_choices = {
                        pygame.K_1: 0,
                        pygame.K_2: 1,
                        pygame.K_3: 2,
                    }
                    behavior = behavior_items[evidence_choices[event.key]]
                    if behavior["id"] not in presented_evidence_ids:
                        evidence_view_id = behavior["id"]
                        support_feedback = ""
                        selected_support_index = None
                        phase = "evidence_presentation"
                elif phase == "evidence_presentation" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    phase = "support_select"
                elif phase == "support_select" and event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    support_choices = {
                        pygame.K_1: 0,
                        pygame.K_2: 1,
                        pygame.K_3: 2,
                    }
                    if support_choices[event.key] == supporting_claim_indices[evidence_view_id]:
                        support_feedback = ""
                        selected_support_index = support_choices[event.key]
                        presented_evidence_ids.add(evidence_view_id)
                        phase = "support_claim"
                    else:
                        support_feedback = "이 근거는 증거를 뒷받침하지 못한다. 다시 골라보자."
                        selected_support_index = None
                elif phase == "support_claim" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if evidence_view_id == "photo_strip":
                        ex_revealed = True
                        ex_confession_index = 0
                        selected_support_index = None
                        phase = "ex_confession"
                    else:
                        phase = "evidence_response"
                elif phase == "evidence_response" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if len(presented_evidence_ids) == len(behavior_items):
                        ex_revealed = True
                        ex_confession_index = 0
                        phase = "ex_confession"
                    else:
                        phase = "evidence_select"
                elif phase == "ex_confession" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    ex_confession_index += 1
                    if ex_confession_index >= len(ex_confession_lines):
                        ex_change_elapsed = 0.0
                        play_effect("changing")
                        phase = "ex_change"
                elif phase == "ex_oni_dialogue" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    begin_ex_confrontation()
                elif phase == "ex_defeat_dialogue" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    ex_defeat_dialogue_index += 1
                    if ex_defeat_dialogue_index >= len(ex_defeat_dialogue_lines):
                        ex_dissolve_timer = 0.0
                        phase = "ex_dissolve"
                elif phase == "shrine_omen" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    shrine_omen_index += 1
                    if shrine_omen_index >= len(shrine_omen_lines):
                        shrine_intro_complete = True
                        shrine_reveal_progress = 0.0
                        phase = "field"
                elif phase == "hand_dialogue" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    hand_dialogue_index += 1
                    if hand_dialogue_index >= len(hand_dialogue_lines):
                        spirit_awake = False
                        spirit_tired = False
                        if creator_mode:
                            unlock_creator_progress()
                        else:
                            behaviors_active = True
                            behaviors_found.clear()
                            ex_revealed = False
                            confrontation_open = False
                            ex_pos.update(420, 195)
                        phase = "field"
                        set_notice("요괴 소녀가 사라졌다. 전남친이 했던 일을 보여주는 기록을 모으자.", 5.0)
                elif phase == "first_meeting" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    first_meeting_index += 1
                    if first_meeting_index >= len(first_meeting_lines):
                        start_spirit_battle()
                elif phase == "ex_casual" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    ex_casual_index += 1
                    if ex_casual_index >= len(ex_casual_lines):
                        phase = "field"
                elif phase == "receptionist_talk" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    receptionist_dialogue_index += 1
                    if receptionist_dialogue_index >= len(receptionist_active_lines):
                        if receptionist_choice_after_dialogue:
                            receptionist_choice_after_dialogue = False
                            if receptionist_active_lines == RECEPTIONIST_INTRO_LINES:
                                receptionist_intro_completed = True
                            phase = "receptionist_choice"
                        else:
                            phase = "field"
                elif phase == "receptionist_choice" and event.key in (pygame.K_1, pygame.K_2):
                    choose_receptionist_topic(event.key - pygame.K_1)
                elif phase == "notice_board" and event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
                    phase = "field"
                elif phase == "transform_talk" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    transform_line_index += 1
                    if transform_line_index >= len(transform_lines):
                        transform_timer = 0.0
                        phase = "transform_glow"
                elif phase == "ending" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    romance_index = 0
                    romance_waiting = False
                    romance_expression = "neutral"
                    romance_affection = 0
                    prepare_romance_choices()
                    phase = "romance"
                elif phase == "romance" and romance_waiting and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    romance_index += 1
                    romance_waiting = False
                    if romance_index >= len(romance_scenes):
                        phase = "romance_end"
                    else:
                        prepare_romance_choices()
                elif phase == "romance" and not romance_waiting and event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    choose_romance_answer(event.key - pygame.K_1)
                elif phase == "retired" and event.key == pygame.K_r:
                    phase = "title"
                    area = "shrine_entrance"
                    spirit_awake = True
                    spirit_defeated = False
                    ex_revealed = False
                    ex_defeated = False
                    player_pos.update(500, 545)
                elif phase == "ghost_gone" and event.key == pygame.K_r:
                    phase = "title"
                    area = "shrine_entrance"
                    spirit_awake = True
                    ex_revealed = False
                    ex_defeated = False
                    player_pos.update(500, 545)
                elif phase == "quiet_ending" and event.key == pygame.K_r:
                    phase = "title"
                    area = "shrine_entrance"
                    player_pos.update(500, 545)
                    spirit_awake = True
                    spirit_tired = False
                    spirit_defeated = False
                    shrine_intro_complete = False
                    shrine_intro_timer = 0.0
                    shrine_reveal_progress = 0.0
                    ex_revealed = False
                    ex_defeated = False
                elif phase == "romance_end" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    ending_fade_elapsed = 0.0
                    phase = "ending_fade_out"
                elif phase == "ending_cutscene" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    ending_cutscene_index += 1
                    if ending_cutscene_index >= len(ending_cutscene_lines):
                        phase = "game_ended"
                elif phase == "game_ended" and event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                    running = False
            elif event.type == pygame.TEXTINPUT and phase == "name_entry" and not title_started_this_frame:
                player_name = (player_name + event.text)[:12]
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and phase == "clock_pin":
                if clock_pin_exit_rect().collidepoint(event.pos):
                    clock_pin = ""
                    clock_error = ""
                    phase = "field"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and phase == "receptionist_choice":
                for index in range(len(RECEPTIONIST_OPTIONS)):
                    if receptionist_choice_rect(index).collidepoint(event.pos):
                        choose_receptionist_topic(index)
                        break
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and phase == "wish_choice":
                for index in range(len(wish_options_for(clock_desire_seen))):
                    if wish_choice_rect(index).collidepoint(event.pos):
                        choose_wish(index)
                        break
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and phase == "romance" and not romance_waiting:
                for index in range(3):
                    button = pygame.Rect(54, 471 + index * 39, 790, 33)
                    if button.collidepoint(event.pos):
                        choose_romance_answer(index)
                        break

        update_background_music()
        creator_field_time_control = creator_field_burst_active or creator_field_time_stopped
        player_dt = frame_dt if creator_field_time_control and not paused and not creator_damage_settings.editing else dt

        if phase == "title":
            screen.fill(INK)
            screen.blit(title_image, title_image.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
        elif phase == "name_entry":
            screen.fill((13, 19, 21))
            pygame.draw.rect(screen, (20, 28, 30), (64, 82, WIDTH - 128, HEIGHT - 164), border_radius=5)
            pygame.draw.rect(screen, (83, 96, 88), (64, 82, WIDTH - 128, HEIGHT - 164), 1, border_radius=5)
            draw_text(screen, small_font, "PLAYER   /   이름 선택", GOLD, (100, 112))
            draw_text(screen, title_font, "당신의 이름은?", PAPER, (100, 190))
            name_box = pygame.Rect(100, 270, WIDTH - 200, 64)
            pygame.draw.rect(screen, (10, 15, 17), name_box, border_radius=4)
            pygame.draw.rect(screen, GOLD, name_box, 1, border_radius=4)
            shown_name = player_name or "이름을 입력하세요"
            name_color = PAPER if player_name else MUTED
            draw_text(screen, heading_font, shown_name, name_color, (name_box.x + 18, name_box.y + 19))
            draw_text(screen, small_font, "한글 또는 영문 · 최대 12자", MUTED, (100, 356))
            draw_text(screen, small_font, "Enter  확인", GOLD, (100, HEIGHT - 116))
        elif phase == "prologue":
            screen.fill((13, 19, 21))
            pygame.draw.rect(screen, (20, 28, 30), (64, 82, WIDTH - 128, HEIGHT - 164), border_radius=5)
            pygame.draw.rect(screen, (83, 96, 88), (64, 82, WIDTH - 128, HEIGHT - 164), 1, border_radius=5)
            draw_text(screen, small_font, "PROLOGUE   /   나의 독백", GOLD, (100, 112))
            draw_wrapped(screen, heading_font, prologue_text, PAPER, pygame.Rect(100, 190, WIDTH - 200, 190), line_gap=12)
            draw_text(screen, small_font, "Enter  신사로 향한다", MUTED, (100, HEIGHT - 116))
        elif phase == "ex_dissolve":
            ex_dissolve_timer += dt
            if ex_dissolve_timer >= ex_dissolve_duration:
                ex_defeated = True
                return_to_spirit = True
                phase = "field"
                set_notice("서이안은 오니의 모습을 드러낸 채 사라졌다. 신사로 돌아가자.", 5.0)
            draw_field()
        elif phase == "field":
            direction = pygame.Vector2(
                float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT]),
                float(keys[pygame.K_s] or keys[pygame.K_DOWN]) - float(keys[pygame.K_w] or keys[pygame.K_UP]),
            )
            if area == "shrine" and spirit_awake and not shrine_intro_complete:
                shrine_intro_timer += dt
            elif area == "shrine" and spirit_awake and shrine_reveal_progress < 1.0:
                shrine_reveal_progress = min(1.0, shrine_reveal_progress + dt / 2.5)
            if direction.x != 0:
                facing_left = direction.x < 0
            if direction.length_squared() > 0:
                move_speed = 105 if area == "shrine" and spirit_awake and shrine_intro_timer < 2.0 else 190
                combat.move_with_collisions(player_pos, direction.normalize() * move_speed, player_radius, player_dt, area_obstacles[area])
            if not creator_field_time_control and area == "shrine_entrance" and player_pos.distance_to(area_portals[area][0][0]) < 45:
                interact_with_field()
            if (not creator_field_time_control and area == "shrine" and spirit_awake and not shrine_intro_complete
                    and player_pos.distance_to(spirit_pos) < 60):
                shrine_omen_index = 0
                phase = "shrine_omen"
            elif (not creator_field_time_control and area == "shrine" and spirit_awake and shrine_intro_complete
                and shrine_reveal_progress >= 1.0 and player_pos.distance_to(spirit_pos) < 72):
                if spirit_tired:
                    hand_dialogue_index = 0
                    phase = "hand_dialogue"
                else:
                    begin_first_meeting()
            draw_field(player_is_moving=direction.length_squared() > 0, facing_left=facing_left)
        elif phase == "field_dialogue":
            draw_field_dialogue()
        elif phase == "wish_choice":
            draw_wish_choice()
        elif phase in ("clock_dialogue", "clock_pin", "clock_reward"):
            draw_field()
            panel = pygame.Rect(300, 455, WIDTH - 332, 150)
            pygame.draw.rect(screen, (15, 20, 22), panel, border_radius=5)
            pygame.draw.rect(screen, (125, 99, 150), panel, 1, border_radius=5)
            if phase == "clock_reward":
                draw_text(screen, small_font, "신비한 시계", (194, 150, 255), (panel.x + 22, panel.y + 10))
                screen.blit(clock_portrait, clock_portrait.get_rect(center=(160, 420)))
                message = "신비한 힘을 전해주고 있다."
                hint = "Enter  계속"
            elif phase == "clock_pin":
                message = f"입력할 숫자: {clock_pin + '_' * (4 - len(clock_pin))}"
                hint = clock_error or "숫자 입력 · Enter 확인 · Esc 닫기"
            else:
                message = CLOCK_INTERACTION_LINES[clock_interactions - 1]
                hint = "Enter  계속"
            draw_wrapped(screen, heading_font, message, PAPER, pygame.Rect(panel.x + 22, panel.y + 35, panel.width - 44, 60))
            draw_text(screen, small_font, hint, MUTED, (panel.x + 22, panel.bottom - 27))
            if phase == "clock_pin":
                exit_button = clock_pin_exit_rect()
                pygame.draw.rect(screen, (29, 39, 39), exit_button, border_radius=3)
                pygame.draw.rect(screen, GOLD, exit_button, 1, border_radius=3)
                draw_centered(screen, small_font, "X 클릭해서 나가기", GOLD, exit_button.center)
        elif phase in ("ex_confession", "ex_oni_dialogue", "ex_defeat_dialogue"):
            draw_field()
            if phase == "ex_oni_dialogue":
                combat.draw_character_sprite(screen, ex_oni_talk_sprite, (160, HEIGHT - 24), ex_oni_talk_sprite.get_size())
                dialogue_line = "순식간에 없애주마."
            elif phase == "ex_defeat_dialogue":
                combat.draw_character_sprite(screen, ex_oni_defeat_talk_sprite, (160, HEIGHT - 24), ex_oni_defeat_talk_sprite.get_size())
                dialogue_line = ex_defeat_dialogue_lines[ex_defeat_dialogue_index]
            else:
                draw_ex_portrait()
                dialogue_line = ex_confession_lines[ex_confession_index]
            dialogue_panel = pygame.Rect(300, 470, WIDTH - 332, 132)
            pygame.draw.rect(screen, (15, 20, 22), dialogue_panel, border_radius=5)
            pygame.draw.rect(screen, (125, 68, 61), dialogue_panel, 1, border_radius=5)
            draw_text(screen, small_font, ex_name, (221, 110, 100), (dialogue_panel.x + 22, dialogue_panel.y + 16))
            draw_wrapped(
                screen, heading_font, dialogue_line,
                PAPER, pygame.Rect(dialogue_panel.x + 22, dialogue_panel.y + 44, dialogue_panel.width - 44, 58),
                line_gap=2,
            )
            draw_text(screen, small_font, "Enter  계속", MUTED, (dialogue_panel.x + 22, dialogue_panel.bottom - 24))
        elif phase == "ex_change":
            draw_field()
            burst_start = ex_change_frame_duration * (len(ex_change_sprites) - 2)
            burst_end = burst_start + ex_change_burst_duration
            if burst_start <= ex_change_elapsed < burst_end:
                progress = combat.clamp((ex_change_elapsed - burst_start) / ex_change_burst_duration, 0, 1)
                sprite_rect = ex_change_sprites[-1].get_rect(
                    midbottom=(round(ex_pos.x), round(ex_pos.y + combat.ONI_BOTTOM_OFFSET))
                )
                burst_center = (sprite_rect.centerx, sprite_rect.centery + sprite_rect.height // 4)
                draw_ex_change_burst(screen, burst_center, progress)
            ex_change_elapsed += dt
            if ex_change_elapsed >= burst_end:
                phase = "ex_oni_dialogue"
        elif phase == "first_meeting":
            draw_first_meeting_panel()
        elif phase == "evidence_view":
            draw_evidence_view()
        elif phase == "evidence_select":
            draw_evidence_selection()
        elif phase == "evidence_presentation":
            draw_evidence_presentation()
        elif phase == "support_select":
            draw_support_selection()
        elif phase == "support_claim":
            draw_support_claim()
        elif phase == "evidence_response":
            draw_evidence_response()
        elif phase == "shrine_omen":
            draw_shrine_omen_panel()
        elif phase == "hand_dialogue":
            draw_hand_dialogue()
        elif phase == "ghost_gone":
            draw_end("요괴 소녀는 사라졌다", "그녀는 다시 안개 속으로 사라졌다. 전남친의 행적을 세상에 알릴 기회도 사라졌다.", "R  처음부터 다시")
        elif phase == "retired":
            draw_end("풀리지 않은 원한", "요괴 소녀는 그렇게 사라졌다. 그 소녀의 저주 때문인지는 몰라도 대학 생활 동안 여자와 그렇다할 접점을 만들지 못한다.", "R  처음부터 다시")
        elif phase == "quiet_ending":
            draw_end("평범한 캠퍼스 생활", "나는 아무 소원도 빌지 않은 채 신사를 나와 캠퍼스로 돌아왔다. 아무 일도 없었던 것처럼, 다시 평범한 대학 생활을 이어가기로 했다.", "R  처음부터 다시")
        elif phase == "transform_talk":
            draw_transform_talk()
        elif phase == "transform_glow":
            transform_timer += dt
            if transform_timer >= 1.6:
                yunhwa_transformed = True
            if transform_timer >= 3.2:
                phase = "ending"
            draw_field()
            flash = (transform_timer - 0.9) / 0.7 if transform_timer < 1.6 else 1 - (transform_timer - 1.6) / 1.0
            if flash > 0:
                white = pygame.Surface((WIDTH, HEIGHT))
                white.fill((255, 255, 255))
                white.set_alpha(int(255 * min(1.0, flash)))
                screen.blit(white, (0, 0))
        elif phase == "ending":
            draw_human_yunhwa()
        elif phase == "romance":
            draw_human_yunhwa(romance=True)
        elif phase == "romance_end":
            draw_human_yunhwa(romance=True)
        elif phase == "ending_fade_out":
            ending_fade_elapsed += dt
            draw_human_yunhwa(romance=True)
            fade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            fade.fill((0, 0, 0, round(255 * min(1.0, ending_fade_elapsed / 1.2))))
            screen.blit(fade, (0, 0))
            if ending_fade_elapsed >= 1.2:
                area = "wish_shrine"
                player_pos.update(455, 275)
                spirit_pos.update(545, 275)
                ending_fade_elapsed = 0.0
                phase = "ending_fade_in"
        elif phase == "ending_fade_in":
            ending_fade_elapsed += dt
            draw_ending_cutscene()
            fade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            fade.fill((0, 0, 0, round(255 * (1 - min(1.0, ending_fade_elapsed / 1.8)))))
            screen.blit(fade, (0, 0))
            if ending_fade_elapsed >= 1.8:
                ending_cutscene_index = 0
                phase = "ending_cutscene"
        elif phase == "ending_cutscene":
            draw_ending_cutscene()
        elif phase == "game_ended":
            draw_game_ended()
        elif phase == "ex_casual":
            draw_ex_dialogue(*ex_casual_lines[ex_casual_index], hint="Enter  다음" if ex_casual_index < len(ex_casual_lines) - 1 else "Enter  닫기")
        elif phase == "receptionist_talk":
            draw_receptionist_dialogue()
        elif phase == "receptionist_choice":
            draw_receptionist_choice()
        elif phase == "notice_board":
            draw_notice_board()

        if phase != "title":
            draw_text(screen, small_font, "P를 눌러 일시정지", MUTED, (WIDTH - 150, HEIGHT - 20))
        if paused:
            pause_shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            pause_shade.fill((5, 9, 12, 150))
            screen.blit(pause_shade, (0, 0))
            draw_centered(screen, heading_font, "일시정지", PAPER, (WIDTH // 2, HEIGHT // 2 - 8))
            draw_centered(screen, small_font, "P를 눌러 계속", MUTED, (WIDTH // 2, HEIGHT // 2 + 24))
        if creator_field_time_control:
            combat.draw_creator_time_stop_effect(
                screen, player_pos, creator_field_burst_max_radius,
                creator_field_burst_elapsed, creator_field_burst_active,
            )
            draw_text(screen, small_font, "V 시간 재개 · 재개 후 상호작용 가능", (200, 200, 200), (30, 82))
        if creator_damage_settings.editing:
            creator_damage_settings.draw(screen, heading_font, body_font, small_font)

        pygame.display.flip()
        if max_frames is not None and frame_count >= max_frames:
            running = False
    # [AI] 끝

    pygame.quit()


if __name__ == "__main__":
    main()

