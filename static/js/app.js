import { blank, decode, maxBytes, read, themes, write } from "./storage.js";
import { categories, levels, percent, record, sessionQueue, shuffle, statistics } from "./quiz.js";
import { effectiveTheme, makeTree, themeNames } from "./tree.js";

const main = document.querySelector("#main");
const notice = document.querySelector("#notice");
const names = {
  home: "ホーム", review: "復習", favorites: "お気に入り", records: "学習記録",
  gacha: "ガチャ", settings: "設定", welcome: "クリスマスカード", quiz: "クイズ",
};
let questions, gifts, questionMap, questionIds, giftIds, state;
let session, currentGift;
const progressUrl = document.body.dataset.progress;
let revision = 0;
let saving = false;
const filters = { category: "", level: "" };

document.querySelector(".skip").addEventListener("click", event => {
  event.preventDefault();
  main.focus();
});

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value !== false) node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children);
  return node;
}
function button(label, action, className = "primary") {
  const node = el("button", { type: "button", class: className }, label);
  node.addEventListener("click", action);
  return node;
}
const link = (label, to, className = "secondary") => el("a", { href: "#" + to, class: className }, label);
const panel = (...content) => el("section", { class: "panel" }, ...content);
const heading = (title, description) => el("div", { class: "section-heading" },
  el("h1", {}, title), ...(description ? [el("p", {}, description)] : []));
function notify(message) {
  notice.hidden = !message;
  notice.textContent = message;
}
function applyProgress(result) {
  if (result.revision >= revision) {
    revision = result.revision;
    state = result.state;
  }
}
async function save(action, value, local, expectedRevision = revision) {
  if (!progressUrl) {
    const result = local();
    return { ok: true, persisted: write(state, notify), ...result };
  }
  if (saving) return { ok: false };
  saving = true;
  try {
    const response = await fetch(progressUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": document.body.dataset.csrf },
      body: JSON.stringify({ action, value, revision: expectedRevision }),
    });
    if (response.status === 401 || response.status === 403) {
      location.reload();
      return { ok: false };
    }
    if (response.ok || response.status === 409) {
      const result = await response.json();
      if (result.state) applyProgress(result);
      if (response.ok) {
        notify("");
        return { ok: true, persisted: true, first: result.first };
      }
      notify(result.error ?? "保存できませんでした。");
      render();
      return { ok: false };
    }
    throw Error();
  } catch {
    notify("学習データを保存できませんでした。接続を確認して同じ操作を再試行してください。");
    return { ok: false };
  } finally {
    saving = false;
  }
}
function go(route) {
  if (location.hash === "#" + route) render();
  else location.hash = route;
}
function choiceSelect(id, title, entries, selected) {
  const select = el("select", { id });
  for (const [value, label] of entries) select.append(el("option", { value }, label));
  select.value = selected;
  return [el("label", { class: "field", for: id }, title, select), select];
}
function statsBadge(label, value) {
  return el("div", { class: "stat" }, el("span", {}, label), el("strong", {}, value));
}
function home() {
  const { mastered, total } = statistics(questions, state.history);
  const theme = effectiveTheme(state.theme);
  const progress = el("progress", { max: total, value: mastered, "aria-label": "全体の習得進捗" });
  const hero = el("section", { class: "hero" },
    el("div", { class: "hero-copy" },
      el("p", { class: "eyebrow" }, themeNames[theme]),
      el("h1", {}, "あなたの学びが、", el("br"), "ツリーを彩る。"),
      el("p", {}, "問題を解いてオーナメントを集め、自分だけの学習ツリーを育てましょう。"),
      el("div", { class: "stats" }, statsBadge("オーナメント", `${mastered} 個`),
        statsBadge("習得した問題", `${mastered} / ${total}`),
        statsBadge("ツリーの装飾", `${Math.floor(mastered / 10)} / ${total / 10}`)),
      progress, mastered === total ? el("p", { class: "celebration" }, "全200問習得おめでとうございます！ ツリーに星が輝きました。") : ""),
    el("div", { class: "tree-wrap" }, makeTree(state.mastered, questionMap, theme)));
  const [categoryField, category] = choiceSelect("category", "カテゴリー",
    [["", "すべてのカテゴリー"], ...Object.entries(categories)], filters.category);
  const [levelField, level] = choiceSelect("level", "難易度",
    [["", "すべての難易度"], ...Object.entries(levels)], filters.level);
  const selected = () => questions.filter(q => (!category.value || q.category === category.value)
    && (!level.value || q.difficulty === level.value));
  const start = button("", () => startQuiz(selected(), "home"));
  const refresh = () => {
    filters.category = category.value;
    filters.level = level.value;
    start.textContent = `${selected().length}問のクイズを始める`;
  };
  category.addEventListener("change", refresh);
  level.addEventListener("change", refresh);
  refresh();
  const reviewCount = reviewQuestions().length;
  return el("div", { class: "stack" }, hero,
    panel(el("h2", {}, "クイズを始める"),
      el("div", { class: "controls" }, categoryField, levelField, start)),
    el("div", { class: "quick" },
      link(`復習 · ${reviewCount}問`, "review"), link(`お気に入り · ${state.favorites.length}問`, "favorites"),
      link("知識カードを引く", "gacha")));
}
function welcome() {
  const finish = async () => {
    const result = await save("welcome", null, () => { state.welcomeSeen = true; });
    if (result.ok && content.isConnected) go("home");
    else open.disabled = false;
  };
  const content = el("div", { class: "welcome stack" },
    heading("クリスマスカード", "プログラミングを学ぶ皆さんへ"),
    el("p", {}, "最初は難しかったことも、一つずつ理解できるようになったはずです。今日まで積み重ねてきた知識は、これからの皆さんの財産です。そんな皆さんに、ちょっとしたクリスマスプレゼントを用意しました。これからも、学ぶことを楽しんでください。"),
    el("p", { class: "greeting" }, "Merry Christmas & Happy Coding!"),
    el("div", { class: "present", "aria-hidden": "true" }, el("span", { class: "present-lid" })));
  let animation;
  const open = button("プレゼントを開く", () => {
    open.disabled = true;
    content.classList.add("opened");
    animation = setTimeout(() => {
      if (content.isConnected) finish();
    }, document.body.dataset.motion === "reduced" || matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 520);
  });
  content.append(el("div", { class: "actions" }, open, button("スキップ", () => {
    clearTimeout(animation);
    finish();
  }, "secondary")));
  return panel(content);
}
function startQuiz(pool, source) {
  session = { queue: sessionQueue(pool, state.mastered), index: 0, correct: 0, source };
  prepare();
  go("quiz");
}
function prepare() {
  const q = session.queue[session.index];
  session.choices = q ? shuffle(q.choices) : [];
  session.answer = null;
  session.first = false;
  session.pendingAnswer = null;
  session.operation = progressUrl ? Array.from(crypto.getRandomValues(new Uint8Array(16)),
    byte => byte.toString(16).padStart(2, "0")).join("") : null;
}
function favorite(id, toggle) {
  const selected = state.favorites.includes(id);
  const item = button(selected ? "お気に入りを解除" : "お気に入りに登録", async () => {
    const result = await save("favorite", { question: id, enabled: !selected }, () => {
      state.favorites = selected ? state.favorites.filter(value => value !== id) : [...state.favorites, id];
    });
    if (!result.ok || !item.isConnected) return;
    toggle?.();
    const replacement = favorite(id, toggle);
    if (item.isConnected) {
      item.replaceWith(replacement);
      replacement.focus();
    }
  }, "secondary");
  item.setAttribute("aria-pressed", selected);
  return item;
}
function quiz() {
  if (!session) return panel(heading("クイズ"), link("問題を選ぶ", "home"));
  const q = session.queue[session.index];
  if (!q) return panel(heading("セッション終了", `${session.queue.length}問中 ${session.correct}問正解しました。`),
    link(names[session.source] + "へ戻る", session.source, "primary"));
  const answered = session.answer !== null;
  const correct = session.answer === q.correctChoiceId;
  const confirm = el("button", { type: "submit", class: "primary", disabled: !session.pendingAnswer }, "解答を確定");
  const options = el("fieldset", { class: "options", disabled: answered || !!session.pendingAnswer },
    el("legend", {}, "解答を選択"));
  for (const choice of session.choices) {
    const suffix = answered && choice.id === q.correctChoiceId ? "（正解）" : "";
    options.append(el("label", { class: "option" },
      el("input", { type: "radio", name: "choice", value: choice.id,
        checked: (session.answer ?? session.pendingAnswer) === choice.id }),
      el("span", {}, choice.text + suffix)));
  }
  const form = el("form", { class: "stack" }, options, ...(answered ? [] : [confirm]));
  form.addEventListener("change", () => { confirm.disabled = !form.elements.choice.value; });
  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (!session || saving) return;
    const answer = session.pendingAnswer ?? form.elements.choice.value;
    if (session.answer !== null || session.queue[session.index]?.id !== q.id
        || !q.choices.some(choice => choice.id === answer)) return;
    const active = session;
    active.pendingAnswer = answer;
    options.disabled = confirm.disabled = true;
    const isCorrect = answer === q.correctChoiceId;
    const result = await save("answer", { question: q.id, choice: answer, operation: active.operation }, () => {
      const first = isCorrect && !state.mastered.includes(q.id);
      record(state, q.id, isCorrect);
      return { first };
    });
    if (!result.ok) {
      confirm.disabled = false;
      return;
    }
    active.answer = answer;
    active.first = result.first;
    active.correct += Number(isCorrect);
    if (session === active && location.hash === "#quiz") render("#feedback");
  });
  const body = panel(
    heading("クイズ", `${categories[q.category]} · ${levels[q.difficulty]} · ${session.index + 1} / ${session.queue.length}`),
    el("h2", { class: "prompt" }, q.prompt),
    ...(q.code ? [el("pre", { tabindex: 0, "aria-label": `${q.language} のコード` }, el("code", {}, q.code))] : []),
    form);
  if (answered) {
    body.append(el("section", { id: "feedback", tabindex: -1, class: correct ? "feedback success" : "feedback wrong" },
      el("h3", {}, correct ? "正解" : "不正解"),
      el("p", {}, q.explanation),
      ...(session.first ? [el("p", { class: "reward" }, "オーナメントを1個獲得しました。")] : [])),
    el("div", { class: "actions" }, button(session.index + 1 === session.queue.length ? "結果を見る" : "次の問題", () => {
      session.index++;
      prepare();
      render();
    }), favorite(q.id)));
  } else {
    body.append(el("div", { class: "actions" }, favorite(q.id)));
  }
  return body;
}
function reviewQuestions() {
  return questions.filter(q => state.history[q.id]?.lastCorrect === false);
}
function collection(isReview) {
  const pool = isReview ? reviewQuestions() : questions.filter(q => state.favorites.includes(q.id));
  const route = isReview ? "review" : "favorites";
  const description = isReview ? "直近の解答を間違えた問題を、もう一度解けます。" : "登録した問題をいつでも解き直せます。";
  const body = panel(heading(names[route], description));
  if (!pool.length) {
    body.append(el("p", {}, isReview ? "復習する問題はありません。" : "お気に入りの問題はありません。"));
    return body;
  }
  const items = el("ul", { class: "item-list" });
  for (const q of pool) {
    const actions = el("div", { class: "actions" }, button("解く", () => startQuiz([q], route), "secondary"));
    if (!isReview) actions.append(favorite(q.id, () => render()));
    items.append(el("li", {}, el("div", {}, el("small", {}, `${q.id} · ${categories[q.category]}`), el("p", {}, q.prompt)), actions));
  }
  body.append(button(`全${pool.length}問を解く`, () => startQuiz(pool, route)), items);
  return body;
}
function records() {
  const total = statistics(questions, state.history);
  const caption = el("caption", {}, "カテゴリー別の学習状況");
  const header = el("tr", {}, ...["カテゴリー", "解答回数", "正答率", "習得問題数"].map(s => el("th", { scope: "col" }, s)));
  const rows = Object.entries(categories).map(([id, name]) => {
    const summary = statistics(questions.filter(q => q.category === id), state.history);
    return el("tr", {}, el("th", { scope: "row" }, name), el("td", {}, String(summary.attempts)),
      el("td", {}, percent(summary.correct, summary.attempts)), el("td", {}, `${summary.mastered} / ${summary.total}`));
  });
  return panel(heading("学習記録"), el("div", { class: "stats" },
    statsBadge("全解答", `${total.attempts} 回`), statsBadge("全体の正答率", percent(total.correct, total.attempts)),
    statsBadge("全体の習得率", percent(total.mastered, total.total))),
    el("div", { class: "table-wrap", tabindex: 0, role: "region", "aria-label": "カテゴリー別の学習状況" },
      el("table", {}, caption, el("thead", {}, header), el("tbody", {}, ...rows))));
}
function gacha() {
  const unread = gifts.filter(g => !state.readGifts.includes(g.id));
  const draw = button("カードを引く", async () => {
    const [gift] = shuffle(unread.length ? unread : gifts);
    const result = await save("gift", gift.id, () => {
      if (!state.readGifts.includes(gift.id)) state.readGifts.push(gift.id);
    });
    if (result.ok && draw.isConnected) {
      currentGift = gift;
      render("#drawn");
    }
  });
  let result = el("p", {}, "カードを引くと、開発のヒントや応援メッセージが届きます。");
  if (currentGift) result = el("div", { class: "gift-card", id: "drawn", tabindex: -1 },
    el("h2", {}, currentGift.topic), el("p", {}, currentGift.message));
  const opened = gifts.filter(g => state.readGifts.includes(g.id));
  const archive = el("details", {}, el("summary", {}, `既読カード · ${opened.length} / ${gifts.length}`),
    el("ul", { class: "item-list" }, ...opened.map(g => el("li", {}, el("div", {}, el("strong", {}, g.topic), el("p", {}, g.message))))));
  return panel(heading("知識カードガチャ"), result, draw, archive);
}
function settings() {
  const [field, select] = choiceSelect("theme", "季節テーマ", themes.map(t => [t, themeNames[t]]), state.theme);
  const preview = el("figure", { class: "theme-preview" });
  const caption = el("figcaption", { role: "status" });
  const updatePreview = setting => {
    const theme = effectiveTheme(setting);
    document.body.dataset.theme = theme;
    caption.textContent = `${themeNames[theme]}のプレビュー`;
    preview.replaceChildren(makeTree(state.mastered, questionMap, theme), caption);
  };
  updatePreview(state.theme);
  select.addEventListener("change", async () => {
    const value = select.value;
    select.disabled = true;
    updatePreview(value);
    await save("theme", value, () => { state.theme = value; });
    select.value = state.theme;
    select.disabled = false;
    applyPreferences();
    updatePreview(state.theme);
  });
  const motion = el("input", { id: "reduced", type: "checkbox", checked: state.reducedMotion });
  motion.addEventListener("change", async () => {
    const value = motion.checked;
    motion.disabled = true;
    await save("motion", value, () => { state.reducedMotion = value; });
    motion.checked = state.reducedMotion;
    motion.disabled = false;
    applyPreferences();
  });
  const file = el("input", { id: "import-file", type: "file", accept: ".json,application/json" });
  file.addEventListener("change", async () => {
    const selected = file.files[0];
    if (!selected) return;
    const expectedRevision = revision;
    try {
      if (selected.size > maxBytes) throw Error("2MB以下のファイルを選択してください。");
      const imported = decode(await selected.text(), questionIds, giftIds);
      if (!window.confirm("現在の学習データをこのファイルの内容で置き換えますか？")) return;
      const result = await save("replace", imported, () => { state = imported; }, expectedRevision);
      if (!result.ok) return;
      session = currentGift = null;
      if (result.persisted) notify("学習データを取り込みました。");
      render();
    } catch (error) {
      notify(error instanceof SyntaxError ? "JSONとして読み取れないファイルです。" : error.message);
    } finally {
      file.value = "";
    }
  });
  return el("div", { class: "stack" }, panel(heading("設定"), el("div", { class: "controls" }, field,
    el("label", { class: "check", for: "reduced" }, motion, "演出を軽減する")),
    preview,
    el("div", { class: "actions" }, link("クリスマスカードを再表示", "welcome"))),
  panel(el("h2", {}, "学習データ"),
    el("p", {}, progressUrl ? "同じ受講者番号でログインすると、端末を変えても学習記録を利用できます。JSONはバックアップに使えます。"
      : "学習履歴はこのブラウザーに保存されます。JSONを保存して、別のブラウザーに引き継げます。"),
    el("div", { class: "actions" }, button("JSONをエクスポート", () => {
      const url = URL.createObjectURL(new Blob([JSON.stringify(state, null, 2)], { type: "application/json" }));
      const anchor = el("a", { href: url, download: "christmas-code-tree.json" });
      document.body.append(anchor);
      anchor.click();
      anchor.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }, "secondary")),
    el("label", { class: "field", for: "import-file" }, "JSONをインポート（最大2MB）", file),
    el("div", { class: "actions" }, button("学習データを初期化", async () => {
      if (!window.confirm("クイズ、ガチャ、設定を含むすべての学習データを初期化しますか？")) return;
      const result = await save("reset", null, () => { state = blank(); });
      if (!result.ok) return;
      session = currentGift = null;
      if (result.persisted) notify("学習データを初期化しました。");
      go("welcome");
    }, "danger"))));
}
function applyPreferences() {
  document.body.dataset.theme = effectiveTheme(state.theme);
  document.body.dataset.motion = state.reducedMotion ? "reduced" : "full";
}
function render(focus = "h1") {
  const key = location.hash.slice(1);
  const views = { home, welcome, quiz, review: () => collection(true), favorites: () => collection(false),
    records, gacha, settings };
  const route = Object.hasOwn(views, key) ? key : state.welcomeSeen ? "home" : "welcome";
  applyPreferences();
  document.title = names[route] + " | Christmas Code Tree";
  for (const item of document.querySelectorAll("nav a")) {
    if (item.hash === "#" + route) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  }
  main.replaceChildren(views[route]());
  const target = main.querySelector(focus) ?? main;
  target.setAttribute("tabindex", "-1");
  target.focus();
}
async function fetchData(url) {
  const response = await fetch(url);
  if (!response.ok) throw Error("データの読み込みに失敗しました。");
  return response.json();
}
async function initialize() {
  [questions, gifts] = await Promise.all([fetchData(document.body.dataset.questions), fetchData(document.body.dataset.gifts)]);
  questionMap = new Map(questions.map(q => [q.id, q]));
  questionIds = new Set(questionMap.keys());
  giftIds = new Set(gifts.map(g => g.id));
  if (progressUrl) {
    applyProgress(await fetchData(progressUrl));
    addEventListener("focus", async () => {
      if (saving) return;
      try {
        const current = await fetchData(progressUrl);
        if (!saving && current.revision > revision) {
          applyProgress(current);
          if (!["#quiz", "#settings"].includes(location.hash)) render();
        }
      } catch {
        // The next save or reload reports a connection failure.
      }
    });
  } else {
    state = read(questionIds, giftIds, notify);
  }
  if (!state.welcomeSeen && location.hash !== "#welcome") {
    history.replaceState(null, "", "#welcome");
  }
  addEventListener("hashchange", () => render());
  render();
}
initialize().catch(() => {
  main.replaceChildren(panel(heading("学習コンテンツを読み込めませんでした。"),
    button("再読み込み", () => location.reload())));
});
