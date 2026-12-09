const pptxgen = require("pptxgenjs");
const { rt, CN_FONT, MATH_FONT } = require("./rich_math");

const solidLine = (color = "000000", width = 1.0) => ({ color, width });
const dashLine = (color = "333333", width = 1.0) => ({ color, width, dashType: "dash" });
const fillCol = (color = "FFFFFF") => ({ color });

function addBox(slide, pres, x, y, w, h, fillHex = "FFFFFF", borderHex = "000000", borderW = 1.0, dashed = false) {
  slide.addShape(pres.shapes.RECTANGLE, {
    x, y, w, h,
    fill: fillCol(fillHex),
    line: dashed ? dashLine(borderHex, borderW) : solidLine(borderHex, borderW),
  });
}

function addArrowH(slide, pres, x, y, w, color = "000000", width = 1.15, reverse = false, both = false) {
  const lineOpts = { color, width };
  if (both) {
    lineOpts.beginArrowType = "triangle";
    lineOpts.endArrowType = "triangle";
  } else if (reverse) {
    lineOpts.beginArrowType = "triangle";
  } else {
    lineOpts.endArrowType = "triangle";
  }
  slide.addShape(pres.shapes.LINE, { x, y, w, h: 0, line: lineOpts });
}

function addArrowV(slide, pres, x, y, h, color = "000000", width = 1.15, up = false, both = false) {
  const lineOpts = { color, width };
  if (both) {
    lineOpts.beginArrowType = "triangle";
    lineOpts.endArrowType = "triangle";
  } else if (up) {
    lineOpts.beginArrowType = "triangle";
  } else {
    lineOpts.endArrowType = "triangle";
  }
  slide.addShape(pres.shapes.LINE, { x, y, w: 0, h, line: lineOpts });
}

function addSegH(slide, pres, x, y, w, color = "000000", width = 1.15, dashed = false) {
  slide.addShape(pres.shapes.LINE, {
    x, y, w, h: 0,
    line: dashed ? dashLine(color, width) : solidLine(color, width),
  });
}

function addSegV(slide, pres, x, y, h, color = "000000", width = 1.15, dashed = false) {
  slide.addShape(pres.shapes.LINE, {
    x, y, w: 0, h,
    line: dashed ? dashLine(color, width) : solidLine(color, width),
  });
}

function addCircleNum(slide, pres, cx, cy, numStr, fillHex = "FFFFFF", textCol = "000000", r = 0.23) {
  slide.addShape(pres.shapes.OVAL, {
    x: cx - r / 2, y: cy - r / 2, w: r, h: r,
    fill: fillCol(fillHex),
    line: solidLine("000000", 1.0),
  });
  slide.addText(numStr, {
    x: cx - r / 2, y: cy - r / 2, w: r, h: r,
    fontFace: MATH_FONT, fontSize: 10.5, bold: true, color: textCol,
    align: "center", valign: "middle", margin: 0,
  });
}

function joinRuns(...arrs) {
  return arrs.flat();
}

// ============================================================================
// A4-Native Compact Vector Canvas: 8.6 in × 6.4 in (content 8.10 in wide)
// Inserted into A4 Word table at 15.4 cm (6.06 in) -> 0.75x scale!
// Canvas 10.5–13 pt fonts render at 8.0–9.8 pt (小五~五号) on A4 paper!
// ============================================================================

// ============================================================================
// SLIDE 1: 论文主要研究内容与工业网算控系统全生命周期映射框架 (图 1-2 / 图 2-1)
// ============================================================================
function buildSlide1_OverallFramework(pres) {
  const slide = pres.addSlide();
  slide.background = { color: "FFFFFF" };

  // Top Spine Box (y: 0.12..0.58)
  addBox(slide, pres, 0.25, 0.12, 8.10, 0.46, "F2F2F2", "000000", 1.2, false);
  slide.addText(joinRuns(
    rt("工业应用确定性网算控调度研究", { fontSize: 12.6, bold: true }),
    rt("  |  单段传输确定性 → 端到端应用确定性（AoD）", { fontSize: 10.8, color: "1F1F1F" })
  ), { x: 0.35, y: 0.12, w: 7.90, h: 0.46, align: "center", valign: "middle", margin: 0 });

  // Orthogonal bus from Top Spine to 3 Chapter Dashed Partitions
  const colW = 2.52;
  const x1 = 0.25, x2 = 3.04, x3 = 5.83;
  const c1x = x1 + colW / 2; // 1.51
  const c2x = x2 + colW / 2; // 4.30
  const c3x = x3 + colW / 2; // 7.09

  addSegV(slide, pres, c2x, 0.58, 0.14, "000000", 1.15);
  addSegH(slide, pres, c1x, 0.72, c3x - c1x, "000000", 1.15);
  addArrowV(slide, pres, c1x, 0.72, 0.18, "000000", 1.15);
  addArrowV(slide, pres, c2x, 0.72, 0.18, "000000", 1.15);
  addArrowV(slide, pres, c3x, 0.72, 0.18, "000000", 1.15);

  const cols = [
    {
      x: x1,
      stage: "阶段一：部署期（第 3 章）",
      title: "网算控静态联合调度",
      vars: joinRuns(
        rt("[控] ", { fontSize: 10.2, bold: true, color: "1F4E79" }),
        rt("周期 $T_i$、增益 $K_i$\n", { fontSize: 10.2 }),
        rt("[算] ", { fontSize: 10.2, bold: true, color: "1F4E79" }),
        rt("计算速率配额 $f_i$\n", { fontSize: 10.2 }),
        rt("[网] ", { fontSize: 10.2, bold: true, color: "1F4E79" }),
        rt("多跳门控偏移 $\\mathbf{s}_i$", { fontSize: 10.2 })
      ),
      mech: joinRuns(
        rt("耦合机理：\n", { fontSize: 10.0, bold: true }),
        rt("增广 $A_{cl,i}$ 双 LMI + Korst 无冲突", { fontSize: 9.8 })
      ),
      algo: joinRuns(
        rt("CUC–CNC 共识 ADMM\n", { fontSize: 10.4, bold: true, color: "1F4E79" }),
        rt("时延 $λ_i$ + 周期 $μ_i$ 交替迭代", { fontSize: 9.6 })
      ),
    },
    {
      x: x2,
      stage: "阶段二：运行期（第 4 章）",
      title: "网算控动态联合调度",
      vars: joinRuns(
        rt("[控] ", { fontSize: 10.2, bold: true, color: "1F4E79" }),
        rt("触发 $γ_i(k)$、控制 $u_i(k)$\n", { fontSize: 10.2 }),
        rt("[算] ", { fontSize: 10.2, bold: true, color: "1F4E79" }),
        rt("瞬时算力配额 $α_i(k)$\n", { fontSize: 10.2 }),
        rt("[网] ", { fontSize: 10.2, bold: true, color: "1F4E79" }),
        rt("动态弹性带宽 $β_i(k)$", { fontSize: 10.2 })
      ),
      mech: joinRuns(
        rt("耦合机理：\n", { fontSize: 10.0, bold: true }),
        rt("$V_i=e_i^T P_i^* e_i$ 一步 CLF + 乘积容量", { fontSize: 9.8 })
      ),
      algo: joinRuns(
        rt("变量凸化 + 单步 SOCP\n", { fontSize: 10.4, bold: true, color: "1F4E79" }),
        rt("平稳休眠让出资源，亚毫秒抗扰", { fontSize: 9.6 })
      ),
    },
    {
      x: x3,
      stage: "阶段三：变更期（第 5 章）",
      title: "网算控增量重构调度",
      vars: joinRuns(
        rt("[控] ", { fontSize: 10.2, bold: true, color: "1F4E79" }),
        rt("无扰/新增益 $(K_i^{tr}, K_i^{new})$\n", { fontSize: 10.0 }),
        rt("[算] ", { fontSize: 10.2, bold: true, color: "1F4E79" }),
        rt("存量算力微调 $Δf_i$\n", { fontSize: 10.2 }),
        rt("[网] ", { fontSize: 10.2, bold: true, color: "1F4E79" }),
        rt("更新 $η_i$、相位微调 $Δ\\mathbf{s}_i$", { fontSize: 10.2 })
      ),
      mech: joinRuns(
        rt("耦合机理：\n", { fontSize: 10.0, bold: true }),
        rt("依 $V_i(k_{sw})$ 定半径，固定高危、微调宽裕", { fontSize: 9.8 })
      ),
      algo: joinRuns(
        rt("裕度预筛 + 增量 MISOCP\n", { fontSize: 10.4, bold: true, color: "1F4E79" }),
        rt("最小化 GCL 更新与无扰切换", { fontSize: 9.6 })
      ),
    },
  ];

  // Outer dashed boxes y: 0.90..3.88 (h = 2.98)
  cols.forEach((c) => {
    addBox(slide, pres, c.x, 0.90, colW, 2.98, "FFFFFF", "262626", 1.0, true);

    addBox(slide, pres, c.x + 0.08, 0.98, colW - 0.16, 0.52, "D9E1F2", "000000", 1.0, false);
    slide.addText(joinRuns(
      rt(c.stage + "\n", { fontSize: 9.2, color: "262626" }),
      rt(c.title, { fontSize: 11.4, bold: true, color: "000000" })
    ), { x: c.x + 0.12, y: 0.98, w: colW - 0.24, h: 0.52, align: "center", valign: "middle", margin: 0 });

    addBox(slide, pres, c.x + 0.08, 1.56, colW - 0.16, 0.92, "FFFFFF", "000000", 0.9, false);
    slide.addText(c.vars, { x: c.x + 0.16, y: 1.60, w: colW - 0.32, h: 0.84, align: "left", valign: "middle", margin: 0 });

    addBox(slide, pres, c.x + 0.08, 2.54, colW - 0.16, 0.66, "F9F9F9", "000000", 0.9, false);
    slide.addText(c.mech, { x: c.x + 0.16, y: 2.56, w: colW - 0.32, h: 0.62, align: "left", valign: "middle", margin: 0 });

    addBox(slide, pres, c.x + 0.08, 3.26, colW - 0.16, 0.54, "E2EFDA", "000000", 0.9, false);
    slide.addText(c.algo, { x: c.x + 0.14, y: 3.28, w: colW - 0.28, h: 0.50, align: "center", valign: "middle", margin: 0 });
  });

  // Stage progression arrows between columns (gap = 0.27")
  addArrowH(slide, pres, x1 + colW + 0.02, 2.38, 0.23, "000000", 1.25, false, false);
  addArrowH(slide, pres, x2 + colW + 0.02, 2.24, 0.23, "000000", 1.25, false, false);
  addArrowH(slide, pres, x2 + colW + 0.02, 2.54, 0.23, "1F4E79", 1.25, true, false);

  // Cross-Chapter Parameter Closed-Loop Bus (y: 3.98..4.38)
  addBox(slide, pres, 0.25, 3.98, 8.10, 0.40, "FFF2CC", "000000", 1.0, false);
  slide.addText(joinRuns(
    rt("跨章衔接：", { fontSize: 10.2, bold: true }),
    rt("① 点一→二/三：基准与 $P_i^*=(Σ_i^*)^{-1}$  |  ② 点二→三：实时值 $V_i(z_i)$  |  ③ 点三→二：回写 $(K_i^{new}, P_i^{new})$", { fontSize: 9.8 })
  ), { x: 0.32, y: 3.98, w: 7.96, h: 0.40, align: "center", valign: "middle", margin: 0 });

  // Vertical <-> arrows between bus & physical layer (y: 4.38..4.70)
  addArrowV(slide, pres, c1x, 4.40, 0.30, "000000", 1.15, false, true);
  addArrowV(slide, pres, c2x, 4.40, 0.30, "000000", 1.15, false, true);
  addArrowV(slide, pres, c3x, 4.40, 0.30, "000000", 1.15, false, true);

  // Bottom Physical System Layer (y: 4.72..5.86, h=1.14)
  addBox(slide, pres, 0.25, 4.72, 8.10, 1.14, "FFFFFF", "000000", 1.0, true);
  addBox(slide, pres, 1.66, 4.60, 2.48, 0.24, "FFFFFF", "000000", 0.85, false);
  slide.addText("底层物理映射（Python 闭环仿真）", {
    x: 1.68, y: 4.60, w: 2.44, h: 0.24, fontFace: CN_FONT, fontSize: 9.2, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });

  // 3 Physical Blocks: w1=2.18, gap=0.62, w2=2.36, gap=0.62, w3=2.12 => total 7.90 (x: 0.35..8.25)
  addBox(slide, pres, 0.35, 4.92, 2.18, 0.84, "F9F9F9", "000000", 1.05, false);
  slide.addText(joinRuns(
    rt("现场传感与执行层\n", { fontSize: 10.6, bold: true }),
    rt("• 伺服/机械臂周期采样\n• 指标 $3σ ≤ ε^{tol}$、$χ_i$", { fontSize: 9.6 })
  ), { x: 0.44, y: 4.96, w: 2.00, h: 0.76, align: "left", valign: "middle", margin: 0 });
  addCircleNum(slide, pres, 2.38, 5.08, "1", "FFFFFF", "000000", 0.22);

  addArrowH(slide, pres, 2.53, 5.22, 0.62, "1F4E79", 1.2, false, false);
  slide.addText("上行帧", { x: 2.53, y: 4.98, w: 0.62, h: 0.22, fontFace: CN_FONT, fontSize: 9.2, color: "1F4E79", align: "center", margin: 0 });
  addArrowH(slide, pres, 2.53, 5.54, 0.62, "C00000", 1.2, true, false);
  slide.addText("下行帧", { x: 2.53, y: 5.56, w: 0.62, h: 0.22, fontFace: CN_FONT, fontSize: 9.2, color: "C00000", align: "center", margin: 0 });

  addBox(slide, pres, 3.15, 4.92, 2.36, 0.84, "F9F9F9", "000000", 1.05, false);
  slide.addText(joinRuns(
    rt("多跳 TSN 确定性交换网\n", { fontSize: 10.6, bold: true }),
    rt("• 4–6 台交换机，802.1AS\n• 802.1Qbv GCL 隔离转发", { fontSize: 9.6 })
  ), { x: 3.24, y: 4.96, w: 2.18, h: 0.76, align: "left", valign: "middle", margin: 0 });
  addCircleNum(slide, pres, 5.36, 5.08, "2", "FFFFFF", "000000", 0.22);

  addArrowH(slide, pres, 5.51, 5.22, 0.62, "1F4E79", 1.2, false, false);
  slide.addText("汇聚接入", { x: 5.50, y: 4.98, w: 0.64, h: 0.22, fontFace: CN_FONT, fontSize: 9.0, color: "1F4E79", align: "center", margin: 0 });
  addArrowH(slide, pres, 5.51, 5.54, 0.62, "C00000", 1.2, true, false);
  slide.addText("门控消抖", { x: 5.50, y: 5.56, w: 0.64, h: 0.22, fontFace: CN_FONT, fontSize: 9.0, color: "C00000", align: "center", margin: 0 });

  addBox(slide, pres, 6.13, 4.92, 2.12, 0.84, "F9F9F9", "000000", 1.05, false);
  slide.addText(joinRuns(
    rt("边缘算力池与管控面\n", { fontSize: 10.6, bold: true }),
    rt("• 实时 vPLC + AI 混部\n• 802.1Qcc CUC/CNC", { fontSize: 9.6 })
  ), { x: 6.22, y: 4.96, w: 1.94, h: 0.76, align: "left", valign: "middle", margin: 0 });
  addCircleNum(slide, pres, 8.10, 5.08, "3", "FFFFFF", "000000", 0.22);

  // Caption (cropped out in DOCX, visible in PPTX/Markdown)
  slide.addText("图 1-2  本文主要研究内容与工业网算控系统全生命周期映射框架。", {
    x: 0.25, y: 5.96, w: 8.10, h: 0.34, fontFace: "SimSun", fontSize: 11, color: "000000", align: "center", valign: "middle", margin: 0,
  });
}

// ============================================================================
// SLIDE 2: 研究点一核心原理图（图 3-1）
// ============================================================================
function buildSlide2_Point1Architecture(pres) {
  const slide = pres.addSlide();
  slide.background = { color: "FFFFFF" };

  // --- Panel (a): 单周期端到端时序因果链与门控消抖机理 (y: 0.20..2.52) ---
  addBox(slide, pres, 0.25, 0.20, 8.10, 2.34, "FFFFFF", "000000", 1.0, true);
  addBox(slide, pres, 0.38, 0.08, 3.85, 0.25, "FFFFFF", "000000", 0.85, false);
  slide.addText("（a）单周期端到端时序因果链与门控消抖机理", {
    x: 0.40, y: 0.08, w: 3.81, h: 0.25, fontFace: CN_FONT, fontSize: 10.2, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });

  const axY = 1.32;
  addArrowH(slide, pres, 0.42, axY, 7.66, "000000", 1.2, false, false);
  slide.addText(rt("$t$", { fontSize: 10.5, bold: true }), { x: 8.10, y: axY - 0.10, w: 0.22, h: 0.22, margin: 0 });

  const xStart = 0.56;
  const xTau = 5.64;
  const xEnd = 7.90;

  addSegV(slide, pres, xStart, 0.52, 1.56, "333333", 0.9, true);
  addSegV(slide, pres, xTau, 0.52, 1.56, "C00000", 1.0, true);
  addSegV(slide, pres, xEnd, 0.52, 1.56, "333333", 0.9, true);

  // 5 Stage blocks above axis (xStart=0.56 to xTau=5.64 -> total 5.08")
  addBox(slide, pres, 0.56, 0.74, 0.68, 0.50, "D9E1F2", "000000", 0.9, false);
  slide.addText(rt("采样\n$a_i$", { fontSize: 9.6, bold: true }), { x: 0.58, y: 0.74, w: 0.64, h: 0.50, align: "center", valign: "middle", margin: 0 });

  addBox(slide, pres, 1.24, 0.74, 1.22, 0.50, "BDD7EE", "000000", 0.9, false);
  slide.addText(rt("上行零等待\n$o_{i,1..H}^{up}$", { fontSize: 9.6, bold: true }), { x: 1.26, y: 0.74, w: 1.18, h: 0.50, align: "center", valign: "middle", margin: 0 });

  addBox(slide, pres, 2.46, 0.74, 1.12, 0.50, "FCE4D6", "000000", 0.9, false);
  slide.addText(rt("边缘计算\n$t_i^c ≤ c_i/f_i$", { fontSize: 9.6, bold: true }), { x: 2.48, y: 0.74, w: 1.08, h: 0.50, align: "center", valign: "middle", margin: 0 });

  addBox(slide, pres, 3.58, 0.74, 0.84, 0.50, "FFF2CC", "000000", 0.9, true);
  slide.addText(rt("消抖窗\n等 $o_{i,1}^{dn}$", { fontSize: 9.4, bold: true }), { x: 3.60, y: 0.74, w: 0.80, h: 0.50, align: "center", valign: "middle", margin: 0 });

  addBox(slide, pres, 4.42, 0.74, 1.22, 0.50, "BDD7EE", "000000", 0.9, false);
  slide.addText(rt("下行零等待\n$o_{i,1..H'}^{dn}$", { fontSize: 9.6, bold: true }), { x: 4.44, y: 0.74, w: 1.18, h: 0.50, align: "center", valign: "middle", margin: 0 });

  // Total deterministic delay bracket above stages
  addArrowH(slide, pres, xStart, 0.54, xTau - xStart, "C00000", 1.0, false, true);
  addBox(slide, pres, 1.98, 0.40, 2.24, 0.27, "FFFFFF", "C00000", 0.85, false);
  slide.addText(rt("确定性总时延 $τ_i$（常数）", { fontSize: 9.6, bold: true, color: "C00000" }), {
    x: 2.00, y: 0.40, w: 2.20, h: 0.27, align: "center", valign: "middle", margin: 0,
  });

  // Actuator ZOH Hold Bars below time axis (y: 1.44..2.04)
  addBox(slide, pres, xStart, 1.44, xTau - xStart, 0.60, "EDEDED", "000000", 0.9, false);
  slide.addText(
    rt("前段保持上一拍指令：$u_i(t) = u_i(k - 1)$（在途时延段 $[0, τ_i)$）", { fontSize: 10.0, bold: true }),
    { x: xStart + 0.08, y: 1.44, w: xTau - xStart - 0.16, h: 0.60, align: "center", valign: "middle", margin: 0 }
  );

  addBox(slide, pres, xTau, 1.44, xEnd - xTau, 0.60, "E2EFDA", "000000", 0.9, false);
  slide.addText(
    rt("切入新指令（增广补偿）：\n$-K_{x,i} x_i(k) - K_{u,i} u_i(k-1)$", { fontSize: 9.4, bold: true }),
    { x: xTau + 0.04, y: 1.44, w: xEnd - xTau - 0.08, h: 0.60, align: "center", valign: "middle", margin: 0 }
  );

  slide.addText(rt("$kT_i$（采样）", { fontSize: 9.6 }), { x: xStart - 0.28, y: 2.12, w: 1.15, h: 0.28, align: "center", margin: 0 });
  slide.addText(rt("$kT_i + τ_i$（动作生效）", { fontSize: 9.6, bold: true, color: "C00000" }), { x: xTau - 0.85, y: 2.12, w: 1.70, h: 0.28, align: "center", margin: 0 });
  slide.addText(rt("$(k+1)T_i$", { fontSize: 9.6 }), { x: xEnd - 0.50, y: 2.12, w: 0.90, h: 0.28, align: "center", margin: 0 });

  // --- Panel (b): IEEE 802.1Qcc CUC–CNC 双共识 ADMM 交替求解流水线 (y: 2.74..5.86) ---
  addBox(slide, pres, 0.25, 2.74, 8.10, 3.12, "FFFFFF", "000000", 1.0, true);
  addBox(slide, pres, 0.38, 2.62, 4.92, 0.26, "FFFFFF", "000000", 0.85, false);
  slide.addText("（b）对齐 IEEE 802.1Qcc 的 CUC–CNC 双共识 ADMM 求解架构", {
    x: 0.40, y: 2.62, w: 4.88, h: 0.26, fontFace: CN_FONT, fontSize: 10.2, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });

  // 3 modules: w1=2.24, gap=0.58, w2=2.28, gap=0.58, w3=2.24 => total 7.92 (x: 0.34..8.26)
  // Module 1: CUC Control Tuning
  addBox(slide, pres, 0.34, 2.98, 2.24, 2.02, "F9F9F9", "000000", 1.05, false);
  addBox(slide, pres, 0.34, 2.98, 2.24, 0.38, "D9E1F2", "000000", 1.05, false);
  slide.addText("CUC 控制整定子块", {
    x: 0.58, y: 2.98, w: 1.94, h: 0.38, fontFace: CN_FONT, fontSize: 10.6, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });
  addCircleNum(slide, pres, 0.51, 3.17, "1", "FFFFFF", "000000", 0.22);
  slide.addText(joinRuns(
    rt("1) 离线 SDP 制表：\n", { fontSize: 9.8, bold: true }),
    rt("双 LMI 求增益 $K_i$ 与价值曲面 $J_i^*(T_m, ϑ)$\n", { fontSize: 9.5 }),
    rt("2) 在线毫秒查表：\n", { fontSize: 9.8, bold: true }),
    rt("依乘子 $(λ_i, μ_i)$ 输出 $(b̂_i, ϑ_i)$", { fontSize: 9.5 })
  ), { x: 0.44, y: 3.44, w: 2.04, h: 1.48, align: "left", valign: "top", paraSpaceAfter: 4, margin: 0 });

  // Module 2: Dual Consensus Coordinator
  addBox(slide, pres, 3.16, 2.98, 2.28, 2.02, "FFF2CC", "000000", 1.05, false);
  addBox(slide, pres, 3.16, 2.98, 2.28, 0.38, "F8CBAD", "000000", 1.05, false);
  slide.addText("双共识对偶乘子协调", {
    x: 3.40, y: 2.98, w: 1.98, h: 0.38, fontFace: CN_FONT, fontSize: 10.6, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });
  addCircleNum(slide, pres, 3.33, 3.17, "2", "FFFFFF", "000000", 0.22);
  slide.addText(joinRuns(
    rt("• 时延对偶更新：\n", { fontSize: 9.8, bold: true }),
    rt("  $λ_i ← λ_i + ρ(τ_i - ϑ_i)$\n", { fontSize: 9.8 }),
    rt("• 周期对偶更新：\n", { fontSize: 9.8, bold: true }),
    rt("  $μ_i ← μ_i + ρ_b(b_i - b̂_i)$\n", { fontSize: 9.8 }),
    rt("拥塞 $λ_i↑$ → 控让时延、算网保紧缺", { fontSize: 9.3, bold: true, color: "C00000" })
  ), { x: 3.26, y: 3.42, w: 2.08, h: 1.50, align: "left", valign: "top", paraSpaceAfter: 2, margin: 0 });

  // Module 3: CNC + Edge MISOCP
  addBox(slide, pres, 6.02, 2.98, 2.24, 2.02, "F9F9F9", "000000", 1.05, false);
  addBox(slide, pres, 6.02, 2.98, 2.24, 0.38, "D9E1F2", "000000", 1.05, false);
  slide.addText("CNC + 边缘算网编排", {
    x: 6.26, y: 2.98, w: 1.94, h: 0.38, fontFace: CN_FONT, fontSize: 10.6, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });
  addCircleNum(slide, pres, 6.19, 3.17, "3", "FFFFFF", "000000", 0.22);
  slide.addText(joinRuns(
    rt("1) 算力旋转二阶锥：\n", { fontSize: 9.8, bold: true }),
    rt("$f_i t_i^c ≥ c_i$，$∑f_i ≤ F_{max}$\n", { fontSize: 9.6 }),
    rt("2) Korst 谐波防冲突：\n", { fontSize: 9.8, bold: true }),
    rt("MISOCP 输出 $(b_i, f_i, \\mathbf{s}_i, τ_i)$", { fontSize: 9.5 })
  ), { x: 6.12, y: 3.44, w: 2.04, h: 1.48, align: "left", valign: "top", paraSpaceAfter: 4, margin: 0 });

  // Bidirectional Coupling Arrows (0.58" gaps)
  addArrowH(slide, pres, 2.58, 3.82, 0.58, "1F4E79", 1.15, false, false);
  slide.addText(rt("$(b̂_i, ϑ_i)$", { fontSize: 9.2 }), { x: 2.58, y: 3.56, w: 0.58, h: 0.24, align: "center", margin: 0 });
  addArrowH(slide, pres, 2.58, 4.42, 0.58, "C00000", 1.15, true, false);
  slide.addText(rt("$(λ_i, μ_i)$", { fontSize: 9.2, color: "C00000" }), { x: 2.58, y: 4.47, w: 0.58, h: 0.24, align: "center", margin: 0 });

  addArrowH(slide, pres, 5.44, 3.82, 0.58, "1F4E79", 1.15, true, false);
  slide.addText(rt("$(b_i, τ_i)$", { fontSize: 9.2 }), { x: 5.44, y: 3.56, w: 0.58, h: 0.24, align: "center", margin: 0 });
  addArrowH(slide, pres, 5.44, 4.42, 0.58, "C00000", 1.15, false, false);
  slide.addText(rt("乘子反馈", { fontSize: 8.8, color: "C00000" }), { x: 5.42, y: 4.47, w: 0.62, h: 0.24, align: "center", margin: 0 });

  // Module 4: Convergence Refinement & Cross-Chapter Output Bar (y: 5.24..5.74)
  addArrowV(slide, pres, 4.30, 5.00, 0.24, "000000", 1.15, false, false);
  addBox(slide, pres, 0.34, 5.24, 7.92, 0.50, "E2EFDA", "000000", 1.05, false);
  addCircleNum(slide, pres, 0.54, 5.49, "4", "FFFFFF", "000000", 0.22);
  slide.addText(joinRuns(
    rt("收敛精修与输出：", { fontSize: 10.0, bold: true }),
    rt("$|τ_i - ϑ_i| ≤ ε$ 且 $b_i = b̂_i$ 后重解 SDP，输出 $(T_i^*, K_i^*, f_i^*, \\mathrm{GCL})$ 与证书 $P_i^* = (Σ_i^*)^{-1}$", { fontSize: 9.7 })
  ), { x: 0.72, y: 5.24, w: 7.46, h: 0.50, align: "left", valign: "middle", margin: 0 });

  slide.addText("图 3-1  面向 TSN 的单周期端到端时序因果链与 CUC–CNC 双共识联合调度架构。", {
    x: 0.25, y: 5.96, w: 8.10, h: 0.34, fontFace: "SimSun", fontSize: 11, color: "000000", align: "center", valign: "middle", margin: 0,
  });
}

// ============================================================================
// SLIDE 3: 传统“三步串行分开调度” vs 本文“三维非可分联合调度”机理对比图（图 1-1）
// ============================================================================
function buildSlide3_PainPointComparison(pres) {
  const slide = pres.addSlide();
  slide.background = { color: "FFFFFF" };

  // Left Panel (x: 0.25..4.17, w=3.92, y: 0.16..5.84, h=5.68)
  addBox(slide, pres, 0.25, 0.16, 3.92, 5.68, "FFFFFF", "000000", 1.0, true);
  addBox(slide, pres, 0.39, 0.30, 3.64, 0.44, "EDEDED", "000000", 1.0, false);
  slide.addText("（a）传统“三步串行分开调度”", {
    x: 0.39, y: 0.30, w: 3.64, h: 0.44, fontFace: CN_FONT, fontSize: 11.4, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });

  // Step 1
  addBox(slide, pres, 0.47, 0.90, 3.48, 0.78, "FFFFFF", "000000", 1.0, false);
  slide.addText(joinRuns(
    rt("步骤 1：控制孤立设计\n", { fontSize: 10.4, bold: true }),
    rt("固定短周期 $T_i$ 与标称增益 $K_0$，人为切分总时延预算", { fontSize: 9.8 })
  ), { x: 0.58, y: 0.94, w: 3.26, h: 0.70, align: "left", valign: "middle", margin: 0 });
  addArrowV(slide, pres, 2.21, 1.68, 0.30, "000000", 1.2, false, false);
  slide.addText("单向传递时延预算", { x: 2.30, y: 1.72, w: 1.65, h: 0.22, fontFace: CN_FONT, fontSize: 9.2, color: "595959", margin: 0 });

  // Step 2
  addBox(slide, pres, 0.47, 1.98, 3.48, 0.74, "FFFFFF", "000000", 1.0, false);
  slide.addText(joinRuns(
    rt("步骤 2：算力静态切分\n", { fontSize: 10.4, bold: true }),
    rt("均分或保守预留算力，不感知网控状态与裕度", { fontSize: 9.8 })
  ), { x: 0.58, y: 2.02, w: 3.26, h: 0.66, align: "left", valign: "middle", margin: 0 });
  addArrowV(slide, pres, 2.21, 2.72, 0.30, "000000", 1.2, false, false);
  slide.addText("仅剩极窄残余时延窗", { x: 2.30, y: 2.76, w: 1.65, h: 0.22, fontFace: CN_FONT, fontSize: 9.2, color: "595959", margin: 0 });

  // Step 3
  addBox(slide, pres, 0.47, 3.02, 3.48, 0.74, "FFFFFF", "000000", 1.0, false);
  slide.addText(joinRuns(
    rt("步骤 3：TSN 被动排表\n", { fontSize: 10.4, bold: true }),
    rt("极窄时延窗下求解 GCL，窗口冲突即宣告无解", { fontSize: 9.8 })
  ), { x: 0.58, y: 3.06, w: 3.26, h: 0.66, align: "left", valign: "middle", margin: 0 });

  addArrowV(slide, pres, 2.21, 3.76, 0.34, "C00000", 1.2, false, false);

  // Left Bottom Red Box
  addBox(slide, pres, 0.39, 4.10, 3.64, 1.56, "FCE4D6", "C00000", 1.1, false);
  slide.addText(joinRuns(
    rt("三类主要工程问题：\n", { fontSize: 10.6, bold: true, color: "C00000" }),
    rt("1. 可行域受限：", { fontSize: 9.9, bold: true }), rt("保守切分致高负载准入骤降\n", { fontSize: 9.7 }),
    rt("2. 时延-增益失配：", { fontSize: 9.9, bold: true }), rt("偏大或偏小均易闭环震荡\n", { fontSize: 9.7 }),
    rt("3. 动态变更脆弱：", { fontSize: 9.9, bold: true }), rt("算力抢占与重排易连锁越界", { fontSize: 9.7 })
  ), { x: 0.50, y: 4.16, w: 3.42, h: 1.44, align: "left", valign: "middle", paraSpaceAfter: 3, margin: 0 });

  // Right Panel (x: 4.43..8.35, w=3.92, y: 0.16..5.84, h=5.68)
  addBox(slide, pres, 4.43, 0.16, 3.92, 5.68, "FFFFFF", "000000", 1.0, true);
  addBox(slide, pres, 4.57, 0.30, 3.64, 0.44, "D9E1F2", "000000", 1.0, false);
  slide.addText("（b）本文“网算控三维联合调度”", {
    x: 4.57, y: 0.30, w: 3.64, h: 0.44, fontFace: CN_FONT, fontSize: 11.4, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });

  const cxR = 6.39;
  // Top Control Node
  addBox(slide, pres, 4.95, 0.88, 2.88, 0.72, "FFFFFF", "000000", 1.05, false);
  slide.addText(joinRuns(
    rt("【控维自由度】\n", { fontSize: 10.4, bold: true, color: "1F4E79" }),
    rt("周期 $T_i$、增益 $K_i$、触发 $γ_i(k)$", { fontSize: 9.8 })
  ), { x: 5.03, y: 0.92, w: 2.72, h: 0.64, align: "center", valign: "middle", margin: 0 });

  addArrowV(slide, pres, cxR, 1.60, 0.30, "000000", 1.15, false, true);

  // Central Coupled Core Box
  addBox(slide, pres, 4.61, 1.90, 3.56, 0.84, "FFF2CC", "000000", 1.15, false);
  slide.addText(joinRuns(
    rt("非可分闭环动力学与稳定评价核心\n", { fontSize: 10.4, bold: true }),
    rt("$A_{cl,i}(T_i, K_i, f_i, \\mathbf{s}_i)$  +  $V_i = z_i^T P_i^* z_i$", { fontSize: 10.0 })
  ), { x: 4.69, y: 1.94, w: 3.40, h: 0.76, align: "center", valign: "middle", margin: 0 });

  const xCompC = 5.42;
  const xNetC = 7.36;
  addArrowV(slide, pres, xCompC, 2.74, 0.30, "000000", 1.15, false, true);
  addArrowV(slide, pres, xNetC, 2.74, 0.30, "000000", 1.15, false, true);

  // Compute & Network Boxes (w=1.64 each, gap=0.30 for <-> arrow)
  addBox(slide, pres, 4.60, 3.04, 1.64, 0.72, "FFFFFF", "000000", 1.05, false);
  slide.addText(joinRuns(
    rt("【算维】\n", { fontSize: 10.2, bold: true, color: "1F4E79" }),
    rt("速率 $f_i$ / 配额 $α_i$", { fontSize: 9.6 })
  ), { x: 4.64, y: 3.08, w: 1.56, h: 0.64, align: "center", valign: "middle", margin: 0 });

  addBox(slide, pres, 6.54, 3.04, 1.64, 0.72, "FFFFFF", "000000", 1.05, false);
  slide.addText(joinRuns(
    rt("【网维】\n", { fontSize: 10.2, bold: true, color: "1F4E79" }),
    rt("门控 $\\mathbf{s}_i$ / 带宽 $β_i$", { fontSize: 9.6 })
  ), { x: 6.58, y: 3.08, w: 1.56, h: 0.64, align: "center", valign: "middle", margin: 0 });

  addArrowH(slide, pres, 6.24, 3.40, 0.30, "000000", 1.15, false, true);

  // Orthogonal Green Collector Bus
  addSegV(slide, pres, xCompC, 3.76, 0.14, "2E7D32", 1.15);
  addSegV(slide, pres, xNetC, 3.76, 0.14, "2E7D32", 1.15);
  addSegH(slide, pres, xCompC, 3.90, xNetC - xCompC, "2E7D32", 1.15);
  addArrowV(slide, pres, cxR, 3.90, 0.20, "2E7D32", 1.2, false, false);

  // Right Bottom Green Summary Box
  addBox(slide, pres, 4.57, 4.10, 3.64, 1.56, "E2EFDA", "2E7D32", 1.1, false);
  slide.addText(joinRuns(
    rt("三维协同优势（面向应用确定性）：\n", { fontSize: 10.6, bold: true, color: "1E5631" }),
    rt("1. 时延域扩 2–6 倍：", { fontSize: 9.9, bold: true }), rt("1 ms 周期 0.16→0.98 ms\n", { fontSize: 9.7 }),
    rt("2. 双向跨维互补：", { fontSize: 9.9, bold: true }), rt("以控让资源、以算补网\n", { fontSize: 9.7 }),
    rt("3. 全周期闭环：", { fontSize: 9.9, bold: true }), rt("高准入、抗抢占、平滑重构", { fontSize: 9.7 })
  ), { x: 4.68, y: 4.16, w: 3.42, h: 1.44, align: "left", valign: "middle", paraSpaceAfter: 3, margin: 0 });

  slide.addText("图 1-1  传统“三步串行分开调度”与本文“网算控三维非可分联合调度”机理对比。", {
    x: 0.25, y: 5.96, w: 8.10, h: 0.34, fontFace: "SimSun", fontSize: 11, color: "000000", align: "center", valign: "middle", margin: 0,
  });
}

async function main() {
  const pres = new pptxgen();
  pres.defineLayout({ name: "A4_FIG", width: 8.6, height: 6.4 });
  pres.layout = "A4_FIG";
  pres.author = "BUPT Master Thesis";
  pres.title = "工业应用确定性网算控调度研究 - 核心原理与总体框架可编辑矢量图（A4高可读大字版）";

  buildSlide1_OverallFramework(pres);
  buildSlide2_Point1Architecture(pres);
  buildSlide3_PainPointComparison(pres);

  const outPath = process.argv[2] || "d:/毕业论文/figures/核心原理与总体框架图_可编辑矢量.pptx";
  await pres.writeFile({ fileName: outPath });
  console.log("Saved A4-readable editable diagrams PPTX:", outPath);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
