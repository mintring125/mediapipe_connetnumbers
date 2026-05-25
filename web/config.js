// 게임 설정 및 상수
export const SCREEN_WIDTH = 1280;
export const SCREEN_HEIGHT = 720;
export const FPS = 60;

// 카메라 해상도
export const CAM_WIDTH = 640;
export const CAM_HEIGHT = 480;

// 색상 (Hex & RGB)
export const COLORS = {
  BG: '#141828',
  WHITE: '#f5f5fa',
  BLACK: '#0f0f14',
  PRIMARY: '#468cf0',       // 파랑
  ACCENT: '#ffb43c',        // 주황 (다음 점 강조)
  SUCCESS: '#5ac86e',       // 초록 (연결됨)
  DANGER: '#eb505a',         // 빨강 (오답)
  HIGHLIGHT: '#fff064',    // 노랑 (호버)
  LINE: '#b4dcff',         // 연결선
  DIM: '#5a6482',
  OVERLAY: 'rgba(0, 0, 0, 0.55)'
};

// 점(Dot) 설정
export const DOT_RADIUS = 56;
export const DOT_HIT_RADIUS = 76;                 // 커서 충돌 판정용
export const DOT_MIN_DISTANCE = 170;              // 점 사이 최소 거리 (점 크기가 늘어났으므로 살짝 벌림)
export const DOT_MARGIN = 90;                     // 화면 가장자리 여백
export const DOT_FONT_SIZE = 48;                  // 숫자 점 폰트 크기

// 폰트 크기 상수
export const FONT_TITLE = 80;
export const FONT_HEADER = 56;
export const FONT_BODY = 32;
export const FONT_SMALL = 26;
export const FONT_HUD = 38;

// 커서
export const CURSOR_RADIUS = 14;
export const CURSOR_OUTER_RADIUS = 28;

// 홀드 게이지 (점 위에 머무는 시간)
export const HOLD_DURATION = 0.7;                 // 초
export const UI_HOLD_DURATION = 0.8;              // UI 메뉴 선택용 홀드 시간 (초)
export const HOLD_RING_THICKNESS = 6;

// 게임 상태
export const STATES = {
  MENU: 'menu',
  LEVEL_SELECT: 'level_select',
  HELP: 'help',
  COUNTDOWN: 'countdown',
  PLAYING: 'playing',
  PAUSED: 'paused',
  LEVEL_CLEAR: 'level_clear',
  GAME_OVER: 'game_over',
  NO_FACE: 'no_face',
  QUIZ: 'quiz',
  QUIZ_CLEAR: 'quiz_clear'
};

// 레벨 정의
export const LEVELS = [
  {
    id: 1,
    name: "1단계: 따라하기",
    description: "1부터 차례대로 5개 점을 이어보세요.",
    count: 5,
    range_type: "single",
    mode: "asc",
    step: 1,
    time_limit: null,
  },
  {
    id: 2,
    name: "2단계: 두 자리 수",
    description: "두 자리 수를 작은 수부터 큰 수까지 이어보세요.",
    count: 5,
    range_type: "double",
    mode: "asc",
    step: 1,
    time_limit: null,
  },
  {
    id: 3,
    name: "3단계: 세 자리 수 차례대로",
    description: "세 자리 수를 차례대로 이어보세요.",
    count: 7,
    range_type: "triple",
    mode: "asc",
    step: 1,
    time_limit: null,
  },
  {
    id: 4,
    name: "4단계: 시간 도전! (60초)",
    description: "60초 안에 세 자리 수를 차례대로 이어보세요.",
    count: 7,
    range_type: "triple",
    mode: "asc",
    step: 1,
    time_limit: 60.0,
  },
  {
    id: 5,
    name: "5단계: 거꾸로 세기 (45초)",
    description: "큰 수부터 작은 수까지 거꾸로 이어보세요.",
    count: 8,
    range_type: "triple",
    mode: "desc",
    step: 1,
    time_limit: 45.0,
  },
  {
    id: 6,
    name: "6단계: 뛰어 세기 (30초)",
    description: "10씩 또는 100씩 뛰어 세며 이어보세요.",
    count: 10,
    range_type: "triple",
    mode: "asc",
    step: 10,            // 10 또는 100 중 랜덤
    time_limit: 30.0,
  },
  {
    id: 7,
    name: "7단계: 네 자리 수 (올림 연습)",
    description: "일의 자리가 9인 네 자리 수 다음을 이어보세요 (예: 1239 -> 1240).",
    count: 6,
    range_type: "quadruple_carry9",
    mode: "asc",
    step: 1,
    time_limit: null,
  },
  {
    id: 8,
    name: "8단계: 큰 올림 도전! (60초)",
    description: "백/십의 자리가 올라가는 올림을 연습해보세요 (예: 1199 -> 1200).",
    count: 7,
    range_type: "quadruple_carry99",
    mode: "asc",
    step: 1,
    time_limit: 60.0,
  },
  {
    id: 9,
    name: "9단계: 네 자리 거꾸로 (45초)",
    description: "올림 경계를 지나며 거꾸로 작아지는 순서로 이어보세요.",
    count: 7,
    range_type: "quadruple_carry99",
    mode: "desc",
    step: 1,
    time_limit: 45.0,
  },
  {
    id: 10,
    name: "10단계: 네 자리 뛰어 세기 (30초)",
    description: "10씩 또는 100씩 올림 경계를 뛰어 세며 이어보세요.",
    count: 8,
    range_type: "quadruple_jump",
    mode: "asc",
    step: 10,
    time_limit: 30.0,
  },
];

// 별점 기준
export const STAR_THRESHOLDS = [0.5, 0.75, 1.0];
