// Web Audio API 기반 효과음 합성 모듈
let audioCtx = null;

function getAudioContext() {
  if (!audioCtx) {
    // browser compatibility
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (AudioContextClass) {
      audioCtx = new AudioContextClass();
    }
  }
  if (audioCtx && audioCtx.state === 'suspended') {
    audioCtx.resume();
  }
  return audioCtx;
}

export function init() {
  getAudioContext();
}

// 1. 버튼 호버 효과음 (짧고 은은한 피드백)
export function playHover() {
  const ctx = getAudioContext();
  if (!ctx) return;

  const osc = ctx.createOscillator();
  const gainNode = ctx.createGain();

  osc.connect(gainNode);
  gainNode.connect(ctx.destination);

  osc.type = 'sine';
  osc.frequency.setValueAtTime(450, ctx.currentTime);
  osc.frequency.exponentialRampToValueAtTime(600, ctx.currentTime + 0.05);

  gainNode.gain.setValueAtTime(0.04, ctx.currentTime);
  gainNode.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.05);

  osc.start(ctx.currentTime);
  osc.stop(ctx.currentTime + 0.06);
}

// 2. 버튼 선택 완료 효과음 (맑고 가벼운 알림음)
export function playClick() {
  const ctx = getAudioContext();
  if (!ctx) return;

  const osc = ctx.createOscillator();
  const gainNode = ctx.createGain();

  osc.connect(gainNode);
  gainNode.connect(ctx.destination);

  osc.type = 'triangle';
  osc.frequency.setValueAtTime(650, ctx.currentTime);
  osc.frequency.exponentialRampToValueAtTime(950, ctx.currentTime + 0.12);

  gainNode.gain.setValueAtTime(0.12, ctx.currentTime);
  gainNode.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.15);

  osc.start(ctx.currentTime);
  osc.stop(ctx.currentTime + 0.15);
}

// 3. 숫자 연결 성공 효과음 (경쾌하고 맑은 화음)
export function playConnect() {
  const ctx = getAudioContext();
  if (!ctx) return;

  const now = ctx.currentTime;
  const notes = [523.25, 659.25, 783.99, 1046.50]; // C5, E5, G5, C6 (맑은 화음)

  notes.forEach((freq, idx) => {
    const osc = ctx.createOscillator();
    const gainNode = ctx.createGain();

    osc.connect(gainNode);
    gainNode.connect(ctx.destination);

    osc.type = 'sine';
    osc.frequency.setValueAtTime(freq, now + idx * 0.04);

    gainNode.gain.setValueAtTime(0.08, now + idx * 0.04);
    gainNode.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.04 + 0.22);

    osc.start(now + idx * 0.04);
    osc.stop(now + idx * 0.04 + 0.25);
  });
}

// 4. 잘못된 연결/실수 효과음 (낮고 둔탁한 버저 소리)
export function playWrong() {
  const ctx = getAudioContext();
  if (!ctx) return;

  const osc = ctx.createOscillator();
  const gainNode = ctx.createGain();

  osc.connect(gainNode);
  gainNode.connect(ctx.destination);

  osc.type = 'sawtooth';
  osc.frequency.setValueAtTime(140, ctx.currentTime);
  osc.frequency.linearRampToValueAtTime(110, ctx.currentTime + 0.35);

  gainNode.gain.setValueAtTime(0.15, ctx.currentTime);
  gainNode.gain.linearRampToValueAtTime(0.001, ctx.currentTime + 0.35);

  osc.start(ctx.currentTime);
  osc.stop(ctx.currentTime + 0.36);
}

// 5. 카운트다운 초당 효과음 (나무블록 타격음 느낌)
export function playCountdownTick() {
  const ctx = getAudioContext();
  if (!ctx) return;

  const osc = ctx.createOscillator();
  const gainNode = ctx.createGain();

  osc.connect(gainNode);
  gainNode.connect(ctx.destination);

  osc.type = 'sine';
  osc.frequency.setValueAtTime(500, ctx.currentTime);

  gainNode.gain.setValueAtTime(0.1, ctx.currentTime);
  gainNode.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.07);

  osc.start(ctx.currentTime);
  osc.stop(ctx.currentTime + 0.08);
}

// 6. 스테이지 완료 축하 효과음 (경쾌하게 상승하는 팡파레)
export function playLevelClear() {
  const ctx = getAudioContext();
  if (!ctx) return;

  const now = ctx.currentTime;
  const notes = [
    { freq: 523.25, time: 0.0, dur: 0.12 }, // C5
    { freq: 659.25, time: 0.1, dur: 0.12 }, // E5
    { freq: 783.99, time: 0.2, dur: 0.12 }, // G5
    { freq: 1046.50, time: 0.3, dur: 0.50 }  // C6 (길게)
  ];

  notes.forEach(n => {
    const osc = ctx.createOscillator();
    const gainNode = ctx.createGain();

    osc.connect(gainNode);
    gainNode.connect(ctx.destination);

    osc.type = 'triangle';
    osc.frequency.setValueAtTime(n.freq, now + n.time);

    gainNode.gain.setValueAtTime(0.1, now + n.time);
    gainNode.gain.exponentialRampToValueAtTime(0.001, now + n.time + n.dur);

    osc.start(now + n.time);
    osc.stop(now + n.time + n.dur);
  });
}

// 7. 게임오버 효과음 (하강하는 슬픈 멜로디)
export function playGameOver() {
  const ctx = getAudioContext();
  if (!ctx) return;

  const now = ctx.currentTime;
  const notes = [
    { freq: 392.00, time: 0.0, dur: 0.15 }, // G4
    { freq: 349.23, time: 0.15, dur: 0.15 }, // F4
    { freq: 311.13, time: 0.30, dur: 0.15 }, // Eb4
    { freq: 261.63, time: 0.45, dur: 0.60 }  // C4 (길게)
  ];

  notes.forEach(n => {
    const osc = ctx.createOscillator();
    const gainNode = ctx.createGain();

    osc.connect(gainNode);
    gainNode.connect(ctx.destination);

    osc.type = 'sawtooth';
    osc.frequency.setValueAtTime(n.freq, now + n.time);

    gainNode.gain.setValueAtTime(0.1, now + n.time);
    gainNode.gain.exponentialRampToValueAtTime(0.001, now + n.time + n.dur);

    osc.start(now + n.time);
    osc.stop(now + n.time + n.dur);
  });
}
