import * as config from './config.js';

export class Dot {
  constructor(number, x, y, orderIndex) {
    this.number = number;
    this.x = x;
    this.y = y;
    this.order_index = orderIndex;
    this.state = 'pending'; // 'pending' | 'next' | 'connected' | 'wrong'
    this.hold_progress = 0.0; // 0 to 1
    this.hold_wrong = false;
  }

  contains(point) {
    const dx = point.x - this.x;
    const dy = point.y - this.y;
    return (dx * dx + dy * dy) <= (config.DOT_HIT_RADIUS * config.DOT_HIT_RADIUS);
  }

  resetHold() {
    this.hold_progress = 0.0;
    this.hold_wrong = false;
  }
}

function generateNumberSequence(count, rangeType, mode, step) {
  // Handle custom carry-over range types first
  if (rangeType === "quadruple_carry9") {
    const abc = Math.floor(Math.random() * (998 - 100 + 1)) + 100;
    const X = abc * 10 + 9;
    const splitIndex = Math.floor(count / 2);
    const start = X - splitIndex;
    const numbers = [];
    for (let i = 0; i < count; i++) {
      numbers.push(start + i);
    }
    let numbersSorted = [...numbers].sort((a, b) => a - b);
    if (mode === "desc") {
      numbersSorted.reverse();
    }
    return numbersSorted;
  }
  
  if (rangeType === "quadruple_carry99") {
    const carryTriple = Math.random() < 0.3;
    let X;
    if (carryTriple) {
      const a = Math.floor(Math.random() * (8 - 1 + 1)) + 1;
      X = a * 1000 + 999;
    } else {
      const ab = Math.floor(Math.random() * (98 - 10 + 1)) + 10;
      X = ab * 100 + 99;
    }
    const splitIndex = Math.floor(count / 2);
    const start = X - splitIndex;
    const numbers = [];
    for (let i = 0; i < count; i++) {
      numbers.push(start + i);
    }
    let numbersSorted = [...numbers].sort((a, b) => a - b);
    if (mode === "desc") {
      numbersSorted.reverse();
    }
    return numbersSorted;
  }

  if (rangeType === "quadruple_jump") {
    const chosenStep = (step === 10 || step === 100) ? step : (Math.random() < 0.5 ? 10 : 100);
    const multiple = chosenStep === 10 ? 100 : 1000;
    const minM = Math.ceil(1000 / multiple);
    const maxM = Math.floor(9500 / multiple);
    const M = Math.floor(Math.random() * (maxM - minM + 1)) + minM;
    const B = M * multiple;
    const splitIndex = Math.floor(count / 2);
    const start = B - splitIndex * chosenStep;
    const numbers = [];
    for (let i = 0; i < count; i++) {
      numbers.push(start + i * chosenStep);
    }
    let numbersSorted = [...numbers].sort((a, b) => a - b);
    if (mode === "desc") {
      numbersSorted.reverse();
    }
    return numbersSorted;
  }

  let lo, hi, maxStep;
  if (rangeType === "single") {
    lo = 1; hi = 9; maxStep = 1;
  } else if (rangeType === "double") {
    lo = 10; hi = 99; maxStep = 1;
  } else if (rangeType === "triple") {
    lo = 100; hi = 999; maxStep = step;
  } else if (rangeType === "quadruple") {
    lo = 1000; hi = 9999; maxStep = step;
  } else {
    lo = 100; hi = 999; maxStep = step;
  }

  let numbers = [];

  if (maxStep >= 10) {
    const allCandidates = (step === 10) ? [10, 100] : [step];
    const usable = allCandidates.filter(s => hi - (count - 1) * s >= lo);
    const chosenStep = usable.length > 0 ? usable[Math.floor(Math.random() * usable.length)] : 1;

    if (chosenStep === 1) {
      const maxStart = hi - (count - 1);
      const start = Math.floor(Math.random() * (maxStart - lo + 1)) + lo;
      for (let i = 0; i < count; i++) {
        numbers.push(start + i);
      }
    } else {
      const maxStart = hi - (count - 1) * chosenStep;
      let minStart = Math.ceil(lo / chosenStep) * chosenStep;
      let maxStartAligned = Math.floor(maxStart / chosenStep) * chosenStep;

      if (maxStartAligned < minStart) {
        minStart = lo;
        maxStartAligned = maxStart;
      }

      let start = Math.floor(Math.random() * (maxStartAligned - minStart + 1)) + minStart;
      if (chosenStep >= 10) {
        start = Math.floor(start / chosenStep) * chosenStep;
        if (start < lo) {
          start += chosenStep;
        }
      }

      for (let i = 0; i < count; i++) {
        numbers.push(start + i * chosenStep);
      }

      // Validation check
      if (numbers[0] < lo || numbers[numbers.length - 1] > hi) {
        numbers = [];
        const maxStartFallback = hi - (count - 1);
        const startFallback = Math.floor(Math.random() * (maxStartFallback - lo + 1)) + lo;
        for (let i = 0; i < count; i++) {
          numbers.push(startFallback + i);
        }
      }
    }
  } else {
    // Sequential integers (step=1)
    const maxStart = hi - (count - 1);
    const start = Math.floor(Math.random() * (maxStart - lo + 1)) + lo;
    for (let i = 0; i < count; i++) {
      numbers.push(start + i);
    }
  }

  let numbersSorted = [...numbers].sort((a, b) => a - b);
  if (mode === "desc") {
    numbersSorted.reverse();
  }
  return numbersSorted;
}

function placeDotsRandom(count, bounds, minDistance, maxAttempts = 2000) {
  const [left, top, right, bottom] = bounds;
  const positions = [];
  let attempts = 0;

  while (positions.length < count && attempts < maxAttempts) {
    attempts++;
    const x = Math.random() * (right - left) + left;
    const y = Math.random() * (bottom - top) + top;
    let ok = true;

    for (const pos of positions) {
      const dx = pos.x - x;
      const dy = pos.y - y;
      if (dx * dx + dy * dy < minDistance * minDistance) {
        ok = false;
        break;
      }
    }

    if (ok) {
      positions.push({ x, y });
    }
  }

  // If failed to place all dots, decrease minimum distance and retry
  if (positions.length < count) {
    let shrink = minDistance;
    while (positions.length < count && shrink > 40) {
      shrink = Math.floor(shrink * 0.85);
      for (let i = 0; i < 500; i++) {
        if (positions.length >= count) break;
        const x = Math.random() * (right - left) + left;
        const y = Math.random() * (bottom - top) + top;
        let ok = true;
        for (const pos of positions) {
          const dx = pos.x - x;
          const dy = pos.y - y;
          if (dx * dx + dy * dy < shrink * shrink) {
            ok = false;
            break;
          }
        }
        if (ok) {
          positions.push({ x, y });
        }
      }
    }
  }

  return positions;
}

export function createLevelDots(levelDef) {
  const count = levelDef.count;
  const rangeType = levelDef.range_type;
  const mode = levelDef.mode;
  const step = levelDef.step || 1;

  const numbersInOrder = generateNumberSequence(count, rangeType, mode, step);

  const margin = config.DOT_MARGIN;
  const bounds = [
    margin,
    margin + 80, // Space for top HUD
    config.SCREEN_WIDTH - margin,
    config.SCREEN_HEIGHT - margin
  ];

  const positions = placeDotsRandom(count, bounds, config.DOT_MIN_DISTANCE);
  
  // Shuffle positions
  const shuffledPositions = [...positions];
  for (let i = shuffledPositions.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [shuffledPositions[i], shuffledPositions[j]] = [shuffledPositions[j], shuffledPositions[i]];
  }

  const dots = numbersInOrder.map((num, i) => {
    const pos = shuffledPositions[i] || { x: config.SCREEN_WIDTH / 2, y: config.SCREEN_HEIGHT / 2 };
    return new Dot(num, pos.x, pos.y, i);
  });

  return dots;
}

export function getLevelDefinition(levelId) {
  return config.LEVELS.find(lv => lv.id === levelId) || null;
}
