// 开题答辩 PPT（5分钟精简版）：12 页正文（含总目录） + 2 页 Backup 备查页 = 14 页
// 100% 沿用现有答辩 PPT 视觉风格（深蓝标题栏 + 北邮校徽 + 黄底红字要点 + 大图公式卡）
// 每页均内置演讲者备注（Speaker Notes），方便演示者视图直接对照计时讲解
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const { rt, CN_FONT, MATH_FONT } = require("./rich_math");

const W = 13.333;
const BLUE = "1B4E9B";
const BAND = "1E64B4";
const NAVY = "002060";
const RED = "C00000";
const YEL = "FFFF00";
const EMBLEM = path.join(__dirname, "media_ref", "emblem.png");
const WORDMARK = path.join(__dirname, "media_ref", "image1.jpeg");
const FIG = "d:/毕业论文/figures/ppt/";

const NAV_SECTIONS = ["一、背景与痛点", "二、研究现状", "三、研究内容", "四、进展与计划"];

// ---------------------------------------------------------------- 基础绘图
const line = (color = "000000", width = 1.0, dash = false) =>
  dash ? { color, width, dashType: "dash" } : { color, width };

function box(s, p, x, y, w, h, fill = "FFFFFF", border = "000000", lw = 1.0, dash = false) {
  s.addShape(p.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: line(border, lw, dash) });
}
function T(s, str, x, y, w, h, o = {}) {
  s.addText(rt(str, { fontSize: o.size || 16, bold: !!o.bold, color: o.color || "000000", fontFace: o.font }), {
    x, y, w, h,
    align: o.align || "left",
    valign: o.valign || "middle",
    margin: o.margin !== undefined ? o.margin : 0,
    paraSpaceAfter: o.para || 0,
  });
}
function BT(s, p, str, x, y, w, h, fill, o = {}) {
  box(s, p, x, y, w, h, fill, o.border || "000000", o.lw || 1.0, !!o.dash);
  const pad = o.pad !== undefined ? o.pad : 0.12;
  T(s, str, x + pad, y + 0.03, w - 2 * pad, h - 0.06, { align: "center", ...o });
}
function arrow(s, p, x, y, w, h, color = "000000", width = 1.5, both = false) {
  const l = { color, width, endArrowType: "triangle" };
  if (both) l.beginArrowType = "triangle";
  const o = { x: Math.min(x, x + w), y: Math.min(y, y + h), w: Math.abs(w), h: Math.abs(h), line: l };
  if (w < 0) o.flipH = true;
  if (h < 0) o.flipV = true;
  s.addShape(p.shapes.LINE, o);
}
function seg(s, p, x, y, w, h, color = "000000", width = 1.5, dash = false) {
  s.addShape(p.shapes.LINE, { x, y, w, h, line: line(color, width, dash) });
}
function ylabel(s, p, str, x, y, w, h = 0.44, size = 16.5) {
  box(s, p, x, y, w, h, YEL, YEL, 0.5);
  T(s, str, x, y, w, h, { size, bold: true, color: "FF0000", align: "center" });
}
function redline(s, str, y = 6.66, size = 18) {
  T(s, str, 0.4, y, W - 0.8, 0.52, { size, bold: true, color: RED, align: "center" });
}
function banner(s, p, str, y = 1.08, h = 0.56, size = 16) {
  box(s, p, 0.45, y, W - 0.9, h, "4472C4", "4472C4", 0.5);
  s.addText(bannerRuns(str, size), { x: 0.62, y, w: W - 1.24, h, valign: "middle", margin: 0 });
}
function bannerRuns(str, size) {
  const runs = [];
  str.split(/(【[^】]+】)/g).forEach((part) => {
    if (!part) return;
    const hl = part.startsWith("【");
    const t = hl ? part.slice(1, -1) : part;
    runs.push(...rt(t, { fontSize: size, bold: true, color: hl ? YEL : "FFFFFF" }));
  });
  return runs;
}

// ---------------------------------------------------------------- 内容页母版（页脚带4段进度高亮）
function content(p, title, pageLabel, secIdx = -1) {
  const s = p.addSlide();
  s.background = { color: "FFFFFF" };
  s.addShape(p.shapes.RECTANGLE, { x: 0, y: 0, w: W, h: 0.92, fill: { color: BLUE }, line: { color: BLUE, width: 0.5 } });
  s.addShape(p.shapes.PARALLELOGRAM, { x: 11.95, y: 0, w: 1.8, h: 0.92, fill: { color: "FFFFFF" }, line: { color: "FFFFFF", width: 0.5 } });
  s.addImage({ path: EMBLEM, x: 12.3, y: 0.04, w: 0.84, h: 0.84 });
  T(s, title, 0.35, 0, 11.5, 0.92, { size: 25.5, bold: true, color: "FFFFFF" });

  s.addShape(p.shapes.RECTANGLE, { x: 0, y: 7.22, w: W, h: 0.28, fill: { color: BLUE }, line: { color: BLUE, width: 0.5 } });
  if (secIdx >= 0) {
    const navRuns = [];
    NAV_SECTIONS.forEach((sec, idx) => {
      if (idx > 0) navRuns.push({ text: "    |    ", options: { fontFace: CN_FONT, fontSize: 10.5, color: "8FAADC" } });
      navRuns.push({
        text: sec,
        options: { fontFace: CN_FONT, fontSize: 10.5, bold: idx === secIdx, color: idx === secIdx ? YEL : "C9D8EE" },
      });
    });
    s.addText(navRuns, { x: 0.40, y: 7.22, w: 10.5, h: 0.28, valign: "middle", margin: 0 });
  } else {
    T(s, "Backup 备查页（供评委提问查阅）", 0.40, 7.22, 6.0, 0.28, { size: 10.5, color: "DCE6F2" });
  }
  s.addText(String(pageLabel), {
    x: 11.6, y: 7.22, w: 1.5, h: 0.28, fontFace: MATH_FONT, fontSize: 10.5, color: "FFFFFF", align: "right", valign: "middle", margin: 0,
  });
  return s;
}

// ---------------------------------------------------------------- P1 封面
function sCover(p) {
  const s = p.addSlide();
  s.background = { color: "FFFFFF" };
  s.addImage({ path: WORDMARK, x: 10.75, y: 0.15, w: 2.18, h: 0.65 });
  s.addShape(p.shapes.RECTANGLE, { x: 0, y: 1.55, w: W, h: 4.35, fill: { color: BLUE }, line: { color: BLUE, width: 0.5 } });
  s.addShape(p.shapes.OVAL, { x: W / 2 - 0.78, y: 0.75, w: 1.56, h: 1.56, fill: { color: "FFFFFF" }, line: { color: "FFFFFF", width: 0.5 } });
  s.addImage({ path: EMBLEM, x: W / 2 - 0.7, y: 0.83, w: 1.4, h: 1.4 });
  seg(s, p, 2.6, 2.72, 2.55, 0, "FFFFFF", 1.5);
  seg(s, p, 8.18, 2.72, 2.55, 0, "FFFFFF", 1.5);
  T(s, "硕士学位论文开题答辩", 5.15, 2.5, 3.03, 0.44, { size: 18, color: "FFFFFF", align: "center" });
  T(s, "工业应用确定性网算控调度研究", 0.5, 3.0, W - 1, 1.05, { size: 44, bold: true, color: "FFFFFF", align: "center" });
  T(s, "汇报人：（姓名）        指导教师：（导师）", 0.5, 4.3, W - 1, 0.55, { size: 22, color: "FFFFFF", align: "center" });
  T(s, "信息与通信工程学院    2026 年 12 月", 0.5, 4.95, W - 1, 0.5, { size: 18, color: "DCE6F2", align: "center" });

  s.addNotes(
    "【建议时长：10 秒】\n" +
    "各位评委老师好，我是信息与通信工程学院的（姓名），指导教师是（导师姓名）。\n" +
    "今天我汇报的硕士学位论文开题题目是《工业应用确定性网算控调度研究》。"
  );
}

// ---------------------------------------------------------------- P2 总目录（保留统一风格，只放1页总目录）
function sToc(p) {
  const s = p.addSlide();
  s.background = { color: "FFFFFF" };
  T(s, "目    录", 0, 0.32, W, 0.82, { size: 34, bold: true, color: "000000", align: "center" });
  s.addShape(p.shapes.RECTANGLE, { x: 0, y: 1.55, w: W, h: 4.40, fill: { color: BAND }, line: { color: BAND, width: 0.5 } });

  const items = [
    ["一、研究背景与痛点", "控网算一体化演进 · 串行切分的可行域瓶颈"],
    ["二、国内外研究现状", "四类代表工作对比与核心研究缺口"],
    ["三、研究内容与方法", "全生命周期框架 · 协同配置 / 动态调度 / 无扰重配"],
    ["四、前期进展与计划", "研究点一模型核验与预实验 · 创新点与进度安排"],
  ];
  items.forEach(([title, sub], i) => {
    const y = 1.88 + i * 0.96;
    T(s, title, 2.35, y, 4.45, 0.72, { size: 29, bold: true, color: i === 0 ? YEL : "FFFFFF" });
    T(s, sub, 6.95, y + 0.04, 5.55, 0.68, { size: 16.5, color: "DCE6F2" });
  });

  s.addImage({ path: WORDMARK, x: 10.75, y: 6.38, w: 2.18, h: 0.65 });
  s.addText("2 / 12", {
    x: 11.6, y: 7.12, w: 1.5, h: 0.26, fontFace: MATH_FONT, fontSize: 10.5, color: "808080", align: "right", margin: 0,
  });

  s.addNotes(
    "【建议时长：8 秒｜快速扫一眼目录，不要展开】\n" +
    "本次汇报共分四个部分：首先介绍研究背景与核心痛点，接着梳理国内外研究现状，第三部分重点介绍本文的总体框架与三个递进研究内容，最后汇报前期预实验进展与后续研究计划。"
  );
}

// ---------------------------------------------------------------- P3 背景与痛点
function sBgAndPain(p) {
  const s = content(p, "研究背景与核心痛点——从传输确定性到应用确定性", "3 / 12", 0);
  banner(s, p, "工业控制从专用 PLC 上移至共享边缘服务器 → 闭环考核从【单段传输确定性】演进至【端到端应用确定性（AoD）】");

  ylabel(s, p, "控网算一体化架构与三步串行痛点", 0.45, 1.76, 5.95, 0.42, 16);

  box(s, p, 0.45, 2.26, 5.25, 1.00, "E2EFDA", "000000", 1.0);
  T(s, "边缘服务器（共享算力池）", 0.45, 2.28, 5.25, 0.30, { size: 14, bold: true, color: "1E5631", align: "center" });
  [["vPLC 1", 0.65], ["vPLC 2", 2.35], ["混部 AI", 4.05]].forEach(([t, x], i) =>
    BT(s, p, t, x, 2.62, 1.45, 0.52, i === 2 ? "FCE4D6" : "FFFFFF", { size: 14, bold: true })
  );
  seg(s, p, 3.07, 3.26, 0, 0.24, "000000", 1.5);

  box(s, p, 0.45, 3.50, 5.25, 0.80, "DEEBF7", "000000", 1.0);
  T(s, "多跳 TSN 确定性交换网（802.1Qbv GCL）", 0.45, 3.52, 5.25, 0.28, { size: 13.5, bold: true, color: NAVY, align: "center" });
  [1.05, 2.70, 4.35].forEach((x) =>
    s.addShape(p.shapes.CAN, { x, y: 3.82, w: 0.72, h: 0.40, fill: { color: "8FAADC" }, line: { color: "1F4E79", width: 1 } })
  );
  seg(s, p, 1.77, 4.02, 0.93, 0, "1F4E79", 1.5);
  seg(s, p, 3.42, 4.02, 0.93, 0, "1F4E79", 1.5);

  [["伺服轴", 0.45], ["机械臂", 1.80], ["传感器", 3.15], ["AGV", 4.50]].forEach(([t, x]) => {
    seg(s, p, x + 0.60, 4.30, 0, 0.24, "000000", 1.2);
    BT(s, p, t, x, 4.54, 1.20, 0.46, "F2F2F2", { size: 13.5 });
  });

  [["算", 2.52, "548235"], ["网", 3.68, "2E75B6"], ["控", 4.54, "C55A11"]].forEach(([t, y, c]) => {
    s.addShape(p.shapes.OVAL, { x: 5.84, y, w: 0.48, h: 0.48, fill: { color: c }, line: { color: c, width: 0.5 } });
    T(s, t, 5.84, y, 0.48, 0.48, { size: 15, bold: true, color: "FFFFFF", align: "center" });
  });

  box(s, p, 0.45, 5.14, 5.95, 1.38, "FCE4D6", RED, 1.1);
  T(
    s,
    "传统“先定控 → 再分算 → 后排网”串行模式的两大问题：\n• 可行域缩为小矩形：1 ms 周期仅容忍 0.16 ms，高负载易无解\n• 增益与实际时延失配：网传零丢包达标，滑台仍可能超调振荡",
    0.60, 5.20, 5.65, 1.26, { size: 13.8, para: 3 }
  );

  ylabel(s, p, "可行域对比（T = 1 ms 伺服，3σ ≤ 20 μm）", 6.68, 1.76, 6.20, 0.42, 16);
  s.addImage({ path: FIG + "fig_feasible_region.png", x: 6.72, y: 2.24, w: 6.12, h: 4.28 });

  redline(s, "网、算、控在同一模型中联合优化，可使单回路容忍时延从 0.16 ms 扩至 0.98 ms（约 6 倍）", 6.64, 17);

  s.addNotes(
    "【建议时长：35 秒｜核心：讲清为什么不能串行切分】\n" +
    "先看背景与痛点。当前新型工业网络正向扁平化演进，原本装在机台旁的专用 PLC 正上移至车间共享边缘服务器，通过多跳 TSN 交换网连接现场伺服轴和机械臂。这时系统真正考核的不再只是某一段网线准不准时，而是整条闭环的物理控制精度能否达标，即端到端应用确定性。\n" +
    "现有工程普遍沿用“先定控、再分算、后排网”的三步串行做法：按理想零时延定死控制参数，再均分算力，最后拿极窄的剩余时间硬排 TSN 门控。\n" +
    "从右图可以看到，串行做法把可行域压缩成右下角很小的红色矩形，1 ms 周期只容忍 0.16 ms，高负载极易无解；而把网、算、控放进同一模型联合优化后，可容忍时延能扩大到 0.98 ms，扩大了约 6 倍。"
  );
}

// ---------------------------------------------------------------- P4 研究现状
function sStatus(p) {
  const s = content(p, "国内外研究现状与主要不足", "4 / 12", 1);
  banner(s, p, "四类相关工作：【TSN 流量调度】、【算网联合排表】、【网络化控制】、【通控协同设计】");
  const H = (t) => ({ text: t, options: { bold: true, fontFace: CN_FONT, fontSize: 16, color: "000000", fill: { color: "D9E1F2" }, align: "center", valign: "middle" } });
  const C = (t, o = {}) => ({ text: rt(t, { fontSize: 15, bold: !!o.bold, color: o.color || "000000" }), options: { fill: { color: o.fill || "FFFFFF" }, align: o.align || "center", valign: "middle" } });
  const ok = (f) => C("✓", { color: "1E5631", bold: true, fill: f }), no = (f) => C("✗", { color: RED, bold: true, fill: f }), half = (f) => C("部分", { color: "7F6000", fill: f });
  const rows = [
    [H("研究方向"), H("代表工作"), H("网"), H("算"), H("控"), H("动态 / 重配"), H("主要不足")],
    [C("TSN 流量调度", { bold: true }), C("Craciunas'16，Dürr'16"), ok(), no(), no(), half(), C("控制被当作固定时延门限", { color: RED })],
    [C("算网联合排表", { bold: true }), C("Barzegaran'21，Jin'24"), ok(), ok(), no(), no(), C("控制增益不随实际时延调整", { color: RED })],
    [C("网络化控制", { bold: true }), C("Lyu'25，Zhang'20"), no(), no(), ok(), half(), C("时延被当作外部干扰", { color: RED })],
    [C("通控协同设计", { bold: true }), C("Wang'24，Lu'23"), ok(), no(), ok(), no(), C("忽略边缘计算耗时", { color: RED })],
    [C("本文", { bold: true, fill: "E2EFDA", color: "1E5631" }), C("—", { fill: "E2EFDA" }), ok("E2EFDA"), ok("E2EFDA"), ok("E2EFDA"), ok("E2EFDA"), C("三维联合 + 全生命周期", { bold: true, color: "1E5631", fill: "E2EFDA" })],
  ];
  s.addTable(rows, { x: 0.45, y: 1.95, w: W - 0.9, colW: [2.1, 2.75, 0.85, 0.85, 0.85, 1.6, 3.433], rowH: 0.64, border: { type: "solid", pt: 1, color: "404040" } });
  redline(s, "核心缺口：缺少把网、算、控放进同一模型联合优化的方法，且多数只关注静态部署阶段", 6.25, 18);

  s.addNotes(
    "【建议时长：22 秒｜看表总结差距，不逐篇念文献】\n" +
    "调研了四类相关工作：纯 TSN 调度把控制当成固定时延门限；算网联合排表虽然兼顾了边缘计算与网络，但控制增益离线固定、不随排表时延重整定；网络化控制把时延视为外部被动干扰；通控协同又忽略了边缘计算耗时。\n" +
    "总体缺口很明确：缺少把网、算、控三维放进同一模型联合优化的方法，而且现有工作大多只停留在静态部署阶段，缺乏运行期抗扰与变更期在线重配能力。"
  );
}

// ---------------------------------------------------------------- P5 总体框架
function sFrame(p) {
  const s = content(p, "研究内容——全生命周期总体框架", "5 / 12", 2);
  BT(s, p, "工业应用确定性网算控调度研究", 3.2, 1.10, 6.93, 0.58, "F2F2F2", { size: 20, bold: true });
  const xs = [0.5, 4.79, 9.08], cw = 3.75, cx = xs.map((x) => x + cw / 2);
  seg(s, p, W / 2, 1.68, 0, 0.18, "000000", 1.5);
  seg(s, p, cx[0], 1.86, cx[2] - cx[0], 0, "000000", 1.5);
  cx.forEach((x) => arrow(s, p, x, 1.86, 0, 0.22, "000000", 1.5));
  const cols = [
    ["研究点一（第 3 章）", "应用确定性网算控协同配置", "D9E1F2", "新业务投产：怎样一次性定好\n控制周期、增益、算力与门控时隙？", "耦合模型 + 共识 ADMM"],
    ["研究点二（第 4 章）", "动态联合调度", "DEEBF7", "运行中：AI 抢算力、突发流\n挤带宽，精度怎么保住？", "李雅普诺夫约束 + 单步 SOCP"],
    ["研究点三（第 5 章）", "无扰增量重配", "FFF2CC", "换型加设备、链路故障：\n怎么改配置不影响老业务？", "安全偏移半径 + 增量 MISOCP"],
  ];
  cols.forEach(([a, b, c, q, m], i) => {
    const x = xs[i];
    box(s, p, x, 2.08, cw, 3.22, "FFFFFF", "404040", 1.0, true);
    box(s, p, x + 0.15, 2.20, cw - 0.3, 0.84, c, "000000", 1.0);
    T(s, a + "\n" + b, x + 0.15, 2.20, cw - 0.3, 0.84, { size: 17, bold: true, color: NAVY, align: "center" });
    BT(s, p, q, x + 0.15, 3.18, cw - 0.3, 1.08, "FFFFFF", { size: 15.5 });
    BT(s, p, m, x + 0.15, 4.40, cw - 0.3, 0.72, "E2EFDA", { size: 16, bold: true, color: "1E5631" });
  });
  arrow(s, p, 4.27, 3.55, 0.5, 0, BLUE, 2.0);
  T(s, "$P_i^*$", 4.25, 3.10, 0.55, 0.4, { size: 16, bold: true, color: BLUE, align: "center" });
  arrow(s, p, 8.56, 3.40, 0.5, 0, BLUE, 2.0);
  arrow(s, p, 9.06, 3.90, -0.5, 0, "C55A11", 2.0);
  T(s, "$V_i$", 8.54, 2.96, 0.55, 0.4, { size: 15.5, bold: true, color: BLUE, align: "center" });
  T(s, "$P_i^{new}$", 8.50, 3.97, 0.64, 0.38, { size: 13.5, bold: true, color: "C55A11", align: "center" });
  const stg = [["投产部署", "8EA9DB"], ["常态运行", "9DC3E6"], ["换型 / 故障", "F4B183"], ["恢复运行", "9DC3E6"]];
  stg.forEach(([t, c], i) => {
    s.addText(rt(t, { fontSize: 18, bold: true, color: "000000" }), {
      shape: p.shapes.CHEVRON, x: 0.52 + i * 3.04, y: 5.54, w: 3.18, h: 0.70,
      fill: { color: c }, line: { color: c, width: 0.5 }, align: "center", valign: "middle", margin: 0,
    });
  });
  redline(s, "跨章衔接：以点一输出的李雅普诺夫矩阵 $P_i^*$ 为统一评价指标，实时度量偏差 $V_i$，重配后刷新为 $P_i^{new}$", 6.50, 16);

  s.addNotes(
    "【建议时长：28 秒｜核心：讲清三章为什么构成闭环而非拼凑】\n" +
    "围绕工业系统全生命周期，本文规划了三个层层递进的研究点，对应论文第 3、4、5 章：\n" +
    "• 研究点一（投产部署期）：从零全局建表，同步定好周期、增益、边缘算力配额和 TSN 门控表；\n" +
    "• 研究点二（常态运行期）：在原路径内毫秒级在线抗扰，应对混部 AI 抢算力和突发流挤带宽；\n" +
    "• 研究点三（换型/故障期）：不停产无扰增量重配，在保护老业务零超差的前提下接纳新流或故障改道。\n" +
    "三章通过点一输出的正定李雅普诺夫矩阵 P_i* 严密衔接：点二用它度量实时偏差 V_i，点三按 V_i 界定安全调整半径，重配完刷新为 P_i^new 交回点二。"
  );
}

// ---------------------------------------------------------------- P6 研究点一：建模
function sP1Model(p) {
  const s = content(p, "研究内容 1——面向应用确定性的 TSN 网算控协同配置", "6 / 12", 2);
  banner(s, p, "核心思路：TSN 门控把闭环时延【固定为已知常数】 → 控制增益【按该时延整定】 → 网、算、控【同一模型联合求解】", 1.06, 0.54, 16);
  box(s, p, 0.45, 1.72, W - 0.9, 2.24, "FFFFFF", "404040", 1.0, true);
  T(s, "单周期端到端时序", 0.65, 1.76, 3.6, 0.34, { size: 15.5, bold: true, color: NAVY });
  const segs = [["采样", 0.9, "D9E1F2"], ["上行门控", 1.6, "BDD7EE"], ["边缘计算 $c_i / f_i$", 2.2, "FCE4D6"], ["门控等待", 1.3, "FFF2CC"], ["下行门控", 1.6, "BDD7EE"]];
  let x = 0.85; const yb = 2.36;
  segs.forEach(([t, w, c], i) => { BT(s, p, t, x, yb, w, 0.54, c, { size: 14.5, bold: true, dash: i === 3, pad: 0.04 }); x += w; });
  const xT = x;
  seg(s, p, xT, 2.20, 0, 1.62, RED, 1.0, true);
  arrow(s, p, 0.6, 2.98, 12.0, 0, "000000", 1.5);
  arrow(s, p, 0.85, 2.23, xT - 0.85, 0, RED, 1.25, true);
  T(s, "闭环时延 $τ_i$（由门控消抖固定，部署时精确已知）", 2.4, 1.86, 5.9, 0.32, { size: 13.5, bold: true, color: RED, align: "center" });
  BT(s, p, "执行器保持上一周期指令 $u_i(k-1)$", 0.85, 3.09, xT - 0.85, 0.72, "EDEDED", { size: 14.5 });
  BT(s, p, "新指令（时延补偿）\n$u_i(k) = -K_{x,i} x_i(k) - K_{u,i} u_i(k-1)$", xT, 3.09, 12.4 - xT, 0.72, "E2EFDA", { size: 13.5, bold: true, color: "1E5631", pad: 0.04 });

  box(s, p, 0.45, 4.10, 6.08, 2.30, "FFFFFF", "404040", 1.1);
  box(s, p, 0.45, 4.10, 6.08, 0.40, "D9E1F2", "404040", 1.1);
  T(s, "三维耦合闭环动力学与约束（控维）", 0.45, 4.10, 6.08, 0.40, { size: 16, bold: true, color: NAVY, align: "center" });
  s.addImage({ path: FIG + "eq_p1_ctrl.png", x: 0.51, y: 4.54, w: 5.95, h: 1.82 });

  box(s, p, 6.80, 4.10, 6.08, 2.30, "FFFFFF", "404040", 1.1);
  box(s, p, 6.80, 4.10, 6.08, 0.40, "FFF2CC", "404040", 1.1);
  T(s, "网算控协同配置模型（控 × 算 × 网）", 6.80, 4.10, 6.08, 0.40, { size: 16, bold: true, color: NAVY, align: "center" });
  s.addImage({ path: FIG + "eq_p1_opt.png", x: 6.86, y: 4.54, w: 5.95, h: 1.82 });

  redline(s, "上一周期指令补偿项本地已知、零通信开销：同等精度下可容忍时延 0.75 → 0.98 ms", 6.56, 17.5);

  s.addNotes(
    "【建议时长：35 秒｜核心：门控消抖 + 补偿项 + 三维统一建模】\n" +
    "来看研究点一的建模思路。上半部是单周期端到端时序：报文经采样、上行门控转发和边缘计算后，由下行首跳门控定时发包，正好把边缘计算抖动吸收掉，使闭环总时延 τ_i 成为部署时精确已知的常数。\n" +
    "下半部把三维变量写进同一个优化模型：控维引入本地已知、零通信开销的上一周期指令补偿项 -K_u u(k-1)，通过双 LMI 约束稳态误差与衰减率；算维把计算耗时约束化为旋转二阶锥；网维将经典 Korst 周期无冲突定理推广到周期可变场景（每对流仅需 1 个整数变量即可严格防撞）。\n" +
    "【术语提醒】Korst 定理（1991）：利用两周期最大公约数取模，一行线性约束保所有周期不撞车。"
  );
}

// ---------------------------------------------------------------- P7 研究点一：共识 ADMM
function sP1Algo(p) {
  const s = content(p, "研究内容 1——共识 ADMM 联合求解算法", "7 / 12", 2);
  box(s, p, 0.45, 1.12, 6.32, 5.28, "FFFFFF", "404040", 1.0, true);
  T(s, "对齐 IEEE 802.1Qcc 的 CUC / CNC 集中式架构", 0.62, 1.18, 6.0, 0.40, { size: 15.5, bold: true, color: NAVY });
  BT(s, p, "CUC 控制侧\n\n查最优误差映射表\n选周期与时延", 0.60, 1.78, 1.66, 2.52, "D9E1F2", { size: 14.5, bold: true, pad: 0.04 });
  BT(s, p, "共识协调\n\n时延乘子 $λ_i$\n周期乘子 $μ_i$", 2.82, 1.78, 1.56, 2.52, "FFF2CC", { size: 14.5, bold: true, pad: 0.04 });
  BT(s, p, "CNC 网络侧\n\n联合排算力\n与门控表", 4.94, 1.78, 1.66, 2.52, "D9E1F2", { size: 14.5, bold: true, pad: 0.04 });
  arrow(s, p, 2.26, 2.54, 0.56, 0, BLUE, 2.0); arrow(s, p, 2.82, 3.64, -0.56, 0, RED, 2.0);
  arrow(s, p, 4.94, 2.54, -0.56, 0, BLUE, 2.0); arrow(s, p, 4.38, 3.64, 0.56, 0, RED, 2.0);
  T(s, "期望", 2.28, 2.14, 0.52, 0.34, { size: 12.5, color: BLUE, align: "center" });
  T(s, "乘子", 2.28, 3.70, 0.52, 0.34, { size: 12.5, color: RED, align: "center" });
  T(s, "实际", 4.40, 2.14, 0.52, 0.34, { size: 12.5, color: BLUE, align: "center" });
  T(s, "乘子", 4.40, 3.70, 0.52, 0.34, { size: 12.5, color: RED, align: "center" });
  arrow(s, p, 3.60, 4.30, 0, 0.44, "000000", 2.0);
  BT(s, p, "收敛输出：$T_i^*$、$K_i^*$、$f_i^*$、GCL 门控表、$P_i^*$", 0.60, 4.76, 6.00, 0.72, "E2EFDA", { size: 15, bold: true, color: "1E5631" });
  T(s, "交替迭代：两侧求解 → 交换期望/实际 → 更新乘子 → 直至一致", 0.60, 5.66, 6.00, 0.50, { size: 13.8, color: "595959", align: "center" });

  ylabel(s, p, "共识 ADMM 增广拉格朗日与三步交替迭代", 7.02, 1.12, 5.86, 0.46, 16.5);
  box(s, p, 7.02, 1.70, 5.86, 4.70, "FFFFFF", RED, 1.25, true);
  s.addImage({ path: FIG + "eq_p1_admm.png", x: 7.12, y: 1.84, w: 5.65, h: 4.42 });

  redline(s, "三维变量共嵌统一模型，通过共识 ADMM 对偶乘子双向协调，而非单向切分预算", 6.56, 17.5);

  s.addNotes(
    "【建议时长：25 秒｜强调：是双向对偶协调，不是串行流水线】\n" +
    "由于门控整数约束与控制矩阵指数紧耦合，直接集中求解非常困难。我们对齐 IEEE 802.1Qcc 架构，设计了 CUC–CNC 双共识 ADMM 算法：\n" +
    "控制侧 CUC 根据离线算好的最优误差映射表快速查表给出期望周期和时延；网络侧 CNC 求解混合整数二阶锥（MISOCP）联合编排算力与门控表；中间通过时延乘子 λ_i 和周期乘子 μ_i 双向反馈，交替迭代直至两侧一致，输出全局配置和李雅普诺夫矩阵 P_i*。"
  );
}

// ---------------------------------------------------------------- P8 研究点二
function sP2(p) {
  const s = content(p, "研究内容 2——随机扰动下网算控动态联合调度", "8 / 12", 2);
  ylabel(s, p, "运行期三类扰动", 0.50, 1.08, 5.95, 0.42, 16.5);
  const ds = ["混部 AI 抢占算力：可用算力 $F_{avail}(k)$ ↓", "突发流量挤占带宽：可用带宽 $B_{avail}(k)$ ↓", "负载突变冲击：跟踪误差 $e_i(k)$ ↑"];
  ds.forEach((t, i) => {
    const y = 1.60 + i * 0.78;
    BT(s, p, t, 0.50, y, 3.72, 0.66, "FCE4D6", { size: 14, border: RED, pad: 0.04 });
    arrow(s, p, 4.22, y + 0.33, 0.51, 0, RED, 1.8);
  });
  BT(s, p, "运行中的\n多条控制回路\n\n精度可能越界", 4.73, 1.60, 1.72, 2.22, "FFFFFF", { size: 15, bold: true });

  ylabel(s, p, "本文：每个周期在线跨维互济", 6.83, 1.08, 6.05, 0.42, 16.5);
  BT(s, p, "平稳回路\n（度量 $V_i$ 低）", 6.83, 1.72, 1.80, 1.15, "E2EFDA", { size: 14.5, bold: true });
  BT(s, p, "空出的\n算力 / 带宽", 8.96, 1.72, 1.80, 1.15, "FFF2CC", { size: 14.5, bold: true });
  BT(s, p, "受扰回路\n（度量 $V_i$ 高）", 11.08, 1.72, 1.80, 1.15, "FCE4D6", { size: 14.5, bold: true });
  arrow(s, p, 8.63, 2.29, 0.33, 0, "000000", 2.0); arrow(s, p, 10.76, 2.29, 0.32, 0, "000000", 2.0);
  T(s, "暂停发送 $γ_i = 0$\n让出资源", 6.75, 2.98, 1.96, 0.72, { size: 14, bold: true, color: "1E5631", align: "center" });
  T(s, "倾斜分配 $α_i$、$β_i$\n拉回误差", 11.00, 2.98, 1.96, 0.72, { size: 14, bold: true, color: RED, align: "center" });

  box(s, p, 0.50, 4.14, 6.05, 2.16, "FFFFFF", "404040", 1.1);
  box(s, p, 0.50, 4.14, 6.05, 0.38, "DEEBF7", "404040", 1.1);
  T(s, "基于李雅普诺夫矩阵的一步 CLF 动态调度模型", 0.50, 4.14, 6.05, 0.38, { size: 15.5, bold: true, color: NAVY, align: "center" });
  s.addImage({ path: FIG + "eq_p2_clf.png", x: 0.55, y: 4.56, w: 5.95, h: 1.68 });

  box(s, p, 6.83, 4.14, 6.05, 2.16, "FFFFFF", "404040", 1.1);
  box(s, p, 6.83, 4.14, 6.05, 0.38, "D9E1F2", "404040", 1.1);
  T(s, "有效变量凸化与单步 SOCP 毫秒级求解", 6.83, 4.14, 6.05, 0.38, { size: 15.5, bold: true, color: NAVY, align: "center" });
  s.addImage({ path: FIG + "eq_p2_socp.png", x: 6.88, y: 4.56, w: 5.95, h: 1.68 });

  redline(s, "触发、算力、带宽在同一个优化模型里同步决定，而不是各自独立设阈值", 6.52, 17.5);

  s.addNotes(
    "【建议时长：28 秒｜核心：平稳回路让资源，算网集中保高危】\n" +
    "进入常态运行期，路径和周期不变，但会遇到混部 AI 抢占算力、突发流挤占带宽和外力冲击三类随机扰动。\n" +
    "研究点二直接承接点一的 P_i* 构造一步控制李雅普诺夫（CLF）衰减约束，每个周期同步决策：是否触发传输 γ_i、瞬时算力 α_i 与动态带宽 β_i。\n" +
    "为满足毫秒级实时性，引入有效资源辅助变量替换消去离散-连续乘积项，并围绕基准时延作一阶展开，化为单步二阶锥规划（SOCP），自然实现平稳回路暂停发送让出资源、集中保障高危回路。"
  );
}

// ---------------------------------------------------------------- P9 研究点三
function sP3(p) {
  const s = content(p, "研究内容 3——业务与拓扑变更下网算控无扰增量重配", "9 / 12", 2);
  ylabel(s, p, "痛点：新增设备 / 链路故障时怎么改配置？", 0.50, 1.12, 6.20, 0.44, 16.5);
  const rows = [
    ["存量全固定", "F2F2F2", [["老流 1", 1.15, "BFBFBF"], ["", 0.30, null], ["老流 2", 1.15, "BFBFBF"], ["", 0.30, null], ["新流放不下", 1.45, "R"]], "碎片太小，新业务接不进 ✗", "595959"],
    ["全部重排", "FCE4D6", [["新流", 1.15, "BDD7EE"], ["老流 1 被挪", 1.55, "F8CBAD"], ["老流 2 被挪", 1.55, "F8CBAD"]], "老业务相位跳变，产线振荡 ✗", RED],
    ["本文", "E2EFDA", [["老流 1 锁定", 1.45, "BFBFBF"], ["老流 2 微移", 1.45, "FFF2CC"], ["新流接入", 1.35, "BDD7EE"]], "高危回路不动，只微调裕度大的 ✓", "1E5631"],
  ];
  rows.forEach(([lab, lc, slots, note, nc], i) => {
    const y = 1.78 + i * 1.44;
    BT(s, p, lab, 0.50, y, 1.35, 0.72, lc, { size: 15.5, bold: true });
    box(s, p, 1.95, y, 4.75, 0.72, "FFFFFF", "000000", 1.0);
    let x = 2.02;
    slots.forEach(([t, w, c]) => {
      if (c === "R") BT(s, p, t, x, y + 0.06, w, 0.6, "FFFFFF", { size: 13.5, bold: true, color: RED, border: RED, dash: true, pad: 0.02 });
      else if (c) BT(s, p, t, x, y + 0.06, w, 0.6, c, { size: 13.5, pad: 0.02 });
      x += w;
    });
    T(s, note, 1.95, y + 0.75, 4.75, 0.40, { size: 14.8, bold: i === 2, color: nc });
  });
  T(s, "（时间轴上的一个门控周期）", 1.95, 6.08, 4.75, 0.28, { size: 12.5, color: "808080", align: "center" });

  ylabel(s, p, "本文方法：控制裕度感知的增量重配建模与求解", 6.93, 1.12, 5.95, 0.44, 16.5);

  box(s, p, 6.93, 1.72, 5.95, 2.02, "FFFFFF", "404040", 1.1);
  box(s, p, 6.93, 1.72, 5.95, 0.38, "DEEBF7", "404040", 1.1);
  T(s, "① 实时李雅普诺夫值决定安全时延偏移半径", 6.93, 1.72, 5.95, 0.38, { size: 15.5, bold: true, color: NAVY, align: "center" });
  s.addImage({ path: FIG + "eq_p3_safe.png", x: 6.98, y: 2.14, w: 5.85, h: 1.55 });

  arrow(s, p, 9.90, 3.76, 0, 0.32, "000000", 2.0);

  box(s, p, 6.93, 4.10, 5.95, 2.02, "FFFFFF", "404040", 1.1);
  box(s, p, 6.93, 4.10, 5.95, 0.38, "FFF2CC", "404040", 1.1);
  T(s, "② 最小扰动增量重配模型与无扰增益切换", 6.93, 4.10, 5.95, 0.38, { size: 15.5, bold: true, color: NAVY, align: "center" });
  s.addImage({ path: FIG + "eq_p3_opt.png", x: 6.98, y: 4.52, w: 5.85, h: 1.55 });

  redline(s, "不停产完成重配置：老业务零超差、新业务能接入；底层模型与代码复用研究点一", 6.54, 17.5);

  s.addNotes(
    "【建议时长：28 秒｜结合左图三行时间轴一眼讲清痛点与优势】\n" +
    "长期运行遇到产线新增工位或局部链路故障时，看左图：如果老流全部固定，会因时隙碎片太小接不进新流；如果把全网全部重排，老业务的发包时刻和时延会突然改变，导致正在运行的老设备发生振荡。\n" +
    "研究点三读取点二上报的实时李雅普诺夫值 V_i，导出每条老回路的安全时延偏移半径 Δ̄_i：高危紧迫回路 Δ̄_i=0 直接冻结不动，连同路径无关老流一并冻结整数变量，只对共享链路上裕度宽裕的老回路求解局部增量 MISOCP 腾出连续空隙，并同步切入无扰过渡增益，实现不停产零超差重配。\n" +
    "【术语提醒】增量 MISOCP：基于旧排表同时冻结“高危紧迫老流”与“路径无关老流”，只对新流及极少数宽裕老流求局部改动量的混合整数二阶锥规划。"
  );
}

// ---------------------------------------------------------------- P10 前期进展与预实验
function sPreMerged(p) {
  const s = content(p, "前期进展——研究点一模型核验与预实验结果", "10 / 12", 3);
  banner(s, p, "底层数学核验全通过：离散积分误差【1.4×10⁻¹³】 · Korst 2万组【0例不符】 · SDP 增益次优间隙【≤ 1.68%】");

  ylabel(s, p, "结果 1：联合整定使可容忍时延扩大 2–6 倍", 0.48, 1.74, 6.02, 0.42, 16);
  s.addImage({ path: FIG + "fig_value_c.png", x: 1.44, y: 2.20, w: 4.10, h: 4.24 });

  ylabel(s, p, "结果 2：增益与时延失配，时延变小也会失稳", 6.83, 1.74, 6.02, 0.42, 16);
  s.addImage({ path: FIG + "fig_value_b.png", x: 7.72, y: 2.20, w: 4.24, h: 4.24 });

  redline(s, "单回路机理已证实：不是“越快越好”，而是“TSN 确定时延 + 增益匹配”；多跳全网对比在下一步仿真验证", 6.58, 16.5);

  s.addNotes(
    "【建议时长：35 秒｜核心：展示硬数据 + 主动说明单回路与下一步全网的关系】\n" +
    "目前研究点一的数学推导和单回路数值验证已全部跑通：离散化误差 1.4×10^-13，扩展 Korst 条件经 2 万组随机实例验证 0 例不符，双 LMI 次优间隙不超过 1.68%。\n" +
    "单回路预实验给出两个关键发现：左图表明，在同等精度约束下，联合整定把 1 ms 周期可容忍时延从串行固定增益的 0.16 ms 扩至 0.98 ms（扩大 6 倍）；右图表明，固定增益在实际时延变小时同样会因过补偿而失稳，说明不是网络越快越好，而是必须由 TSN 精确固定时延并与增益匹配。\n" +
    "这里单回路可容忍时延的扩张，将在下一步多跳全网仿真中直接转化为最大可准入回路数提升与算网开销下降。"
  );
}

// ---------------------------------------------------------------- P11 创新点与进度计划
function sInnovAndPlan(p) {
  const s = content(p, "预期创新点与硕士研究进度计划", "11 / 12", 3);

  ylabel(s, p, "三项预期创新点（分别对应论文第 3、4、5 章，全书共 6 章）", 0.48, 1.06, 12.37, 0.42, 16.5);
  const innovs = [
    ["创新 1（第 3 章 · 配置）", "D9E1F2", "增广补偿双 LMI + 可变周期 Korst 线性化，借共识 ADMM 实现三维同步寻优"],
    ["创新 2（第 4 章 · 动态）", "DEEBF7", "承接 $P_i^*$ 构建一步 CLF 约束，借有效变量凸化实现亚毫秒级 SOCP 跨维抗扰"],
    ["创新 3（第 5 章 · 重配）", "FFF2CC", "由实时 $V_i$ 导出安全偏移半径，高危固定、宽裕微调并配合无扰增益切换"],
  ];
  innovs.forEach(([hd, bg, body], i) => {
    const x = 0.48 + i * 4.20;
    box(s, p, x, 1.56, 3.97, 1.40, "FFFFFF", "404040", 1.0);
    box(s, p, x, 1.56, 3.97, 0.40, bg, "404040", 1.0);
    T(s, hd, x, 1.56, 3.97, 0.40, { size: 15, bold: true, color: NAVY, align: "center" });
    T(s, body, x + 0.12, 2.00, 3.73, 0.90, { size: 13.8, align: "left" });
  });

  const cols = ["2026.09–12", "2027.01–03", "2027.04–06", "2027.07–09", "2027.10–12", "2028.01–03", "2028.04–05"];
  const x0 = 4.10, cw = 1.25, y0 = 3.06, rh = 0.46;
  cols.forEach((c, i) => BT(s, p, c, x0 + i * cw, y0, cw, 0.40, "D9E1F2", { size: 12.5, bold: true, pad: 0.02, font: MATH_FONT }));
  const tasks = [
    ["文献调研、研究点一建模与核验", 0, 1, "70AD47", "已完成"],
    ["研究点一多跳仿真与消融验证", 1, 1, "4472C4"],
    ["研究点二（动态调度）推导与仿真", 2, 1, "4472C4"],
    ["研究点三（增量重配）推导与仿真", 3, 1, "4472C4"],
    ["全套代码逐行审查、注释与存档", 3, 2, "A5A5A5"],
    ["学位论文撰写、修改与毕业答辩", 4, 3, "ED7D31"],
  ];
  tasks.forEach(([t, st, len, c, tag], i) => {
    const y = y0 + 0.44 + i * rh;
    box(s, p, 0.48, y, x0 - 0.48 + cols.length * cw, rh, i % 2 ? "FFFFFF" : "F7F7F7", "D9D9D9", 0.5);
    T(s, t, 0.58, y, x0 - 0.68, rh, { size: 14 });
    box(s, p, x0 + st * cw + 0.05, y + 0.10, len * cw - 0.10, rh - 0.20, c, c, 0.5);
    if (tag) T(s, tag, x0 + st * cw, y + 0.10, len * cw, rh - 0.20, { size: 12, bold: true, color: "FFFFFF", align: "center" });
  });
  seg(s, p, x0 + cw, y0, 0, 0.44 + tasks.length * rh, RED, 1.75, true);
  T(s, "当前", x0 + cw - 0.4, y0 + 0.44 + tasks.length * rh + 0.01, 0.8, 0.26, { size: 12, bold: true, color: RED, align: "center" });

  redline(s, "预期成果：三大研究点完整闭环仿真 · 硕士学位论文 1 篇（6 章） · 可公开存档的纯 Python 代码 1 套", 6.66, 16.5);

  s.addNotes(
    "【建议时长：20 秒｜收尾利落】\n" +
    "最后总结三项预期创新点，分别对应论文第 3、4、5 章：部署期三维协同配置、动态亚毫秒 SOCP 跨维抗扰，以及基于控制裕度的不停产无扰增量重配。\n" +
    "进度上，研究点一的建模与核验已完成；下季度重点开展研究点一多跳 TSN 闭环仿真与基线对比，随后按季度推进点二、点三仿真以及全套代码的逐行自查与存档。"
  );
}

// ---------------------------------------------------------------- P12 结束致谢
function sEnd(p) {
  const s = p.addSlide();
  s.background = { color: "FFFFFF" };
  s.addImage({ path: WORDMARK, x: 10.75, y: 0.2, w: 2.18, h: 0.65 });
  T(s, "请各位老师批评指正！", 0.5, 2.6, W - 1, 1.4, { size: 54, bold: true, color: BLUE, align: "center" });
  T(s, "工业应用确定性网算控调度研究", 0.5, 4.2, W - 1, 0.6, { size: 22, color: "595959", align: "center" });
  s.addShape(p.shapes.RECTANGLE, { x: 0, y: 7.22, w: W, h: 0.28, fill: { color: BLUE }, line: { color: BLUE, width: 0.5 } });

  s.addNotes(
    "【建议时长：5 秒】\n" +
    "以上是我的开题汇报，恳请各位老师批评指正！（若老师追问仿真拓扑/基线指标或参考文献，按下一页翻到 Backup 1 / Backup 2）"
  );
}

// ---------------------------------------------------------------- Backup 1：多跳仿真方案
function sBackupSim(p) {
  const s = content(p, "Backup 1——多跳仿真平台、对比方案与评价指标", "Backup 1", -1);
  box(s, p, 0.45, 1.12, 5.85, 5.45, "FFFFFF", "404040", 1.0, true);
  T(s, "多跳汇聚 TSN 仿真拓扑", 0.65, 1.18, 5, 0.4, { size: 16, bold: true, color: NAVY });
  const st = ["伺服工位\n$T_i = 1$ ms", "机械臂工位\n$T_i = 2$ ms", "导引 + 背景流\n$T_i = 4$ ms"];
  st.forEach((t, i) => {
    const y = 1.8 + i * 1.15;
    BT(s, p, t, 0.65, y, 1.7, 0.85, "F2F2F2", { size: 14, pad: 0.04 });
    arrow(s, p, 2.35, y + 0.42, 0.4, 0, "000000", 1.25, true);
    s.addShape(p.shapes.CAN, { x: 2.75, y: y + 0.15, w: 0.85, h: 0.55, fill: { color: "8FAADC" }, line: { color: "1F4E79", width: 1 } });
    T(s, "SW" + (i + 1), 2.75, y + 0.28, 0.85, 0.35, { size: 13, bold: true, align: "center" });
    seg(s, p, 3.6, y + 0.42, 0.35, 0, "000000", 1.25);
  });
  seg(s, p, 3.95, 2.22, 0, 2.3, "000000", 1.25);
  arrow(s, p, 3.95, 3.37, 0.35, 0, "000000", 1.25);
  s.addShape(p.shapes.CAN, { x: 4.3, y: 3.02, w: 1.1, h: 0.7, fill: { color: "F4B183" }, line: { color: RED, width: 1.25 } });
  T(s, "汇聚\nSW4", 4.3, 3.18, 1.1, 0.5, { size: 13, bold: true, align: "center" });
  arrow(s, p, 4.85, 3.72, 0, 0.45, "000000", 1.25, true);
  BT(s, p, "边缘服务器\nvPLC + AI", 4.15, 4.17, 1.4, 0.8, "E2EFDA", { size: 13.5, bold: true, pad: 0.03 });
  T(s, "4–6 台交换机 · 8–16 条回路\n纯 Python 自研（NumPy / SciPy / CVXPY）\n代码逐行可审查，按学校要求存档", 0.65, 5.25, 5.5, 1.2, { size: 15, color: "333333" });

  const H = (t) => ({ text: t, options: { bold: true, fontFace: CN_FONT, fontSize: 16, color: "FFFFFF", fill: { color: BLUE }, align: "center", valign: "middle" } });
  const C = (t, f = "FFFFFF", b = false) => ({ text: rt(t, { fontSize: 15, bold: b }), options: { fill: { color: f }, align: b ? "center" : "left", valign: "middle" } });
  s.addTable([
    [H("章节"), H("对比方案"), H("评价指标")],
    [C("第 3 章\n静态", "D9E1F2", true), C("串行三步；算网两维；通控两维；去掉补偿项"), C("可接入回路数\n资源利用率")],
    [C("第 4 章\n动态", "DEEBF7", true), C("只用静态配置；固定阈值触发 + EDF；串行补救"), C("精度违约率\n跟踪误差")],
    [C("第 5 章\n重构", "FFF2CC", true), C("存量全固定；全网重排；无裕度感知的随机局部调整"), C("新业务接入率\n老业务最大误差\n门控表改动率")],
  ], { x: 6.55, y: 1.12, w: 6.33, colW: [1.25, 3.08, 2.0], rowH: [0.55, 1.6, 1.6, 1.7], border: { type: "solid", pt: 1, color: "404040" } });

  s.addNotes(
    "【问答备查页 1：评委问仿真怎么搭、没真机怎么验证、最终指标是什么时翻到本页】\n" +
    "1. 拓扑与参数：网络侧参照 IEC/IEEE 60802（4–6 台交换机汇聚拓扑、8–16 条 1/2/4 ms 异构回路），控制侧引用 IEEE TIE/TII 公开真机辨识的直线伺服参数。\n" +
    "2. 纯 Python 自研微秒级离散事件 + 连续微分方程耦合仿真器，代码逐行可审查归档。\n" +
    "3. 右表给出三章各自的公平基线与最终评价指标。"
  );
}

// ---------------------------------------------------------------- Backup 2：参考文献
function sBackupRefs(p) {
  const s = content(p, "Backup 2——主要参考文献", "Backup 2", -1);
  const refs = [
    "[1] 工业互联网产业联盟. 新型工业网络体系架构蓝皮书（2025年）[R]. 2025.",
    "[2] 工业互联网产业联盟. 工业互联网面向应用的确定性技术总体框架蓝皮书[R]. 2023.",
    "[3] 张彤, 冯佳琦, 马延滢, 等. 时间敏感网络流量调度综述[J]. 计算机研究与发展, 2022, 59(4): 747-764.",
    "[4] 李宗辉, 杨思琪, 喻敬海, 等. 时间敏感网络中确定性传输技术综述[J]. 软件学报, 2022, 33(11): 4334-4355.",
    "[5] S. S. Craciunas, R. S. Oliver, M. Chmelík, et al. Scheduling Real-Time Communication in IEEE 802.1Qbv Time Sensitive Networks[C]. RTNS, 2016: 183-192.",
    "[6] F. Dürr, N. G. Nayak. No-Wait Packet Scheduling for IEEE Time-Sensitive Networks (TSN)[C]. RTNS, 2016: 203-212.",
    "[7] M. Barzegaran, P. Pop. Communication Scheduling for Control Performance in TSN-Based Fog Computing Platforms[J]. IEEE Access, 2021, 9: 50782-50797.",
    "[8] J. Jin, K. Yu, J. Kua, et al. Cloud-Fog Automation: Vision, Enabling Technologies, and Future Research Directions[J]. IEEE TII, 2024, 20(2): 1039-1054.",
    "[9] X. Wang, J. Zhang, C. Chen, et al. Trust-AoI-Aware Codesign of Scheduling and Control for Edge-Enabled IIoT Systems[J]. IEEE TII, 2024, 20(2): 2833-2842.",
    "[10] H. Lyu, A. Bengtsson, S. Nilsson, et al. Latency-Aware Control for Wireless Cloud-Fog Automation[J]. IEEE T-ASE, 2025, 22: 5400-5410.",
    "[11] K. J. Åström, B. Wittenmark. Computer-Controlled Systems: Theory and Design[M]. 3rd ed. Prentice Hall, 1997.",
    "[12] J. Korst, E. Aarts, J. K. Lenstra, et al. Periodic Multiprocessor Scheduling[C]. PARLE, LNCS 505, 1991: 166-178.",
    "[13] S. Boyd, N. Parikh, E. Chu, et al. Distributed Optimization and Statistical Learning via ADMM[J]. Found. Trends Mach. Learn., 2011, 3(1): 1-122.",
  ];
  s.addText(
    refs.map((r, i) => ({
      text: r,
      options: { fontFace: /^\[\d+\] [\u4e00-\u9fff]/.test(r) ? CN_FONT : MATH_FONT, fontSize: 14, breakLine: i < refs.length - 1 },
    })),
    { x: 0.6, y: 1.12, w: W - 1.2, h: 5.95, valign: "top", paraSpaceAfter: 5, margin: 0 }
  );

  s.addNotes(
    "【问答备查页 2：评委问关键参考文献来源时翻到本页】\n" +
    "• [5][6] TSN 802.1Qbv 与零等待调度奠基文献；\n" +
    "• [7] Barzegaran & Pop (IEEE Access 2021)：最贴近本文的控制驱动 TSN 雾调度对标；\n" +
    "• [11] Åström 经典教材：跨周期时延离散化推导来源；\n" +
    "• [12] Korst (1991)：周期窗口无冲突定理来源；\n" +
    "• [13] Boyd (2011)：共识 ADMM 理论来源。"
  );
}

async function main() {
  for (const f of [EMBLEM, WORDMARK]) {
    if (!fs.existsSync(f)) throw new Error("Missing required logo asset: " + f);
  }
  const p = new pptxgen();
  p.layout = "LAYOUT_WIDE";
  p.title = "工业应用确定性网算控调度研究 - 5分钟开题答辩";

  sCover(p);         // 1
  sToc(p);           // 2 (总目录)
  sBgAndPain(p);     // 3
  sStatus(p);        // 4
  sFrame(p);         // 5
  sP1Model(p);       // 6
  sP1Algo(p);        // 7
  sP2(p);            // 8
  sP3(p);            // 9
  sPreMerged(p);     // 10
  sInnovAndPlan(p);  // 11
  sEnd(p);           // 12
  sBackupSim(p);     // 13 (Backup 1)
  sBackupRefs(p);    // 14 (Backup 2)

  const out = process.argv[2] || "d:/毕业论文/figures/开题答辩PPT_工业应用确定性网算控调度研究_5分钟精简版.pptx";
  await p.writeFile({ fileName: out });
  console.log("saved", out);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
