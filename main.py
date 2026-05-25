"""코로 잇는 수의 순서 - 메인 진입점.

실행:
    python main.py
"""
from __future__ import annotations

import os
import sys
import threading
import time
import traceback
from typing import Callable, Optional, Tuple, TypeVar

# 윈도우가 모니터 가운데에 뜨도록 (멀티/4K 환경에서 잘 안 보이는 문제 방지)
os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
# OpenCV MSMF 백엔드는 Windows 첫 실행에서 자주 행 → 완전히 비활성화.
os.environ.setdefault("OPENCV_VIDEOIO_PRIORITY_MSMF", "0")
# DSHOW 우선
os.environ.setdefault("OPENCV_VIDEOIO_PRIORITY_DSHOW", "1000")

import numpy as np
import pygame

from src import config, ui
from src.camera import Camera
from src.game import Game


T = TypeVar("T")


def run_with_loading(
    screen: pygame.Surface,
    label: str,
    work: Callable[[], T],
    timeout: float = 60.0,
) -> Tuple[Optional[T], Optional[BaseException]]:
    """`work`를 백그라운드 스레드에서 실행하면서 로딩 화면을 계속 갱신.

    완료(또는 timeout)될 때까지 매 프레임 spinner를 그려서 윈도우가
    "응답 없음"으로 표시되지 않게 한다.
    """
    result: list = [None]
    error: list = [None]

    def runner() -> None:
        try:
            result[0] = work()
        except BaseException as exc:  # noqa: BLE001
            error[0] = exc

    th = threading.Thread(target=runner, daemon=True)
    th.start()

    spinner_chars = ["·   ", "··  ", "··· ", "····"]
    t0 = time.monotonic()
    while th.is_alive():
        if time.monotonic() - t0 > timeout:
            break
        # 사용자가 창 닫기 버튼을 누르면 종료할 수 있게 이벤트 펌프
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                # 스레드는 데몬이므로 그대로 두고 종료 신호만 반환
                error[0] = KeyboardInterrupt("user closed window")
                return None, error[0]
        idx = int((time.monotonic() - t0) * 4) % len(spinner_chars)
        elapsed = time.monotonic() - t0
        step = f"{label}  {spinner_chars[idx]}  ({elapsed:0.1f}s)"
        show_loading(screen, step)
        pygame.time.wait(80)
    th.join(timeout=0.1)
    return result[0], error[0]

try:
    from src.nose_tracker import NoseTracker
    from src.hand_tracker import HandTracker
except ImportError as exc:
    NoseTracker = None  # type: ignore[assignment]
    HandTracker = None  # type: ignore[assignment]
    _IMPORT_ERROR = exc
else:
    _IMPORT_ERROR = None


def show_loading(screen: pygame.Surface, step: str) -> None:
    """초기화 동안 사용자에게 진행 상황을 알리는 로딩 화면."""
    screen.fill(config.COLOR_BG)
    # 영문 + 한글 동시 표기 (폰트 미로딩 시에도 최소 영문은 보이게)
    ui.render_text(
        screen,
        "LOADING...",
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2 - 60),
        config.FONT_TITLE,
        config.COLOR_HIGHLIGHT,
        bold=True,
        center=True,
        shadow=True,
    )
    ui.render_text(
        screen,
        "잠시만 기다려 주세요",
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2),
        config.FONT_HEADER,
        config.COLOR_WHITE,
        center=True,
    )
    ui.render_text(
        screen,
        step,
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2 + 80),
        config.FONT_BODY,
        config.COLOR_ACCENT,
        center=True,
    )
    pygame.display.flip()
    # OS에 윈도우 그리기 기회를 줘서 검정 깜빡임을 줄임
    pygame.event.pump()


def _normalized_to_screen(
    norm: Optional[Tuple[float, float]]
) -> Optional[Tuple[float, float]]:
    if norm is None:
        return None
    x = norm[0] * config.SCREEN_WIDTH
    y = norm[1] * config.SCREEN_HEIGHT
    return (x, y)


def show_fatal_message(screen: pygame.Surface, message: str) -> None:
    screen.fill(config.COLOR_BG)
    ui.render_text(
        screen,
        "문제가 생겼어요",
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2 - 60),
        config.FONT_HEADER,
        config.COLOR_DANGER,
        bold=True,
        center=True,
    )
    ui.render_text(
        screen,
        message,
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2 + 10),
        config.FONT_BODY,
        config.COLOR_WHITE,
        center=True,
    )
    ui.render_text(
        screen,
        "아무 키나 누르면 종료됩니다.",
        (config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2 + 80),
        config.FONT_SMALL,
        config.COLOR_DIM,
        center=True,
    )
    pygame.display.flip()
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type in (pygame.KEYDOWN, pygame.QUIT):
                waiting = False
                break


def show_user_select(screen: pygame.Surface) -> str:
    """프로그램 시작 시 키보드로 유저 이름을 선택하도록 하는 화면."""
    clock = pygame.time.Clock()
    selected_index = 0
    users = ["홍길동", "심춘향", "전우치", "박씨부인", "admin"]
    pygame.mouse.set_visible(False)
    
    waiting = True
    while waiting:
        # 키보드 이벤트 처리
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w, pygame.K_LEFT, pygame.K_a):
                    selected_index = (selected_index - 1) % len(users)
                elif event.key in (pygame.K_DOWN, pygame.K_s, pygame.K_RIGHT, pygame.K_d):
                    selected_index = (selected_index + 1) % len(users)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                    waiting = False
                    break
                elif event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit(0)
        
        ui.draw_user_select(screen, selected_index)
        pygame.display.flip()
        clock.tick(config.FPS)
        
    return users[selected_index]


def show_admin_mode(screen: pygame.Surface) -> None:
    """관리자 모드 기록 뷰어 루프."""
    clock = pygame.time.Clock()
    page = 0
    pygame.mouse.set_visible(False)
    
    from src.records import load_records, clear_records
    
    waiting = True
    while waiting:
        records = load_records()
        records = list(reversed(records))  # 최신 기록이 위로 가도록 정렬
        
        total_records = len(records)
        total_pages = max(1, (total_records + 9) // 10)
        
        if page >= total_pages:
            page = max(0, total_pages - 1)
            
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    page = max(0, page - 1)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    page = min(total_pages - 1, page + 1)
                elif event.key == pygame.K_c:
                    clear_records()
                    page = 0
                elif event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                    waiting = False
                    break
                    
        ui.draw_admin_mode(screen, records, page, total_pages)
        pygame.display.flip()
        clock.tick(config.FPS)


def show_mode_select(screen: pygame.Surface, username: str) -> str:
    """프로그램 시작 시 키보드로 코 추적 / 양손 추적 모드를 선택하도록 하는 화면."""
    clock = pygame.time.Clock()
    selected_index = 0
    modes = ["nose", "hands", "quiz"]
    pygame.mouse.set_visible(False)
    
    waiting = True
    while waiting:
        # 키보드 이벤트 처리
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w, pygame.K_LEFT, pygame.K_a):
                    selected_index = (selected_index - 1) % len(modes)
                elif event.key in (pygame.K_DOWN, pygame.K_s, pygame.K_RIGHT, pygame.K_d):
                    selected_index = (selected_index + 1) % len(modes)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                    waiting = False
                    break
                elif event.key == pygame.K_ESCAPE:
                    return "back"
        
        ui.draw_mode_select(screen, selected_index, username)
        pygame.display.flip()
        clock.tick(config.FPS)
        
    return modes[selected_index]


def main() -> int:
    pygame.init()
    pygame.display.set_caption("코로 잇는 수의 순서 - Nose Number Connect")
    screen = pygame.display.set_mode(
        (config.SCREEN_WIDTH, config.SCREEN_HEIGHT),
        pygame.FULLSCREEN | pygame.SCALED,
        vsync=1,
    )
    pygame.mouse.set_visible(False)
    clock = pygame.time.Clock()

    while True:
        # 사용자 및 조작 모드 키보드 선택 루프
        while True:
            user_choice = show_user_select(screen)
            if user_choice == "admin":
                show_admin_mode(screen)
                continue
            
            control_mode = show_mode_select(screen, username=user_choice)
            if control_mode == "back":
                continue
                
            username = user_choice
            break

        # 첫 프레임을 즉시 보여줘서 사용자가 "검정 화면"으로 오해하지 않게 함
        show_loading(screen, "준비 중... (1/4)")

        if NoseTracker is None or HandTracker is None:
            show_fatal_message(
                screen,
                f"mediapipe 또는 관련 의존성 설치가 필요해요: {_IMPORT_ERROR}",
            )
            pygame.quit()
            return 1

        camera = Camera()
        camera_result, camera_err = run_with_loading(
            screen,
            "카메라를 여는 중... (2/4)",
            camera.open,
            timeout=45.0,
        )
        if isinstance(camera_err, KeyboardInterrupt):
            camera.release()
            pygame.quit()
            return 0
        if not camera_result:
            show_fatal_message(
                screen,
                "카메라를 열 수 없어요. Zoom/Teams/브라우저 등 카메라를 쓰는 "
                "다른 앱을 닫고 다시 실행해 주세요.",
            )
            pygame.quit()
            return 2

        # 모델 초기화 백그라운드에서 진행
        def _init_tracker():
            if control_mode == "nose":
                return NoseTracker(smoothing=0.4)
            else:
                return HandTracker(smoothing=0.4)

        loading_msg = (
            "코 추적 모델을 불러오는 중... (3/4)"
            if control_mode == "nose"
            else "양손 추적 모델을 불러오는 중... (3/4)"
        )
        tracker, tracker_err = run_with_loading(
            screen,
            loading_msg,
            _init_tracker,
            timeout=30.0,
        )
        if isinstance(tracker_err, KeyboardInterrupt):
            camera.release()
            pygame.quit()
            return 0
        if tracker is None or tracker_err is not None:
            tracker_name = "코 추적" if control_mode == "nose" else "양손 추적"
            show_fatal_message(
                screen, f"{tracker_name} 초기화 실패: {tracker_err}"
            )
            camera.release()
            pygame.quit()
            return 3

        # MediaPipe 워밍업도 백그라운드에서. 첫 호출이 가장 느리다 (3~10초).
        def _warmup() -> None:
            dummy = np.zeros((480, 640, 3), dtype=np.uint8)
            try:
                tracker.track(dummy)
            except Exception:
                pass

        run_with_loading(screen, "워밍업 중... (4/4)", _warmup, timeout=30.0)

        game = Game()
        game.username = username
        game.control_mode = control_mode
        
        # 퀴즈 모드로 진입한 경우 즉시 퀴즈 시작
        if control_mode == "quiz":
            game.start_quiz()
            
        running = True
        try:
            while running:
                dt = clock.tick(config.FPS) / 1000.0
                elapsed_wall = time.monotonic()

                # 카메라 + 추적
                frame = camera.read()
                visible = False
                cursor_positions = []
                if frame is not None:
                    if control_mode == "nose":
                        norm, visible = tracker.track(frame)
                        if norm is not None and visible:
                            screen_pos = _normalized_to_screen(norm)
                            if screen_pos is not None:
                                cursor_positions.append((screen_pos, "nose"))
                    else:  # "hands" 및 "quiz"
                        hands_data, visible = tracker.track(frame)
                        for norm, side in hands_data:
                            screen_pos = _normalized_to_screen(norm)
                            if screen_pos is not None:
                                cursor_positions.append((screen_pos, side))

                # 이벤트 처리
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                        game.exit_to_startup = False
                        break
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_F11 or (
                            event.key == pygame.K_RETURN
                            and (event.mod & pygame.KMOD_ALT)
                        ):
                            pygame.display.toggle_fullscreen()
                            continue
                        running = handle_key(event, game) and running

                # 게임 종료/메뉴 복귀 플래그 체크
                if game.exit_to_startup:
                    running = False
                    
                if not running:
                    break

                # 게임 상태 업데이트
                game.update(cursor_positions, visible, dt)
                game.update_post(time.monotonic())

                # 렌더링
                screen.fill(config.COLOR_BG)
                if game.state == config.STATE_QUIZ:
                    ui.draw_quiz(screen, game, frame_rgb=frame)
                elif game.state == config.STATE_QUIZ_CLEAR:
                    ui.draw_quiz_clear(screen, game)
                elif game.state == config.STATE_MENU:
                    ui.draw_menu(screen, game, game.menu_selection, frame_rgb=frame)
                elif game.state == config.STATE_LEVEL_SELECT:
                    ui.draw_level_select(
                        screen, game, game.level_select_index, frame_rgb=frame
                    )
                elif game.state == config.STATE_HELP:
                    ui.draw_help(screen, game, frame_rgb=frame)
                elif game.state == config.STATE_COUNTDOWN:
                    ui.draw_countdown(screen, game, frame_rgb=frame)
                elif game.state == config.STATE_PLAYING:
                    ui.draw_playing(screen, game, frame_rgb=frame, elapsed=elapsed_wall)
                elif game.state == config.STATE_PAUSED:
                    ui.draw_playing(screen, game, frame_rgb=frame, elapsed=elapsed_wall)
                    ui.draw_paused(screen, game, frame_rgb=frame)
                elif game.state == config.STATE_LEVEL_CLEAR:
                    ui.draw_playing(screen, game, frame_rgb=frame, elapsed=elapsed_wall)
                    ui.draw_level_clear(screen, game)
                elif game.state == config.STATE_GAME_OVER:
                    ui.draw_playing(screen, game, frame_rgb=frame, elapsed=elapsed_wall)
                    ui.draw_game_over(screen, game)

                pygame.display.flip()
        except Exception:
            traceback.print_exc()
        finally:
            try:
                pygame.mouse.set_visible(True)
            except Exception:
                pass
            try:
                tracker.close()
            except Exception:
                pass
            camera.release()
            
        if not game.exit_to_startup:
            break
            
    pygame.quit()
    return 0


def handle_key(event: pygame.event.Event, game: Game) -> bool:
    """키 입력 처리. False를 반환하면 종료."""
    key = event.key

    if game.state == config.STATE_QUIZ or game.state == config.STATE_QUIZ_CLEAR:
        if key == pygame.K_ESCAPE:
            game.exit_to_startup = True
        return True

    if game.state == config.STATE_MENU:
        if key == pygame.K_ESCAPE:
            return False
        if key in (pygame.K_DOWN, pygame.K_s):
            game.menu_selection = (game.menu_selection + 1) % len(ui.MENU_ITEMS)
        elif key in (pygame.K_UP, pygame.K_w):
            game.menu_selection = (game.menu_selection - 1) % len(ui.MENU_ITEMS)
        elif key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            _, action = ui.MENU_ITEMS[game.menu_selection]
            if action == "start":
                game.start_level(1)
            elif action == "level_select":
                game.to_level_select()
            elif action == "help":
                game.to_help()
            elif action == "quit":
                return False
        return True

    if game.state == config.STATE_LEVEL_SELECT:
        if key == pygame.K_ESCAPE:
            game.to_menu()
        elif key in (pygame.K_DOWN, pygame.K_s):
            game.level_select_index = (game.level_select_index + 1) % len(config.LEVELS)
        elif key in (pygame.K_UP, pygame.K_w):
            game.level_select_index = (game.level_select_index - 1) % len(config.LEVELS)
        elif key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            level_id = config.LEVELS[game.level_select_index]["id"]
            game.start_level(level_id)
        return True

    if game.state == config.STATE_HELP:
        if key == pygame.K_ESCAPE:
            game.to_menu()
        return True

    if game.state == config.STATE_COUNTDOWN:
        if key == pygame.K_ESCAPE:
            game.to_menu()
        return True

    if game.state == config.STATE_PLAYING:
        if key == pygame.K_ESCAPE:
            game.to_menu()
        elif key == pygame.K_SPACE:
            game.pause()
        elif key == pygame.K_r:
            game.retry_level()
        return True

    if game.state == config.STATE_PAUSED:
        if key == pygame.K_ESCAPE:
            game.to_menu()
        elif key == pygame.K_SPACE:
            game.resume()
        elif key == pygame.K_r:
            game.retry_level()
        return True

    if game.state == config.STATE_LEVEL_CLEAR:
        if key == pygame.K_ESCAPE:
            game.to_menu()
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if game.has_next_level():
                game.advance_level()
            else:
                game.to_menu()
        elif key == pygame.K_r:
            game.retry_level()
        return True

    if game.state == config.STATE_GAME_OVER:
        if key == pygame.K_ESCAPE:
            game.to_menu()
        elif key == pygame.K_r or key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            game.retry_level()
        return True

    return True


if __name__ == "__main__":
    sys.exit(main())
