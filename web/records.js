// LocalStorage 기반 게임 기록 관리
const RECORDS_KEY = "game_records";

export function loadRecords() {
  const data = localStorage.getItem(RECORDS_KEY);
  if (!data) return [];
  try {
    return JSON.parse(data);
  } catch (e) {
    console.error("Failed to load records:", e);
    return [];
  }
}

export function saveRecord(username, levelId, controlMode, status, elapsedTime, stars, mistakes) {
  const records = loadRecords();
  const modeStr = controlMode === "hands" ? "양손" : (controlMode === "quiz" ? "양손" : "코");
  
  // Format date: YYYY-MM-DD HH:MM:SS
  const now = new Date();
  const timestamp = now.getFullYear() + '-' +
    String(now.getMonth() + 1).padStart(2, '0') + '-' +
    String(now.getDate()).padStart(2, '0') + ' ' +
    String(now.getHours()).padStart(2, '0') + ':' +
    String(now.getMinutes()).padStart(2, '0') + ':' +
    String(now.getSeconds()).padStart(2, '0');

  const newRecord = {
    username: username,
    timestamp: timestamp,
    level_id: levelId,
    control_mode: modeStr,
    status: status,
    elapsed_time: parseFloat(elapsedTime.toFixed(1)),
    stars: stars,
    mistakes: mistakes
  };

  records.push(newRecord);
  try {
    localStorage.setItem(RECORDS_KEY, JSON.stringify(records));
  } catch (e) {
    console.error("Failed to save record:", e);
  }
}

export function clearRecords() {
  try {
    localStorage.removeItem(RECORDS_KEY);
  } catch (e) {
    console.error("Failed to clear records:", e);
  }
}
