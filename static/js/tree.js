const svgNS = "http://www.w3.org/2000/svg";
const positions = [[180,107],[160,134],[200,137],[138,169],[180,166],[220,174],
  [114,207],[154,201],[194,210],[238,206],[99,247],[133,240],[173,247],
  [215,241],[261,243],[117,278],[155,279],[192,275],[229,279],[250,276]];
const seasonalPositions = {
  christmas: positions,
  "new-year": [[178,96],[125,124],[231,122],[157,139],[197,142],[109,157],[244,158],
    [135,180],[168,178],[202,184],[233,182],[119,208],[152,209],[184,209],[218,209],
    [246,213],[133,236],[168,238],[200,235],[231,239]],
  sakura: [[168,99],[205,93],[124,119],[157,130],[192,123],[232,118],[266,135],
    [95,155],[128,157],[163,165],[210,155],[244,159],[278,173],[103,189],[137,191],
    [177,196],[220,187],[255,195],[123,214],[238,213]],
  knowledge: [[180,104],[147,115],[215,112],[121,145],[163,140],[197,140],[243,143],
    [99,172],[138,175],[174,170],[210,176],[255,174],[110,202],[150,206],[185,201],
    [224,206],[251,204],[134,226],[184,228],[230,223]],
};
const palette = {
  basics: ["#ffcc77", "circle"], java: ["#ff887b", "diamond"], python: ["#accaff", "triangle"],
  vba: ["#adf0bf", "square"], sql: ["#ffd3ef", "diamond"], web: ["#fff2b1", "triangle"],
  git: ["#ffa85d", "square"], vscode: ["#82dcff", "circle"], it: ["#d2b7ff", "diamond"],
};
export const themeNames = {
  auto: "自動（端末の日付）", christmas: "クリスマス", "new-year": "正月",
  sakura: "桜", knowledge: "知識の樹",
};
export function effectiveTheme(setting, date = new Date()) {
  const month = date.getMonth() + 1;
  if (setting !== "auto") return setting;
  if (month === 12) return "christmas";
  if (month === 1) return "new-year";
  if (month === 3 || month === 4) return "sakura";
  return "knowledge";
}

function svgNode(tag, attrs) {
  const node = document.createElementNS(svgNS, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  return node;
}

function path(d, fill, attrs = {}) {
  return svgNode("path", { d, fill, ...attrs });
}

function circle(cx, cy, r, fill, attrs = {}) {
  return svgNode("circle", { cx, cy, r, fill, ...attrs });
}

function christmas(scene) {
  scene.append(circle(261, 81, 30, "#fff2c3"),
    path("M0 270 63 181 107 253 146 200 191 264 258 186 360 276V350H0Z", "#2e6c7d"),
    path("M0 296Q104 261 194 295T360 286V350H0Z", "#a6d4de"),
    svgNode("rect", { x: 167, y: 253, width: 26, height: 61, rx: 6, fill: "#8b5743" }),
    path("M180 78Q135 153 76 217L111 218Q85 251 63 285Q180 306 297 285Q265 246 249 218L284 217Q223 149 180 78Z", "#14644f"),
    path("M180 70Q144 124 107 162L133 162Q114 193 88 220Q180 238 272 220Q238 181 227 162L253 162Q211 121 180 70Z", "#218b6b"),
    path("M180 58Q154 103 124 137Q180 151 236 137Q203 102 180 58Z", "#3cac83"),
    path("M111 220Q159 235 218 220M123 162Q158 173 207 162M91 285Q146 302 204 288",
      "none", { stroke: "#d2f4ee", "stroke-width": 5, "stroke-linecap": "round" }));
  for (const [x, y, r] of [[57,60,3],[313,51,3],[307,117,2],[44,153,2],[305,209,3],[58,264,2],[271,128,2],[125,48,2]]) {
    scene.append(circle(x, y, r, "#e4f7fa", { class: "season-particle" }));
  }
}

function newYear(scene) {
  scene.append(circle(180, 150, 115, "#f6bb66"),
    path("M0 236 71 157 122 220 173 169 252 252 300 184 360 230V350H0Z", "#a73d4f"),
    path("M0 293Q70 269 145 294T360 285V350H0Z", "#e78260"),
    path("M140 285 121 103 142 109 161 287ZM169 282 168 59 190 48 191 282ZM201 286 226 105 249 95 224 286Z", "#32735d"),
    path("M124 148 145 144M172 110H188M172 165H190M172 220H190M220 148 242 151M211 210 233 213M131 207 152 204", "none",
      { stroke: "#a7cb96", "stroke-width": 4 }),
    path("M178 273Q98 181 73 145Q120 154 146 204Q112 135 104 111Q151 126 178 214Q199 125 250 109Q239 155 214 202Q251 151 291 150Q252 229 187 279Z", "#215843", { opacity: ".83" }),
    path("M111 261H249L237 310Q180 324 123 310Z", "#ab4246"),
    path("M114 269Q180 274 246 269M120 286Q180 294 240 286M123 301Q180 309 237 301", "none",
      { stroke: "#ffdb85", "stroke-width": 4, "stroke-linecap": "round" }));
  for (const [x, y] of [[57,86],[290,74],[320,135],[50,221],[309,241]]) {
    scene.append(path("M0 -9 5 0 0 9 -5 0Z", "#ffdc92",
      { transform: `translate(${x} ${y})`, class: "season-particle" }));
  }
}

function sakura(scene) {
  scene.append(circle(244, 107, 58, "#ffe7d1"),
    path("M0 246Q91 183 181 239T360 223V350H0Z", "#c17d9b"),
    path("M0 299Q76 265 169 293T360 281V350H0Z", "#efb1c2"),
    path("M153 324Q174 282 168 226L113 178 126 165 174 205 190 139 204 144 196 219 248 183 260 197 196 248Q188 286 210 324Z", "#794957"));
  for (const [x, y, r, fill] of [[117,166,51,"#ec99b8"],[152,125,48,"#ffbbca"],[200,121,51,"#ffc6d3"],
    [244,151,53,"#f1a0be"],[260,182,38,"#e989ac"],[175,173,56,"#ffc3d1"],[126,196,35,"#f5a6c2"],[219,188,42,"#ffb3cc"]]) {
    scene.append(circle(x, y, r, fill));
  }
  for (const [x, y, angle] of [[49,87,-30],[298,88,20],[307,215,70],[55,234,42],[61,286,-24],[270,271,68],[229,61,25]]) {
    scene.append(svgNode("ellipse", { cx: x, cy: y, rx: 4, ry: 8, fill: "#ffe2ed",
      transform: `rotate(${angle} ${x} ${y})`, class: "season-particle" }));
  }
}

function knowledge(scene) {
  scene.append(circle(180, 163, 115, "#183f65", { stroke: "#629bd4", "stroke-width": 1 }),
    path("M0 265H360M21 301H340M80 349 146 259M278 349 215 259M180 259V350", "none",
      { stroke: "#5284ba", opacity: ".55" }),
    path("M180 299Q169 265 180 232V115M180 217 134 180 113 149M180 213 221 177 249 152M180 162 154 130M181 164 209 126M180 253 132 230M180 251 231 221", "none",
      { stroke: "#a0e6ff", "stroke-width": 4, "stroke-linecap": "round" }),
    path("M180 315Q129 286 78 309L69 328Q128 313 180 336Q232 313 291 328L282 309Q231 286 180 315Z", "#d4ecfc"),
    path("M180 315V334M89 311Q140 305 166 321M271 311Q221 305 194 321", "none",
      { stroke: "#548ac0", "stroke-width": 2 }));
  for (const [x,y,r] of [[180,112,17],[153,127,18],[212,125,22],[111,150,20],[250,152,22],
    [137,180,18],[222,178,18],[133,229,20],[229,222,19],[69,97,4],[296,100,4],[57,215,4],[302,220,4]]) {
    scene.append(path(`M${x} ${y-r}l${r} ${r} -${r} ${r} -${r} -${r}Z`, "#296d9b",
      { stroke: "#b4edff", "stroke-width": 2, class: r === 4 ? "season-particle" : "knowledge-node" }));
  }
}

const scenes = { christmas, "new-year": newYear, sakura, knowledge };

export function makeTree(mastered, questions, theme) {
  const svg = svgNode("svg", { viewBox: "0 0 360 350", role: "img",
    "aria-label": `${themeNames[theme]}のツリー。オーナメント${mastered.length}個` });
  svg.classList.add("tree");
  const scene = svgNode("g", { "data-scene": theme });
  scenes[theme](scene);
  svg.append(scene);
  mastered.filter((_, index) => (index + 1) % 10 === 0).slice(0, 20).forEach((id, index) => {
    const [x, y] = seasonalPositions[theme][index];
    const [fill, shape] = palette[questions.get(id).category];
    const shapes = {
      circle: ["circle", { cx: 0, cy: 0, r: 6 }],
      diamond: ["polygon", { points: "0,-8 7,0 0,8 -7,0" }],
      triangle: ["polygon", { points: "0,-7 7,6 -7,6" }],
      square: ["rect", { x: -6, y: -6, width: 12, height: 12, rx: 1 }],
    };
    const [tag, attrs] = shapes[shape];
    svg.append(svgNode(tag, { ...attrs, fill, transform: `translate(${x} ${y})`, class: "ornament" }));
  });
  if (mastered.length === questions.size) {
    svg.append(svgNode("polygon", { points: "180,22 186,39 205,40 190,51 195,69 180,58 165,69 170,51 155,40 174,39", fill: "#ffdb83", class: "star" }));
  }
  return svg;
}
