"""게임 상태 머신: 메뉴/플레이/일시정지/완료 처리"""
from __future__ import annotations

import time
from typing import List, Optional, Tuple

from . import config
from .dot import Dot
from .level import create_level_dots, get_level_definition


QUIZ_QUESTIONS = [
    {
        "q": "식사하기 전과 외출 후에는 손을 깨끗이 씻어야 합니다.",
        "a": "O",
        "desc": "손에 있는 세균을 없애기 위해 꼭 씻어야 해요."
    },
    {
        "q": "기침을 할 때는 다른 사람을 향해 그냥 해도 괜찮습니다.",
        "a": "X",
        "desc": "기침할 때는 옷소매나 휴지로 입과 코를 가려야 해요."
    },
    {
        "q": "양치질은 아침에 일어나서 하루에 한 번만 하면 충분합니다.",
        "a": "X",
        "desc": "하루에 3번, 식사 후에 꼭 양치질을 해야 해요."
    },
    {
        "q": "일주일에 3번 이상 규칙적으로 운동하는 것이 좋습니다.",
        "a": "O",
        "desc": "규칙적인 운동은 몸과 마음을 건강하게 만들어요."
    },
    {
        "q": "불을 끄고 누워서 스마트폰을 가까이 보는 것은 눈 건강에 좋습니다.",
        "a": "X",
        "desc": "어두운 곳에서 스마트폰을 보면 눈이 많이 나빠져요."
    },
    {
        "q": "매일 밤 일찍 잠자리에 들고 푹 자는 것은 성장에 좋습니다.",
        "a": "O",
        "desc": "규칙적인 수면은 키를 크고 튼튼하게 도와줘요."
    },
    {
        "q": "탄산음료나 단 과자를 매일 많이 먹는 것은 몸에 이롭습니다.",
        "a": "X",
        "desc": "단 음식은 충치와 비만의 원인이 될 수 있어요."
    },
    {
        "q": "상처가 났을 때는 소독 후 밴드를 붙여야 합니다.",
        "a": "O",
        "desc": "세균 감염을 막기 위해 깨끗하게 소독해야 해요."
    }
]


class Game:
    """게임 진행 상태와 로직을 보관한다.

    렌더링은 UI 모듈이 담당하고, 본 클래스는 데이터 + 상태 전이만 처리한다.
    """

    def __init__(self):
        self.state: str = config.STATE_MENU
        self.previous_state: str = config.STATE_MENU
        self.current_level_id: int = 1
        self.dots: List[Dot] = []
        self.next_order_index: int = 0
        self.connection_path: List[Tuple[float, float]] = []
        self.start_time: Optional[float] = None
        self.elapsed_time: float = 0.0
        self.time_limit: Optional[float] = None
        self.face_visible: bool = True
        self.face_missing_since: Optional[float] = None
        self.error_flash_until: float = 0.0
        self.last_correct_at: float = 0.0
        self.last_cursor: Tuple[float, float] = (
            config.SCREEN_WIDTH / 2,
            config.SCREEN_HEIGHT / 2,
        )
        self.cursor_active: bool = False
        self.hovered_dot: Optional[Dot] = None
        self.hover_start: Optional[float] = None
        self.menu_selection: int = 0
        self.level_select_index: int = 0
        self.last_stars: int = 0
        self.countdown_start: float = 0.0
        self.message: str = ""
        self.ui_hovered_action: Optional[str] = None
        self.ui_hover_progress: float = 0.0
        self.mistakes_on_current_step: int = 0
        self.clear_screen_start: Optional[float] = None
        self.control_mode: str = "nose"
        self.active_cursors: List[Tuple[float, float, str]] = []
        self.username: str = "홍길동"
        self.total_mistakes: int = 0
        self.exit_to_startup: bool = False
        
        # 퀴즈 관련 상태
        self.quiz_questions: List[dict] = []
        self.quiz_current_index: int = 0
        self.quiz_score: int = 0
        self.quiz_state: str = "question"  # "question" | "feedback"
        self.quiz_feedback_until: float = 0.0
        self.quiz_pose_hold_progress: float = 0.0
        self.quiz_selected_answer: Optional[str] = None
        self.quiz_pose_detected: Optional[str] = None

    def _reset_hover_states(self) -> None:
        self.hovered_dot = None
        self.hover_start = None
        self.ui_hovered_action = None
        self.ui_hover_progress = 0.0
        self.clear_screen_start = None

    # ----------------------- 상태 전이 -----------------------
    def to_menu(self) -> None:
        self.state = config.STATE_MENU
        self.dots = []
        self.connection_path = []
        self.next_order_index = 0
        self._reset_hover_states()

    def to_level_select(self) -> None:
        self.state = config.STATE_LEVEL_SELECT
        self._reset_hover_states()

    def to_help(self) -> None:
        self.state = config.STATE_HELP
        self._reset_hover_states()

    def start_level(self, level_id: int) -> None:
        level_def = get_level_definition(level_id)
        if level_def is None:
            return
        self.current_level_id = level_id
        self.dots = create_level_dots(level_def)
        self.next_order_index = 0
        self.mistakes_on_current_step = 0
        self.total_mistakes = 0
        self.connection_path = []
        self.time_limit = level_def.get("time_limit")
        self.elapsed_time = 0.0
        self.start_time = None  # 카운트다운 후 설정
        self.error_flash_until = 0.0
        self._reset_hover_states()
        self._refresh_dot_states()
        self.countdown_start = time.monotonic()
        self.state = config.STATE_COUNTDOWN

    def pause(self) -> None:
        if self.state == config.STATE_PLAYING:
            self.previous_state = self.state
            self.state = config.STATE_PAUSED
            self._pause_started_at = time.monotonic()
            self._reset_hover_states()

    def resume(self) -> None:
        if self.state == config.STATE_PAUSED:
            # 일시정지 동안 흐른 시간을 start_time에서 보정
            if hasattr(self, "_pause_started_at") and self.start_time is not None:
                paused_for = time.monotonic() - self._pause_started_at
                self.start_time += paused_for
            self.state = config.STATE_PLAYING
            self._reset_hover_states()

    def get_ui_buttons(self) -> List[Tuple[str, pygame.Rect, str]]:
        """현재 상태에서 마우스/코로 클릭 가능한 UI 버튼 목록을 반환.
        반환 형식: [(action_name, pygame.Rect, label_text), ...]
        """
        import pygame
        from . import ui

        buttons = []
        if self.state == config.STATE_MENU:
            start_y = 320
            for i, (label, action) in enumerate(ui.MENU_ITEMS):
                y = start_y + i * 78
                rect = pygame.Rect(config.SCREEN_WIDTH // 2 - 230, y - 32, 460, 64)
                buttons.append((action, rect, label))

        elif self.state == config.STATE_LEVEL_SELECT:
            # 레벨 카드들
            card_w, card_h = 540, 70
            start_y = 170
            for i, lv in enumerate(config.LEVELS):
                y = start_y + i * (card_h + 14)
                rect = pygame.Rect(config.SCREEN_WIDTH // 2 - card_w // 2, y - card_h // 2, card_w, card_h)
                buttons.append((f"level_{lv['id']}", rect, lv["name"]))
            # 뒤로 가기 버튼 (상단 좌측)
            rect = pygame.Rect(50, 40, 120, 50)
            buttons.append(("back", rect, "뒤로"))

        elif self.state == config.STATE_HELP:
            # 뒤로 가기 버튼 (하단 중앙)
            rect = pygame.Rect(config.SCREEN_WIDTH // 2 - 120, 600, 240, 54)
            buttons.append(("back", rect, "메뉴로 가기"))

        elif self.state == config.STATE_PLAYING:
            # 일시정지 버튼 (HUD 영역)
            rect = pygame.Rect(860, 12, 90, 40)
            buttons.append(("pause", rect, "일시정지"))

        elif self.state == config.STATE_PAUSED:
            # 일시정지 메뉴 버튼들
            buttons.append(("resume", pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 420 - 27, 300, 54), "계속하기"))
            buttons.append(("retry", pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 490 - 27, 300, 54), "다시 하기"))
            buttons.append(("menu", pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 560 - 27, 300, 54), "메인 메뉴"))

        elif self.state == config.STATE_QUIZ_CLEAR:
            # 퀴즈 클리어 버튼들
            buttons.append(("quiz_retry", pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 510 - 27, 300, 54), "다시 도전"))
            buttons.append(("quiz_exit", pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 580 - 27, 300, 54), "메뉴로 가기"))

        elif self.state == config.STATE_LEVEL_CLEAR:
            # 레벨 클리어 버튼들
            if self.has_next_level():
                if self.control_mode == "hands":
                    # 양손 모드: 다시 도전 (위), 다음 단계 (아래)
                    buttons.append(("retry", pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 510 - 27, 300, 54), "다시 도전"))
                    buttons.append(("next_level", pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 580 - 27, 300, 54), "다음 단계"))
                else:
                    # 코 모드: 다시 도전 (위), 다음 단계 (중간), 메인 메뉴 (아래)
                    buttons.append(("retry", pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 490 - 27, 300, 54), "다시 도전"))
                    buttons.append(("next_level", pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 555 - 27, 300, 54), "다음 단계"))
                    buttons.append(("menu", pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 620 - 27, 300, 54), "메인 메뉴"))
            else:
                # 마지막 레벨 클리어: 다시 도전 (위), 메인 메뉴 (아래)
                buttons.append(("retry", pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 510 - 27, 300, 54), "다시 도전"))
                buttons.append(("menu", pygame.Rect(config.SCREEN_WIDTH // 2 - 150, 580 - 27, 300, 54), "메인 메뉴"))

        elif self.state == config.STATE_GAME_OVER:
            # 게임 오버 버튼들
            buttons.append(("retry", pygame.Rect(480 - 130, 480 - 28, 260, 56), "다시 도전"))
            buttons.append(("menu", pygame.Rect(800 - 130, 480 - 28, 260, 56), "메인 메뉴"))

        return buttons

    def _handle_ui_action(self, action: str) -> None:
        """UI 버튼 홀드 완료 시 동작 처리."""
        import pygame

        if action == "start":
            self.start_level(1)
        elif action == "level_select":
            self.to_level_select()
        elif action == "help":
            self.to_help()
        elif action == "quit":
            pygame.event.post(pygame.event.Event(pygame.QUIT))
        elif action == "back":
            self.to_menu()
        elif action == "pause":
            self.pause()
        elif action == "resume":
            self.resume()
        elif action == "retry":
            self.retry_level()
        elif action == "menu":
            self.to_menu()
        elif action == "next_level":
            self.advance_level()
        elif action.startswith("level_"):
            try:
                lvl_id = int(action.split("_")[1])
                self.start_level(lvl_id)
            except (IndexError, ValueError):
                pass
        elif action == "quiz_retry":
            self.start_quiz()
        elif action == "quiz_exit":
            self.exit_to_startup = True

    # ----------------------- 업데이트 -----------------------
    def update(
        self,
        cursor_positions: List[Tuple[Tuple[float, float], str]],
        face_visible: bool,
        dt: float,
    ) -> None:
        now = time.monotonic()

        self.active_cursors = []
        for pos, ctype in cursor_positions:
            self.active_cursors.append((pos[0], pos[1], ctype))

        if self.active_cursors:
            self.cursor_active = True
            self.last_cursor = (self.active_cursors[0][0], self.active_cursors[0][1])
        else:
            self.cursor_active = False

        # 퀴즈 상태 처리
        if self.state == config.STATE_QUIZ:
            self._update_quiz(now, dt)
            return

        # 얼굴 미검출 처리 (플레이 중에만)
        if self.state == config.STATE_PLAYING:
            if not face_visible:
                if self.face_missing_since is None:
                    self.face_missing_since = now
            else:
                self.face_missing_since = None
        else:
            self.face_missing_since = None

        # 카운트다운 처리
        if self.state == config.STATE_COUNTDOWN:
            elapsed = now - self.countdown_start
            if elapsed >= 3.0:
                self.state = config.STATE_PLAYING
                self.start_time = now
                self._reset_hover_states()

        # UI 호버 판정
        ui_button_hovered = False
        if self.cursor_active:
            buttons = self.get_ui_buttons()
            hovered_btn = None
            for cx, cy, ctype in self.active_cursors:
                for action, rect, label in buttons:
                    if rect.collidepoint((cx, cy)):
                        hovered_btn = (action, rect, label)
                        break
                if hovered_btn is not None:
                    break
            
            if hovered_btn is not None:
                action, rect, label = hovered_btn
                ui_button_hovered = True
                
                # 포커스 동기화 (메인 메뉴 / 레벨 선택 리스트)
                if self.state == config.STATE_MENU:
                    from . import ui
                    for idx, (_, act) in enumerate(ui.MENU_ITEMS):
                        if act == action:
                            self.menu_selection = idx
                            break
                elif self.state == config.STATE_LEVEL_SELECT:
                    for idx, lv in enumerate(config.LEVELS):
                        if f"level_{lv['id']}" == action:
                            self.level_select_index = idx
                            break

                if self.ui_hovered_action == action:
                    self.ui_hover_progress += dt / config.UI_HOLD_DURATION
                    if self.ui_hover_progress >= 1.0:
                        self.ui_hover_progress = 0.0
                        self.ui_hovered_action = None
                        self._handle_ui_action(action)
                else:
                    self.ui_hovered_action = action
                    self.ui_hover_progress = 0.0
            else:
                self.ui_hovered_action = None
                self.ui_hover_progress = 0.0
        else:
            self.ui_hovered_action = None
            self.ui_hover_progress = 0.0

        # UI 버튼이 호버되는 동안에는 플레이 상태에서 점 호버 판정을 생략하여 충돌 방지
        if ui_button_hovered:
            if self.hovered_dot is not None:
                self.hovered_dot.reset_hold()
            self.hovered_dot = None
            self.hover_start = None

        # 레벨 클리어 후 5초 뒤 자동 다음 단계 진입 처리
        if self.state == config.STATE_LEVEL_CLEAR:
            if self.has_next_level() and self.clear_screen_start is not None:
                if self.ui_hovered_action is None:
                    elapsed = now - self.clear_screen_start
                    if elapsed >= 5.0:
                        self.advance_level()
                else:
                    self.clear_screen_start += dt

        if self.state != config.STATE_PLAYING:
            return

        # 시간 갱신
        if self.start_time is not None:
            self.elapsed_time = now - self.start_time

        # 시간 제한 체크
        if self.time_limit is not None and self.elapsed_time >= self.time_limit:
            self.state = config.STATE_GAME_OVER
            self.message = "시간이 다 됐어요! 다시 도전해 볼까요?"
            self._reset_hover_states()
            
            # 실패 기록 저장
            from .records import save_record
            save_record(
                username=self.username,
                level_id=self.current_level_id,
                control_mode=self.control_mode,
                status="실패",
                elapsed_time=self.elapsed_time,
                stars=0,
                mistakes=self.total_mistakes
            )
            return

        # UI 버튼을 호버 중이 아닐 때만 숫자 점 호버 판정 수행
        if not ui_button_hovered:
            self._update_hover(now, dt)

        # 클리어 확인
        if self.next_order_index >= len(self.dots):
            self._on_level_clear(now)

    def _update_hover(self, now: float, dt: float) -> None:
        # 각 커서 중 어떤 점 안에 있는 커서가 있는지 찾음
        hovered: Optional[Dot] = None
        for cx, cy, ctype in self.active_cursors:
            for dot in self.dots:
                if dot.state == Dot.STATE_CONNECTED:
                    continue
                if dot.contains((cx, cy)):
                    hovered = dot
                    break
            if hovered is not None:
                break

        if hovered is None:
            # 호버 해제
            if self.hovered_dot is not None:
                self.hovered_dot.reset_hold()
            self.hovered_dot = None
            self.hover_start = None
            return

        if hovered is not self.hovered_dot:
            # 새로 호버 시작
            if self.hovered_dot is not None:
                self.hovered_dot.reset_hold()
            self.hovered_dot = hovered
            self.hover_start = now
            hovered.hold_progress = 0.0
            hovered.hold_wrong = (hovered.order_index != self.next_order_index)
            return

        # 동일 점을 계속 호버 중
        if self.hover_start is None:
            self.hover_start = now
        progress = (now - self.hover_start) / config.HOLD_DURATION
        hovered.hold_progress = min(1.0, progress)
        hovered.hold_wrong = (hovered.order_index != self.next_order_index)

        if progress >= 1.0:
            # 홀드 완료
            if hovered.order_index == self.next_order_index:
                self._connect_dot(hovered, now)
            else:
                self._flash_wrong(hovered, now)

    def _connect_dot(self, dot: Dot, now: float) -> None:
        dot.state = Dot.STATE_CONNECTED
        dot.hold_progress = 0.0
        self.connection_path.append(dot.position)
        self.next_order_index += 1
        self.last_correct_at = now
        self.hovered_dot = None
        self.hover_start = None
        self.mistakes_on_current_step = 0
        self._refresh_dot_states()

    def _flash_wrong(self, dot: Dot, now: float) -> None:
        previous = dot.state
        dot.state = Dot.STATE_WRONG
        self.error_flash_until = now + 0.4
        # 0.4초 뒤 복귀를 위해 메타 기록
        dot._restore_state = previous  # type: ignore[attr-defined]
        dot._restore_at = now + 0.4    # type: ignore[attr-defined]
        dot.hold_progress = 0.0
        self.hovered_dot = None
        self.hover_start = None
        self.mistakes_on_current_step += 1
        self.total_mistakes += 1

    def _refresh_dot_states(self) -> None:
        """조건에 따라 다음 차례 점을 STATE_NEXT로, 나머지를 PENDING으로 설정."""
        for dot in self.dots:
            if dot.state == Dot.STATE_CONNECTED:
                continue
            if dot.state == Dot.STATE_WRONG:
                # 깜빡임 유지 (시간 지나면 update에서 복귀)
                continue
            if dot.order_index == self.next_order_index:
                # 첫 번째 숫자이거나, 현재 단계에서 실수를 한 번 이상 한 경우에만 하이라이트 표시
                if self.next_order_index == 0 or self.mistakes_on_current_step > 0:
                    dot.state = Dot.STATE_NEXT
                else:
                    dot.state = Dot.STATE_PENDING
            else:
                dot.state = Dot.STATE_PENDING

    def update_post(self, now: float) -> None:
        """오답 깜빡임 복귀 등 매 프레임 마지막 처리."""
        for dot in self.dots:
            if dot.state == Dot.STATE_WRONG and hasattr(dot, "_restore_at"):
                if now >= dot._restore_at:
                    dot.state = Dot.STATE_PENDING
                    del dot._restore_at
                    if hasattr(dot, "_restore_state"):
                        del dot._restore_state
        if self.state == config.STATE_PLAYING:
            self._refresh_dot_states()

    def _on_level_clear(self, now: float) -> None:
        # 별점 계산
        if self.time_limit is None:
            self.last_stars = 3
        else:
            ratio = self.elapsed_time / self.time_limit
            if ratio <= config.STAR_THRESHOLDS[0]:
                self.last_stars = 3
            elif ratio <= config.STAR_THRESHOLDS[1]:
                self.last_stars = 2
            else:
                self.last_stars = 1
        self.state = config.STATE_LEVEL_CLEAR
        self.message = f"{self.current_level_id}단계 완료!"
        self._reset_hover_states()
        self.clear_screen_start = now

        # 성공 기록 저장
        from .records import save_record
        save_record(
            username=self.username,
            level_id=self.current_level_id,
            control_mode=self.control_mode,
            status="성공",
            elapsed_time=self.elapsed_time,
            stars=self.last_stars,
            mistakes=self.total_mistakes
        )

    # ----------------------- 헬퍼 -----------------------
    def get_next_dot(self) -> Optional[Dot]:
        for dot in self.dots:
            if dot.order_index == self.next_order_index:
                return dot
        return None

    def get_remaining_time(self) -> Optional[float]:
        if self.time_limit is None or self.start_time is None:
            return None
        return max(0.0, self.time_limit - self.elapsed_time)

    def get_countdown_value(self) -> int:
        elapsed = time.monotonic() - self.countdown_start
        remaining = max(0.0, 3.0 - elapsed)
        return int(remaining) + 1 if remaining > 0 else 0

    def has_next_level(self) -> bool:
        return any(lv["id"] == self.current_level_id + 1 for lv in config.LEVELS)

    def advance_level(self) -> None:
        if self.has_next_level():
            self.start_level(self.current_level_id + 1)

    def retry_level(self) -> None:
        self.start_level(self.current_level_id)

    # ----------------------- 퀴즈 모드 로직 -----------------------
    def start_quiz(self) -> None:
        import random
        # 퀴즈 질문들을 복사하여 셔플한 후 5문제 선택
        questions = list(QUIZ_QUESTIONS)
        random.shuffle(questions)
        self.quiz_questions = questions[:5]
        
        self.quiz_current_index = 0
        self.quiz_score = 0
        self.quiz_state = "question"
        self.quiz_feedback_until = 0.0
        self.quiz_pose_hold_progress = 0.0
        self.quiz_selected_answer = None
        self.quiz_pose_detected = None
        self.exit_to_startup = False
        self.state = config.STATE_QUIZ
        self._reset_hover_states()

    def _detect_quiz_pose(self) -> Optional[str]:
        left_pos = None
        right_pos = None
        for cx, cy, side in self.active_cursors:
            if side == "left":
                left_pos = (cx, cy)
            elif side == "right":
                right_pos = (cx, cy)
                
        if left_pos is None or right_pos is None:
            return None
            
        lx, ly = left_pos
        rx, ry = right_pos
        
        # 1. X Pose: Cursors crossed (left-side cursor on screen-right has crossed to the left of right-side cursor on screen-left)
        # We require them to cross horizontally (lx < rx - 10) and be raised to at least chest/neck level (ly < 550 and ry < 550)
        if lx < rx - 10 and ly < 550 and ry < 550:
            return "X"
            
        # 2. O Pose: Both hands raised high (ly < 380 and ry < 380) and brought together horizontally (abs(lx - rx) < 300)
        # And they are not crossed (lx > rx)
        if ly < 380 and ry < 380 and abs(lx - rx) < 300 and lx > rx:
            return "O"
            
        return None

    def _update_quiz(self, now: float, dt: float) -> None:
        if self.quiz_state == "feedback":
            if now >= self.quiz_feedback_until:
                self.quiz_current_index += 1
                if self.quiz_current_index >= len(self.quiz_questions):
                    self.state = config.STATE_QUIZ_CLEAR
                    # 퀴즈 기록 저장
                    from .records import save_record
                    save_record(
                        username=self.username,
                        level_id=100,  # 퀴즈 모드 스페셜 ID
                        control_mode="hands",
                        status=f"퀴즈 {self.quiz_score}점",
                        elapsed_time=0.0,
                        stars=self.quiz_score,
                        mistakes=0
                    )
                else:
                    self.quiz_state = "question"
                    self.quiz_pose_hold_progress = 0.0
                    self.quiz_selected_answer = None
                    self.quiz_pose_detected = None
            return

        # 퀴즈 진행 중 (질문 상태)
        pose = self._detect_quiz_pose()
        self.quiz_pose_detected = pose
        
        if pose is not None:
            self.quiz_pose_hold_progress += dt / 1.5  # 1.5초 홀드 시 선택 완료
            if self.quiz_pose_hold_progress >= 1.0:
                self.quiz_selected_answer = pose
                current_q = self.quiz_questions[self.quiz_current_index]
                if pose == current_q["a"]:
                    self.quiz_score += 1
                self.quiz_state = "feedback"
                self.quiz_feedback_until = now + 3.0  # 정답 설명 3초 동안 보여주기
        else:
            self.quiz_pose_hold_progress = 0.0
