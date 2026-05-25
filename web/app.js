import * as config from './config.js';
import * as level from './level.js';
import * as records from './records.js';
import { Tracker } from './tracker.js';
import * as sound from './sound.js';

// Browser Audio Context Unlock
['click', 'keydown', 'touchstart'].forEach(evt => {
  window.addEventListener(evt, () => sound.init(), { once: true });
});

// --- 전역 상태 및 DOM 요소 ---
const canvas = document.getElementById('game-canvas');
const ctx = canvas.getContext('2d');
const video = document.getElementById('webcam');
const gameWrapper = document.getElementById('game-wrapper');

// High-DPI Canvas Scaling
function setupCanvasScale() {
  const dpr = window.devicePixelRatio || 1;
  canvas.width = config.SCREEN_WIDTH * dpr;
  canvas.height = config.SCREEN_HEIGHT * dpr;
  ctx.scale(dpr, dpr);
}
setupCanvasScale();
window.addEventListener('resize', setupCanvasScale);

const tracker = new Tracker(0.35);

const QUIZ_QUESTIONS = [
  {
    q: "식사하기 전과 외출 후에는 손을 깨끗이 씻어야 합니다.",
    a: "O",
    desc: "손에 있는 세균을 없애기 위해 꼭 씻어야 해요."
  },
  {
    q: "기침을 할 때는 다른 사람을 향해 그냥 해도 괜찮습니다.",
    a: "X",
    desc: "기침할 때는 옷소매나 휴지로 입과 코를 가려야 해요."
  },
  {
    q: "양치질은 아침에 일어나서 하루에 한 번만 하면 충분합니다.",
    a: "X",
    desc: "하루에 3번, 식사 후에 꼭 양치질을 해야 해요."
  },
  {
    q: "일주일에 3번 이상 규칙적으로 운동하는 것이 좋습니다.",
    a: "O",
    desc: "규칙적인 운동은 몸과 마음을 건강하게 만들어요."
  },
  {
    q: "불을 끄고 누워서 스마트폰을 가까이 보는 것은 눈 건강에 좋습니다.",
    a: "X",
    desc: "어두운 곳에서 스마트폰을 보면 눈이 많이 나빠져요."
  },
  {
    q: "매일 밤 일찍 잠자리에 들고 푹 자는 것은 성장에 좋습니다.",
    a: "O",
    desc: "규칙적인 수면은 키를 크고 튼튼하게 도와줘요."
  },
  {
    q: "탄산음료나 단 과자를 매일 많이 먹는 것은 몸에 이롭습니다.",
    a: "X",
    desc: "단 음식은 충치와 비만의 원인이 될 수 있어요."
  },
  {
    q: "상처가 났을 때는 소독 후 밴드를 붙여야 합니다.",
    a: "O",
    desc: "세균 감염을 막기 위해 깨끗하게 소독해야 해요."
  }
];

// 게임 클래스 정의 (Python의 Game 클래스 이식)
class WebGame {
  constructor() {
    this._state = 'user_select'; // 웹 전용 시작 상태
    this.state_changed_at = 0.0;
    this.previous_state = 'user_select';
    this.current_level_id = 1;
    this.dots = [];
    this.next_order_index = 0;
    this.connection_path = [];
    this.start_time = null;
    this.elapsed_time = 0.0;
    this.time_limit = null;
    
    this.face_visible = true;
    this.face_missing_since = null;
    this.error_flash_until = 0.0;
    this.last_correct_at = 0.0;
    
    this.last_cursor = { x: config.SCREEN_WIDTH / 2, y: config.SCREEN_HEIGHT / 2 };
    this.cursor_active = false;
    this.hovered_dot = null;
    this.hover_start = null;
    
    // 선택 및 네비게이션 인덱스
    this.user_selection_index = 0; // 유저 선택용
    this.menu_selection = 0;       // 메인 메뉴용
    this.level_select_index = 0;   // 레벨 선택용
    this.admin_page = 0;           // 관리자 페이지
    
    this.last_stars = 0;
    this.countdown_start = 0.0;
    this.message = "";
    
    // UI 호버 기작
    this.ui_hovered_action = null;
    this.ui_hover_progress = 0.0;
    
    this.mistakes_on_current_step = 0;
    this.total_mistakes = 0;
    this.clear_screen_start = null;
    
    this.control_mode = "hands"; // "nose" | "hands" | "quiz"
    this.active_cursors = [];   // Array of { x, y, type: 'nose'|'left'|'right'|'mouse' }
    this.username = "홍길동";
    
    // 퀴즈 관련 상태
    this.quiz_questions = [];
    this.quiz_current_index = 0;
    this.quiz_score = 0;
    this.quiz_state = "question"; // "question" | "feedback"
    this.quiz_feedback_until = 0.0;
    this.quiz_pose_hold_progress = 0.0;
    this.quiz_selected_answer = null;
    this.quiz_pose_detected = null;
    
    // 로딩 진행 상황 표시용
    this.loading_message = "준비 중...";
    this.is_tracker_initialized = false;
    this.tracker_init_error = null;
  }

  get state() {
    return this._state;
  }

  set state(value) {
    if (this._state !== value) {
      this.previous_state = this._state;
      this._state = value;
      this.state_changed_at = performance.now();
      this.resetHoverStates();
    }
  }

  resetHoverStates() {
    this.hovered_dot = null;
    this.hover_start = null;
    this.ui_hovered_action = null;
    this.ui_hover_progress = 0.0;
    this.clear_screen_start = null;
  }

  toMenu() {
    this.state = 'mode_select';
    this.dots = [];
    this.connection_path = [];
    this.next_order_index = 0;
    this.resetHoverStates();
    gameWrapper.classList.remove('active-nose');
    this.control_mode = "hands";
  }

  toLevelSelect() {
    this.state = config.STATES.LEVEL_SELECT;
    this.resetHoverStates();
  }

  toHelp() {
    this.state = config.STATES.HELP;
    this.resetHoverStates();
  }

  startLevel(levelId) {
    const levelDef = level.getLevelDefinition(levelId);
    if (!levelDef) return;
    this.current_level_id = levelId;
    this.dots = level.createLevelDots(levelDef);
    this.next_order_index = 0;
    this.mistakes_on_current_step = 0;
    this.total_mistakes = 0;
    this.connection_path = [];
    this.time_limit = levelDef.time_limit;
    this.elapsed_time = 0.0;
    this.start_time = null; // 카운트다운 완료 후 설정
    this.error_flash_until = 0.0;
    this.resetHoverStates();
    this.refreshDotStates();
    this.countdown_start = performance.now();
    this.last_countdown_val = null;
    this.state = config.STATES.COUNTDOWN;
  }

  pause() {
    if (this.state === config.STATES.PLAYING) {
      this.previous_state = this.state;
      this.state = config.STATES.PAUSED;
      this.pause_started_at = performance.now();
      this.resetHoverStates();
    }
  }

  resume() {
    if (this.state === config.STATES.PAUSED) {
      if (this.pause_started_at && this.start_time !== null) {
        const pausedFor = performance.now() - this.pause_started_at;
        this.start_time += pausedFor;
      }
      this.state = config.STATES.PLAYING;
      this.resetHoverStates();
    }
  }

  retryLevel() {
    this.startLevel(this.current_level_id);
  }

  advanceLevel() {
    if (this.hasNextLevel()) {
      this.startLevel(this.current_level_id + 1);
    }
  }

  hasNextLevel() {
    return config.LEVELS.some(lv => lv.id === this.current_level_id + 1);
  }

  getRemainingTime() {
    if (this.time_limit === null || this.start_time === null) return null;
    return Math.max(0.0, this.time_limit - this.elapsed_time);
  }

  getCountdownValue() {
    const elapsed = (performance.now() - this.countdown_start) / 1000;
    const remaining = Math.max(0.0, 3.0 - elapsed);
    return remaining > 0 ? Math.floor(remaining) + 1 : 0;
  }

  getNextDot() {
    return this.dots.find(d => d.order_index === this.next_order_index) || null;
  }

  startQuiz() {
    const questions = [...QUIZ_QUESTIONS];
    // Shuffle questions
    for (let i = questions.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [questions[i], questions[j]] = [questions[j], questions[i]];
    }
    this.quiz_questions = questions.slice(0, 5);
    
    this.quiz_current_index = 0;
    this.quiz_score = 0;
    this.quiz_state = "question";
    this.quiz_feedback_until = 0.0;
    this.quiz_pose_hold_progress = 0.0;
    this.quiz_selected_answer = null;
    this.quiz_pose_detected = null;
    this.state = config.STATES.QUIZ;
    this.resetHoverStates();
  }

  getUIButtons() {
    const buttons = [];
    const cx = config.SCREEN_WIDTH / 2;

    if (this.state === 'user_select') {
      const users = ["홍길동", "심춘향", "전우치", "박씨부인", "관리자 모드"];
      const startY = 240;
      const spacing = 82;
      users.forEach((name, i) => {
        const y = startY + i * spacing;
        const rect = { x: cx - 225, y: y - 35, w: 450, h: 70 };
        const action = name === "관리자 모드" ? "admin" : `user_${name}`;
        buttons.push({ action, rect, label: name });
      });
    }
    else if (this.state === 'mode_select') {
      const modes = [
        { name: "코 추적 모드 (Nose Tracking)", key: "nose" },
        { name: "양손 추적 모드 (Two-Hand Tracking)", key: "hands" },
        { name: "건강 퀴즈 모드 (Health Quiz)", key: "quiz" }
      ];
      const startY = 310;
      const spacing = 114;
      modes.forEach((m, i) => {
        const y = startY + i * spacing;
        const rect = { x: cx - 300, y: y - 45, w: 600, h: 90 };
        buttons.push({ action: `mode_${m.key}`, rect, label: m.name });
      });
      // 뒤로가기
      buttons.push({ action: "back_user", rect: { x: 50, y: 40, w: 120, h: 50 }, label: "뒤로" });
    }
    else if (this.state === 'admin_mode') {
      buttons.push({ action: "back_user", rect: { x: 50, y: 40, w: 120, h: 50 }, label: "뒤로" });
      buttons.push({ action: "clear_records", rect: { x: config.SCREEN_WIDTH - 200, y: 40, w: 150, h: 50 }, label: "기록 초기화" });
    }
    else if (this.state === config.STATES.MENU) {
      const MENU_ITEMS = [
        ["게임 시작", "start"],
        ["레벨 선택", "level_select"],
        ["도움말", "help"],
        ["모드 변경", "back_mode"]
      ];
      const startY = 320;
      MENU_ITEMS.forEach(([label, action], i) => {
        const y = startY + i * 78;
        const rect = { x: cx - 230, y: y - 32, w: 460, h: 64 };
        buttons.push({ action, rect, label });
      });
    }
    else if (this.state === config.STATES.LEVEL_SELECT) {
      const cardW = 480;
      const cardH = 70;
      const startY = 180;
      config.LEVELS.forEach((lv, i) => {
        const col = i < 5 ? 0 : 1;
        const row = i % 5;
        const x = col === 0 ? (cx - 20 - cardW) : (cx + 20);
        const y = startY + row * (cardH + 16);
        const rect = { x, y: y - cardH / 2, w: cardW, h: cardH };
        buttons.push({ action: `level_${lv.id}`, rect, label: lv.name });
      });
      buttons.push({ action: "back_menu", rect: { x: 50, y: 40, w: 120, h: 50 }, label: "뒤로" });
    }
    else if (this.state === config.STATES.HELP) {
      buttons.push({ action: "back_menu", rect: { x: cx - 120, y: 600, w: 240, h: 54 }, label: "메뉴로 가기" });
    }
    else if (this.state === config.STATES.PLAYING) {
      buttons.push({ action: "pause", rect: { x: 860, y: 12, w: 90, h: 40 }, label: "일시정지" });
    }
    else if (this.state === config.STATES.PAUSED) {
      buttons.push({ action: "resume", rect: { x: cx - 150, y: 420 - 27, w: 300, h: 54 }, label: "계속하기" });
      buttons.push({ action: "retry", rect: { x: cx - 150, y: 490 - 27, w: 300, h: 54 }, label: "다시 하기" });
      buttons.push({ action: "back_menu", rect: { x: cx - 150, y: 560 - 27, w: 300, h: 54 }, label: "메인 메뉴" });
    }
    else if (this.state === config.STATES.QUIZ_CLEAR) {
      buttons.push({ action: "quiz_retry", rect: { x: cx - 150, y: 510 - 27, w: 300, h: 54 }, label: "다시 도전" });
      buttons.push({ action: "quiz_exit", rect: { x: cx - 150, y: 580 - 27, w: 300, h: 54 }, label: "메뉴로 가기" });
    }
    else if (this.state === config.STATES.LEVEL_CLEAR) {
      if (this.hasNextLevel()) {
        buttons.push({ action: "next_level", rect: { x: cx - 150, y: 540 - 27, w: 300, h: 54 }, label: "다음 단계" });
      } else {
        buttons.push({ action: "back_menu", rect: { x: cx - 150, y: 540 - 27, w: 300, h: 54 }, label: "메인 메뉴" });
      }
    }
    else if (this.state === config.STATES.GAME_OVER) {
      buttons.push({ action: "retry", rect: { x: 480 - 130, y: 480 - 28, w: 260, h: 56 }, label: "다시 도전" });
      buttons.push({ action: "back_menu", rect: { x: 800 - 130, y: 480 - 28, w: 260, h: 56 }, label: "메인 메뉴" });
    }

    return buttons;
  }

  handleUIAction(action) {
    sound.playClick();
    if (action.startsWith("user_")) {
      this.username = action.split("_")[1];
      this.state = 'mode_select';
      this.resetHoverStates();
    }
    else if (action === "admin") {
      this.username = "admin";
      this.state = 'admin_mode';
      this.admin_page = 0;
      this.resetHoverStates();
    }
    else if (action.startsWith("mode_")) {
      const mode = action.split("_")[1];
      this.control_mode = mode;
      gameWrapper.classList.add('active-nose');
      if (mode === "quiz") {
        this.startQuiz();
      } else {
        this.startLevel(1);
      }
      this.resetHoverStates();
    }
    else if (action === "back_user") {
      gameWrapper.classList.remove('active-nose');
      this.control_mode = "hands";
      this.state = 'user_select';
      this.resetHoverStates();
    }
    else if (action === "clear_records") {
      records.clearRecords();
    }
    else if (action === "back_mode") {
      gameWrapper.classList.remove('active-nose');
      this.control_mode = "hands";
      this.state = 'mode_select';
      this.resetHoverStates();
    }
    else if (action === "start") {
      this.startLevel(1);
    }
    else if (action === "level_select") {
      this.toLevelSelect();
    }
    else if (action === "help") {
      this.toHelp();
    }
    else if (action === "back_menu") {
      this.toMenu();
    }
    else if (action === "pause") {
      this.pause();
    }
    else if (action === "resume") {
      this.resume();
    }
    else if (action === "retry") {
      this.retryLevel();
    }
    else if (action === "next_level") {
      this.advanceLevel();
    }
    else if (action.startsWith("level_")) {
      const lvlId = parseInt(action.split("_")[1]);
      this.startLevel(lvlId);
    }
    else if (action === "quiz_retry") {
      this.startQuiz();
    }
    else if (action === "quiz_exit") {
      this.state = 'mode_select';
      this.resetHoverStates();
    }
  }

  detectQuizPose() {
    let leftPos = null;
    let rightPos = null;
    this.active_cursors.forEach(c => {
      if (c.type === "left") leftPos = c;
      else if (c.type === "right") rightPos = c;
    });

    if (!leftPos || !rightPos) return null;

    const lx = leftPos.x;
    const ly = leftPos.y;
    const rx = rightPos.x;
    const ry = rightPos.y;

    // 1. X Pose: Cursors crossed (left-side cursor on screen-right has crossed to the left of right-side cursor on screen-left)
    // Horizontal cross check: lx < rx - 10, Height check: both raised above chest level (< 550)
    if (lx < rx - 10 && ly < 550 && ry < 550) {
      return "X";
    }

    // 2. O Pose: Both hands raised high (< 380) and brought close together horizontally (< 300)
    // Hands must not be crossed (lx > rx)
    if (ly < 380 && ry < 380 && Math.abs(lx - rx) < 300 && lx > rx) {
      return "O";
    }

    return null;
  }

  updateQuiz(now, dt) {
    if (this.quiz_state === "feedback") {
      if (now >= this.quiz_feedback_until) {
        this.quiz_current_index++;
        if (this.quiz_current_index >= this.quiz_questions.length) {
          this.state = config.STATES.QUIZ_CLEAR;
          // 성공 기록 저장
          records.saveRecord(
            this.username,
            100, // Quiz special ID
            "hands",
            `퀴즈 ${this.quiz_score}점`,
            0.0,
            this.quiz_score,
            0
          );
        } else {
          this.quiz_state = "question";
          this.quiz_pose_hold_progress = 0.0;
          this.quiz_selected_answer = null;
          this.quiz_pose_detected = null;
        }
      }
      return;
    }

    // Quiz Question active state
    const pose = this.detectQuizPose();
    this.quiz_pose_detected = pose;

    if (pose) {
      this.quiz_pose_hold_progress += dt / 1.5; // 1.5 seconds hold
      if (this.quiz_pose_hold_progress >= 1.0) {
        this.quiz_selected_answer = pose;
        const currentQ = this.quiz_questions[this.quiz_current_index];
        if (pose === currentQ.a) {
          this.quiz_score++;
        }
        this.quiz_state = "feedback";
        this.quiz_feedback_until = now + 3000; // 3 seconds delay (now is in ms)
      }
    } else {
      this.quiz_pose_hold_progress = 0.0;
    }
  }

  update(cursorPositions, faceVisible, dt) {
    const now = performance.now();

    this.active_cursors = cursorPositions;
    if (this.active_cursors.length > 0) {
      this.cursor_active = true;
      this.last_cursor = { x: this.active_cursors[0].x, y: this.active_cursors[0].y };
    } else {
      this.cursor_active = false;
    }

    // 퀴즈 처리
    if (this.state === config.STATES.QUIZ) {
      this.updateQuiz(now, dt);
      return;
    }

    // 얼굴 미검출 (플레이 단계에서만)
    if (this.state === config.STATES.PLAYING) {
      if (!faceVisible) {
        if (this.face_missing_since === null) {
          this.face_missing_since = now;
        }
      } else {
        this.face_missing_since = null;
      }
    } else {
      this.face_missing_since = null;
    }

    // 카운트다운 처리
    if (this.state === config.STATES.COUNTDOWN) {
      const elapsed = (now - this.countdown_start) / 1000;
      const currentVal = this.getCountdownValue();
      if (currentVal !== this.last_countdown_val) {
        this.last_countdown_val = currentVal;
        if (currentVal > 0) {
          sound.playCountdownTick();
        } else {
          sound.playClick(); // "출발!" sound
        }
      }
      if (elapsed >= 3.0) {
        this.state = config.STATES.PLAYING;
        this.start_time = now;
        this.resetHoverStates();
      }
    }

    // UI 호버 판정
    let uiButtonHovered = false;
    if (this.cursor_active) {
      const buttons = this.getUIButtons();
      let hoveredBtn = null;
      for (const cursor of this.active_cursors) {
        for (const btn of buttons) {
          const rx = btn.rect.x;
          const ry = btn.rect.y;
          const rw = btn.rect.w;
          const rh = btn.rect.h;
          if (cursor.x >= rx && cursor.x <= rx + rw && cursor.y >= ry && cursor.y <= ry + rh) {
            hoveredBtn = btn;
            break;
          }
        }
        if (hoveredBtn) break;
      }

      if (hoveredBtn) {
        const action = hoveredBtn.action;
        uiButtonHovered = true;

        // 포커스 싱크
        if (this.state === 'user_select') {
          const users = ["홍길동", "심춘향", "전우치", "박씨부인", "관리자 모드"];
          const idx = users.findIndex(u => (u === "관리자 모드" ? "admin" : `user_${u}`) === action);
          if (idx !== -1) this.user_selection_index = idx;
        } else if (this.state === config.STATES.MENU) {
          const menuActions = ["start", "level_select", "help", "back_mode"];
          const idx = menuActions.indexOf(action);
          if (idx !== -1) this.menu_selection = idx;
        } else if (this.state === config.STATES.LEVEL_SELECT) {
          const idx = config.LEVELS.findIndex(lv => `level_${lv.id}` === action);
          if (idx !== -1) this.level_select_index = idx;
        }

        if (this.ui_hovered_action === action) {
          if (performance.now() - this.state_changed_at > 1200) {
            this.ui_hover_progress += dt / config.UI_HOLD_DURATION;
            if (this.ui_hover_progress >= 1.0) {
              this.ui_hover_progress = 0.0;
              this.ui_hovered_action = null;
              this.handleUIAction(action);
            }
          } else {
            this.ui_hover_progress = 0.0;
          }
        } else {
          if (this.ui_hovered_action !== action) {
            sound.playHover();
          }
          this.ui_hovered_action = action;
          this.ui_hover_progress = 0.0;
        }
      } else {
        this.ui_hovered_action = null;
        this.ui_hover_progress = 0.0;
      }
    } else {
      this.ui_hovered_action = null;
      this.ui_hover_progress = 0.0;
    }

    // UI 버튼 위에 있을 때는 숫자 점 호버 판정을 취소
    if (uiButtonHovered) {
      if (this.hovered_dot) this.hovered_dot.resetHold();
      this.hovered_dot = null;
      this.hover_start = null;
    }

    // 레벨 클리어 후 자동 5초 카운트다운
    if (this.state === config.STATES.LEVEL_CLEAR) {
      if (this.hasNextLevel() && this.clear_screen_start !== null) {
        if (this.ui_hovered_action === null) {
          const elapsed = (now - this.clear_screen_start) / 1000;
          if (elapsed >= 5.0) {
            this.advanceLevel();
          }
        } else {
          this.clear_screen_start += dt * 1000; // 호버 중에는 자동 넘김 타이머 지연
        }
      }
    }

    if (this.state !== config.STATES.PLAYING) return;

    // 플레이 시 경과 시간 업데이트
    if (this.start_time !== null) {
      this.elapsed_time = (now - this.start_time) / 1000;
    }

    // 시간 제한 체크
    if (this.time_limit !== null && this.elapsed_time >= this.time_limit) {
      this.state = config.STATES.GAME_OVER;
      sound.playGameOver();
      this.message = "시간이 다 됐어요! 다시 도전해 볼까요?";
      this.resetHoverStates();

      // 실패 기록
      records.saveRecord(
        this.username,
        this.current_level_id,
        this.control_mode,
        "실패",
        this.elapsed_time,
        0,
        this.total_mistakes
      );
      return;
    }

    // 점 호버 판정
    if (!uiButtonHovered) {
      this.updateHover(now, dt);
    }

    // 클리어 판정
    if (this.next_order_index >= this.dots.length) {
      this.onLevelClear(now);
    }
  }

  updateHover(now, dt) {
    let hovered = null;
    for (const cursor of this.active_cursors) {
      for (const dot of this.dots) {
        if (dot.state === 'connected') continue;
        if (dot.contains(cursor)) {
          hovered = dot;
          break;
        }
      }
      if (hovered) break;
    }

    if (!hovered) {
      if (this.hovered_dot) this.hovered_dot.resetHold();
      this.hovered_dot = null;
      this.hover_start = null;
      return;
    }

    if (hovered !== this.hovered_dot) {
      if (this.hovered_dot) this.hovered_dot.resetHold();
      this.hovered_dot = hovered;
      this.hover_start = now;
      hovered.hold_progress = 0.0;
      hovered.hold_wrong = (hovered.order_index !== this.next_order_index);
      return;
    }

    // 동일 점 계속 호버
    if (this.hover_start === null) this.hover_start = now;
    const progress = ((now - this.hover_start) / 1000) / config.HOLD_DURATION;
    hovered.hold_progress = Math.min(1.0, progress);
    hovered.hold_wrong = (hovered.order_index !== this.next_order_index);

    if (progress >= 1.0) {
      if (hovered.order_index === this.next_order_index) {
        this.connectDot(hovered, now);
      } else {
        this.flashWrong(hovered, now);
      }
    }
  }

  connectDot(dot, now) {
    sound.playConnect();
    dot.state = 'connected';
    dot.hold_progress = 0.0;
    this.connection_path.push({ x: dot.x, y: dot.y });
    this.next_order_index++;
    this.last_correct_at = now;
    this.hovered_dot = null;
    this.hover_start = null;
    this.mistakes_on_current_step = 0;
    this.refreshDotStates();
  }

  flashWrong(dot, now) {
    sound.playWrong();
    const previous = dot.state;
    dot.state = 'wrong';
    this.error_flash_until = now + 400; // 0.4 seconds flash
    dot._restore_state = previous;
    dot._restore_at = now + 400;
    dot.hold_progress = 0.0;
    this.hovered_dot = null;
    this.hover_start = null;
    this.mistakes_on_current_step++;
    this.total_mistakes++;
  }

  refreshDotStates() {
    this.dots.forEach(dot => {
      if (dot.state === 'connected') return;
      if (dot.state === 'wrong') return; // 깜빡임 상태 대기

      if (dot.order_index === this.next_order_index) {
        // 첫 점이거나, 오답을 1회 이상 유발한 상태일 때 힌트로 STATE_NEXT 노출
        if (this.next_order_index === 0 || this.mistakes_on_current_step > 0) {
          dot.state = 'next';
        } else {
          dot.state = 'pending';
        }
      } else {
        dot.state = 'pending';
      }
    });
  }

  updatePost(now) {
    this.dots.forEach(dot => {
      if (dot.state === 'wrong' && dot._restore_at) {
        if (now >= dot._restore_at) {
          dot.state = 'pending';
          delete dot._restore_at;
          delete dot._restore_state;
        }
      }
    });
    if (this.state === config.STATES.PLAYING) {
      this.refreshDotStates();
    }
  }

  onLevelClear(now) {
    sound.playLevelClear();
    if (this.time_limit === null) {
      this.last_stars = 3;
    } else {
      const ratio = this.elapsed_time / this.time_limit;
      if (ratio <= config.STAR_THRESHOLDS[0]) this.last_stars = 3;
      else if (ratio <= config.STAR_THRESHOLDS[1]) this.last_stars = 2;
      else this.last_stars = 1;
    }
    this.state = config.STATES.LEVEL_CLEAR;
    this.message = `${this.current_level_id}단계 완료!`;
    this.resetHoverStates();
    this.clear_screen_start = now;

    // 성공 기록 저장
    records.saveRecord(
      this.username,
      this.current_level_id,
      this.control_mode,
      "성공",
      this.elapsed_time,
      this.last_stars,
      this.total_mistakes
    );
  }
}

const game = new WebGame();

// --- 렌더링 헬퍼 함수 ---
const fontStack = "'Outfit', 'Noto Sans KR', sans-serif";
function getFont(size, bold = false) {
  return `${bold ? 'bold' : 'normal'} ${size}px ${fontStack}`;
}

function renderText(ctx, text, x, y, size, color, bold = false, center = false, shadow = false) {
  ctx.save();
  ctx.font = getFont(size, bold);
  ctx.fillStyle = color;
  ctx.textBaseline = 'middle';
  
  let drawX = x;
  if (center) {
    ctx.textAlign = 'center';
  } else {
    ctx.textAlign = 'left';
  }
  
  if (shadow) {
    ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
    ctx.fillText(text, drawX + 2, y + 2);
    ctx.fillStyle = color;
  }
  
  ctx.fillText(text, drawX, y);
  ctx.restore();
}

function renderTextWrapped(ctx, text, x, y, size, color, maxWidth, bold = false, center = false, shadow = false, lineSpacing = 6) {
  ctx.save();
  ctx.font = getFont(size, bold);
  ctx.textBaseline = 'top';
  
  const words = text.split(' ');
  const lines = [];
  let currentLine = "";
  
  for (const word of words) {
    const testLine = currentLine ? currentLine + " " + word : word;
    const width = ctx.measureText(testLine).width;
    if (width <= maxWidth) {
      currentLine = testLine;
    } else {
      if (currentLine) lines.push(currentLine);
      currentLine = word;
    }
  }
  if (currentLine) lines.push(currentLine);
  
  const fontHeight = size; // rough estimate
  const totalH = lines.length * fontHeight + (lines.length - 1) * lineSpacing;
  const startY = center ? y - totalH / 2 : y;
  
  let currY = startY;
  lines.forEach(line => {
    let drawX = x;
    if (center) {
      ctx.textAlign = 'center';
    } else {
      ctx.textAlign = 'left';
    }
    
    if (shadow) {
      ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
      ctx.fillText(line, drawX + 2, currY + 2);
    }
    
    ctx.fillStyle = color;
    ctx.fillText(line, drawX, currY);
    currY += fontHeight + lineSpacing;
  });
  
  ctx.restore();
  return currY;
}

function drawRoundRectPath(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

function drawButton(ctx, rect, label, isSelected, hoverProgress = 0.0, fontSize = config.FONT_HEADER - 14, borderRadius = 18) {
  let bgColor, borderColor, textColor;
  if (isSelected) {
    bgColor = config.COLORS.ACCENT;
    borderColor = config.COLORS.WHITE;
    textColor = '#1e1e1e';
  } else {
    bgColor = '#2d375a';
    borderColor = '#5a6ea0';
    textColor = config.COLORS.WHITE;
  }

  // 1. 배경
  ctx.fillStyle = bgColor;
  drawRoundRectPath(ctx, rect.x, rect.y, rect.w, rect.h, borderRadius);
  ctx.fill();

  // 2. 호버 진행도
  if (hoverProgress > 0.0) {
    const fillWidth = rect.w * hoverProgress;
    if (fillWidth > 0) {
      ctx.save();
      // clip
      ctx.beginPath();
      drawRoundRectPath(ctx, rect.x, rect.y, rect.w, rect.h, borderRadius);
      ctx.clip();
      ctx.fillStyle = config.COLORS.HIGHLIGHT;
      ctx.fillRect(rect.x, rect.y, fillWidth, rect.h);
      ctx.restore();
    }
  }

  // 3. 테두리
  ctx.strokeStyle = borderColor;
  ctx.lineWidth = isSelected ? 3 : 2;
  ctx.beginPath();
  drawRoundRectPath(ctx, rect.x, rect.y, rect.w, rect.h, borderRadius);
  ctx.stroke();

  // 4. 글자
  if (hoverProgress > 0.5) {
    textColor = '#1e1e1e';
  }
  renderText(ctx, label, rect.x + rect.w / 2, rect.y + rect.h / 2, fontSize, textColor, isSelected, true);
}

function drawGradientBg(ctx) {
  const gradient = ctx.createLinearGradient(0, 0, 0, config.SCREEN_HEIGHT);
  gradient.addColorStop(0, '#1c2038');
  gradient.addColorStop(1, '#0c0e1c');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, config.SCREEN_WIDTH, config.SCREEN_HEIGHT);
}

function drawCameraBackground(ctx, alpha = 90) {
  drawGradientBg(ctx);
  if (video.readyState >= 2) {
    ctx.save();
    ctx.globalAlpha = alpha / 255;
    
    // Mirror webcam draw
    ctx.translate(config.SCREEN_WIDTH, 0);
    ctx.scale(-1, 1);
    ctx.drawImage(video, 0, 0, config.SCREEN_WIDTH, config.SCREEN_HEIGHT);
    
    ctx.restore();
  }
}

function pulse(elapsed, freq = 1.0, lo = 0.0, hi = 1.0) {
  const val = Math.sin(elapsed * freq * 2 * Math.PI);
  const norm = (val + 1) / 2;
  return lo + norm * (hi - lo);
}

function drawStar(ctx, cx, cy, size, color) {
  ctx.save();
  ctx.beginPath();
  for (let i = 0; i < 10; i++) {
    const angle = -Math.PI / 2 + i * Math.PI / 5;
    const r = (i % 2 === 0) ? size : size * 0.45;
    ctx.lineTo(cx + r * Math.cos(angle), cy + r * Math.sin(angle));
  }
  ctx.closePath();
  ctx.fillStyle = color;
  ctx.fill();
  ctx.strokeStyle = '#ffffff';
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.restore();
}

function drawNoseCursor(ctx, pos, elapsed) {
  const x = Math.round(pos.x);
  const y = Math.round(pos.y);
  
  ctx.save();
  // 1. 바깥쪽 부드러운 발광 (Glow)
  ctx.fillStyle = 'rgba(255, 240, 100, 0.25)';
  ctx.beginPath();
  ctx.arc(x, y, 22, 0, Math.PI * 2);
  ctx.fill();
  
  // 2. 바깥쪽 링 테두리
  ctx.strokeStyle = 'rgba(255, 240, 100, 0.6)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(x, y, 16, 0, Math.PI * 2);
  ctx.stroke();

  // 3. 중앙 코어 원
  ctx.fillStyle = '#ffffff';
  ctx.beginPath();
  ctx.arc(x, y, 8, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function drawHandCursor(ctx, pos, isLeft, elapsed) {
  const x = Math.round(pos.x);
  const y = Math.round(pos.y);
  
  const color = isLeft ? '#64c8ff' : '#ff7850';
  const glowColor = isLeft ? 'rgba(100, 200, 255, 0.25)' : 'rgba(255, 120, 80, 0.25)';
  const ringColor = isLeft ? 'rgba(100, 200, 255, 0.6)' : 'rgba(255, 120, 80, 0.6)';
  const label = isLeft ? "L" : "R";

  ctx.save();
  // 1. 바깥쪽 부드러운 발광 (Glow)
  ctx.fillStyle = glowColor;
  ctx.beginPath();
  ctx.arc(x, y, 22, 0, Math.PI * 2);
  ctx.fill();
  
  // 2. 바깥쪽 링 테두리
  ctx.strokeStyle = ringColor;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(x, y, 16, 0, Math.PI * 2);
  ctx.stroke();

  // 3. 중앙 코어 원
  ctx.fillStyle = '#ffffff';
  ctx.beginPath();
  ctx.arc(x, y, 8, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // L/R 글자
  renderText(ctx, label, x, y - 26, 16, '#ffffff', true, true, true);
}

// --- 각 화면 렌더링 함수 ---
function drawUserSelect(ctx) {
  drawCameraBackground(ctx, 40);

  renderText(ctx, "코로 잇는 수의 순서", config.SCREEN_WIDTH / 2, 80, config.FONT_TITLE, config.COLORS.HIGHLIGHT, true, true, true);
  renderText(ctx, "이름을 선택해 주세요", config.SCREEN_WIDTH / 2, 160, config.FONT_HEADER, config.COLORS.WHITE, false, true);

  const users = ["홍길동", "심춘향", "전우치", "박씨부인", "관리자 모드"];
  const startY = 240;
  const cardW = 450;
  const cardH = 70;
  const spacing = 82;

  users.forEach((name, i) => {
    const y = startY + i * spacing;
    const isSel = (i === game.user_selection_index);
    const rect = { x: config.SCREEN_WIDTH / 2 - cardW / 2, y: y - cardH / 2, w: cardW, h: cardH };

    const isHovered = (game.ui_hovered_action === (name === "관리자 모드" ? "admin" : `user_${name}`));
    const progress = isHovered ? game.ui_hover_progress : 0.0;

    let borderCol, textCol;
    if (isSel) {
      borderCol = name === "관리자 모드" ? config.COLORS.SUCCESS : config.COLORS.ACCENT;
      ctx.fillStyle = borderCol;
      drawRoundRectPath(ctx, rect.x, rect.y, rect.w, rect.h, 18);
      ctx.fill();
      ctx.strokeStyle = config.COLORS.WHITE;
      ctx.lineWidth = 3;
      ctx.stroke();
      textCol = "#1e1e1e";
    } else {
      const bgCol = name === "관리자 모드" ? '#232d4b' : '#2d375a';
      ctx.fillStyle = bgCol;
      drawRoundRectPath(ctx, rect.x, rect.y, rect.w, rect.h, 18);
      ctx.fill();
      const edgeCol = name === "관리자 모드" ? '#465a8c' : '#5a6ea0';
      ctx.strokeStyle = edgeCol;
      ctx.lineWidth = 2;
      ctx.stroke();
      textCol = name === "관리자 모드" ? config.COLORS.HIGHLIGHT : config.COLORS.WHITE;
    }

    if (progress > 0.0) {
      ctx.save();
      ctx.beginPath();
      drawRoundRectPath(ctx, rect.x, rect.y, rect.w, rect.h, 18);
      ctx.clip();
      ctx.fillStyle = config.COLORS.HIGHLIGHT;
      ctx.fillRect(rect.x, rect.y, rect.w * progress, rect.h);
      ctx.restore();
      if (progress > 0.5) textCol = "#1e1e1e";
    }

    renderText(ctx, name, rect.x + rect.w / 2, rect.y + rect.h / 2, config.FONT_HUD - 4, textCol, isSel, true);
  });

  renderText(ctx, "↑/↓ 이동 · Enter / Space 선택", config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT - 45, config.FONT_SMALL, config.COLORS.DIM, false, true);
}

function drawModeSelect(ctx) {
  drawCameraBackground(ctx, 40);

  renderText(ctx, "코로 잇는 수의 순서", config.SCREEN_WIDTH / 2, 110, config.FONT_TITLE, config.COLORS.HIGHLIGHT, true, true, true);
  renderText(ctx, `안녕하세요, ${game.username}님!`, config.SCREEN_WIDTH / 2, 190, config.FONT_HEADER - 6, config.COLORS.WHITE, false, true);
  renderText(ctx, "조작 방법을 선택해 주세요", config.SCREEN_WIDTH / 2, 245, config.FONT_BODY, config.COLORS.DIM, false, true);

  const modes = [
    { name: "코 추적 모드 (Nose Tracking)", desc: "얼굴을 인식하여 코끝의 움직임으로 조작합니다.", key: "nose" },
    { name: "양손 추적 모드 (Two-Hand Tracking)", desc: "양손의 검지 끝 움직임으로 조작합니다.", key: "hands" },
    { name: "건강 퀴즈 모드 (Health Quiz)", desc: "양팔로 O/X 동작을 표현해 건강 퀴즈를 풉니다.", key: "quiz" }
  ];

  const startY = 310;
  modes.forEach((m, i) => {
    const y = startY + i * 114;
    const isSel = (i === game.menu_selection);
    const rect = { x: config.SCREEN_WIDTH / 2 - 300, y: y - 45, w: 600, h: 90 };

    const isHovered = (game.ui_hovered_action === `mode_${m.key}`);
    const progress = isHovered ? game.ui_hover_progress : 0.0;

    let textCol, descCol;
    if (isSel) {
      ctx.fillStyle = config.COLORS.ACCENT;
      drawRoundRectPath(ctx, rect.x, rect.y, rect.w, rect.h, 18);
      ctx.fill();
      ctx.strokeStyle = config.COLORS.WHITE;
      ctx.lineWidth = 3;
      ctx.stroke();
      textCol = '#1e1e1e';
      descCol = '#323232';
    } else {
      ctx.fillStyle = '#2d375a';
      drawRoundRectPath(ctx, rect.x, rect.y, rect.w, rect.h, 18);
      ctx.fill();
      ctx.strokeStyle = '#5a6ea0';
      ctx.lineWidth = 2;
      ctx.stroke();
      textCol = config.COLORS.WHITE;
      descCol = config.COLORS.DIM;
    }

    if (progress > 0.0) {
      ctx.save();
      ctx.beginPath();
      drawRoundRectPath(ctx, rect.x, rect.y, rect.w, rect.h, 18);
      ctx.clip();
      ctx.fillStyle = config.COLORS.HIGHLIGHT;
      ctx.fillRect(rect.x, rect.y, rect.w * progress, rect.h);
      ctx.restore();
      if (progress > 0.5) {
        textCol = '#1e1e1e';
        descCol = '#323232';
      }
    }

    renderText(ctx, m.name, rect.x + rect.w / 2, rect.y + rect.h / 2 - 16, config.FONT_HUD - 4, textCol, isSel, true);
    renderText(ctx, m.desc, rect.x + rect.w / 2, rect.y + rect.h / 2 + 18, config.FONT_SMALL, descCol, false, true);
  });

  // 뒤로
  const backRect = { x: 50, y: 40, w: 120, h: 50 };
  const isBackHovered = (game.ui_hovered_action === "back_user");
  drawButton(ctx, backRect, "뒤로", isBackHovered, isBackHovered ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 12);

  renderText(ctx, "↑/↓ 이동 · Enter / Space 선택 · ESC 뒤로", config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT - 60, config.FONT_SMALL, config.COLORS.DIM, false, true);
}

function drawAdminMode(ctx) {
  drawGradientBg(ctx);

  renderText(ctx, "관리자 모드 - 플레이 기록", config.SCREEN_WIDTH / 2, 50, config.FONT_HEADER - 4, config.COLORS.HIGHLIGHT, true, true, true);
  renderText(ctx, "이전/다음 페이지: ← / → 키  ·  기록 초기화: C 키  ·  나가기: ESC 키", config.SCREEN_WIDTH / 2, 100, config.FONT_SMALL, config.COLORS.WHITE, false, true);

  const headers = [
    ["번호", 80],
    ["플레이어", 150],
    ["스테이지", 120],
    ["조작 모드", 120],
    ["결과", 100],
    ["소요 시간", 140],
    ["별점", 140],
    ["날짜/시간", 210]
  ];

  const totalW = headers.reduce((sum, h) => sum + h[1], 0);
  const startX = (config.SCREEN_WIDTH - totalW) / 2;
  const headerY = 150;
  const rowH = 42;

  // 헤더
  let currX = startX;
  headers.forEach(([name, w]) => {
    ctx.fillStyle = '#1e2846';
    ctx.fillRect(currX, headerY, w, rowH);
    ctx.strokeStyle = '#5a6ea0';
    ctx.lineWidth = 1;
    ctx.strokeRect(currX, headerY, w, rowH);
    renderText(ctx, name, currX + w / 2, headerY + rowH / 2, config.FONT_SMALL, config.COLORS.HIGHLIGHT, true, true);
    currX += w;
  });

  const recordsList = records.loadRecords().reverse(); // Latest first
  const totalRecords = recordsList.length;
  const totalPages = Math.max(1, Math.ceil(totalRecords / 10));

  if (game.admin_page >= totalPages) {
    game.admin_page = Math.max(0, totalPages - 1);
  }

  if (totalRecords === 0) {
    ctx.fillStyle = '#191e32';
    ctx.fillRect(startX, headerY + rowH, totalW, rowH * 10);
    ctx.strokeStyle = '#5a6ea0';
    ctx.lineWidth = 1;
    ctx.strokeRect(startX, headerY + rowH, totalW, rowH * 10);
    renderText(ctx, "기록이 없습니다. 플레이 결과가 여기에 저장됩니다.", startX + totalW / 2, headerY + rowH + (rowH * 10) / 2, config.FONT_BODY - 4, config.COLORS.DIM, false, true);
  } else {
    const startIdx = game.admin_page * 10;
    const endIdx = Math.min(totalRecords, startIdx + 10);
    const pageRecords = recordsList.slice(startIdx, endIdx);

    for (let i = 0; i < 10; i++) {
      const rowY = headerY + rowH + i * rowH;
      const bgCol = i % 2 === 0 ? '#232d4b' : '#191e32';
      ctx.fillStyle = bgCol;
      ctx.fillRect(startX, rowY, totalW, rowH);
      ctx.strokeStyle = '#3c5078';
      ctx.lineWidth = 1;
      ctx.strokeRect(startX, rowY, totalW, rowH);

      if (i < pageRecords.length) {
        const rec = pageRecords[i];
        const starsVal = rec.stars || 0;
        const starsStr = "★".repeat(starsVal) + "☆".repeat(3 - starsVal);
        const timeStr = `${rec.elapsed_time.toFixed(1)}초`;
        const statusColor = rec.status === "성공" ? config.COLORS.SUCCESS : config.COLORS.DANGER;

        const rowData = [
          [String(startIdx + i + 1), config.COLORS.WHITE, false],
          [String(rec.username), config.COLORS.WHITE, true],
          [rec.level_id === 100 ? "건강 퀴즈" : `Stage ${rec.level_id}`, config.COLORS.WHITE, false],
          [String(rec.control_mode), config.COLORS.WHITE, false],
          [rec.status, statusColor, true],
          [timeStr, config.COLORS.WHITE, false],
          [starsStr, starsVal > 0 ? config.COLORS.ACCENT : config.COLORS.DIM, false],
          [String(rec.timestamp), config.COLORS.WHITE, false]
        ];

        let valX = startX;
        rowData.forEach(([val, col, isBold], colIdx) => {
          const w = headers[colIdx][1];
          renderText(ctx, val, valX + w / 2, rowY + rowH / 2, config.FONT_SMALL - 2, col, isBold, true);
          valX += w;
        });
      }
    }
  }

  // 푸터
  const footerY = headerY + rowH + 10 * rowH + 20;
  let footerStr = "";
  if (totalRecords > 0) {
    const startDisp = game.admin_page * 10 + 1;
    const endDisp = Math.min(totalRecords, (game.admin_page + 1) * 10);
    footerStr = `총 ${totalRecords}개 기록 중 ${startDisp}~${endDisp} 표시  |  페이지 ${game.admin_page + 1} / ${totalPages}`;
  } else {
    footerStr = "기록 0개  |  페이지 0 / 0";
  }
  renderText(ctx, footerStr, config.SCREEN_WIDTH / 2, footerY, config.FONT_SMALL, config.COLORS.DIM, false, true);

  // 뒤로
  const backRect = { x: 50, y: 40, w: 120, h: 50 };
  const isBackHovered = (game.ui_hovered_action === "back_user");
  drawButton(ctx, backRect, "뒤로", isBackHovered, isBackHovered ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 12);

  // 초기화 버튼
  const clearRect = { x: config.SCREEN_WIDTH - 200, y: 40, w: 150, h: 50 };
  const isClearHovered = (game.ui_hovered_action === "clear_records");
  drawButton(ctx, clearRect, "기록 초기화", isClearHovered, isClearHovered ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 12);
}

function drawMenu(ctx, elapsed) {
  drawCameraBackground(ctx, 70);

  const titleColor = lerpColorHex(config.COLORS.HIGHLIGHT, config.COLORS.ACCENT, pulse(elapsed / 1000, 0.6, 0, 1));
  renderText(ctx, "코로 잇는 수의 순서", config.SCREEN_WIDTH / 2, 140, config.FONT_TITLE, titleColor, true, true, true);
  renderText(ctx, "Nose Number Connect — 세 자리 수의 순서를 익혀요", config.SCREEN_WIDTH / 2, 210, config.FONT_BODY - 4, config.COLORS.WHITE, false, true);

  const MENU_ITEMS = [
    ["게임 시작", "start"],
    ["레벨 선택", "level_select"],
    ["도움말", "help"],
    ["모드 변경", "back_mode"]
  ];
  const startY = 320;
  MENU_ITEMS.forEach(([label, action], i) => {
    const y = startY + i * 78;
    const isSel = (i === game.menu_selection);
    const rect = { x: config.SCREEN_WIDTH / 2 - 230, y: y - 32, w: 460, h: 64 };

    const isHovered = (game.ui_hovered_action === action);
    const progress = isHovered ? game.ui_hover_progress : 0.0;

    drawButton(ctx, rect, label, isSel, progress, config.FONT_HEADER - 14, 18);
  });

  renderText(ctx, "↑/↓ 이동 · Enter 선택 · ESC 뒤로", config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT - 50, config.FONT_SMALL, config.COLORS.DIM, false, true);
}

function drawLevelSelect(ctx) {
  drawCameraBackground(ctx, 60);

  renderText(ctx, "레벨을 골라보세요", config.SCREEN_WIDTH / 2, 90, config.FONT_HEADER - 4, config.COLORS.WHITE, true, true, true);

  const cardW = 480;
  const cardH = 70;
  const startY = 180;

  config.LEVELS.forEach((lv, i) => {
    const col = i < 5 ? 0 : 1;
    const row = i % 5;
    const x = col === 0 ? (config.SCREEN_WIDTH / 2 - 20 - cardW) : (config.SCREEN_WIDTH / 2 + 20);
    const y = startY + row * (cardH + 16);
    const isSel = (i === game.level_select_index);
    const rect = { x, y: y - cardH / 2, w: cardW, h: cardH };

    const isHovered = (game.ui_hovered_action === `level_${lv.id}`);
    const progress = isHovered ? game.ui_hover_progress : 0.0;

    let textCol;
    if (isSel) {
      ctx.fillStyle = config.COLORS.ACCENT;
      drawRoundRectPath(ctx, rect.x, rect.y, rect.w, rect.h, 16);
      ctx.fill();
      ctx.strokeStyle = config.COLORS.WHITE;
      ctx.lineWidth = 3;
      ctx.stroke();
      textCol = "#191919";
    } else {
      ctx.fillStyle = '#2d375a';
      drawRoundRectPath(ctx, rect.x, rect.y, rect.w, rect.h, 16);
      ctx.fill();
      ctx.strokeStyle = '#5a6ea0';
      ctx.lineWidth = 2;
      ctx.stroke();
      textCol = config.COLORS.WHITE;
    }

    if (progress > 0.0) {
      ctx.save();
      ctx.beginPath();
      drawRoundRectPath(ctx, rect.x, rect.y, rect.w, rect.h, 16);
      ctx.clip();
      ctx.fillStyle = config.COLORS.HIGHLIGHT;
      ctx.fillRect(rect.x, rect.y, rect.w * progress, rect.h);
      ctx.restore();
      if (progress > 0.5) textCol = "#191919";
    }

    renderText(ctx, lv.name, rect.x + 20, rect.y + 22, config.FONT_BODY - 4, textCol, isSel);
    renderText(ctx, lv.description, rect.x + 20, rect.y + 46, config.FONT_SMALL - 2, textCol);
  });

  // 뒤로
  const backRect = { x: 50, y: 40, w: 120, h: 50 };
  const isBackHovered = (game.ui_hovered_action === "back_menu");
  drawButton(ctx, backRect, "뒤로", isBackHovered, isBackHovered ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 12);

  renderText(ctx, "←/→/↑/↓ 이동 · Enter 선택 · ESC 뒤로", config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT - 40, config.FONT_SMALL, config.COLORS.DIM, false, true);
}

function drawHelp(ctx) {
  drawCameraBackground(ctx, 60);

  renderText(ctx, "도움말", config.SCREEN_WIDTH / 2, 90, config.FONT_HEADER - 4, config.COLORS.WHITE, true, true, true);

  const lines = [
    "1. 카메라 앞에 얼굴을 보여주세요.",
    game.control_mode === "nose" 
      ? "2. 화면의 +가 여러분의 코 위치를 따라다녀요." 
      : "2. 화면의 커서가 양손(검지 끝) 위치를 따라다녀요.",
    game.control_mode === "nose" 
      ? "3. 작은 수부터 차례대로 점에 코를 올리세요." 
      : "3. 작은 수부터 차례대로 점에 손가락을 올리세요.",
    "4. 점 위에 잠시 멈추면 동그라미가 채워지고 연결돼요!",
    "5. 5단계는 큰 수부터 거꾸로 이어가야 해요.",
    "6. 6단계는 10씩 또는 100씩 뛰어 세며 이어가요.",
    "",
    "단축키: ESC 메뉴 · F11 창모드 (마우스 조작 지원)"
  ];

  let y = 190;
  lines.forEach(line => {
    renderText(ctx, line, config.SCREEN_WIDTH / 2, y, config.FONT_BODY - 4, config.COLORS.WHITE, false, true);
    y += 46;
  });

  const backRect = { x: config.SCREEN_WIDTH / 2 - 120, y: 600, w: 240, h: 54 };
  const isBackHovered = (game.ui_hovered_action === "back_menu");
  drawButton(ctx, backRect, "메뉴로 가기", isBackHovered, isBackHovered ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 14);

  renderText(ctx, "ESC 뒤로", config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT - 40, config.FONT_SMALL, config.COLORS.DIM, false, true);
}

function drawPlaying(ctx, elapsed) {
  // 카메라 배경
  drawCameraBackground(ctx, 110);

  // 연결선
  if (game.connection_path.length >= 2) {
    ctx.save();
    ctx.strokeStyle = config.COLORS.LINE;
    ctx.lineWidth = 8;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.beginPath();
    ctx.moveTo(game.connection_path[0].x, game.connection_path[0].y);
    for (let i = 1; i < game.connection_path.length; i++) {
      ctx.lineTo(game.connection_path[i].x, game.connection_path[i].y);
    }
    ctx.stroke();
    ctx.restore();
  }

  // 마지막 연결점 -> 마우스/코커서 반투명 가이드선
  if (game.connection_path.length > 0 && game.cursor_active) {
    const last = game.connection_path[game.connection_path.length - 1];
    ctx.save();
    ctx.strokeStyle = 'rgba(180, 220, 255, 0.45)';
    ctx.lineWidth = 3;
    ctx.setLineDash([5, 5]);
    ctx.beginPath();
    ctx.moveTo(last.x, last.y);
    ctx.lineTo(game.last_cursor.x, game.last_cursor.y);
    ctx.stroke();
    ctx.restore();
  }

  // 숫자 점들 그리기
  game.dots.forEach(dot => {
    drawDot(ctx, dot, elapsed);
  });

  // HUD 그리기
  drawHUD(ctx);

  // 커서들 그리기
  if (game.cursor_active) {
    game.active_cursors.forEach(c => {
      if (c.type === "nose") {
        drawNoseCursor(ctx, c, elapsed);
      } else if (c.type === "left" || c.type === "right") {
        drawHandCursor(ctx, c, c.type === "left", elapsed);
      } else if (c.type === "mouse") {
        if (game.control_mode === "nose") {
          drawNoseCursor(ctx, c, elapsed);
        } else {
          drawHandCursor(ctx, c, false, elapsed);
        }
      }
    });
  }
}

function drawDot(ctx, dot, elapsed) {
  let radius = config.DOT_RADIUS;
  if (dot.state === 'next') {
    radius = Math.round(radius * pulse(elapsed / 1000, 1.6, 0.95, 1.12));
  }

  let fill, ring;
  if (dot.state === 'connected') {
    fill = config.COLORS.SUCCESS; ring = '#28783c';
  } else if (dot.state === 'next') {
    fill = config.COLORS.ACCENT; ring = '#c8821e';
  } else if (dot.state === 'wrong') {
    fill = config.COLORS.DANGER; ring = '#a02832';
  } else {
    fill = config.COLORS.PRIMARY; ring = '#1e50a0';
  }

  ctx.save();
  // 1. 그림자
  ctx.shadowColor = 'rgba(0, 0, 0, 0.6)';
  ctx.shadowBlur = 12;
  ctx.shadowOffsetX = 3;
  ctx.shadowOffsetY = 4;
  
  // 2. 본체
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.arc(dot.x, dot.y, radius, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // 3. 링 테두리
  ctx.strokeStyle = ring;
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.arc(dot.x, dot.y, radius, 0, Math.PI * 2);
  ctx.stroke();

  // 4. 홀드 게이지
  if (dot.hold_progress > 0.0 && dot.hold_progress < 1.0) {
    const thickness = config.HOLD_RING_THICKNESS;
    const arcRadius = radius + 10;
    ctx.save();
    ctx.strokeStyle = dot.hold_wrong ? config.COLORS.DANGER : config.COLORS.HIGHLIGHT;
    ctx.lineWidth = thickness;
    ctx.lineCap = 'round';
    ctx.beginPath();
    // Start angle -PI/2 (top), clockwise
    ctx.arc(dot.x, dot.y, arcRadius, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * dot.hold_progress);
    ctx.stroke();
    ctx.restore();
  }

  // 5. 숫자
  let fontSize = config.DOT_FONT_SIZE;
  if (dot.number >= 1000) {
    fontSize = Math.round(fontSize * 0.70);
  } else if (dot.number >= 100) {
    fontSize = Math.round(fontSize * 0.85);
  }
  renderText(ctx, String(dot.number), dot.x, dot.y, fontSize, '#ffffff', true, true);
}

function drawHUD(ctx) {
  // 상단 바
  ctx.fillStyle = '#0a0e1e';
  ctx.fillRect(0, 0, config.SCREEN_WIDTH, 64);

  // 레벨 명칭
  const lvDef = level.getLevelDefinition(game.current_level_id);
  if (lvDef) {
    renderText(ctx, lvDef.name, 24, 32, config.FONT_HUD - 4, config.COLORS.WHITE, true);
  }

  // 진행도
  const progressText = `${game.next_order_index} / ${game.dots.length}`;
  renderText(ctx, progressText, config.SCREEN_WIDTH / 2, 32, config.FONT_HUD - 4, config.COLORS.HIGHLIGHT, true, true);

  // 시간 제한 바
  const remaining = game.getRemainingTime();
  if (remaining !== null) {
    const barW = 280;
    const barH = 18;
    const x = config.SCREEN_WIDTH - barW - 24;
    const y = 22;
    const ratio = Math.max(0.0, Math.min(1.0, remaining / (game.time_limit || 1.0)));

    // 배경
    ctx.fillStyle = '#3c4664';
    drawRoundRectPath(ctx, x, y, barW, barH, 9);
    ctx.fill();

    // 채우기
    const fillCol = ratio > 0.5 ? config.COLORS.SUCCESS : (ratio > 0.25 ? config.COLORS.ACCENT : config.COLORS.DANGER);
    ctx.fillStyle = fillCol;
    ctx.save();
    ctx.beginPath();
    drawRoundRectPath(ctx, x, y, barW, barH, 9);
    ctx.clip();
    ctx.fillRect(x, y, barW * ratio, barH);
    ctx.restore();

    // 초 표시
    renderText(ctx, `${Math.ceil(remaining)}초`, x - 50, y + barH / 2, config.FONT_SMALL - 2, config.COLORS.WHITE, false, false);
  }

  // 힌트
  const nextDot = game.getNextDot();
  if (nextDot) {
    const showHint = (game.next_order_index === 0 || game.mistakes_on_current_step > 0);
    const hintText = showHint ? `다음: ${nextDot.number}` : "다음: ?";
    renderText(ctx, hintText, 24, config.SCREEN_HEIGHT - 50, config.FONT_HUD - 4, config.COLORS.ACCENT, true);
  }

  // 얼굴 미인식 에러 배너
  if (game.face_missing_since !== null) {
    const elapsed = performance.now() - game.face_missing_since;
    if (elapsed > 1000) {
      ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
      ctx.fillRect(0, config.SCREEN_HEIGHT / 2 - 40, config.SCREEN_WIDTH, 80);
      const msg = game.control_mode === "hands" 
        ? "손이 보이지 않아요. 카메라 앞으로 양손을 올려주세요!" 
        : "얼굴이 보이지 않아요. 카메라 앞으로 와 주세요!";
      renderText(ctx, msg, config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2, config.FONT_HEADER - 14, config.COLORS.HIGHLIGHT, true, true);
    }
  }

  // 일시정지 버튼
  const pauseRect = { x: 860, y: 12, w: 90, h: 40 };
  const isPauseHovered = (game.ui_hovered_action === "pause");
  drawButton(ctx, pauseRect, "일시정지", isPauseHovered, isPauseHovered ? game.ui_hover_progress : 0.0, config.FONT_SMALL - 4, 8);
}

function drawCountdown(ctx) {
  drawPlaying(ctx, performance.now());
  
  // 반투명 오버레이
  ctx.fillStyle = 'rgba(0, 0, 0, 0.47)';
  ctx.fillRect(0, 0, config.SCREEN_WIDTH, config.SCREEN_HEIGHT);

  const value = game.getCountdownValue();
  const text = value > 0 ? String(value) : "출발!";
  renderText(ctx, text, config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2, 160, config.COLORS.ACCENT, true, true, true);

  const guide = game.control_mode === "nose" 
    ? "준비됐나요? 코로 점을 이어보세요!" 
    : "준비됐나요? 손가락으로 점을 이어보세요!";
  renderText(ctx, guide, config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2 + 110, config.FONT_BODY - 4, config.COLORS.WHITE, false, true);
}

function drawPaused(ctx) {
  // 반투명 배경
  ctx.fillStyle = 'rgba(0, 0, 0, 0.66)';
  ctx.fillRect(0, 0, config.SCREEN_WIDTH, config.SCREEN_HEIGHT);

  renderText(ctx, "일시정지", config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2 - 120, config.FONT_TITLE, config.COLORS.WHITE, true, true, true);

  const cx = config.SCREEN_WIDTH / 2;
  const btnResume = { x: cx - 150, y: 420 - 27, w: 300, h: 54 };
  const btnRetry = { x: cx - 150, y: 490 - 27, w: 300, h: 54 };
  const btnMenu = { x: cx - 150, y: 560 - 27, w: 300, h: 54 };

  const isResumeH = (game.ui_hovered_action === "resume");
  const isRetryH = (game.ui_hovered_action === "retry");
  const isMenuH = (game.ui_hovered_action === "menu");

  drawButton(ctx, btnResume, "계속하기", isResumeH, isResumeH ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 14);
  drawButton(ctx, btnRetry, "다시 하기", isRetryH, isRetryH ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 14);
  drawButton(ctx, btnMenu, "메인 메뉴", isMenuH, isMenuH ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 14);

  renderText(ctx, "SPACE 계속 · R 재시작 · ESC 메뉴", config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT - 40, config.FONT_SMALL, config.COLORS.DIM, false, true);
}

function drawLevelClear(ctx) {
  ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
  ctx.fillRect(0, 0, config.SCREEN_WIDTH, config.SCREEN_HEIGHT);

  renderText(ctx, "잘했어요!", config.SCREEN_WIDTH / 2, 180, config.FONT_TITLE, config.COLORS.HIGHLIGHT, true, true, true);
  renderText(ctx, game.message || "통과!", config.SCREEN_WIDTH / 2, 260, config.FONT_HEADER - 6, config.COLORS.WHITE, false, true);

  // 별점 그리기
  const stars = game.last_stars;
  const cx = config.SCREEN_WIDTH / 2;
  const cy = 360;
  for (let i = 0; i < 3; i++) {
    const color = i < stars ? config.COLORS.HIGHLIGHT : '#505a6e';
    drawStar(ctx, cx - 100 + i * 100, cy, 38, color);
  }

  // 소요 시간 정보
  const info = game.time_limit !== null 
    ? `걸린 시간: ${game.elapsed_time.toFixed(1)}초 / ${parseInt(game.time_limit)}초`
    : `걸린 시간: ${game.elapsed_time.toFixed(1)}초`;
  renderText(ctx, info, config.SCREEN_WIDTH / 2, 440, config.FONT_BODY - 4, config.COLORS.WHITE, false, true);

  // 버튼들
  if (game.hasNextLevel()) {
    const rectNext = { x: cx - 150, y: 540 - 27, w: 300, h: 54 };
    const isNextH = (game.ui_hovered_action === "next_level");
    drawButton(ctx, rectNext, "다음 단계", isNextH, isNextH ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 14);

    // 자동 진입
    if (game.clear_screen_start !== null) {
      const elapsed = (performance.now() - game.clear_screen_start) / 1000;
      const rem = Math.max(0.0, 5.0 - elapsed);
      const countdownStr = game.ui_hovered_action === null 
        ? `${Math.floor(rem) + 1}초 후 다음 단계로 자동 진입합니다...`
        : "자동 진입 대기 중 (선택 시 취소)...";
      
      renderText(ctx, countdownStr, config.SCREEN_WIDTH / 2, 680, config.FONT_SMALL, config.COLORS.HIGHLIGHT, false, true);
    }
  } else {
    // 마지막 레벨 완료
    const rectMenu = { x: cx - 150, y: 540 - 27, w: 300, h: 54 };

    const isMenuH = (game.ui_hovered_action === "back_menu");

    drawButton(ctx, rectMenu, "메인 메뉴", isMenuH, isMenuH ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 14);
  }
}

function drawGameOver(ctx) {
  ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
  ctx.fillRect(0, 0, config.SCREEN_WIDTH, config.SCREEN_HEIGHT);

  renderText(ctx, "아쉬워요!", config.SCREEN_WIDTH / 2, 220, config.FONT_TITLE, config.COLORS.DANGER, true, true, true);
  renderText(ctx, game.message || "다시 한 번 도전해 볼까요?", config.SCREEN_WIDTH / 2, 320, config.FONT_HEADER - 6, config.COLORS.WHITE, false, true);

  const rectRetry = { x: 480 - 130, y: 480 - 28, w: 260, h: 56 };
  const rectMenu = { x: 800 - 130, y: 480 - 28, w: 260, h: 56 };

  const isRetryH = (game.ui_hovered_action === "retry");
  const isMenuH = (game.ui_hovered_action === "back_menu");

  drawButton(ctx, rectRetry, "다시 도전", isRetryH, isRetryH ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 14);
  drawButton(ctx, rectMenu, "메인 메뉴", isMenuH, isMenuH ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 14);
}

function drawQuiz(ctx) {
  drawCameraBackground(ctx, 110);

  if (game.quiz_current_index < game.quiz_questions.length) {
    const qData = game.quiz_questions[game.quiz_current_index];

    // 질문 카드 배경
    const qRect = { x: config.SCREEN_WIDTH / 2 - 400, y: 40, w: 800, h: 160 };
    ctx.fillStyle = '#191e32';
    drawRoundRectPath(ctx, qRect.x, qRect.y, qRect.w, qRect.h, 18);
    ctx.fill();
    ctx.strokeStyle = config.COLORS.PRIMARY;
    ctx.lineWidth = 3;
    ctx.stroke();

    // 문제 번호
    renderText(ctx, `문제 ${game.quiz_current_index + 1} / 5`, config.SCREEN_WIDTH / 2, 70, config.FONT_BODY - 4, config.COLORS.HIGHLIGHT, true, true);
    // 질문 텍스트
    renderTextWrapped(ctx, qData.q, config.SCREEN_WIDTH / 2, 110, config.FONT_HEADER - 14, config.COLORS.WHITE, 740, true, true);

    // O / X 카드 그리기
    const oCenter = { x: 360, y: 400 };
    const xCenter = { x: 920, y: 400 };
    const radius = 90;

    // O 카드
    const isODetected = (game.quiz_pose_detected === "O");
    const oFill = isODetected ? '#289646' : '#193c28';
    const oRing = isODetected ? config.COLORS.SUCCESS : '#327850';

    ctx.save();
    ctx.shadowColor = 'rgba(0,0,0,0.6)';
    ctx.shadowBlur = 10;
    ctx.shadowOffsetX = 3;
    ctx.shadowOffsetY = 4;
    ctx.fillStyle = oFill;
    ctx.beginPath();
    ctx.arc(oCenter.x, oCenter.y, radius, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    ctx.strokeStyle = oRing;
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.arc(oCenter.x, oCenter.y, radius, 0, Math.PI * 2);
    ctx.stroke();
    renderText(ctx, "O", oCenter.x, oCenter.y, 80, config.COLORS.WHITE, true, true);

    // X 카드
    const isXDetected = (game.quiz_pose_detected === "X");
    const xFill = isXDetected ? '#b4323c' : '#3c191e';
    const xRing = isXDetected ? config.COLORS.DANGER : '#82323c';

    ctx.save();
    ctx.shadowColor = 'rgba(0,0,0,0.6)';
    ctx.shadowBlur = 10;
    ctx.shadowOffsetX = 3;
    ctx.shadowOffsetY = 4;
    ctx.fillStyle = xFill;
    ctx.beginPath();
    ctx.arc(xCenter.x, xCenter.y, radius, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    ctx.strokeStyle = xRing;
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.arc(xCenter.x, xCenter.y, radius, 0, Math.PI * 2);
    ctx.stroke();
    renderText(ctx, "X", xCenter.x, xCenter.y, 80, config.COLORS.WHITE, true, true);

    // 게이지
    if (game.quiz_pose_hold_progress > 0.0) {
      const prog = Math.min(1.0, game.quiz_pose_hold_progress);
      const startAngle = -Math.PI / 2;
      const endAngle = startAngle + 2 * Math.PI * prog;
      const thickness = 8;
      const arcRadius = radius + 12;

      ctx.save();
      ctx.strokeStyle = config.COLORS.HIGHLIGHT;
      ctx.lineWidth = thickness;
      ctx.beginPath();
      if (isODetected) {
        ctx.arc(oCenter.x, oCenter.y, arcRadius, startAngle, endAngle);
      } else if (isXDetected) {
        ctx.arc(xCenter.x, xCenter.y, arcRadius, startAngle, endAngle);
      }
      ctx.stroke();
      ctx.restore();
    }

    // 포즈 가이드
    const guideY = 570;
    if (game.quiz_state === "question") {
      let guideText = "양팔을 머리 위로 모아 O를 그리거나, 양팔을 교차해서 X를 만드세요!";
      let guideColor = config.COLORS.WHITE;
      if (game.quiz_pose_detected === "O") {
        guideText = "O 선택 중... 가만히 계세요!";
        guideColor = config.COLORS.HIGHLIGHT;
      } else if (game.quiz_pose_detected === "X") {
        guideText = "X 선택 중... 가만히 계세요!";
        guideColor = config.COLORS.HIGHLIGHT;
      }

      ctx.fillStyle = 'rgba(20, 24, 40, 0.7)';
      drawRoundRectPath(ctx, config.SCREEN_WIDTH / 2 - 380, guideY - 25, 760, 50, 10);
      ctx.fill();
      renderText(ctx, guideText, config.SCREEN_WIDTH / 2, guideY, config.FONT_BODY - 8, guideColor, false, true);
    }

    // 피드백 오버레이
    if (game.quiz_state === "feedback") {
      ctx.fillStyle = 'rgba(0,0,0,0.78)';
      ctx.fillRect(0, 0, config.SCREEN_WIDTH, config.SCREEN_HEIGHT);

      const isCorrect = (game.quiz_selected_answer === qData.a);
      const fbRect = { x: config.SCREEN_WIDTH / 2 - 420, y: config.SCREEN_HEIGHT / 2 - 200, w: 840, h: 400 };

      ctx.fillStyle = '#14192d';
      drawRoundRectPath(ctx, fbRect.x, fbRect.y, fbRect.w, fbRect.h, 24);
      ctx.fill();

      ctx.strokeStyle = isCorrect ? config.COLORS.SUCCESS : config.COLORS.DANGER;
      ctx.lineWidth = 4;
      ctx.beginPath();
      drawRoundRectPath(ctx, fbRect.x, fbRect.y, fbRect.w, fbRect.h, 24);
      ctx.stroke();

      const resultStr = isCorrect ? "정답입니다! 🎉" : "아쉬워요! 틀렸습니다. 😢";
      const resultColor = isCorrect ? config.COLORS.SUCCESS : config.COLORS.DANGER;
      renderText(ctx, resultStr, config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2 - 130, config.FONT_TITLE - 10, resultColor, true, true);
      renderText(ctx, `정답: ${qData.a}`, config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2 - 50, config.FONT_HEADER - 10, config.COLORS.HIGHLIGHT, true, true);

      const descY = config.SCREEN_HEIGHT / 2 + 35;
      renderTextWrapped(ctx, qData.desc, config.SCREEN_WIDTH / 2, descY, config.FONT_BODY - 4, config.COLORS.WHITE, 780, false, true);

      renderText(ctx, "잠시 후 다음 문제로 넘어갑니다...", config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2 + 150, config.FONT_SMALL, config.COLORS.DIM, false, true);
    }
  }

  // 퀴즈 커서 렌더링
  if (game.cursor_active) {
    const elapsed = performance.now();
    game.active_cursors.forEach(c => {
      drawHandCursor(ctx, c, c.type === "left", elapsed);
    });
  }
}

function drawQuizClear(ctx) {
  drawGradientBg(ctx);

  renderText(ctx, "퀴즈 완료!", config.SCREEN_WIDTH / 2, 170, config.FONT_TITLE, config.COLORS.HIGHLIGHT, true, true, true);
  
  const scoreStr = `5문제 중 ${game.quiz_score}문제를 맞췄습니다!`;
  renderText(ctx, scoreStr, config.SCREEN_WIDTH / 2, 270, config.FONT_HEADER - 6, config.COLORS.WHITE, false, true);

  const cx = config.SCREEN_WIDTH / 2;
  const cy = 380;
  let starCount = 0;
  if (game.quiz_score === 5) starCount = 3;
  else if (game.quiz_score >= 3) starCount = 2;
  else if (game.quiz_score >= 1) starCount = 1;

  for (let i = 0; i < 3; i++) {
    const color = i < starCount ? config.COLORS.HIGHLIGHT : '#505a6e';
    drawStar(ctx, cx - 100 + i * 100, cy, 38, color);
  }

  const rectRetry = { x: cx - 150, y: 510 - 27, w: 300, h: 54 };
  const rectExit = { x: cx - 150, y: 580 - 27, w: 300, h: 54 };

  const isRetryH = (game.ui_hovered_action === "quiz_retry");
  const isExitH = (game.ui_hovered_action === "quiz_exit");

  drawButton(ctx, rectRetry, "다시 도전", isRetryH, isRetryH ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 14);
  drawButton(ctx, rectExit, "메뉴로 가기", isExitH, isExitH ? game.ui_hover_progress : 0.0, config.FONT_BODY - 4, 14);

  if (game.cursor_active) {
    const elapsed = performance.now();
    game.active_cursors.forEach(c => {
      drawHandCursor(ctx, c, c.type === "left", elapsed);
    });
  }
}

// 로딩 화면 그리기
function drawLoading(ctx, step) {
  drawGradientBg(ctx);
  renderText(ctx, "LOADING...", config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2 - 60, config.FONT_TITLE, config.COLORS.HIGHLIGHT, true, true, true);
  renderText(ctx, "잠시만 기다려 주세요", config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2, config.FONT_HEADER - 6, config.COLORS.WHITE, false, true);
  renderText(ctx, step, config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2 + 80, config.FONT_BODY - 4, config.COLORS.ACCENT, false, true);
}

// --- 색상 헬퍼 ---
function hexToRgb(hex) {
  const bigint = parseInt(hex.slice(1), 16);
  return [(bigint >> 16) & 255, (bigint >> 8) & 255, bigint & 255];
}

function lerpColorHex(hex1, hex2, t) {
  const c1 = hexToRgb(hex1);
  const c2 = hexToRgb(hex2);
  const r = Math.round(c1[0] * (1 - t) + c2[0] * t);
  const g = Math.round(c1[1] * (1 - t) + c2[1] * t);
  const b = Math.round(c1[2] * (1 - t) + c2[2] * t);
  return `rgb(${r}, ${g}, ${b})`;
}

// --- 마우스 관련 디버깅/폴백 변수 ---
let mouseActive = false;
let mousePos = { x: 0, y: 0 };

canvas.addEventListener('mousemove', (e) => {
  const rect = canvas.getBoundingClientRect();
  mousePos = {
    x: (e.clientX - rect.left) * (config.SCREEN_WIDTH / rect.width),
    y: (e.clientY - rect.top) * (config.SCREEN_HEIGHT / rect.height)
  };
  mouseActive = true;
});

canvas.addEventListener('mouseleave', () => {
  mouseActive = false;
});

// 터치 지원 추가
canvas.addEventListener('touchmove', (e) => {
  if (e.touches.length > 0) {
    const t = e.touches[0];
    const rect = canvas.getBoundingClientRect();
    mousePos = {
      x: (t.clientX - rect.left) * (config.SCREEN_WIDTH / rect.width),
      y: (t.clientY - rect.top) * (config.SCREEN_HEIGHT / rect.height)
    };
    mouseActive = true;
  }
}, { passive: true });

canvas.addEventListener('touchend', () => {
  mouseActive = false;
});

// 키보드 지원 추가 (Pygame과 동일하게)
window.addEventListener('keydown', (e) => {
  if (game.state === 'user_select') {
    const users = ["홍길동", "심춘향", "전우치", "박씨부인", "관리자 모드"];
    if (e.key === "ArrowUp" || e.key === "w" || e.key === "ArrowLeft" || e.key === "a") {
      game.user_selection_index = (game.user_selection_index - 1 + users.length) % users.length;
      sound.playHover();
    } else if (e.key === "ArrowDown" || e.key === "s" || e.key === "ArrowRight" || e.key === "d") {
      game.user_selection_index = (game.user_selection_index + 1) % users.length;
      sound.playHover();
    } else if (e.key === "Enter" || e.key === " ") {
      const selectedName = users[game.user_selection_index];
      game.handleUIAction(selectedName === "관리자 모드" ? "admin" : `user_${selectedName}`);
    }
  }
  else if (game.state === 'mode_select') {
    const modes = ["nose", "hands", "quiz"];
    if (e.key === "ArrowUp" || e.key === "w" || e.key === "ArrowLeft" || e.key === "a") {
      game.menu_selection = (game.menu_selection - 1 + modes.length) % modes.length;
      sound.playHover();
    } else if (e.key === "ArrowDown" || e.key === "s" || e.key === "ArrowRight" || e.key === "d") {
      game.menu_selection = (game.menu_selection + 1) % modes.length;
      sound.playHover();
    } else if (e.key === "Enter" || e.key === " ") {
      game.handleUIAction(`mode_${modes[game.menu_selection]}`);
    } else if (e.key === "Escape") {
      game.handleUIAction("back_user");
    }
  }
  else if (game.state === 'admin_mode') {
    const recordsList = records.loadRecords().reverse();
    const totalRecords = recordsList.length;
    const totalPages = Math.max(1, Math.ceil(totalRecords / 10));
    
    if (e.key === "ArrowLeft" || e.key === "a") {
      game.admin_page = Math.max(0, game.admin_page - 1);
      sound.playHover();
    } else if (e.key === "ArrowRight" || e.key === "d") {
      game.admin_page = Math.min(totalPages - 1, game.admin_page + 1);
      sound.playHover();
    } else if (e.key === "c" || e.key === "C") {
      game.handleUIAction("clear_records");
    } else if (e.key === "Escape" || e.key === "Enter" || e.key === " ") {
      game.handleUIAction("back_user");
    }
  }
  else if (game.state === config.STATES.MENU) {
    const actions = ["start", "level_select", "help", "back_mode"];
    if (e.key === "ArrowDown" || e.key === "s") {
      game.menu_selection = (game.menu_selection + 1) % actions.length;
      sound.playHover();
    } else if (e.key === "ArrowUp" || e.key === "w") {
      game.menu_selection = (game.menu_selection - 1 + actions.length) % actions.length;
      sound.playHover();
    } else if (e.key === "Enter" || e.key === " ") {
      game.handleUIAction(actions[game.menu_selection]);
    } else if (e.key === "Escape") {
      game.handleUIAction("back_mode");
    }
  }
  else if (game.state === config.STATES.LEVEL_SELECT) {
    if (e.key === "ArrowDown" || e.key === "s") {
      game.level_select_index = (game.level_select_index + 1) % config.LEVELS.length;
      sound.playHover();
    } else if (e.key === "ArrowUp" || e.key === "w") {
      game.level_select_index = (game.level_select_index - 1 + config.LEVELS.length) % config.LEVELS.length;
      sound.playHover();
    } else if (e.key === "ArrowRight" || e.key === "d") {
      if (game.level_select_index < 5 && game.level_select_index + 5 < config.LEVELS.length) {
        game.level_select_index += 5;
        sound.playHover();
      }
    } else if (e.key === "ArrowLeft" || e.key === "a") {
      if (game.level_select_index >= 5) {
        game.level_select_index -= 5;
        sound.playHover();
      }
    } else if (e.key === "Enter" || e.key === " ") {
      const lv = config.LEVELS[game.level_select_index];
      game.handleUIAction(`level_${lv.id}`);
    } else if (e.key === "Escape") {
      game.handleUIAction("back_menu");
    }
  }
  else if (game.state === config.STATES.HELP) {
    if (e.key === "Escape" || e.key === "Enter" || e.key === " ") {
      game.handleUIAction("back_menu");
    }
  }
  else if (game.state === config.STATES.PLAYING) {
    if (e.key === "Escape") {
      game.toMenu();
    } else if (e.key === " ") {
      game.pause();
    } else if (e.key === "r" || e.key === "R") {
      game.retryLevel();
    }
  }
  else if (game.state === config.STATES.PAUSED) {
    if (e.key === "Escape") {
      game.toMenu();
    } else if (e.key === " ") {
      game.resume();
    } else if (e.key === "r" || e.key === "R") {
      game.retryLevel();
    }
  }
  else if (game.state === config.STATES.LEVEL_CLEAR) {
    if (e.key === "Escape") {
      game.toMenu();
    } else if (e.key === "Enter" || e.key === " ") {
      if (game.hasNextLevel()) game.advanceLevel();
      else game.toMenu();
    }
  }
  else if (game.state === config.STATES.GAME_OVER) {
    if (e.key === "Escape") {
      game.toMenu();
    } else if (e.key === "Enter" || e.key === " " || e.key === "r" || e.key === "R") {
      game.retryLevel();
    }
  }
  else if (game.state === config.STATES.QUIZ || game.state === config.STATES.QUIZ_CLEAR) {
    if (e.key === "Escape") {
      game.handleUIAction("quiz_exit");
    }
  }

  // F11 Fullscreen support
  if (e.key === "F11") {
    e.preventDefault();
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen().catch(() => {});
    } else {
      document.exitFullscreen().catch(() => {});
    }
  }
});

// --- 메인 게임 루프 ---
let lastTime = performance.now();

// MediaPipe 비동기 패키지 로딩 처리
(async function initMediaPipe() {
  try {
    game.loading_message = "추적 모델 준비 중... (1/4)";
    await tracker.initialize((msg) => {
      game.loading_message = msg;
    });
    
    // 워밍업
    game.loading_message = "워밍업 진행 중... (4/4)";
    // WebGL Context & MP Task warm up logic (simple wait / dummy detect)
    await new Promise(resolve => setTimeout(resolve, 500));
    
    game.is_tracker_initialized = true;
    
    // 초기 로딩 후 즉시 웹캠 시작
    game.loading_message = "카메라 켜는 중...";
    await tracker.startCamera(video);
    
    // 초기 로딩 후 유저 선택 상태로 진입
    game.state = 'user_select';
  } catch (err) {
    console.error("Tracker init failed:", err);
    game.tracker_init_error = err.message || "의존성 라이브러리를 가져오는데 실패했습니다.";
    game.state = 'error';
  }
})();

function gameLoop(now) {
  const dt = (now - lastTime) / 1000;
  lastTime = now;

  // 1. Get Tracking Input
  const cursors = [];
  let faceVisible = true;
  
  if (game.is_tracker_initialized && video.readyState >= 2) {
    const timestamp = now;
    if (game.control_mode === "nose") {
      const tracking = tracker.trackNose(video, timestamp);
      faceVisible = tracking.visible;
      if (tracking.position && tracking.visible) {
        cursors.push({
          x: tracking.position.x * config.SCREEN_WIDTH,
          y: tracking.position.y * config.SCREEN_HEIGHT,
          type: "nose"
        });
      }
    } else { // hands 및 quiz
      const tracking = tracker.trackHands(video, timestamp);
      faceVisible = tracking.visible;
      tracking.positions.forEach(hand => {
        cursors.push({
          x: hand.x * config.SCREEN_WIDTH,
          y: hand.y * config.SCREEN_HEIGHT,
          type: hand.side
        });
      });
    }
  }

  // Fallback / Debugging controls using mouse
  if (cursors.length === 0 && mouseActive) {
    cursors.push({
      x: mousePos.x,
      y: mousePos.y,
      type: "mouse"
    });
    faceVisible = true;
  }

  // 2. Update logic
  if (game.state !== 'error' && game.is_tracker_initialized) {
    game.update(cursors, faceVisible, dt);
    game.updatePost(now);
  }

  // 3. Render logic
  ctx.clearRect(0, 0, config.SCREEN_WIDTH, config.SCREEN_HEIGHT);

  if (!game.is_tracker_initialized) {
    if (game.state === 'error') {
      drawGradientBg(ctx);
      renderText(ctx, "문제가 발생했어요", config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2 - 50, config.FONT_HEADER, config.COLORS.DANGER, true, true);
      renderText(ctx, game.tracker_init_error, config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2 + 10, config.FONT_BODY - 4, config.COLORS.WHITE, false, true);
      renderText(ctx, "네트워크 상태 혹은 카메라 하드웨어를 점검해 주세요.", config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2 + 80, config.FONT_SMALL, config.COLORS.DIM, false, true);
    } else {
      drawLoading(ctx, game.loading_message);
    }
  } else {
    // Normal states rendering
    switch (game.state) {
      case 'user_select':
        drawUserSelect(ctx);
        break;
      case 'mode_select':
        drawModeSelect(ctx);
        break;
      case 'admin_mode':
        drawAdminMode(ctx);
        break;
      case config.STATES.MENU:
        drawMenu(ctx, now);
        break;
      case config.STATES.LEVEL_SELECT:
        drawLevelSelect(ctx);
        break;
      case config.STATES.HELP:
        drawHelp(ctx);
        break;
      case config.STATES.COUNTDOWN:
        drawCountdown(ctx);
        break;
      case config.STATES.PLAYING:
        drawPlaying(ctx, now);
        break;
      case config.STATES.PAUSED:
        drawPlaying(ctx, now);
        drawPaused(ctx);
        break;
      case config.STATES.LEVEL_CLEAR:
        drawPlaying(ctx, now);
        drawLevelClear(ctx);
        break;
      case config.STATES.GAME_OVER:
        drawPlaying(ctx, now);
        drawGameOver(ctx);
        break;
      case config.STATES.QUIZ:
        drawQuiz(ctx);
        break;
      case config.STATES.QUIZ_CLEAR:
        drawQuizClear(ctx);
        break;
    }
    
    // Draw cursors on top of menus
    if (game.cursor_active && (game.state === 'user_select' || game.state === 'mode_select' || game.state === 'admin_mode')) {
      game.active_cursors.forEach(c => {
        if (c.type === "nose") {
          drawNoseCursor(ctx, c, now);
        } else if (c.type === "left" || c.type === "right") {
          drawHandCursor(ctx, c, c.type === "left", now);
        } else if (c.type === "mouse") {
          drawHandCursor(ctx, c, false, now); // default to hand cursor for mouse
        }
      });
    }
  }

  // Draw general debug text if needed
  if (game.state !== 'user_select' && game.state !== 'mode_select' && game.state !== 'admin_mode' && !cursors.length && game.is_tracker_initialized) {
    // Show instruction to activate mouse fallback
    renderText(ctx, "카메라 대기 중 (마우스 움직임으로 조작 가능)", config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT - 30, config.FONT_SMALL - 2, config.COLORS.DIM, false, true);
  }

  requestAnimationFrame(gameLoop);
}

requestAnimationFrame(gameLoop);
