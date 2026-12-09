// 开题答辩 PPT（v3）：参考学院往届答辩 PPT 风格——大图 + 大字 + 黄底红字要点 + 蓝色标题栏
const pptxgen = require("pptxgenjs");
const path = require("path");
const { rt, CN_FONT, MATH_FONT } = require("./rich_math");

const W = 13.333;
const BLUE = "1B4E9B";      // 标题栏深蓝
const BAND = "1E64B4";      // 目录页蓝带
const NAVY = "002060";
const RED = "C00000";
const YEL = "FFFF00";
const EMBLEM = path.join(__dirname, "media_ref", "emblem.png");
const WORDMARK = path.join(__dirname, "media_ref", "image1.jpeg");
const FIG = "d:/毕业论文/figures/ppt/";
const TOTAL = 21;

// ---------------------------------------------------------------- 基础绘图
const line = (color = "000000", width = 1.0, dash = false) => (dash ? { color, width, dashType: "dash" } : { color, width });

function box(s, p, x, y, w, h, fill = "FFFFFF", border = "000000", lw = 1.0, dash = false) {
  s.addShape(p.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: line(border, lw, dash) });
}
function T(s, str, x, y, w, h, o = {}) {
  s.addText(rt(str, { fontSize: o.size || 16, bold: !!o.bold, color: o.color || "000000", fontFace: o.font }), {
    x, y, w, h, align: o.align || "left", valign: o.valign || "middle", margin: o.margin !== undefined ? o.margin : 0,
    paraSpaceAfter: o.para || 0,
  });
}
function BT(s, p, str, x, y, w, h, fill, o = {}) { // 带框文字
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
function ylabel(s, p, str, x, y, w, h = 0.46, size = 17) { // 黄底红字（往届风格）
  box(s, p, x, y, w, h, YEL, YEL, 0.5);
  T(s, str, x, y, w, h, { size, bold: true, color: "FF0000", align: "center" });
}
function redline(s, str, y = 6.68, size = 19) {
  T(s, str, 0.4, y, W - 0.8, 0.52, { size, bold: true, color: RED, align: "center" });
}
function banner(s, p, str, y = 1.12, h = 0.62, size = 17) { // 蓝底白字+黄色关键词
  box(s, p, 0.45, y, W - 0.9, h, "4472C4", "4472C4", 0.5);
  s.addText(bannerRuns(str, size), { x: 0.65, y, w: W - 1.3, h, valign: "middle", margin: 0 });
}
function bannerRuns(str, size) { // 【】包裹的词标黄
  const runs = [];
  str.split(/(【[^】]+】)/g).forEach((part) => {
    if (!part) return;
    const hl = part.startsWith("【");
    const t = hl ? part.slice(1, -1) : part;
    runs.push(...rt(t, { fontSize: size, bold: true, color: hl ? YEL : "FFFFFF" }));
  });
  return runs;
}

// ---------------------------------------------------------------- 版式
function content(p, title, page) {
  const s = p.addSlide();
  s.background = { color: "FFFFFF" };
  s.addShape(p.shapes.RECTANGLE, { x: 0, y: 0, w: W, h: 0.92, fill: { color: BLUE }, line: { color: BLUE, width: 0.5 } });
  s.addShape(p.shapes.PARALLELOGRAM, { x: 11.95, y: 0, w: 1.8, h: 0.92, fill: { color: "FFFFFF" }, line: { color: "FFFFFF", width: 0.5 } });
  s.addImage({ path: EMBLEM, x: 12.3, y: 0.04, w: 0.84, h: 0.84 });
  T(s, title, 0.35, 0, 11.5, 0.92, { size: 26, bold: true, color: "FFFFFF" });
  s.addShape(p.shapes.RECTANGLE, { x: 0, y: 7.3, w: W, h: 0.2, fill: { color: BLUE }, line: { color: BLUE, width: 0.5 } });
  s.addText(String(page), { x: 12.3, y: 7.3, w: 0.8, h: 0.2, fontFace: MATH_FONT, fontSize: 10, color: "FFFFFF", align: "right", valign: "middle", margin: 0 });
  return s;
}

const SECTIONS = ["一、研究背景", "二、研究现状", "三、研究内容", "四、研究基础与计划"];
function divider(p, idx, page) {
  const s = p.addSlide();
  s.background = { color: "FFFFFF" };
  T(s, "目    录", 0, 0.3, W, 0.8, { size: 32, bold: true, color: "000000", align: "center" });
  s.addShape(p.shapes.RECTANGLE, { x: 0, y: 1.6, w: W, h: 4.3, fill: { color: BAND }, line: { color: BAND, width: 0.5 } });
  SECTIONS.forEach((t, i) => {
    T(s, t, 4.6, 1.95 + i * 0.92, 6, 0.8, { size: 34, bold: true, color: i === idx ? YEL : "FFFFFF" });
  });
  s.addImage({ path: WORDMARK, x: 10.75, y: 6.4, w: 2.18, h: 0.65 });
  s.addText(String(page), { x: 12.3, y: 7.1, w: 0.8, h: 0.25, fontFace: MATH_FONT, fontSize: 10, color: "808080", align: "right", margin: 0 });
  return s;
}

// ---------------------------------------------------------------- 1 封面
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
}

// ---------------------------------------------------------------- 3 背景：架构演进
function sArch(p) {
  const s = content(p, "研究背景——工业网络架构演进", 3);
  // 左：ISA-95 金字塔
  ylabel(s, p, "传统：ISA-95 金字塔分层", 0.7, 1.2, 5.2);
  const layers = [["企业层 ERP", 1.9, "F2F2F2"], ["制造执行 MES", 2.75, "EDEDED"], ["监控层 SCADA", 3.6, "E3E3E3"], ["控制层 专用 PLC", 4.45, "D9D9D9"], ["现场设备层", 5.3, "CFCFCF"]];
  layers.forEach(([t, w, c], i) => BT(s, p, t, 3.3 - w / 2, 1.95 + i * 0.72, w, 0.62, c, { size: 16, bold: i === 3 }));
  T(s, "专用硬件 · 封闭总线 · 算力无法共享", 0.6, 5.62, 5.4, 0.45, { size: 16, color: "595959", align: "center" });

  // 中：箭头
  arrow(s, p, 6.15, 3.7, 0.95, 0, "1F4E79", 3.0);
  T(s, "扁平化\n云边化", 6.05, 2.95, 1.15, 0.7, { size: 15, bold: true, color: "1F4E79", align: "center" });

  // 右：控网算一体化
  ylabel(s, p, "新型：控网算一体化架构", 7.45, 1.2, 5.2);
  box(s, p, 7.6, 1.95, 4.95, 1.25, "E2EFDA", "000000", 1.0);
  T(s, "边缘服务器（共享算力池）", 7.6, 1.98, 4.95, 0.36, { size: 15, bold: true, color: "1E5631", align: "center" });
  [["vPLC 1", 7.8], ["vPLC 2", 9.4], ["工业 AI", 11.0]].forEach(([t, x], i) => BT(s, p, t, x, 2.4, 1.35, 0.6, i === 2 ? "FCE4D6" : "FFFFFF", { size: 15, bold: true }));
  // TSN
  seg(s, p, 10.07, 3.2, 0, 0.45, "000000", 1.5);
  box(s, p, 7.6, 3.65, 4.95, 0.95, "DEEBF7", "000000", 1.0);
  T(s, "TSN 时间敏感网络", 7.6, 3.67, 4.95, 0.34, { size: 15, bold: true, color: NAVY, align: "center" });
  [8.2, 9.75, 11.3].forEach((x) => s.addShape(p.shapes.CAN, { x, y: 4.03, w: 0.75, h: 0.48, fill: { color: "8FAADC" }, line: { color: "1F4E79", width: 1 } }));
  seg(s, p, 8.95, 4.27, 0.8, 0, "1F4E79", 1.5); seg(s, p, 10.5, 4.27, 0.8, 0, "1F4E79", 1.5);
  // 现场设备
  [["伺服轴", 7.6], ["机械臂", 8.88], ["传感器", 10.16], ["AGV", 11.44]].forEach(([t, x]) => {
    seg(s, p, x + 0.555, 4.6, 0, 0.45, "000000", 1.2);
    BT(s, p, t, x, 5.05, 1.11, 0.55, "F2F2F2", { size: 15 });
  });
  // 维度标签
  [["算", 2.35, "548235"], ["网", 3.9, "2E75B6"], ["控", 5.1, "C55A11"]].forEach(([t, y, c]) => {
    s.addShape(p.shapes.OVAL, { x: 12.68, y, w: 0.5, h: 0.5, fill: { color: c }, line: { color: c, width: 0.5 } });
    T(s, t, 12.68, y, 0.5, 0.5, { size: 16, bold: true, color: "FFFFFF", align: "center" });
  });
  T(s, "控制上移 · 算力共享 · 网络融合", 7.45, 5.62, 5.2, 0.45, { size: 16, color: "595959", align: "center" });
  redline(s, "控制从专用 PLC 上移到共享边缘服务器 → 闭环性能由“网、算、控”共同决定");
}

// ---------------------------------------------------------------- 4 背景：应用确定性
function sAoD(p) {
  const s = content(p, "研究背景——从“传输确定性”到“应用确定性”", 4);
  ylabel(s, p, "蓝皮书（2025）：工业网络要提供面向应用的确定性", 3.0, 1.15, 7.33);
  const names = [["传感采样", "D9E1F2"], ["上行传输", "BDD7EE"], ["边缘计算", "FCE4D6"], ["下行传输", "BDD7EE"], ["执行动作", "D9E1F2"]];
  const x0 = 0.75, bw = 2.05, gap = 0.48, y = 2.55, bh = 0.9;
  names.forEach(([t, c], i) => {
    const x = x0 + i * (bw + gap);
    BT(s, p, t, x, y, bw, bh, c, { size: 18, bold: true, border: (i === 1 || i === 3) ? RED : "000000", lw: (i === 1 || i === 3) ? 2.25 : 1.0 });
    if (i < 4) arrow(s, p, x + bw, y + bh / 2, gap, 0, "000000", 2.0);
  });
  // 传统：只管网络段
  T(s, "传统：只保证这两段网络时延 ≤ 阈值", 2.2, 2.05, 7.0, 0.42, { size: 16, bold: true, color: RED, align: "center" });
  seg(s, p, x0 + 1 * (bw + gap) + bw / 2, 2.47, 0, 0.08, RED, 1.5);
  seg(s, p, x0 + 3 * (bw + gap) + bw / 2, 2.47, 0, 0.08, RED, 1.5);
  // 闭环回路
  const xl = x0 + bw / 2, xr = x0 + 4 * (bw + gap) + bw / 2, yb = 4.05;
  seg(s, p, xr, y + bh, 0, yb - y - bh, "000000", 1.5);
  seg(s, p, xl, yb, xr - xl, 0, "000000", 1.5);
  arrow(s, p, xl, yb, 0, -(yb - y - bh), "000000", 1.5);
  BT(s, p, "受控对象（伺服轴 / 机械臂）", 4.95, yb - 0.27, 3.45, 0.54, "FFFFFF", { size: 15 });
  // 应用确定性
  box(s, p, 0.6, 4.45, 12.13, 0.55, "E2EFDA", "1E5631", 1.5);
  T(s, "应用确定性：整条闭环的控制精度达标，而不只是某一段网络准时", 0.6, 4.45, 12.13, 0.55, { size: 18, bold: true, color: "1E5631", align: "center" });
  // 三个指标卡
  const cards = [["0.5 – 4 ms", "运动控制周期（IEC/IEEE 60802）"], ["3σ ≤ 20 μm", "精密伺服典型容差（σ 为误差标准差）"], ["网 + 算 + 控", "任一环节抖动都会传导到精度"]];
  cards.forEach(([big, small], i) => {
    const x = 0.6 + i * 4.11;
    box(s, p, x, 5.3, 3.91, 1.3, "F9F9F9", "8EA9DB", 1.0);
    T(s, big, x, 5.36, 3.91, 0.62, { size: 28, bold: true, color: BLUE, align: "center", font: MATH_FONT });
    T(s, small, x, 5.98, 3.91, 0.5, { size: 15, color: "333333", align: "center" });
  });
}

// ---------------------------------------------------------------- 5 研究需求
function sNeed(p) {
  const s = content(p, "研究需求——“先定控、再分算、后排网”的问题", 5);
  ylabel(s, p, "现有做法：三步串行，单向切分时延预算", 0.6, 1.15, 5.7);
  const steps = [
    "① 控制设计：按零时延定周期与控制增益\n    → 留给算网的总时延上限仅剩 $0.16$ ms",
    "② 算力分配：凭经验均分 CPU 配额",
    "③ TSN 排表：在剩余时延阈值内硬排，排不下就拒绝",
  ];
  steps.forEach((t, i) => {
    const y = 1.85 + i * 1.12;
    BT(s, p, t, 0.6, y, 5.7, 0.84, "FFFFFF", { size: 16, align: "left", pad: 0.2 });
    if (i < 2) arrow(s, p, 3.45, y + 0.84, 0, 0.28, "000000", 2.0);
  });
  ylabel(s, p, "带来的问题", 0.6, 5.3, 2.2, 0.42, 16);
  T(s, "• 可行域缩为小矩形（单回路占核多），能接入的回路少\n• 控制增益与实际时延失配，时延变小也会引发滑台振荡", 0.6, 5.75, 5.9, 0.85, { size: 15.5 });
  // 右：可行域图
  s.addImage({ path: FIG + "fig_feasible_region.png", x: 6.65, y: 1.12, w: 6.25, h: 4.47 });
  T(s, "可行域对比（$T = 1$ ms 伺服回路，控制增益决定上限高度）", 6.65, 5.6, 6.25, 0.4, { size: 13.5, color: "595959", align: "center" });
  redline(s, "联合调度：同一模型同步决定控制周期、反馈增益、算力配额与门控时隙，可容忍时延约扩大 6 倍", 6.62, 16.5);
}

// ---------------------------------------------------------------- 7 研究现状
function sStatus(p) {
  const s = content(p, "研究现状", 7);
  banner(s, p, "四类相关工作：【TSN 流量调度】、【算网联合排表】、【网络化控制】、【通控协同设计】");
  const H = (t) => ({ text: t, options: { bold: true, fontFace: CN_FONT, fontSize: 16, color: "000000", fill: { color: "D9E1F2" }, align: "center", valign: "middle" } });
  const C = (t, o = {}) => ({ text: rt(t, { fontSize: 15, bold: !!o.bold, color: o.color || "000000" }), options: { fill: { color: o.fill || "FFFFFF" }, align: o.align || "center", valign: "middle" } });
  const ok = (f) => C("✓", { color: "1E5631", bold: true, fill: f }), no = (f) => C("✗", { color: RED, bold: true, fill: f }), half = (f) => C("部分", { color: "7F6000", fill: f });
  const rows = [
    [H("研究方向"), H("代表工作"), H("网"), H("算"), H("控"), H("动态 / 重构"), H("主要不足")],
    [C("TSN 流量调度", { bold: true }), C("Craciunas'16，Dürr'16"), ok(), no(), no(), half(), C("控制被当作固定时延门限", { color: RED })],
    [C("算网联合排表", { bold: true }), C("Barzegaran'21，Jin'24"), ok(), ok(), no(), no(), C("控制增益不随实际时延调整", { color: RED })],
    [C("网络化控制", { bold: true }), C("Lyu'25，Zhang'20"), no(), no(), ok(), half(), C("时延被当作外部干扰", { color: RED })],
    [C("通控协同设计", { bold: true }), C("Wang'24，Lu'23"), ok(), no(), ok(), no(), C("忽略边缘计算耗时", { color: RED })],
    [C("本文", { bold: true, fill: "E2EFDA", color: "1E5631" }), C("—", { fill: "E2EFDA" }), ok("E2EFDA"), ok("E2EFDA"), ok("E2EFDA"), ok("E2EFDA"), C("三维联合 + 全生命周期", { bold: true, color: "1E5631", fill: "E2EFDA" })],
  ];
  s.addTable(rows, { x: 0.45, y: 2.0, w: W - 0.9, colW: [2.1, 2.75, 0.85, 0.85, 0.85, 1.6, 3.433], rowH: 0.62, border: { type: "solid", pt: 1, color: "404040" } });
  redline(s, "不足与挑战：缺少把网、算、控放进同一模型联合优化的方法，且多只考虑静态部署", 6.05);
}

// ---------------------------------------------------------------- 9 总体框架
function sFrame(p) {
  const s = content(p, "研究内容——总体框架", 9);
  BT(s, p, "工业应用确定性网算控调度研究", 3.2, 1.12, 6.93, 0.6, "F2F2F2", { size: 20, bold: true });
  const xs = [0.5, 4.79, 9.08], cw = 3.75, cx = xs.map((x) => x + cw / 2);
  seg(s, p, W / 2, 1.72, 0, 0.18, "000000", 1.5);
  seg(s, p, cx[0], 1.9, cx[2] - cx[0], 0, "000000", 1.5);
  cx.forEach((x) => arrow(s, p, x, 1.9, 0, 0.22, "000000", 1.5));
  const cols = [
    ["研究点一（第 3 章）", "静态联合调度", "D9E1F2", "新业务投产：怎样一次性定好\n控制周期、增益、算力与门控时隙？", "耦合模型 + 共识 ADMM"],
    ["研究点二（第 4 章）", "动态联合调度", "DEEBF7", "运行中：AI 抢算力、突发流\n挤带宽，精度怎么保住？", "李雅普诺夫约束 + 单步 SOCP"],
    ["研究点三（第 5 章）", "增量重构调度", "FFF2CC", "换型加设备、链路故障：\n怎么改配置不影响老业务？", "安全偏移半径 + 增量 MISOCP"],
  ];
  cols.forEach(([a, b, c, q, m], i) => {
    const x = xs[i];
    box(s, p, x, 2.12, cw, 3.25, "FFFFFF", "404040", 1.0, true);
    box(s, p, x + 0.15, 2.25, cw - 0.3, 0.86, c, "000000", 1.0);
    T(s, a + "\n" + b, x + 0.15, 2.25, cw - 0.3, 0.86, { size: 17, bold: true, color: NAVY, align: "center" });
    BT(s, p, q, x + 0.15, 3.24, cw - 0.3, 1.1, "FFFFFF", { size: 15.5 });
    BT(s, p, m, x + 0.15, 4.47, cw - 0.3, 0.72, "E2EFDA", { size: 16, bold: true, color: "1E5631" });
  });
  arrow(s, p, 4.27, 3.6, 0.5, 0, BLUE, 2.0);
  T(s, "$P_i^*$", 4.25, 3.15, 0.55, 0.4, { size: 16, bold: true, color: BLUE, align: "center" });
  arrow(s, p, 8.56, 3.45, 0.5, 0, BLUE, 2.0);
  arrow(s, p, 9.06, 3.95, -0.5, 0, "C55A11", 2.0);
  T(s, "$V_i$", 8.54, 3.0, 0.55, 0.4, { size: 15.5, bold: true, color: BLUE, align: "center" });
  T(s, "$P_i^{new}$", 8.50, 4.02, 0.64, 0.38, { size: 13.5, bold: true, color: "C55A11", align: "center" });
  // 生命周期
  const stg = [["投产部署", "8EA9DB"], ["常态运行", "9DC3E6"], ["换型 / 故障", "F4B183"], ["恢复运行", "9DC3E6"]];
  stg.forEach(([t, c], i) => {
    s.addText(rt(t, { fontSize: 18, bold: true, color: "000000" }), { shape: p.shapes.CHEVRON, x: 0.52 + i * 3.04, y: 5.6, w: 3.18, h: 0.72, fill: { color: c }, line: { color: c, width: 0.5 }, align: "center", valign: "middle", margin: 0 });
  });
  T(s, "跨章衔接：以点一输出的李雅普诺夫矩阵 $P_i^*$ 作为统一评价指标，实时度量偏差 $V_i$，重构后刷新为 $P_i^{new}$", 0.4, 6.55, W - 0.8, 0.5, { size: 16, bold: true, color: RED, align: "center" });
}

// ---------------------------------------------------------------- 10 研究点一 建模
function sP1Model(p) {
  const s = content(p, "研究内容 1——面向 TSN 的网算控静态联合调度", 10);
  banner(s, p, "核心思路：TSN 门控把闭环时延【固定为已知常数】 → 控制增益【按该时延整定】 → 网、算、控【同一模型联合求解】", 1.08, 0.56, 16.2);
  box(s, p, 0.45, 1.76, W - 0.9, 2.26, "FFFFFF", "404040", 1.0, true);
  T(s, "单周期时序因果链", 0.65, 1.80, 3.6, 0.34, { size: 15.5, bold: true, color: NAVY });
  const segs = [["采样", 0.9, "D9E1F2"], ["上行门控", 1.6, "BDD7EE"], ["边缘计算 $c_i / f_i$", 2.2, "FCE4D6"], ["门控等待", 1.3, "FFF2CC"], ["下行门控", 1.6, "BDD7EE"]];
  let x = 0.85; const yb = 2.40;
  segs.forEach(([t, w, c], i) => { BT(s, p, t, x, yb, w, 0.54, c, { size: 14.5, bold: true, dash: i === 3, pad: 0.04 }); x += w; });
  const xT = x;
  seg(s, p, xT, 2.24, 0, 1.62, RED, 1.0, true);
  arrow(s, p, 0.6, 3.02, 12.0, 0, "000000", 1.5);
  arrow(s, p, 0.85, 2.27, xT - 0.85, 0, RED, 1.25, true);
  T(s, "闭环时延 $τ_i$（由门控消抖固定，部署时精确已知）", 2.4, 1.90, 5.9, 0.32, { size: 13.5, bold: true, color: RED, align: "center" });
  BT(s, p, "执行器保持上一拍指令 $u_i(k-1)$", 0.85, 3.13, xT - 0.85, 0.72, "EDEDED", { size: 14.5 });
  BT(s, p, "新指令（时延补偿）\n$u_i(k) = -K_{x,i} x_i(k) - K_{u,i} u_i(k-1)$", xT, 3.13, 12.4 - xT, 0.72, "E2EFDA", { size: 13.5, bold: true, color: "1E5631", pad: 0.04 });

  // 下半部：核心建模公式双卡片
  box(s, p, 0.45, 4.16, 6.08, 2.30, "FFFFFF", "404040", 1.1);
  box(s, p, 0.45, 4.16, 6.08, 0.40, "D9E1F2", "404040", 1.1);
  T(s, "三维耦合闭环动力学与约束（控维）", 0.45, 4.16, 6.08, 0.40, { size: 16, bold: true, color: NAVY, align: "center" });
  s.addImage({ path: FIG + "eq_p1_ctrl.png", x: 0.51, y: 4.60, w: 5.95, h: 1.82 });

  box(s, p, 6.80, 4.16, 6.08, 2.30, "FFFFFF", "404040", 1.1);
  box(s, p, 6.80, 4.16, 6.08, 0.40, "FFF2CC", "404040", 1.1);
  T(s, "静态联合调度模型（控 × 算 × 网）", 6.80, 4.16, 6.08, 0.40, { size: 16, bold: true, color: NAVY, align: "center" });
  s.addImage({ path: FIG + "eq_p1_opt.png", x: 6.86, y: 4.60, w: 5.95, h: 1.82 });

  redline(s, "上一拍补偿项本地已知、零通信开销：同等精度下可容忍时延 0.75 → 0.98 ms", 6.62, 18);
}

// ---------------------------------------------------------------- 11 研究点一 算法
function sP1Algo(p) {
  const s = content(p, "研究内容 1——共识 ADMM 联合求解算法", 11);
  box(s, p, 0.45, 1.15, 6.32, 5.32, "FFFFFF", "404040", 1.0, true);
  T(s, "对齐 IEEE 802.1Qcc 的 CUC / CNC 集中式架构", 0.62, 1.20, 6.0, 0.40, { size: 15.5, bold: true, color: NAVY });
  BT(s, p, "CUC 控制侧\n\n查控制价值曲面\n选周期与时延", 0.60, 1.82, 1.66, 2.55, "D9E1F2", { size: 14.5, bold: true, pad: 0.04 });
  BT(s, p, "共识协调\n\n时延乘子 $λ_i$\n周期乘子 $μ_i$", 2.82, 1.82, 1.56, 2.55, "FFF2CC", { size: 14.5, bold: true, pad: 0.04 });
  BT(s, p, "CNC 网络侧\n\n联合排算力\n与门控表", 4.94, 1.82, 1.66, 2.55, "D9E1F2", { size: 14.5, bold: true, pad: 0.04 });
  arrow(s, p, 2.26, 2.58, 0.56, 0, BLUE, 2.0); arrow(s, p, 2.82, 3.68, -0.56, 0, RED, 2.0);
  arrow(s, p, 4.94, 2.58, -0.56, 0, BLUE, 2.0); arrow(s, p, 4.38, 3.68, 0.56, 0, RED, 2.0);
  T(s, "期望", 2.28, 2.18, 0.52, 0.34, { size: 12.5, color: BLUE, align: "center" });
  T(s, "乘子", 2.28, 3.74, 0.52, 0.34, { size: 12.5, color: RED, align: "center" });
  T(s, "实际", 4.40, 2.18, 0.52, 0.34, { size: 12.5, color: BLUE, align: "center" });
  T(s, "乘子", 4.40, 3.74, 0.52, 0.34, { size: 12.5, color: RED, align: "center" });
  arrow(s, p, 3.60, 4.37, 0, 0.43, "000000", 2.0);
  BT(s, p, "收敛输出：$T_i^*$、$K_i^*$、$f_i^*$、GCL 门控表、$P_i^*$", 0.60, 4.82, 6.00, 0.72, "E2EFDA", { size: 15, bold: true, color: "1E5631" });
  T(s, "交替迭代：两侧求解 → 交换期望/实际 → 更新乘子 → 直至一致", 0.60, 5.72, 6.00, 0.52, { size: 13.8, color: "595959", align: "center" });

  // 右侧：共识 ADMM 核心公式框
  ylabel(s, p, "共识 ADMM 增广拉格朗日与三步交替迭代", 7.02, 1.15, 5.86, 0.46, 16.5);
  box(s, p, 7.02, 1.74, 5.86, 4.73, "FFFFFF", RED, 1.25, true);
  s.addImage({ path: FIG + "eq_p1_admm.png", x: 7.12, y: 1.88, w: 5.65, h: 4.45 });

  redline(s, "三维变量共嵌统一模型，通过共识 ADMM 对偶乘子双向协调，而非单向切分预算", 6.62, 18);
}

// ---------------------------------------------------------------- 12 研究点二
function sP2(p) {
  const s = content(p, "研究内容 2——随机扰动下网算控动态联合调度", 12);
  ylabel(s, p, "运行期三类扰动", 0.50, 1.10, 5.95, 0.42, 16.5);
  const ds = ["混部 AI 抢占算力：可用算力 $F_{avail}(k)$ ↓", "突发流量挤占带宽：可用带宽 $B_{avail}(k)$ ↓", "负载突变冲击：跟踪误差 $e_i(k)$ ↑"];
  ds.forEach((t, i) => {
    const y = 1.62 + i * 0.78;
    BT(s, p, t, 0.50, y, 3.72, 0.66, "FCE4D6", { size: 14, border: RED, pad: 0.04 });
    arrow(s, p, 4.22, y + 0.33, 0.51, 0, RED, 1.8);
  });
  BT(s, p, "运行中的\n多条控制回路\n\n精度可能越界", 4.73, 1.62, 1.72, 2.22, "FFFFFF", { size: 15, bold: true });

  ylabel(s, p, "本文：每个周期在线跨维互济", 6.83, 1.10, 6.05, 0.42, 16.5);
  BT(s, p, "平稳回路\n（度量 $V_i$ 低）", 6.83, 1.74, 1.80, 1.15, "E2EFDA", { size: 14.5, bold: true });
  BT(s, p, "空出的\n算力 / 带宽", 8.96, 1.74, 1.80, 1.15, "FFF2CC", { size: 14.5, bold: true });
  BT(s, p, "受扰回路\n（度量 $V_i$ 高）", 11.08, 1.74, 1.80, 1.15, "FCE4D6", { size: 14.5, bold: true });
  arrow(s, p, 8.63, 2.31, 0.33, 0, "000000", 2.0); arrow(s, p, 10.76, 2.31, 0.32, 0, "000000", 2.0);
  T(s, "暂停发送 $γ_i = 0$\n让出资源", 6.75, 3.00, 1.96, 0.72, { size: 14, bold: true, color: "1E5631", align: "center" });
  T(s, "倾斜分配 $α_i$、$β_i$\n拉回误差", 11.00, 3.00, 1.96, 0.72, { size: 14, bold: true, color: RED, align: "center" });

  // 下半部：动态建模与凸化求解双公式卡
  box(s, p, 0.50, 4.18, 6.05, 2.16, "FFFFFF", "404040", 1.1);
  box(s, p, 0.50, 4.18, 6.05, 0.38, "DEEBF7", "404040", 1.1);
  T(s, "基于李雅普诺夫矩阵的一步 CLF 动态调度模型", 0.50, 4.18, 6.05, 0.38, { size: 15.5, bold: true, color: NAVY, align: "center" });
  s.addImage({ path: FIG + "eq_p2_clf.png", x: 0.55, y: 4.60, w: 5.95, h: 1.68 });

  box(s, p, 6.83, 4.18, 6.05, 2.16, "FFFFFF", "404040", 1.1);
  box(s, p, 6.83, 4.18, 6.05, 0.38, "D9E1F2", "404040", 1.1);
  T(s, "有效变量凸化与单步 SOCP 毫秒级求解", 6.83, 4.18, 6.05, 0.38, { size: 15.5, bold: true, color: NAVY, align: "center" });
  s.addImage({ path: FIG + "eq_p2_socp.png", x: 6.88, y: 4.60, w: 5.95, h: 1.68 });

  redline(s, "触发、算力、带宽在同一个优化模型里同步决定，而不是各自独立设阈值", 6.56, 18);
}

// ---------------------------------------------------------------- 13 研究点三
function sP3(p) {
  const s = content(p, "研究内容 3——业务与拓扑变更下网算控增量重构调度", 13);
  ylabel(s, p, "痛点：新增设备 / 链路故障时怎么改配置？", 0.50, 1.15, 6.20, 0.44, 16.5);
  const rows = [
    ["存量全固定", "F2F2F2", [["老流 1", 1.15, "BFBFBF"], ["", 0.30, null], ["老流 2", 1.15, "BFBFBF"], ["", 0.30, null], ["新流放不下", 1.45, "R"]], "碎片太小，新业务接不进 ✗", "595959"],
    ["全部重排", "FCE4D6", [["新流", 1.15, "BDD7EE"], ["老流 1 被挪", 1.55, "F8CBAD"], ["老流 2 被挪", 1.55, "F8CBAD"]], "老业务相位跳变，产线振荡 ✗", RED],
    ["本文", "E2EFDA", [["老流 1 锁定", 1.45, "BFBFBF"], ["老流 2 微移", 1.45, "FFF2CC"], ["新流接入", 1.35, "BDD7EE"]], "高危回路不动，只微调裕度大的 ✓", "1E5631"],
  ];
  rows.forEach(([lab, lc, slots, note, nc], i) => {
    const y = 1.82 + i * 1.45;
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
  T(s, "（时间轴上的一个门控周期）", 1.95, 6.14, 4.75, 0.28, { size: 12.5, color: "808080", align: "center" });

  ylabel(s, p, "本文方法：控制裕度感知的增量重构建模与求解", 6.93, 1.15, 5.95, 0.44, 16.5);

  box(s, p, 6.93, 1.76, 5.95, 2.02, "FFFFFF", "404040", 1.1);
  box(s, p, 6.93, 1.76, 5.95, 0.38, "DEEBF7", "404040", 1.1);
  T(s, "① 实时李雅普诺夫值决定安全时延偏移半径", 6.93, 1.76, 5.95, 0.38, { size: 15.5, bold: true, color: NAVY, align: "center" });
  s.addImage({ path: FIG + "eq_p3_safe.png", x: 6.98, y: 2.18, w: 5.85, h: 1.55 });

  arrow(s, p, 9.90, 3.80, 0, 0.32, "000000", 2.0);

  box(s, p, 6.93, 4.14, 5.95, 2.02, "FFFFFF", "404040", 1.1);
  box(s, p, 6.93, 4.14, 5.95, 0.38, "FFF2CC", "404040", 1.1);
  T(s, "② 最小扰动增量重构模型与无扰增益切换", 6.93, 4.14, 5.95, 0.38, { size: 15.5, bold: true, color: NAVY, align: "center" });
  s.addImage({ path: FIG + "eq_p3_opt.png", x: 6.98, y: 4.56, w: 5.85, h: 1.55 });

  redline(s, "不停产完成重配置：老业务零超差、新业务能接入；底层模型与代码复用研究点一", 6.60, 18);
}

// ---------------------------------------------------------------- 15 前期进展
function sPre1(p) {
  const s = content(p, "前期进展——研究点一模型验证与预实验", 15);
  s.addImage({ path: FIG + "fig_value_c.png", x: 0.5, y: 1.1, w: 5.05, h: 5.23 });
  ylabel(s, p, "数值验证（脚本可复现）", 6.0, 1.15, 6.85);
  const v = [["$1.4×10^{-13}$", "离散模型 vs 连续仿真的最大误差"], ["2 万组，0 例不符", "Korst 无冲突条件 vs 暴力枚举"], ["≤ 1.68%", "SDP 增益 vs 直接搜索的次优间隙"]];
  v.forEach(([b, d], i) => {
    const y = 1.8 + i * 0.92;
    T(s, b, 6.0, y, 3.4, 0.8, { size: 22, bold: true, color: BLUE, align: "center" });
    T(s, d, 9.4, y, 3.45, 0.8, { size: 15 });
    seg(s, p, 6.0, y + 0.86, 6.85, 0, "BFBFBF", 0.75, true);
  });
  ylabel(s, p, "预实验结论（$T_i = 1$ ms，精度要求不变）", 6.0, 4.7, 6.85);
  T(s, "可容忍时延：串行 0.16 ms → 本文 0.98 ms", 6.0, 5.25, 6.85, 0.55, { size: 20, bold: true, color: RED, align: "center" });
  T(s, "注：目前为单回路结果，多回路、多跳 TSN 对比在下一步仿真中验证", 6.0, 5.85, 6.85, 0.5, { size: 13.5, color: "808080", align: "center" });
  redline(s, "联合整定使同一回路可容忍的时延扩大约 6 倍，为算力与网络排表释放空间", 6.62, 18);
}

function sPre2(p) {
  const s = content(p, "前期进展——为什么必须依靠确定性 TSN", 16);
  s.addImage({ path: FIG + "fig_value_b.png", x: 0.5, y: 1.08, w: 5.3, h: 5.3 });
  const pts = [["关键机理现象", "按某个时延整定的固定增益，时延“变小”时同样会失稳（过补偿）"], ["原因", "增益与真实时延不匹配，无论偏大还是偏小都会让精度恶化"], ["启示", "必须由 TSN 把时延精确固定，再按该时延整定增益 → 网与控必须联合"]];
  pts.forEach(([h, t], i) => {
    const y = 1.25 + i * 1.7;
    ylabel(s, p, h, 6.3, y, 3.0, 0.46, 17);
    T(s, t, 6.3, y + 0.55, 6.55, 0.95, { size: 18 });
  });
  redline(s, "不是“网络越快越好”，而是“时延确定 + 增益匹配”", 6.62, 19);
}

// ---------------------------------------------------------------- 17 仿真方案
function sSim(p) {
  const s = content(p, "研究计划——仿真平台与对比方案", 17);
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
}

// ---------------------------------------------------------------- 18 章节安排
function sChapters(p) {
  const s = content(p, "研究计划——论文章节安排", 18);
  BT(s, p, "第 1 章  绪论", 0.8, 1.3, 3.6, 0.75, "F2F2F2", { size: 18, bold: true });
  arrow(s, p, 4.4, 1.675, 0.6, 0, "000000", 2.0);
  BT(s, p, "第 2 章  网算控耦合机理与基础模型", 5.0, 1.3, 7.5, 0.75, "F2F2F2", { size: 18, bold: true });
  seg(s, p, 8.75, 2.05, 0, 0.3, "000000", 1.5);
  const xs = [0.8, 4.77, 8.74], w = 3.76;
  seg(s, p, xs[0] + w / 2, 2.35, xs[2] - xs[0], 0, "000000", 1.5);
  const ch = [["第 3 章", "面向 TSN 的网算控\n静态联合调度", "部署期（研究点一）", "D9E1F2"], ["第 4 章", "随机扰动下网算控\n动态联合调度", "运行期（研究点二）", "DEEBF7"], ["第 5 章", "业务与拓扑变更下\n网算控增量重构调度", "变更期（研究点三）", "FFF2CC"]];
  ch.forEach(([a, b, c, f], i) => {
    const x = xs[i];
    arrow(s, p, x + w / 2, 2.35, 0, 0.3, "000000", 1.5);
    box(s, p, x, 2.65, w, 2.1, f, "000000", 1.0);
    T(s, a, x, 2.72, w, 0.5, { size: 20, bold: true, color: NAVY, align: "center" });
    T(s, b, x, 3.22, w, 0.95, { size: 18, bold: true, align: "center" });
    T(s, c, x, 4.2, w, 0.45, { size: 15, color: "595959", align: "center" });
    arrow(s, p, x + w / 2, 4.75, 0, 0.45, "000000", 1.5);
  });
  seg(s, p, xs[0] + w / 2, 5.2, xs[2] - xs[0], 0, "000000", 1.5);
  arrow(s, p, W / 2, 5.2, 0, 0.3, "000000", 1.5);
  BT(s, p, "第 6 章  总结与展望", 3.9, 5.5, 5.53, 0.75, "F2F2F2", { size: 18, bold: true });
  redline(s, "三章对应系统全生命周期的三个阶段，层层递进、模型与代码前后复用", 6.5, 18);
}

// ---------------------------------------------------------------- 19 进度
function sGantt(p) {
  const s = content(p, "研究计划——进度安排", 19);
  const cols = ["2026.09–12", "2027.01–03", "2027.04–06", "2027.07–09", "2027.10–12", "2028.01–03", "2028.04–05"];
  const x0 = 4.0, cw = 1.25, y0 = 1.2, rh = 0.62;
  cols.forEach((c, i) => BT(s, p, c, x0 + i * cw, y0, cw, 0.5, "D9E1F2", { size: 13, bold: true, pad: 0.02, font: MATH_FONT }));
  const tasks = [
    ["文献调研、研究点一建模与验证", 0, 1, "70AD47", "已完成"],
    ["研究点一多跳仿真 + 小论文投稿", 1, 1, "4472C4"],
    ["研究点二推导与仿真", 2, 1, "4472C4"],
    ["研究点三推导与仿真", 3, 1, "4472C4"],
    ["代码逐行自查、注释与存档", 3, 2, "A5A5A5"],
    ["学位论文撰写、修改与答辩", 4, 3, "ED7D31"],
  ];
  tasks.forEach(([t, st, len, c, tag], i) => {
    const y = y0 + 0.6 + i * rh;
    box(s, p, 0.5, y, x0 - 0.5 + cols.length * cw, rh, i % 2 ? "FFFFFF" : "F7F7F7", "D9D9D9", 0.5);
    T(s, t, 0.6, y, x0 - 0.7, rh, { size: 15 });
    box(s, p, x0 + st * cw + 0.06, y + 0.14, len * cw - 0.12, rh - 0.28, c, c, 0.5);
    if (tag) T(s, tag, x0 + st * cw, y + 0.14, len * cw, rh - 0.28, { size: 13, bold: true, color: "FFFFFF", align: "center" });
  });
  seg(s, p, x0 + cw, y0, 0, 0.6 + tasks.length * rh, RED, 1.75, true);
  T(s, "当前", x0 + cw - 0.4, y0 + 0.6 + tasks.length * rh + 0.02, 0.8, 0.32, { size: 13, bold: true, color: RED, align: "center" });
  ylabel(s, p, "预期成果", 0.5, 5.75, 2.0, 0.46, 17);
  T(s, "学术论文 1 篇（研究点一）  ·  硕士学位论文 1 篇  ·  可公开存档的仿真代码 1 套", 2.7, 5.73, 10.2, 0.5, { size: 18, bold: true });
}

// ---------------------------------------------------------------- 20 参考文献
function sRefs(p) {
  const s = content(p, "主要参考文献", 20);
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
  s.addText(refs.map((r, i) => ({ text: r, options: { fontFace: /^\[\d+\] [\u4e00-\u9fff]/.test(r) ? CN_FONT : MATH_FONT, fontSize: 14, breakLine: i < refs.length - 1 } })),
    { x: 0.6, y: 1.15, w: W - 1.2, h: 6.0, valign: "top", paraSpaceAfter: 5, margin: 0 });
}

// ---------------------------------------------------------------- 21 结束
function sEnd(p) {
  const s = p.addSlide();
  s.background = { color: "FFFFFF" };
  s.addImage({ path: WORDMARK, x: 10.75, y: 0.2, w: 2.18, h: 0.65 });
  T(s, "请各位老师批评指正！", 0.5, 2.6, W - 1, 1.4, { size: 54, bold: true, color: BLUE, align: "center" });
  T(s, "工业应用确定性网算控调度研究", 0.5, 4.2, W - 1, 0.6, { size: 22, color: "595959", align: "center" });
  s.addShape(p.shapes.RECTANGLE, { x: 0, y: 7.3, w: W, h: 0.2, fill: { color: BLUE }, line: { color: BLUE, width: 0.5 } });
}

async function main() {
  const p = new pptxgen();
  p.layout = "LAYOUT_WIDE";
  p.title = "工业应用确定性网算控调度研究 - 开题答辩";
  sCover(p);                 // 1
  divider(p, 0, 2);          // 2
  sArch(p);                  // 3
  sAoD(p);                   // 4
  sNeed(p);                  // 5
  divider(p, 1, 6);          // 6
  sStatus(p);                // 7
  divider(p, 2, 8);          // 8
  sFrame(p);                 // 9
  sP1Model(p);               // 10
  sP1Algo(p);                // 11
  sP2(p);                    // 12
  sP3(p);                    // 13
  divider(p, 3, 14);         // 14
  sPre1(p);                  // 15
  sPre2(p);                  // 16
  sSim(p);                   // 17
  sChapters(p);              // 18
  sGantt(p);                 // 19
  sRefs(p);                  // 20
  sEnd(p);                   // 21
  const targets = [
    "d:/毕业论文/figures/开题答辩PPT_工业应用确定性网算控调度研究.pptx",
    "d:/毕业论文/figures/开题答辩PPT_工业应用确定性网算控调度研究_v2.pptx",
    "d:/毕业论文/figures/开题答辩PPT_工业应用确定性网算控调度研究_v3.pptx",
  ];
  for (const out of targets) {
    try {
      await p.writeFile({ fileName: out });
      console.log("saved", out);
    } catch (err) {
      console.log("locked/skipped", out, err.code);
    }
  }
}
main().catch((e) => { console.error(e); process.exit(1); });
