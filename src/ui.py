"""UI 렌더링: 메뉴, HUD, 결과 화면 등"""
from __future__ import annotations

import time
from typing import List, Optional, Tuple

import numpy as np
import pygame

from . import config
from .dot import Dot
from .game import Game
from .utils import get_font, lerp_color, pulse, render_text


MENU_ITEMS = [
    ("게임 시작", "start"),
    ("레벨 선택", "level_select"),
    ("도움말", "help"),
    ("나가기", "quit"),
]


def render_text_wrapped(
    surface: pygame.Surface,
    text: str,
    pos: Tuple[int, int],
    size: int,
    color: Tuple[int, int, int],
    max_width: int,
    bold: bool = False,
    center: bool = False,
    shadow: bool = False,
    line_spacing: int = 6
) -> int:
    """텍스트가 max_width를 넘어가면 자동 개행하여 그린다. Y축 최종 위치(아래 끝)를 반환."""
    font = get_font(size, bold=bold)
    words = text.split(' ')
    lines = []
    current_line = ""
    
    for word in words:
        test_line = current_line + " " + word if current_line else word
        width, _ = font.size(test_line)
        if width <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = word
    if current_line:
        lines.append(current_line)
        
    if not lines:
        lines = [text]
        
    _, font_height = font.size("가")
    total_h = len(lines) * font_height + (len(lines) - 1) * line_spacing
    
    start_y = pos[1] - total_h // 2 if center else pos[1]
    
    curr_y = start_y
    for line in lines:
        line_rect = font.render(line, True, color)
        w, h = line_rect.get_size()
        x = pos[0] - w // 2 if center else pos[0]
        
        if shadow:
            shadow_surf = font.render(line, True, (0, 0, 0))
            surface.blit(shadow_surf, (x + 2, curr_y + 2))
            
        surface.blit(line_rect, (x, curr_y))
        curr_y += font_height + line_spacing
        
    return curr_y


def draw_button(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    is_selected: bool,
    hover_progress: float = 0.0,
    font_size: int = config.FONT_HEADER,
    border_radius: int = 18,
) -> None:
    # 기본/선택 색상 설정
    if is_selected:
        bg_color = config.COLOR_ACCENT
        border_color = config.COLOR_WHITE
        text_color = (30, 30, 30)
    else:
        bg_color = (45, 55, 90)
        border_color = (90, 110, 160)
        text_color = config.COLOR_WHITE

    # 1. 배경 그리기
    pygame.draw.rect(surface, bg_color, rect, border_radius=border_radius)

    # 2. 호버 진행도 그리기 (게이지 채우기)
    if hover_progress > 0.0:
        fill_width = int(rect.width * hover_progress)
        if fill_width > 0:
            fill_rect = pygame.Rect(rect.left, rect.top, fill_width, rect.height)
            pygame.draw.rect(surface, config.COLOR_HIGHLIGHT, fill_rect, border_radius=border_radius)

    # 3. 테두리 그리기
    pygame.draw.rect(
        surface, border_color, rect, 3 if is_selected else 2, border_radius=border_radius
    )

    # 4. 텍스트 그리기
    if hover_progress > 0.5:
        text_color = (30, 30, 30)
    render_text(
        surface,
        label,
        rect.center,
        font_size,
        text_color,
        bold=is_selected,
        center=True,
    )


def _draw_gradient_bg(surface: pygame.Surface) -> None:
    top = (28, 32, 56)
    bottom = (12, 14, 28)
    h = surface.get_height()
    w = surface.get_width()
    # 간단한 세로 그라데이션
    for y in range(0, h, 4):
        t = y / max(1, h - 1)
        color = lerp_color(top, bottom, t)
        pygame.draw.rect(surface, color, (0, y, w, 4))


def draw_camera_background(
    surface: pygame.Surface, frame_rgb: Optional[np.ndarray], alpha: int = 90
) -> None:
    """카메라 프레임을 반투명 배경으로 그린다."""
    _draw_gradient_bg(surface)
    if frame_rgb is None:
        return
    # frame_rgb: HxWx3 (RGB)
    try:
        # pygame surface로 변환 (W, H, 3) → transpose 필요
        h, w, _ = frame_rgb.shape
        surf = pygame.image.frombuffer(frame_rgb.tobytes(), (w, h), "RGB")
        surf = pygame.transform.smoothscale(
            surf, (config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
        )
        surf.set_alpha(alpha)
        surface.blit(surf, (0, 0))
    except Exception:
        # 변환 실패 시 무시
        pass


def draw_menu(
    surface: pygame.Surface, game: Game, selected_index: int, frame_rgb=None
) -> None:
    draw_camera_background(surface, frame_rgb, alpha=70)

    # 상단 타이틀
    elapsed = time.monotonic()
    title_color = lerp_color(
        config.COLOR_HIGHLIGHT, config.COLOR_ACCENT, (pulse(elapsed, 0.6, 0, 1))
    )
    render_text(
        surface,
        "코로 잇는 수의 순서",
        (config.SCREEN_WIDTH // 2, 140),
        config.FONT_TITLE,
        title_color,
        bold=True,
        center=True,
        shadow=True,
    )
    render_text(
        surface,
        "Nose Number Connect — 세 자리 수의 순서를 익혀요",
        (config.SCREEN_WIDTH // 2, 210),
        config.FONT_BODY,
        config.COLOR_WHITE,
        center=True,
    )

    # 메뉴 항목
    start_y = 320
    for i, (label, action) in enumerate(MENU_ITEMS):
        y = start_y + i * 78
        is_sel = i == selected_index
        bg_rect = pygame.Rect(0, 0, 460, 64)
        bg_rect.center = (config.SCREEN_WIDTH // 2, y)
        
        is_hovered = (game.ui_hovered_action == action)
        progress = game.ui_hover_progress if is_hovered else 0.0
        
        draw_button(
            surface,
            bg_rect,
            label,
            is_selected=is_sel,
            hover_progress=progress,
            font_size=config.FONT_HEADER,
            border_radius=18,
        )

    # 하단 안내
    render_text(
        surface,
        "↑/↓ 이동 · Enter 선택 · ESC 종료",
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT - 50),
        config.FONT_SMALL,
        config.COLOR_DIM,
        center=True,
    )


def draw_level_select(
    surface: pygame.Surface, game: Game, selected_index: int, frame_rgb=None
) -> None:
    draw_camera_background(surface, frame_rgb, alpha=60)
    render_text(
        surface,
        "레벨을 골라보세요",
        (config.SCREEN_WIDTH // 2, 90),
        config.FONT_HEADER,
        config.COLOR_WHITE,
        bold=True,
        center=True,
        shadow=True,
    )

    levels = config.LEVELS
    card_w, card_h = 540, 70
    start_y = 170
    for i, lv in enumerate(levels):
        y = start_y + i * (card_h + 14)
        rect = pygame.Rect(0, 0, card_w, card_h)
        rect.center = (config.SCREEN_WIDTH // 2, y)
        is_sel = i == selected_index
        
        is_hovered = (game.ui_hovered_action == f"level_{lv['id']}")
        progress = game.ui_hover_progress if is_hovered else 0.0
        
        # 1. 배경
        bg_color = config.COLOR_ACCENT if is_sel else (45, 55, 90)
        pygame.draw.rect(surface, bg_color, rect, border_radius=16)

        # 2. 호버 진행도
        if progress > 0.0:
            fill_width = int(rect.width * progress)
            if fill_width > 0:
                fill_rect = pygame.Rect(rect.left, rect.top, fill_width, rect.height)
                pygame.draw.rect(surface, config.COLOR_HIGHLIGHT, fill_rect, border_radius=16)

        # 3. 테두리
        border_color = config.COLOR_WHITE if is_sel else (90, 110, 160)
        pygame.draw.rect(surface, border_color, rect, 2, border_radius=16)

        # 4. 텍스트
        color = (25, 25, 25) if (is_sel or progress > 0.5) else config.COLOR_WHITE
        
        render_text(
            surface,
            lv["name"],
            (rect.left + 20, rect.centery - 14),
            config.FONT_BODY,
            color,
            bold=is_sel,
        )
        render_text(
            surface,
            lv["description"],
            (rect.left + 20, rect.centery + 10),
            config.FONT_SMALL,
            color,
        )

    # 뒤로 가기 버튼 (상단 좌측)
    back_rect = pygame.Rect(50, 40, 120, 50)
    is_back_hovered = (game.ui_hovered_action == "back")
    draw_button(
        surface,
        back_rect,
        "뒤로",
        is_selected=is_back_hovered,
        hover_progress=game.ui_hover_progress if is_back_hovered else 0.0,
        font_size=config.FONT_BODY,
        border_radius=12,
    )

    render_text(
        surface,
        "↑/↓ 이동 · Enter 선택 · ESC 뒤로",
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT - 40),
        config.FONT_SMALL,
        config.COLOR_DIM,
        center=True,
    )


def draw_help(surface: pygame.Surface, game: Game, frame_rgb=None) -> None:
    draw_camera_background(surface, frame_rgb, alpha=60)
    render_text(
        surface,
        "도움말",
        (config.SCREEN_WIDTH // 2, 90),
        config.FONT_HEADER,
        config.COLOR_WHITE,
        bold=True,
        center=True,
        shadow=True,
    )
    lines = [
        "1. 카메라 앞에 얼굴을 보여주세요.",
        "2. 화면의 +가 여러분의 코 위치를 따라다녀요." if game.control_mode == "nose" else "2. 화면의 커서가 양손(검지 끝) 위치를 따라다녀요.",
        "3. 작은 수부터 차례대로 점에 코를 올리세요." if game.control_mode == "nose" else "3. 작은 수부터 차례대로 점에 손가락을 올리세요.",
        "4. 점 위에 잠시 멈추면 동그라미가 채워지고 연결돼요!",
        "5. 5단계는 큰 수부터 거꾸로 이어가야 해요.",
        "6. 6단계는 10씩 또는 100씩 뛰어 세며 이어가요.",
        "",
        "단축키: SPACE 일시정지 · R 재시작 · ESC 메뉴 · F11 창모드",
    ]
    y = 190
    for line in lines:
        render_text(
            surface,
            line,
            (config.SCREEN_WIDTH // 2, y),
            config.FONT_BODY,
            config.COLOR_WHITE,
            center=True,
        )
        y += 46

    # 뒤로 가기 버튼 (하단 중앙)
    back_rect = pygame.Rect(config.SCREEN_WIDTH // 2 - 120, 600, 240, 54)
    is_back_hovered = (game.ui_hovered_action == "back")
    draw_button(
        surface,
        back_rect,
        "메뉴로 가기",
        is_selected=is_back_hovered,
        hover_progress=game.ui_hover_progress if is_back_hovered else 0.0,
        font_size=config.FONT_BODY,
        border_radius=14,
    )

    render_text(
        surface,
        "ESC 뒤로",
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT - 40),
        config.FONT_SMALL,
        config.COLOR_DIM,
        center=True,
    )


def draw_playing(
    surface: pygame.Surface, game: Game, frame_rgb=None, elapsed: float = 0.0
) -> None:
    # 카메라 배경 (반투명)
    draw_camera_background(surface, frame_rgb, alpha=110)

    # 연결선
    if len(game.connection_path) >= 2:
        pts = [(int(p[0]), int(p[1])) for p in game.connection_path]
        pygame.draw.lines(surface, config.COLOR_LINE, False, pts, 8)

    # 마지막 연결점 → 코 커서 미리보기 선 (반투명)
    if game.connection_path and game.cursor_active:
        last = game.connection_path[-1]
        preview = pygame.Surface(
            (config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA
        )
        pygame.draw.line(
            preview,
            (180, 220, 255, 120),
            (int(last[0]), int(last[1])),
            (int(game.last_cursor[0]), int(game.last_cursor[1])),
            3,
        )
        surface.blit(preview, (0, 0))

    # 점들
    for dot in game.dots:
        dot.draw(surface, elapsed)

    # HUD
    _draw_hud(surface, game)

    # 커서 그리기
    if game.cursor_active:
        for cx, cy, ctype in game.active_cursors:
            if ctype == "nose":
                _draw_nose_cursor(surface, (cx, cy), elapsed)
            else:
                _draw_hand_cursor(surface, (cx, cy), is_left=(ctype == "left"), elapsed=elapsed)


def _draw_hud(surface: pygame.Surface, game: Game) -> None:
    # 상단 배너
    pygame.draw.rect(
        surface,
        (10, 14, 30),
        pygame.Rect(0, 0, config.SCREEN_WIDTH, 64),
    )
    # 레벨 정보
    level_def = next(
        (lv for lv in config.LEVELS if lv["id"] == game.current_level_id), None
    )
    if level_def:
        render_text(
            surface,
            level_def["name"],
            (24, 16),
            config.FONT_HUD,
            config.COLOR_WHITE,
            bold=True,
        )

    # 진행도
    total = len(game.dots)
    done = game.next_order_index
    progress_text = f"{done} / {total}"
    render_text(
        surface,
        progress_text,
        (config.SCREEN_WIDTH // 2, 32),
        config.FONT_HUD,
        config.COLOR_HIGHLIGHT,
        bold=True,
        center=True,
    )

    # 타이머
    remaining = game.get_remaining_time()
    if remaining is not None:
        # 시간 바
        bar_w = 280
        bar_h = 18
        x = config.SCREEN_WIDTH - bar_w - 24
        y = 22
        ratio = remaining / max(0.001, game.time_limit or 1.0)
        ratio = max(0.0, min(1.0, ratio))
        # 배경
        pygame.draw.rect(surface, (60, 70, 100), (x, y, bar_w, bar_h), border_radius=9)
        # 진행
        fill_color = config.COLOR_SUCCESS if ratio > 0.5 else (
            config.COLOR_ACCENT if ratio > 0.25 else config.COLOR_DANGER
        )
        pygame.draw.rect(
            surface, fill_color, (x, y, int(bar_w * ratio), bar_h), border_radius=9
        )
        # 시간 텍스트
        render_text(
            surface,
            f"{int(remaining)}초",
            (x + bar_w // 2, y + bar_h + 4),
            config.FONT_SMALL,
            config.COLOR_WHITE,
            center=False,
        )

    # 다음에 찾을 숫자 힌트
    next_dot = game.get_next_dot()
    if next_dot is not None:
        show_hint = (game.next_order_index == 0 or game.mistakes_on_current_step > 0)
        hint_text = f"다음: {next_dot.number}" if show_hint else "다음: ?"
        render_text(
            surface,
            hint_text,
            (24, config.SCREEN_HEIGHT - 50),
            config.FONT_HUD,
            config.COLOR_ACCENT,
            bold=True,
        )

    # 얼굴/손 미검출 안내
    if game.face_missing_since is not None:
        if (time.monotonic() - game.face_missing_since) > 1.0:
            overlay = pygame.Surface(
                (config.SCREEN_WIDTH, 80), pygame.SRCALPHA
            )
            overlay.fill((0, 0, 0, 140))
            surface.blit(overlay, (0, config.SCREEN_HEIGHT // 2 - 40))
            msg = "손이 보이지 않아요. 카메라 앞으로 손을 올려주세요!" if game.control_mode == "hands" else "얼굴이 보이지 않아요. 카메라 앞으로 와 주세요!"
            render_text(
                surface,
                msg,
                (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2),
                config.FONT_HEADER,
                config.COLOR_HIGHLIGHT,
                bold=True,
                center=True,
            )

    # 일시정지 버튼 (HUD 영역)
    pause_rect = pygame.Rect(860, 12, 90, 40)
    is_pause_hovered = (game.ui_hovered_action == "pause")
    draw_button(
        surface,
        pause_rect,
        "일시정지",
        is_selected=is_pause_hovered,
        hover_progress=game.ui_hover_progress if is_pause_hovered else 0.0,
        font_size=config.FONT_SMALL,
        border_radius=8,
    )


def _draw_nose_cursor(
    surface: pygame.Surface, pos: Tuple[float, float], elapsed: float
) -> None:
    x, y = int(pos[0]), int(pos[1])
    r = config.CURSOR_OUTER_RADIUS
    # 펄스 링
    pulse_r = int(r * pulse(elapsed, 1.4, 0.9, 1.2))
    pygame.draw.circle(surface, config.COLOR_HIGHLIGHT, (x, y), pulse_r, 3)
    # 내부 십자
    pygame.draw.circle(surface, (255, 255, 255), (x, y), config.CURSOR_RADIUS, 3)
    pygame.draw.line(surface, (255, 255, 255), (x - 16, y), (x + 16, y), 2)
    pygame.draw.line(surface, (255, 255, 255), (x, y - 16), (x, y + 16), 2)


def _draw_hand_cursor(
    surface: pygame.Surface, pos: Tuple[float, float], is_left: bool, elapsed: float
) -> None:
    x, y = int(pos[0]), int(pos[1])
    r = config.CURSOR_OUTER_RADIUS
    
    pulse_r = int(r * pulse(elapsed, 1.4, 0.9, 1.2))
    
    color = (100, 200, 255) if is_left else (255, 120, 80)
    label = "L" if is_left else "R"
    
    pygame.draw.circle(surface, color, (x, y), pulse_r, 3)
    pygame.draw.circle(surface, (255, 255, 255), (x, y), config.CURSOR_RADIUS, 2)
    pygame.draw.line(surface, color, (x - 14, y), (x + 14, y), 2)
    pygame.draw.line(surface, color, (x, y - 14), (x, y + 14), 2)
    
    font = get_font(18, bold=True)
    text_surf = font.render(label, True, (255, 255, 255))
    text_rect = text_surf.get_rect(center=(x, y - 24))
    
    shadow = get_font(18, bold=True).render(label, True, (0, 0, 0))
    surface.blit(shadow, (text_rect.x + 1, text_rect.y + 1))
    surface.blit(text_surf, text_rect)


def draw_countdown(surface: pygame.Surface, game: Game, frame_rgb=None) -> None:
    draw_playing(surface, game, frame_rgb=frame_rgb, elapsed=time.monotonic())
    overlay = pygame.Surface(
        (config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA
    )
    overlay.fill((0, 0, 0, 120))
    surface.blit(overlay, (0, 0))
    value = game.get_countdown_value()
    text = str(value) if value > 0 else "출발!"
    render_text(
        surface,
        text,
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2),
        160,
        config.COLOR_ACCENT,
        bold=True,
        center=True,
        shadow=True,
    )
    guide = "준비됐나요? 코로 점을 이어보세요!" if game.control_mode == "nose" else "준비됐나요? 손으로 점을 이어보세요!"
    render_text(
        surface,
        guide,
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2 + 110),
        config.FONT_BODY,
        config.COLOR_WHITE,
        center=True,
    )


def draw_paused(surface: pygame.Surface, game: Game, frame_rgb=None) -> None:
    overlay = pygame.Surface(
        (config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA
    )
    overlay.fill((0, 0, 0, 170))
    surface.blit(overlay, (0, 0))
    render_text(
        surface,
        "일시정지",
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2 - 120),
        config.FONT_TITLE,
        config.COLOR_WHITE,
        bold=True,
        center=True,
        shadow=True,
    )

    btn_resume = pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 420 - 27, 300, 54)
    btn_retry = pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 490 - 27, 300, 54)
    btn_menu = pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 560 - 27, 300, 54)

    is_resume_h = (game.ui_hovered_action == "resume")
    is_retry_h = (game.ui_hovered_action == "retry")
    is_menu_h = (game.ui_hovered_action == "menu")

    draw_button(
        surface, btn_resume, "계속하기",
        is_selected=is_resume_h,
        hover_progress=game.ui_hover_progress if is_resume_h else 0.0,
        font_size=config.FONT_BODY,
        border_radius=14
    )
    draw_button(
        surface, btn_retry, "다시 하기",
        is_selected=is_retry_h,
        hover_progress=game.ui_hover_progress if is_retry_h else 0.0,
        font_size=config.FONT_BODY,
        border_radius=14
    )
    draw_button(
        surface, btn_menu, "메인 메뉴",
        is_selected=is_menu_h,
        hover_progress=game.ui_hover_progress if is_menu_h else 0.0,
        font_size=config.FONT_BODY,
        border_radius=14
    )

    render_text(
        surface,
        "SPACE 계속 · R 재시작 · ESC 메뉴",
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT - 40),
        config.FONT_SMALL,
        config.COLOR_DIM,
        center=True,
    )


def draw_level_clear(surface: pygame.Surface, game: Game) -> None:
    overlay = pygame.Surface(
        (config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA
    )
    overlay.fill((0, 0, 0, 180))
    surface.blit(overlay, (0, 0))

    render_text(
        surface,
        "잘했어요!",
        (config.SCREEN_WIDTH // 2, 180),
        config.FONT_TITLE,
        config.COLOR_HIGHLIGHT,
        bold=True,
        center=True,
        shadow=True,
    )
    render_text(
        surface,
        game.message or "통과!",
        (config.SCREEN_WIDTH // 2, 260),
        config.FONT_HEADER,
        config.COLOR_WHITE,
        center=True,
    )

    # 별점
    stars = game.last_stars
    cx = config.SCREEN_WIDTH // 2
    cy = 360
    for i in range(3):
        color = config.COLOR_HIGHLIGHT if i < stars else (80, 90, 110)
        _draw_star(surface, (cx - 100 + i * 100, cy), 38, color)

    # 시간 정보
    if game.time_limit is not None:
        info = f"걸린 시간: {game.elapsed_time:0.1f}초 / {int(game.time_limit)}초"
    else:
        info = f"걸린 시간: {game.elapsed_time:0.1f}초"
    render_text(
        surface,
        info,
        (config.SCREEN_WIDTH // 2, 440),
        config.FONT_BODY,
        config.COLOR_WHITE,
        center=True,
    )

    # 안내 텍스트 대신 버튼들
    if game.has_next_level():
        if game.control_mode == "hands":
            rect_retry = pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 510 - 27, 300, 54)
            rect_next = pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 580 - 27, 300, 54)

            is_next_h = (game.ui_hovered_action == "next_level")
            is_retry_h = (game.ui_hovered_action == "retry")

            draw_button(
                surface, rect_retry, "다시 도전",
                is_selected=is_retry_h,
                hover_progress=game.ui_hover_progress if is_retry_h else 0.0,
                font_size=config.FONT_BODY,
                border_radius=14
            )
            draw_button(
                surface, rect_next, "다음 단계",
                is_selected=is_next_h,
                hover_progress=game.ui_hover_progress if is_next_h else 0.0,
                font_size=config.FONT_BODY,
                border_radius=14
            )
        else:
            rect_retry = pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 490 - 27, 300, 54)
            rect_next = pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 555 - 27, 300, 54)
            rect_menu = pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 620 - 27, 300, 54)

            is_next_h = (game.ui_hovered_action == "next_level")
            is_retry_h = (game.ui_hovered_action == "retry")
            is_menu_h = (game.ui_hovered_action == "menu")

            draw_button(
                surface, rect_retry, "다시 도전",
                is_selected=is_retry_h,
                hover_progress=game.ui_hover_progress if is_retry_h else 0.0,
                font_size=config.FONT_BODY,
                border_radius=14
            )
            draw_button(
                surface, rect_next, "다음 단계",
                is_selected=is_next_h,
                hover_progress=game.ui_hover_progress if is_next_h else 0.0,
                font_size=config.FONT_BODY,
                border_radius=14
            )
            draw_button(
                surface, rect_menu, "메인 메뉴",
                is_selected=is_menu_h,
                hover_progress=game.ui_hover_progress if is_menu_h else 0.0,
                font_size=config.FONT_BODY,
                border_radius=14
            )

        # 5초 자동 다음 단계 카운트다운 표시
        if game.clear_screen_start is not None:
            elapsed = time.monotonic() - game.clear_screen_start
            rem = max(0.0, 5.0 - elapsed)
            if game.ui_hovered_action is None:
                countdown_str = f"{int(rem) + 1}초 후 다음 단계로 자동 진입합니다..."
            else:
                countdown_str = "자동 진입 대기 중 (선택 시 취소)..."
            
            render_text(
                surface,
                countdown_str,
                (config.SCREEN_WIDTH // 2, 680),
                config.FONT_SMALL,
                config.COLOR_HIGHLIGHT,
                center=True,
            )
    else:
        rect_retry = pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 510 - 27, 300, 54)
        rect_menu = pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 580 - 27, 300, 54)

        is_retry_h = (game.ui_hovered_action == "retry")
        is_menu_h = (game.ui_hovered_action == "menu")

        draw_button(
            surface, rect_retry, "다시 도전",
            is_selected=is_retry_h,
            hover_progress=game.ui_hover_progress if is_retry_h else 0.0,
            font_size=config.FONT_BODY,
            border_radius=14
        )
        draw_button(
            surface, rect_menu, "메인 메뉴",
            is_selected=is_menu_h,
            hover_progress=game.ui_hover_progress if is_menu_h else 0.0,
            font_size=config.FONT_BODY,
            border_radius=14
        )


def draw_game_over(surface: pygame.Surface, game: Game) -> None:
    overlay = pygame.Surface(
        (config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA
    )
    overlay.fill((0, 0, 0, 180))
    surface.blit(overlay, (0, 0))

    render_text(
        surface,
        "아쉬워요!",
        (config.SCREEN_WIDTH // 2, 220),
        config.FONT_TITLE,
        config.COLOR_DANGER,
        bold=True,
        center=True,
        shadow=True,
    )
    render_text(
        surface,
        game.message or "다시 한 번 도전해 볼까요?",
        (config.SCREEN_WIDTH // 2, 320),
        config.FONT_HEADER,
        config.COLOR_WHITE,
        center=True,
    )
    rect_retry = pygame.Rect(480 - 130, 480 - 28, 260, 56)
    rect_menu = pygame.Rect(800 - 130, 480 - 28, 260, 56)

    is_retry_h = (game.ui_hovered_action == "retry")
    is_menu_h = (game.ui_hovered_action == "menu")

    draw_button(
        surface, rect_retry, "다시 도전",
        is_selected=is_retry_h,
        hover_progress=game.ui_hover_progress if is_retry_h else 0.0,
        font_size=config.FONT_BODY,
        border_radius=14
    )
    draw_button(
        surface, rect_menu, "메인 메뉴",
        is_selected=is_menu_h,
        hover_progress=game.ui_hover_progress if is_menu_h else 0.0,
        font_size=config.FONT_BODY,
        border_radius=14
    )


def _draw_star(
    surface: pygame.Surface,
    center: Tuple[int, int],
    size: int,
    color: Tuple[int, int, int],
) -> None:
    import math

    cx, cy = center
    points = []
    for i in range(10):
        angle = -math.pi / 2 + i * math.pi / 5
        r = size if i % 2 == 0 else size * 0.45
        points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    pygame.draw.polygon(surface, color, points)
    pygame.draw.polygon(surface, (255, 255, 255), points, 2)


def draw_mode_select(surface: pygame.Surface, selected_index: int, username: str) -> None:
    """프로그램 시작 시 조작 모드를 선택하는 화면."""
    _draw_gradient_bg(surface)

    render_text(
        surface,
        "코로 잇는 수의 순서",
        (config.SCREEN_WIDTH // 2, 110),
        config.FONT_TITLE,
        config.COLOR_HIGHLIGHT,
        bold=True,
        center=True,
        shadow=True,
    )
    render_text(
        surface,
        f"안녕하세요, {username}님!",
        (config.SCREEN_WIDTH // 2, 190),
        config.FONT_HEADER,
        config.COLOR_WHITE,
        center=True,
    )
    render_text(
        surface,
        "조작 방법을 선택해 주세요",
        (config.SCREEN_WIDTH // 2, 245),
        config.FONT_BODY,
        config.COLOR_DIM,
        center=True,
    )

    modes = [
        ("코 추적 모드 (Nose Tracking)", "얼굴을 인식하여 코끝의 움직임으로 조작합니다.", "nose"),
        ("양손 추적 모드 (Two-Hand Tracking)", "양손의 검지 끝 움직임으로 조작합니다.", "hands"),
        ("건강 퀴즈 모드 (Health Quiz)", "양팔로 O/X 동작을 표현해 건강 퀴즈를 풉니다.", "quiz"),
    ]

    start_y = 310
    for i, (name, desc, _) in enumerate(modes):
        y = start_y + i * 114
        is_sel = i == selected_index
        bg_rect = pygame.Rect(0, 0, 600, 90)
        bg_rect.center = (config.SCREEN_WIDTH // 2, y)

        if is_sel:
            pygame.draw.rect(surface, config.COLOR_ACCENT, bg_rect, border_radius=18)
            pygame.draw.rect(surface, config.COLOR_WHITE, bg_rect, 3, border_radius=18)
            text_color = (30, 30, 30)
            desc_color = (50, 50, 50)
        else:
            pygame.draw.rect(surface, (45, 55, 90), bg_rect, border_radius=18)
            pygame.draw.rect(surface, (90, 110, 160), bg_rect, 2, border_radius=18)
            text_color = config.COLOR_WHITE
            desc_color = config.COLOR_DIM

        render_text(
            surface,
            name,
            (bg_rect.centerx, bg_rect.centery - 16),
            config.FONT_HUD,
            text_color,
            bold=is_sel,
            center=True,
        )
        render_text(
            surface,
            desc,
            (bg_rect.centerx, bg_rect.centery + 18),
            config.FONT_SMALL,
            desc_color,
            center=True,
        )

    render_text(
        surface,
        "←/→ 또는 ↑/↓ 이동 · Enter / Space 선택",
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT - 60),
        config.FONT_SMALL,
        config.COLOR_DIM,
        center=True,
    )


def draw_user_select(surface: pygame.Surface, selected_index: int) -> None:
    """프로그램 시작 시 사용자를 선택하는 화면."""
    _draw_gradient_bg(surface)

    render_text(
        surface,
        "코로 잇는 수의 순서",
        (config.SCREEN_WIDTH // 2, 80),
        config.FONT_TITLE,
        config.COLOR_HIGHLIGHT,
        bold=True,
        center=True,
        shadow=True,
    )
    render_text(
        surface,
        "이름을 선택해 주세요",
        (config.SCREEN_WIDTH // 2, 160),
        config.FONT_HEADER,
        config.COLOR_WHITE,
        center=True,
    )

    users = ["홍길동", "심춘향", "전우치", "박씨부인", "관리자 모드"]

    start_y = 240
    card_w, card_h = 450, 70
    spacing = 82
    for i, name in enumerate(users):
        y = start_y + i * spacing
        is_sel = (i == selected_index)
        bg_rect = pygame.Rect(0, 0, card_w, card_h)
        bg_rect.center = (config.SCREEN_WIDTH // 2, y)

        if is_sel:
            border_color = config.COLOR_SUCCESS if name == "관리자 모드" else config.COLOR_ACCENT
            pygame.draw.rect(surface, border_color, bg_rect, border_radius=18)
            pygame.draw.rect(surface, config.COLOR_WHITE, bg_rect, 3, border_radius=18)
            text_color = (30, 30, 30)
        else:
            bg_color = (35, 45, 75) if name == "관리자 모드" else (45, 55, 90)
            pygame.draw.rect(surface, bg_color, bg_rect, border_radius=18)
            border_col = (70, 90, 140) if name == "관리자 모드" else (90, 110, 160)
            pygame.draw.rect(surface, border_col, bg_rect, 2, border_radius=18)
            text_color = config.COLOR_HIGHLIGHT if name == "관리자 모드" else config.COLOR_WHITE

        render_text(
            surface,
            name,
            (bg_rect.centerx, bg_rect.centery),
            config.FONT_HUD,
            text_color,
            bold=is_sel,
            center=True,
        )

    render_text(
        surface,
        "↑/↓ 이동 · Enter / Space 선택",
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT - 45),
        config.FONT_SMALL,
        config.COLOR_DIM,
        center=True,
    )


def draw_admin_mode(surface: pygame.Surface, records: list, page: int, total_pages: int) -> None:
    """관리자 모드 플레이 기록 화면."""
    _draw_gradient_bg(surface)

    # 타이틀
    render_text(
        surface,
        "관리자 모드 - 플레이 기록",
        (config.SCREEN_WIDTH // 2, 50),
        config.FONT_HEADER,
        config.COLOR_HIGHLIGHT,
        bold=True,
        center=True,
        shadow=True,
    )
    
    # 도움말
    render_text(
        surface,
        "이전/다음 페이지: ← / → 키  ·  기록 초기화: C 키  ·  나가기: ESC 키",
        (config.SCREEN_WIDTH // 2, 100),
        config.FONT_SMALL,
        config.COLOR_WHITE,
        center=True,
    )

    # 테이블 헤더 그리기
    headers = [
        ("번호", 80),
        ("플레이어", 150),
        ("스테이지", 120),
        ("조작 모드", 120),
        ("결과", 100),
        ("소요 시간", 140),
        ("별점", 140),
        ("날짜/시간", 210)
    ]
    
    # 헤더들 총 너비 계산
    total_w = sum(w for _, w in headers)
    start_x = (config.SCREEN_WIDTH - total_w) // 2
    header_y = 150
    row_h = 42

    # 헤더 그리기
    curr_x = start_x
    for name, w in headers:
        rect = pygame.Rect(curr_x, header_y, w, row_h)
        pygame.draw.rect(surface, (30, 40, 70), rect)
        pygame.draw.rect(surface, (90, 110, 160), rect, 1)
        render_text(
            surface,
            name,
            (rect.centerx, rect.centery),
            config.FONT_SMALL,
            config.COLOR_HIGHLIGHT,
            bold=True,
            center=True,
        )
        curr_x += w

    # 레코드 데이터 그리기
    if not records:
        empty_rect = pygame.Rect(start_x, header_y + row_h, total_w, row_h * 10)
        pygame.draw.rect(surface, (25, 30, 50), empty_rect)
        pygame.draw.rect(surface, (90, 110, 160), empty_rect, 1)
        render_text(
            surface,
            "기록이 없습니다. 플레이 결과가 여기에 저장됩니다.",
            (empty_rect.centerx, empty_rect.centery),
            config.FONT_BODY,
            config.COLOR_DIM,
            center=True,
        )
    else:
        # 현재 페이지의 레코드 범위 가져오기
        start_idx = page * 10
        end_idx = min(len(records), start_idx + 10)
        page_records = records[start_idx:end_idx]

        for i in range(10):
            row_y = header_y + row_h + i * row_h
            row_rect = pygame.Rect(start_x, row_y, total_w, row_h)
            
            # 홀수/짝수 줄 배경 교차
            bg_color = (35, 45, 75) if i % 2 == 0 else (25, 30, 50)
            pygame.draw.rect(surface, bg_color, row_rect)
            pygame.draw.rect(surface, (60, 80, 120), row_rect, 1)
            
            if i < len(page_records):
                record = page_records[i]
                rec_num = start_idx + i + 1
                
                # 별점 문자열
                stars_val = record.get("stars", 0)
                stars_str = "★" * stars_val + "☆" * (3 - stars_val)
                
                # 결과 컬러
                status = record.get("status", "성공")
                status_color = config.COLOR_SUCCESS if status == "성공" else config.COLOR_DANGER
                
                # 시간 포맷
                time_val = record.get("elapsed_time", 0.0)
                time_str = f"{time_val:0.1f}초"
                
                row_data = [
                    (str(rec_num), config.COLOR_WHITE, False),
                    (str(record.get("username", "")), config.COLOR_WHITE, True),
                    (f"Stage {record.get('level_id', 1)}", config.COLOR_WHITE, False),
                    (str(record.get("control_mode", "")), config.COLOR_WHITE, False),
                    (status, status_color, True),
                    (time_str, config.COLOR_WHITE, False),
                    (stars_str, config.COLOR_ACCENT if stars_val > 0 else config.COLOR_DIM, False),
                    (str(record.get("timestamp", "")), config.COLOR_WHITE, False)
                ]
                
                curr_x = start_x
                for col_idx, (val, color, is_bold) in enumerate(row_data):
                    cell_w = headers[col_idx][1]
                    cell_rect = pygame.Rect(curr_x, row_y, cell_w, row_h)
                    render_text(
                        surface,
                        val,
                        (cell_rect.centerx, cell_rect.centery),
                        config.FONT_SMALL,
                        color,
                        bold=is_bold,
                        center=True,
                    )
                    curr_x += cell_w

    # 페이지 정보 푸터
    footer_y = header_y + row_h + 10 * row_h + 20
    total_records = len(records)
    if total_records > 0:
        start_disp = start_idx + 1
        end_disp = end_idx
        footer_str = f"총 {total_records}개 기록 중 {start_disp}~{end_disp} 표시  |  페이지 {page + 1} / {total_pages}"
    else:
        footer_str = "기록 0개  |  페이지 0 / 0"
        
    render_text(
        surface,
        footer_str,
        (config.SCREEN_WIDTH // 2, footer_y),
        config.FONT_SMALL,
        config.COLOR_DIM,
        center=True,
    )


def draw_quiz(surface: pygame.Surface, game: Game, frame_rgb=None) -> None:
    """건강 퀴즈 진행 화면."""
    draw_camera_background(surface, frame_rgb, alpha=110)

    if game.quiz_current_index < len(game.quiz_questions):
        q_data = game.quiz_questions[game.quiz_current_index]
        
        # 질문 카드 배경
        q_rect = pygame.Rect(config.SCREEN_WIDTH // 2 - 400, 40, 800, 160)
        pygame.draw.rect(surface, (25, 30, 50), q_rect, border_radius=18)
        pygame.draw.rect(surface, config.COLOR_PRIMARY, q_rect, 3, border_radius=18)
        
        # 문제 번호
        render_text(
            surface,
            f"문제 {game.quiz_current_index + 1} / 5",
            (config.SCREEN_WIDTH // 2, 70),
            config.FONT_BODY,
            config.COLOR_HIGHLIGHT,
            bold=True,
            center=True,
        )
        
        # 질문 텍스트 (자동 줄바꿈 지원)
        render_text_wrapped(
            surface,
            q_data["q"],
            (config.SCREEN_WIDTH // 2, 130),
            config.FONT_HEADER - 6,
            config.COLOR_WHITE,
            max_width=740,
            bold=True,
            center=True,
        )

        # O / X 카드 그리기
        o_center = (360, 400)
        o_radius = 90
        
        x_center = (920, 400)
        x_radius = 90

        # O 카드 채우기/윤곽선
        is_o_detected = (game.quiz_pose_detected == "O")
        o_fill = (40, 150, 70) if is_o_detected else (25, 60, 40)
        o_ring = config.COLOR_SUCCESS if is_o_detected else (50, 120, 80)
        pygame.draw.circle(surface, (0, 0, 0), (o_center[0] + 3, o_center[1] + 4), o_radius + 4)
        pygame.draw.circle(surface, o_fill, o_center, o_radius)
        pygame.draw.circle(surface, o_ring, o_center, o_radius, 5)
        
        render_text(
            surface,
            "O",
            o_center,
            80,
            config.COLOR_WHITE,
            bold=True,
            center=True,
        )

        # X 카드 채우기/윤곽선
        is_x_detected = (game.quiz_pose_detected == "X")
        x_fill = (180, 50, 60) if is_x_detected else (60, 25, 30)
        x_ring = config.COLOR_DANGER if is_x_detected else (130, 50, 60)
        pygame.draw.circle(surface, (0, 0, 0), (x_center[0] + 3, x_center[1] + 4), x_radius + 4)
        pygame.draw.circle(surface, x_fill, x_center, x_radius)
        pygame.draw.circle(surface, x_ring, x_center, x_radius, 5)
        
        render_text(
            surface,
            "X",
            x_center,
            80,
            config.COLOR_WHITE,
            bold=True,
            center=True,
        )

        # 게이지 그리기
        if game.quiz_pose_hold_progress > 0.0:
            prog = min(1.0, game.quiz_pose_hold_progress)
            import math
            start = -math.pi / 2
            end = start + 2 * math.pi * prog
            thickness = 8
            
            if is_o_detected:
                arc_rect = pygame.Rect(o_center[0] - o_radius - 12, o_center[1] - o_radius - 12, (o_radius + 12) * 2, (o_radius + 12) * 2)
                try:
                    pygame.draw.arc(surface, config.COLOR_HIGHLIGHT, arc_rect, start, end, thickness)
                except Exception:
                    pass
            elif is_x_detected:
                arc_rect = pygame.Rect(x_center[0] - x_radius - 12, x_center[1] - x_radius - 12, (x_radius + 12) * 2, (x_radius + 12) * 2)
                try:
                    pygame.draw.arc(surface, config.COLOR_HIGHLIGHT, arc_rect, start, end, thickness)
                except Exception:
                    pass

        # 하단 포즈 가이드
        guide_y = 570
        if game.quiz_state == "question":
            if game.quiz_pose_detected == "O":
                guide_text = "O 선택 중... 가만히 계세요!"
                guide_color = config.COLOR_HIGHLIGHT
            elif game.quiz_pose_detected == "X":
                guide_text = "X 선택 중... 가만히 계세요!"
                guide_color = config.COLOR_HIGHLIGHT
            else:
                guide_text = "양팔을 머리 위로 모아 O를 그리거나, 양팔을 교차해서 X를 만드세요!"
                guide_color = config.COLOR_WHITE
            
            guide_rect = pygame.Rect(config.SCREEN_WIDTH // 2 - 380, guide_y - 25, 760, 50)
            pygame.draw.rect(surface, (20, 24, 40, 160), guide_rect, border_radius=10)
            render_text(
                surface,
                guide_text,
                (config.SCREEN_WIDTH // 2, guide_y),
                config.FONT_BODY - 4,
                guide_color,
                center=True,
            )

        # 피드백 카드 (정답/오답 설명)
        if game.quiz_state == "feedback":
            fb_overlay = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA)
            fb_overlay.fill((0, 0, 0, 200))
            surface.blit(fb_overlay, (0, 0))
            
            is_correct = (game.quiz_selected_answer == q_data["a"])
            
            fb_rect = pygame.Rect(config.SCREEN_WIDTH // 2 - 420, config.SCREEN_HEIGHT // 2 - 200, 840, 400)
            pygame.draw.rect(surface, (20, 25, 45), fb_rect, border_radius=24)
            fb_border = config.COLOR_SUCCESS if is_correct else config.COLOR_DANGER
            pygame.draw.rect(surface, fb_border, fb_rect, 4, border_radius=24)
            
            result_str = "정답입니다! 🎉" if is_correct else "아쉬워요! 틀렸습니다. 😢"
            result_color = config.COLOR_SUCCESS if is_correct else config.COLOR_DANGER
            render_text(
                surface,
                result_str,
                (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2 - 130),
                config.FONT_TITLE - 10,
                result_color,
                bold=True,
                center=True,
            )
            
            render_text(
                surface,
                f"정답: {q_data['a']}",
                (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2 - 50),
                config.FONT_HEADER - 10,
                config.COLOR_HIGHLIGHT,
                bold=True,
                center=True,
            )
            
            desc_y = config.SCREEN_HEIGHT // 2 + 35
            render_text_wrapped(
                surface,
                q_data["desc"],
                (config.SCREEN_WIDTH // 2, desc_y),
                config.FONT_BODY,
                config.COLOR_WHITE,
                max_width=780,
                center=True,
            )

            render_text(
                surface,
                "잠시 후 다음 문제로 넘어갑니다...",
                (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2 + 150),
                config.FONT_SMALL,
                config.COLOR_DIM,
                center=True,
            )

    # 검지 커서 렌더링
    if game.cursor_active:
        import time
        elapsed = time.monotonic()
        for cx, cy, ctype in game.active_cursors:
            _draw_hand_cursor(surface, (cx, cy), is_left=(ctype == "left"), elapsed=elapsed)


def draw_quiz_clear(surface: pygame.Surface, game: Game) -> None:
    """건강 퀴즈 최종 완료 화면."""
    _draw_gradient_bg(surface)

    render_text(
        surface,
        "퀴즈 완료!",
        (config.SCREEN_WIDTH // 2, 170),
        config.FONT_TITLE,
        config.COLOR_HIGHLIGHT,
        bold=True,
        center=True,
        shadow=True,
    )
    
    score_str = f"5문제 중 {game.quiz_score}문제를 맞췄습니다!"
    render_text(
        surface,
        score_str,
        (config.SCREEN_WIDTH // 2, 270),
        config.FONT_HEADER,
        config.COLOR_WHITE,
        center=True,
    )

    stars = game.quiz_score
    cx = config.SCREEN_WIDTH // 2
    cy = 380
    star_count = 0
    if stars == 5:
        star_count = 3
    elif stars >= 3:
        star_count = 2
    elif stars >= 1:
        star_count = 1
        
    for i in range(3):
        color = config.COLOR_HIGHLIGHT if i < star_count else (80, 90, 110)
        _draw_star(surface, (cx - 100 + i * 100, cy), 38, color)

    rect_retry = pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 510 - 27, 300, 54)
    rect_exit = pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 580 - 27, 300, 54)

    is_retry_h = (game.ui_hovered_action == "quiz_retry")
    is_exit_h = (game.ui_hovered_action == "quiz_exit")

    draw_button(
        surface, rect_retry, "다시 도전",
        is_selected=is_retry_h,
        hover_progress=game.ui_hover_progress if is_retry_h else 0.0,
        font_size=config.FONT_BODY,
        border_radius=14
    )
    draw_button(
        surface, rect_exit, "메뉴로 가기",
        is_selected=is_exit_h,
        hover_progress=game.ui_hover_progress if is_exit_h else 0.0,
        font_size=config.FONT_BODY,
        border_radius=14
    )
    
    if game.cursor_active:
        import time
        elapsed = time.monotonic()
        for cx, cy, ctype in game.active_cursors:
            _draw_hand_cursor(surface, (cx, cy), is_left=(ctype == "left"), elapsed=elapsed)
