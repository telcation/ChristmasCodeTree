export const categories = {
  basics: "プログラミング基礎", java: "Java", python: "Python", vba: "VBA",
  sql: "SQL", web: "HTML・CSS", git: "Git・GitHub", vscode: "VSCode", it: "IT基礎知識",
};
export const levels = { beginner: "初級", intermediate: "中級", advanced: "応用" };

export function shuffle(values) {
  const copy = [...values];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

export function sessionQueue(questions, mastered) {
  const learned = new Set(mastered);
  return [
    ...shuffle(questions.filter(q => !learned.has(q.id))),
    ...shuffle(questions.filter(q => learned.has(q.id))),
  ];
}

export function record(state, id, correct) {
  const previous = state.history[id];
  const previousCorrect = previous?.correct ?? 0;
  state.history[id] = {
    attempts: (previous?.attempts ?? 0) + 1,
    correct: previousCorrect + Number(correct),
    lastCorrect: correct, lastAt: new Date().toISOString(),
  };
  if (correct && previousCorrect === 0) state.mastered.push(id);
}

export function statistics(questions, history) {
  const stats = { attempts: 0, correct: 0, mastered: 0, total: questions.length };
  for (const question of questions) {
    const result = history[question.id];
    if (!result) continue;
    stats.attempts += result.attempts;
    stats.correct += result.correct;
    stats.mastered += Number(result.correct > 0);
  }
  return stats;
}

export const percent = (count, total) => total ? `${Math.round(count / total * 1000) / 10}%` : "—";
