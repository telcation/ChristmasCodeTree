export const key = "christmas-code-tree:v1";
export const maxBytes = 2 * 1024 * 1024;
export const themes = ["auto", "christmas", "new-year", "sakura", "knowledge"];

export function blank() {
  return {
    version: 1, welcomeSeen: false, history: {}, mastered: [],
    favorites: [], readGifts: [], theme: "auto", reducedMotion: false,
  };
}

export function decode(raw, questionIds, giftIds) {
  if (new TextEncoder().encode(raw).length > maxBytes) throw Error("2MB以下のファイルを選択してください。");
  const data = JSON.parse(raw);
  const object = value => value && typeof value === "object" && !Array.isArray(value);
  const count = n => Number.isSafeInteger(n) && n >= 0;
  const bool = value => typeof value === "boolean";
  const ids = (list, allowed) => Array.isArray(list)
    && new Set(list).size === list.length && list.every(id => allowed.has(id));
  if (!object(data) || data.version !== 1 || !object(data.history)
      || !bool(data.welcomeSeen) || !bool(data.reducedMotion) || !themes.includes(data.theme)
      || !ids(data.mastered, questionIds) || !ids(data.favorites, questionIds)
      || !ids(data.readGifts, giftIds)) throw Error("学習データの形式またはバージョンが無効です。");

  const history = {};
  for (const [id, row] of Object.entries(data.history)) {
    if (!questionIds.has(id) || !object(row) || !count(row.attempts) || row.attempts < 1
        || !count(row.correct) || row.correct > row.attempts || !bool(row.lastCorrect)
        || (row.lastCorrect && row.correct === 0) || (!row.lastCorrect && row.correct === row.attempts)
        || typeof row.lastAt !== "string" || !Number.isFinite(Date.parse(row.lastAt))) {
      throw Error("解答履歴の形式が無効です。");
    }
    const { attempts, correct, lastCorrect, lastAt } = row;
    history[id] = { attempts, correct, lastCorrect, lastAt };
  }
  const mastered = Object.keys(history).filter(id => history[id].correct > 0);
  if (mastered.length !== data.mastered.length || !data.mastered.every(id => mastered.includes(id))) {
    throw Error("解答履歴と習得済み問題が一致しません。");
  }
  const { version, welcomeSeen, favorites, readGifts, theme, reducedMotion } = data;
  return { version, welcomeSeen, history, mastered: data.mastered, favorites, readGifts, theme, reducedMotion };
}

export function read(questionIds, giftIds, notify) {
  try {
    const raw = localStorage.getItem(key);
    return raw === null ? blank() : decode(raw, questionIds, giftIds);
  } catch {
    notify("学習データを読み込めませんでした。新しい学習データで開始します。");
    return blank();
  }
}

export function write(state, notify) {
  try {
    localStorage.setItem(key, JSON.stringify(state));
    return true;
  } catch {
    notify("学習データを保存できません。設定からバックアップを保存してください。");
    return false;
  }
}
