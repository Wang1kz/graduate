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

function addCircleNum(slide, pres, cx, cy, numStr, fillHex = "FFFFFF", textCol = "000000") {
  const r = 0.24;
  slide.addShape(pres.shapes.OVAL, {
    x: cx - r / 2, y: cy - r / 2, w: r, h: r,
    fill: fillCol(fillHex),
    line: solidLine("000000", 1.0),
  });
  slide.addText(numStr, {
    x: cx - r / 2, y: cy - r / 2, w: r, h: r,
    fontFace: MATH_FONT, fontSize: 10, bold: true, color: textCol,
    align: "center", valign: "middle", margin: 0,
  });
}

function joinRuns(...arrs) {
  return arrs.flat();
}

// ============================================================================
// SLIDE 1: 论文主要研究内容与工业网算控系统全生命周期映射框架 (图 1-2)
// ============================================================================
function buildSlide1_OverallFramework(pres) {
  const slide = pres.addSlide();
  slide.background = { color: "FFFFFF" };

  // Top Spine Box
  addBox(slide, pres, 0.55, 0.16, 12.23, 0.52, "F2F2F2", "000000", 1.2, false);
  slide.addText(joinRuns(
    rt("工业应用确定性网算控调度研究", { fontSize: 13.2, bold: true }),
    rt("  |  核心主线：从“单段网络传输确定性”跃迁至“全周期端到端应用确定性（AoD）”", { fontSize: 10.8, color: "1F1F1F" })
  ), { x: 0.70, y: 0.16, w: 11.93, h: 0.52, align: "center", valign: "middle", margin: 0 });

  // Orthogonal bus from Top Spine to 3 Chapter Dashed Partitions (generous 0.36" vertical space)
  const c1x = 0.55 + 3.85 / 2; // 2.475
  const c2x = 4.74 + 3.85 / 2; // 6.665
  const c3x = 8.93 + 3.85 / 2; // 10.855
  addSegV(slide, pres, c2x, 0.68, 0.16, "000000", 1.15);
  addSegH(slide, pres, c1x, 0.84, c3x - c1x, "000000", 1.15);
  addArrowV(slide, pres, c1x, 0.84, 0.22, "000000", 1.15);
  addArrowV(slide, pres, c2x, 0.84, 0.22, "000000", 1.15);
  addArrowV(slide, pres, c3x, 0.84, 0.22, "000000", 1.15);

  const cols = [
    {
      x: 0.55,
      stage: "阶段一：投产部署期（第三章 · 研究点一）",
      title: "面向 TSN 的网算控静态联合调度",
      vars: joinRuns(
        rt("三维同步决策变量（从零全局建表）：\n", { fontSize: 9.2, bold: true }),
        rt("[控] ", { fontSize: 9.0, bold: true, color: "1F4E79" }),
        rt("采样周期 $T_i$、补偿增益 $K_i = [K_{x,i}, K_{u,i}]$\n", { fontSize: 8.9 }),
        rt("[算] ", { fontSize: 9.0, bold: true, color: "1F4E79" }),
        rt("边缘确定性计算速率配额 $f_i$\n", { fontSize: 8.9 }),
        rt("[网] ", { fontSize: 9.0, bold: true, color: "1F4E79" }),
        rt("多跳 802.1Qbv 门控开启偏移 $\\mathbf{s}_i$", { fontSize: 8.9 })
      ),
      mech: joinRuns(
        rt("非可分耦合机理：\n", { fontSize: 9.0, bold: true }),
        rt("共嵌增广矩阵 $A_{cl,i}$ 协方差/衰减 LMI，联立算网因果链与 Korst 谐波门控无冲突约束", { fontSize: 8.7 })
      ),
      algo: joinRuns(
        rt("求解方法：", { fontSize: 9.0, bold: true }),
        rt("CUC–CNC 双共识 ADMM\n", { fontSize: 9.0, bold: true, color: "1F4E79" }),
        rt("时延乘子 $λ_i$ + 周期乘子 $μ_i$ 对偶交替迭代", { fontSize: 8.7 })
      ),
    },
    {
      x: 4.74,
      stage: "阶段二：常态运行期（第四章 · 研究点二）",
      title: "随机扰动下网算控动态联合调度",
      vars: joinRuns(
        rt("三维在线决策变量（抗混部算力与突发流）：\n", { fontSize: 9.2, bold: true }),
        rt("[控] ", { fontSize: 9.0, bold: true, color: "1F4E79" }),
        rt("按需触发指示 $γ_i(k)$、控制量 $u_i(k)$\n", { fontSize: 8.9 }),
        rt("[算] ", { fontSize: 9.0, bold: true, color: "1F4E79" }),
        rt("瞬时算力与求解精度配额 $α_i(k)$\n", { fontSize: 8.9 }),
        rt("[网] ", { fontSize: 9.0, bold: true, color: "1F4E79" }),
        rt("动态传输带宽与弹性时隙 $β_i(k)$", { fontSize: 8.9 })
      ),
      mech: joinRuns(
        rt("非可分耦合机理：\n", { fontSize: 9.0, bold: true }),
        rt("以 $V_i = e_i^T P_i^* e_i$ 构建一步 CLF 衰减约束；平稳回路静默让资源，算网联手保高危回路", { fontSize: 8.7 })
      ),
      algo: joinRuns(
        rt("求解方法：", { fontSize: 9.0, bold: true }),
        rt("透视凸化 + 单步二阶锥规划\n", { fontSize: 9.0, bold: true, color: "1F4E79" }),
        rt("旋转锥消去离散-连续乘积，亚毫秒级在线求解", { fontSize: 8.7 })
      ),
    },
    {
      x: 8.93,
      stage: "阶段三：换型与异常期（第五章 · 研究点三）",
      title: "业务与拓扑变更下网算控增量重构调度",
      vars: joinRuns(
        rt("三维重构决策变量（新流接入/故障改道）：\n", { fontSize: 9.2, bold: true }),
        rt("[控] ", { fontSize: 9.0, bold: true, color: "1F4E79" }),
        rt("无扰过渡与新稳态增益 $(K_i^{trans}, K_i^{new})$\n", { fontSize: 8.9 }),
        rt("[算] ", { fontSize: 9.0, bold: true, color: "1F4E79" }),
        rt("存量算力微调 $Δf_i$ 与变更流速率配额\n", { fontSize: 8.9 }),
        rt("[网] ", { fontSize: 9.0, bold: true, color: "1F4E79" }),
        rt("重刷指示 $η_i$、相位微调 $Δ\\mathbf{s}_i$", { fontSize: 8.9 })
      ),
      mech: joinRuns(
        rt("非可分耦合机理：\n", { fontSize: 9.0, bold: true }),
        rt("由实时李雅普诺夫值 $V_i(k_{sw})$ 导出安全时延偏移半径，锁死高危存量流，仅微调宽裕流腾挪窗口", { fontSize: 8.7 })
      ),
      algo: joinRuns(
        rt("求解方法：", { fontSize: 9.0, bold: true }),
        rt("裕度预筛 + 稀疏惩罚增量锥规划\n", { fontSize: 9.0, bold: true, color: "1F4E79" }),
        rt("冻结紧迫变量，最小化 GCL 重刷且零超差过渡", { fontSize: 8.7 })
      ),
    },
  ];

  cols.forEach((c) => {
    addBox(slide, pres, c.x, 1.06, 3.85, 3.28, "FFFFFF", "262626", 1.0, true);
    addBox(slide, pres, c.x + 0.12, 1.15, 3.61, 0.54, "D9E1F2", "000000", 1.0, false);
    slide.addText(joinRuns(
      rt(c.stage + "\n", { fontSize: 8.6, color: "262626" }),
      rt(c.title, { fontSize: 10.3, bold: true, color: "000000" })
    ), { x: c.x + 0.20, y: 1.15, w: 3.45, h: 0.54, align: "center", valign: "middle", margin: 0 });

    addBox(slide, pres, c.x + 0.12, 1.76, 3.61, 0.98, "FFFFFF", "000000", 0.9, false);
    slide.addText(c.vars, { x: c.x + 0.26, y: 1.80, w: 3.33, h: 0.90, align: "left", valign: "middle", margin: 0 });

    addBox(slide, pres, c.x + 0.12, 2.81, 3.61, 0.74, "F9F9F9", "000000", 0.9, false);
    slide.addText(c.mech, { x: c.x + 0.26, y: 2.85, w: 3.33, h: 0.66, align: "left", valign: "middle", margin: 0 });

    addBox(slide, pres, c.x + 0.12, 3.62, 3.61, 0.62, "E2EFDA", "000000", 0.9, false);
    slide.addText(c.algo, { x: c.x + 0.26, y: 3.65, w: 3.33, h: 0.56, align: "left", valign: "middle", margin: 0 });
  });

  // Stage progression arrows
  addArrowH(slide, pres, 4.40, 2.68, 0.34, "000000", 1.3, false, false);
  addArrowH(slide, pres, 8.59, 2.52, 0.34, "000000", 1.3, false, false);
  addArrowH(slide, pres, 8.59, 2.88, 0.34, "1F4E79", 1.3, true, false);

  // Cross-Chapter Parameter Closed-Loop Bus (y: 4.46, h: 0.40 -> bottom: 4.86)
  addBox(slide, pres, 0.55, 4.46, 12.23, 0.40, "FFF2CC", "000000", 0.95, false);
  slide.addText(joinRuns(
    rt("跨章闭环接口：", { fontSize: 9.0, bold: true }),
    rt("① 点一 → 点二/三：基准 $(T_i^*, τ_i^*, K_i^*)$ 与李雅普诺夫矩阵 $P_i^* = (Σ_i^*)^{-1}$  |  ② 点二 → 点三：实时值 $V_i(z_i)$  |  ③ 点三 → 点二：回写 $(K_i^{new}, P_i^{new})$", { fontSize: 8.6 })
  ), { x: 0.70, y: 4.46, w: 11.93, h: 0.40, align: "center", valign: "middle", margin: 0 });

  // Generous 0.40" vertical gap (y: 4.86 -> 5.26) for non-colliding <-> arrows!
  addArrowV(slide, pres, c1x, 4.88, 0.36, "000000", 1.1, false, true);
  addArrowV(slide, pres, c2x, 4.88, 0.36, "000000", 1.1, false, true);
  addArrowV(slide, pres, c3x, 4.88, 0.36, "000000", 1.1, false, true);

  // Bottom Physical System Layer (y: 5.26, h: 1.64 -> bottom: 6.90)
  // Place header badge at x=3.45..6.35 cleanly between c1x (2.475) and c2x (6.665) so zero arrow overlaps it!
  addBox(slide, pres, 0.55, 5.26, 12.23, 1.64, "FFFFFF", "000000", 1.0, true);
  addBox(slide, pres, 3.10, 5.14, 2.95, 0.24, "FFFFFF", "000000", 0.85, false);
  slide.addText("底层物理承载系统映射（纯 Python 闭环仿真底座）", {
    x: 3.12, y: 5.14, w: 2.91, h: 0.24, fontFace: CN_FONT, fontSize: 8.5, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });

  // Physical Block A
  addBox(slide, pres, 0.78, 5.50, 2.85, 1.24, "F9F9F9", "000000", 1.1, false);
  slide.addText(joinRuns(
    rt("工业现场执行与传感层\n", { fontSize: 9.8, bold: true }),
    rt("• 多异构闭环对象（伺服轴 / 机械臂）\n• 传感器周期采样，执行器零阶保持\n• 应用确定性契约：$3σ ≤ ε^{tol}$，衰减率 $χ_i$", { fontSize: 8.5 })
  ), { x: 0.94, y: 5.56, w: 2.54, h: 1.12, align: "left", valign: "middle", margin: 0 });
  addCircleNum(slide, pres, 3.41, 5.72, "1");

  addArrowH(slide, pres, 3.63, 5.88, 1.02, "1F4E79", 1.2, false, false);
  slide.addText("上行传感帧", { x: 3.63, y: 5.62, w: 1.02, h: 0.22, fontFace: CN_FONT, fontSize: 8.2, color: "1F4E79", align: "center", margin: 0 });
  addArrowH(slide, pres, 3.63, 6.34, 1.02, "C00000", 1.2, true, false);
  slide.addText("下行指令帧", { x: 3.63, y: 6.39, w: 1.02, h: 0.22, fontFace: CN_FONT, fontSize: 8.2, color: "C00000", align: "center", margin: 0 });

  // Physical Block B
  addBox(slide, pres, 4.65, 5.50, 4.02, 1.24, "F9F9F9", "000000", 1.1, false);
  slide.addText(joinRuns(
    rt("车间多跳确定性交换网（TSN 承载层）\n", { fontSize: 9.8, bold: true }),
    rt("• $4$–$6$ 台交换机汇聚拓扑，IEEE 802.1AS 时钟同步\n• 802.1Qbv 时间感知门控表（GCL）独占时隙转发\n• 周期控制流与突发非实时背景流量同网隔离共存", { fontSize: 8.5 })
  ), { x: 4.82, y: 5.56, w: 3.68, h: 1.12, align: "left", valign: "middle", margin: 0 });
  addCircleNum(slide, pres, 8.45, 5.72, "2");

  addArrowH(slide, pres, 8.67, 5.88, 1.02, "1F4E79", 1.2, false, false);
  slide.addText("汇聚接入", { x: 8.67, y: 5.62, w: 1.02, h: 0.22, fontFace: CN_FONT, fontSize: 8.2, color: "1F4E79", align: "center", margin: 0 });
  addArrowH(slide, pres, 8.67, 6.34, 1.02, "C00000", 1.2, true, false);
  slide.addText("门控消抖下发", { x: 8.67, y: 6.39, w: 1.02, h: 0.22, fontFace: CN_FONT, fontSize: 8.2, color: "C00000", align: "center", margin: 0 });

  // Physical Block C
  addBox(slide, pres, 9.69, 5.50, 2.90, 1.24, "F9F9F9", "000000", 1.1, false);
  slide.addText(joinRuns(
    rt("边缘虚拟化算力池与管控面\n", { fontSize: 9.8, bold: true }),
    rt("• 实时 vPLC 控制容器池（配额 $f_i$）\n• 非实时工业 AI 混部任务同池共享\n• IEEE 802.1Qcc CUC/CNC 集中编排器", { fontSize: 8.5 })
  ), { x: 9.85, y: 5.56, w: 2.58, h: 1.12, align: "left", valign: "middle", margin: 0 });
  addCircleNum(slide, pres, 12.37, 5.72, "3");

  slide.addText("图 1-2  本文主要研究内容与工业网算控系统全生命周期映射框架。", {
    x: 0.55, y: 7.02, w: 12.23, h: 0.32, fontFace: "SimSun", fontSize: 11, color: "000000", align: "center", valign: "middle", margin: 0,
  });
}

// ============================================================================
// SLIDE 2: 研究点一核心原理图（图 3-1）
// ============================================================================
function buildSlide2_Point1Architecture(pres) {
  const slide = pres.addSlide();
  slide.background = { color: "FFFFFF" };

  // --- Panel (a): 单控制周期端到端时序因果链与门控消抖机理 ---
  addBox(slide, pres, 0.55, 0.24, 12.23, 2.90, "FFFFFF", "000000", 1.0, true);
  addBox(slide, pres, 0.70, 0.12, 4.95, 0.24, "FFFFFF", "000000", 0.85, false);
  slide.addText("（a）单控制周期端到端网算控时序因果链与门控吸收计算抖动机理", {
    x: 0.72, y: 0.12, w: 4.91, h: 0.24, fontFace: CN_FONT, fontSize: 8.8, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });

  const axY = 1.54;
  addArrowH(slide, pres, 0.90, axY, 11.50, "000000", 1.2, false, false);
  slide.addText(rt("时间 $t$", { fontSize: 8.8, bold: true }), { x: 12.10, y: axY + 0.06, w: 0.60, h: 0.22, margin: 0 });

  const xStart = 1.20;
  const xEnd = 11.80;
  const xTau = 8.45;

  addSegV(slide, pres, xStart, 0.62, 1.76, "333333", 0.9, true);
  addSegV(slide, pres, xTau, 0.62, 1.76, "C00000", 1.0, true);
  addSegV(slide, pres, xEnd, 0.62, 1.76, "333333", 0.9, true);

  // Stage blocks above time axis (y: 0.88, h: 0.54)
  addBox(slide, pres, 1.20, 0.88, 0.88, 0.54, "D9E1F2", "000000", 0.9, false);
  slide.addText(rt("传感采样\n$a_i$", { fontSize: 8.3, bold: true }), { x: 1.24, y: 0.88, w: 0.80, h: 0.54, align: "center", valign: "middle", margin: 0 });

  addBox(slide, pres, 2.08, 0.88, 1.80, 0.54, "BDD7EE", "000000", 0.9, false);
  slide.addText(rt("上行零等待门控转发\n$o_{i,1..H}^{up}$", { fontSize: 8.3, bold: true }), { x: 2.14, y: 0.88, w: 1.68, h: 0.54, align: "center", valign: "middle", margin: 0 });

  addBox(slide, pres, 3.88, 0.88, 1.65, 0.54, "FCE4D6", "000000", 0.9, false);
  slide.addText(rt("边缘 vPLC 计算\n$t_i^c ≤ c_i / f_i$", { fontSize: 8.3, bold: true }), { x: 3.94, y: 0.88, w: 1.53, h: 0.54, align: "center", valign: "middle", margin: 0 });

  addBox(slide, pres, 5.53, 0.88, 1.15, 0.54, "FFF2CC", "000000", 0.9, true);
  slide.addText(rt("门控消抖窗\n等 $o_{i,1}^{dn}$ 开启", { fontSize: 8.0, bold: true }), { x: 5.61, y: 0.88, w: 0.99, h: 0.54, align: "center", valign: "middle", margin: 0 });

  addBox(slide, pres, 6.68, 0.88, 1.77, 0.54, "BDD7EE", "000000", 0.9, false);
  slide.addText(rt("下行零等待门控转发\n$o_{i,1..H'}^{dn}$", { fontSize: 8.3, bold: true }), { x: 6.74, y: 0.88, w: 1.65, h: 0.54, align: "center", valign: "middle", margin: 0 });

  // Total deterministic delay brace/double-arrow above [xStart, xTau] (y=0.52 -> 0.16" clear below header badge!)
  addArrowH(slide, pres, xStart, 0.64, xTau - xStart, "C00000", 1.0, false, true);
  addBox(slide, pres, 3.60, 0.50, 2.55, 0.26, "FFFFFF", "C00000", 0.85, false);
  slide.addText(rt("确定性闭环总时延 $τ_i$（精确常数）", { fontSize: 8.3, bold: true, color: "C00000" }), {
    x: 3.65, y: 0.50, w: 2.45, h: 0.26, align: "center", valign: "middle", margin: 0,
  });

  // Actuator ZOH Hold Bars below time axis
  addBox(slide, pres, xStart, 1.70, xTau - xStart, 0.60, "EDEDED", "000000", 0.9, false);
  slide.addText(
    rt("执行器前段保持上一拍指令：$u_i(t) = u_i(k - 1)$  （在途时延段 $[0, τ_i)$）", { fontSize: 8.7, bold: true }),
    { x: xStart + 0.16, y: 1.70, w: xTau - xStart - 0.32, h: 0.60, align: "center", valign: "middle", margin: 0 }
  );

  addBox(slide, pres, xTau, 1.70, xEnd - xTau, 0.60, "E2EFDA", "000000", 0.9, false);
  slide.addText(
    rt("切换新指令（时延补偿增广反馈）：\n$u_i(k) = -K_{x,i} x_i(k) - K_{u,i} u_i(k - 1)$", { fontSize: 8.4, bold: true }),
    { x: xTau + 0.12, y: 1.70, w: xEnd - xTau - 0.24, h: 0.60, align: "center", valign: "middle", margin: 0 }
  );

  slide.addText(rt("$kT_i$（采样起点 $a_i$）", { fontSize: 8.4 }), { x: xStart - 0.45, y: 2.44, w: 1.55, h: 0.26, align: "center", margin: 0 });
  slide.addText(rt("$kT_i + τ_i$（动作生效点）", { fontSize: 8.4, bold: true, color: "C00000" }), { x: xTau - 0.90, y: 2.44, w: 1.80, h: 0.26, align: "center", margin: 0 });
  slide.addText(rt("$(k+1)T_i$（下一拍起点）", { fontSize: 8.4 }), { x: xEnd - 0.85, y: 2.44, w: 1.65, h: 0.26, align: "center", margin: 0 });

  // --- Panel (b): IEEE 802.1Qcc CUC-CNC 双共识 ADMM 交替求解流水线 ---
  addBox(slide, pres, 0.55, 3.34, 12.23, 3.54, "FFFFFF", "000000", 1.0, true);
  addBox(slide, pres, 0.70, 3.22, 5.20, 0.24, "FFFFFF", "000000", 0.85, false);
  slide.addText("（b）对齐 IEEE 802.1Qcc 架构的 CUC–CNC 双共识 ADMM 交替求解流水线", {
    x: 0.72, y: 3.22, w: 5.16, h: 0.24, fontFace: CN_FONT, fontSize: 8.8, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });

  // Module 1: CUC Control Tuning Block
  addBox(slide, pres, 0.78, 3.60, 3.22, 2.36, "F9F9F9", "000000", 1.05, false);
  addBox(slide, pres, 0.78, 3.60, 3.22, 0.42, "D9E1F2", "000000", 1.05, false);
  slide.addText("CUC 控制整定子块（各回路并行）", {
    x: 1.04, y: 3.60, w: 2.90, h: 0.42, fontFace: CN_FONT, fontSize: 9.4, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });
  addCircleNum(slide, pres, 0.96, 3.81, "1");
  slide.addText(joinRuns(
    rt("1) 离线价值制表（小规模 SDP）：\n", { fontSize: 8.6, bold: true }),
    rt("由 Schur 补协方差/衰减 LMI 求最优增益 $K_i$，解李雅普诺夫方程得精确价值曲面 $J_i^*(T_m, ϑ)$；\n", { fontSize: 8.3 }),
    rt("2) 在线快速查表更新（ms 级）：\n", { fontSize: 8.6, bold: true }),
    rt("依据当前对偶乘子 $(λ_i, μ_i)$ 权衡控制误差与资源开销，输出控制侧期望 $(b̂_i, ϑ_i)$。", { fontSize: 8.3 })
  ), { x: 0.95, y: 4.14, w: 2.88, h: 1.72, align: "left", valign: "top", paraSpaceAfter: 4, margin: 0 });

  // Module 2: Dual Consensus Multiplier Coordinator
  addBox(slide, pres, 4.94, 3.60, 3.44, 2.36, "FFF2CC", "000000", 1.05, false);
  addBox(slide, pres, 4.94, 3.60, 3.44, 0.42, "F8CBAD", "000000", 1.05, false);
  slide.addText("双共识对偶乘子协调模块（ADMM 对偶步）", {
    x: 5.16, y: 3.60, w: 3.16, h: 0.42, fontFace: CN_FONT, fontSize: 9.4, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });
  addCircleNum(slide, pres, 5.11, 3.81, "2");
  slide.addText(joinRuns(
    rt("• 时延对偶乘子更新：\n", { fontSize: 8.6, bold: true }),
    rt("   $λ_i ← λ_i + ρ(τ_i - ϑ_i)$\n", { fontSize: 8.6 }),
    rt("• 周期对偶乘子更新：\n", { fontSize: 8.6, bold: true }),
    rt("   $μ_i ← μ_i + ρ_b(b_i - b̂_i)$\n", { fontSize: 8.6 }),
    rt("• 双向互济：", { fontSize: 8.5, bold: true, color: "C00000" }),
    rt("拥塞致 $λ_i↑$ → 宽裕回路放宽时延重整定增益，紧缺回路获算力倾斜与早发门控。", { fontSize: 8.2 })
  ), { x: 5.11, y: 4.12, w: 3.10, h: 1.74, align: "left", valign: "top", paraSpaceAfter: 3, margin: 0 });

  // Module 3: CNC + Edge Computing MISOCP Block
  addBox(slide, pres, 9.32, 3.60, 3.24, 2.36, "F9F9F9", "000000", 1.05, false);
  addBox(slide, pres, 9.32, 3.60, 3.24, 0.42, "D9E1F2", "000000", 1.05, false);
  slide.addText("CNC + 边缘算网联合编排子块", {
    x: 9.54, y: 3.60, w: 2.96, h: 0.42, fontFace: CN_FONT, fontSize: 9.4, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });
  addCircleNum(slide, pres, 9.49, 3.81, "3");
  slide.addText(joinRuns(
    rt("1) 算维确定性速率旋转二阶锥：\n", { fontSize: 8.6, bold: true }),
    rt("   $f_i t_i^c ≥ c_i$，且总配额 $∑ f_i ≤ F_{max}$；\n", { fontSize: 8.3 }),
    rt("2) 网维 Korst 谐波无冲突线性化：\n", { fontSize: 8.6, bold: true }),
    rt("   单整数变量 $n_{ij}^e$ + Big-M 约束 + 非 TT 保护伪流；\n", { fontSize: 8.3 }),
    rt("3) 集中式 MISOCP 输出 $(b_i, f_i, \\mathbf{s}_i, τ_i)$。", { fontSize: 8.5, bold: true })
  ), { x: 9.49, y: 4.14, w: 2.90, h: 1.72, align: "left", valign: "top", paraSpaceAfter: 4, margin: 0 });

  // Bidirectional Coupling Arrows (0.94" wide gaps!)
  addArrowH(slide, pres, 4.00, 4.52, 0.94, "1F4E79", 1.15, false, false);
  slide.addText(rt("期望 $(b̂_i, ϑ_i)$", { fontSize: 7.5 }), { x: 4.04, y: 4.24, w: 0.86, h: 0.24, align: "center", margin: 0 });
  addArrowH(slide, pres, 4.00, 5.24, 0.94, "C00000", 1.15, true, false);
  slide.addText(rt("乘子 $(λ_i, μ_i)$", { fontSize: 7.5, color: "C00000" }), { x: 4.04, y: 5.29, w: 0.86, h: 0.24, align: "center", margin: 0 });

  addArrowH(slide, pres, 8.38, 4.52, 0.94, "1F4E79", 1.15, true, false);
  slide.addText(rt("实际 $(b_i, τ_i)$", { fontSize: 7.5 }), { x: 8.42, y: 4.24, w: 0.86, h: 0.24, align: "center", margin: 0 });
  addArrowH(slide, pres, 8.38, 5.24, 0.94, "C00000", 1.15, false, false);
  slide.addText(rt("共识量与乘子", { fontSize: 7.5, color: "C00000" }), { x: 8.42, y: 5.29, w: 0.86, h: 0.24, align: "center", margin: 0 });

  // Module 4: Bottom Convergence Refinement & Cross-Chapter Output Bar
  addArrowV(slide, pres, 6.65, 5.96, 0.24, "000000", 1.15, false, false);
  addBox(slide, pres, 0.80, 6.20, 11.74, 0.52, "E2EFDA", "000000", 1.05, false);
  addCircleNum(slide, pres, 1.04, 6.46, "4");
  slide.addText(joinRuns(
    rt("收敛精修与跨章输出：", { fontSize: 9.0, bold: true }),
    rt("当 $|τ_i - ϑ_i| ≤ ε$ 且 $b_i = b̂_i$ 收敛后，重解精确 SDP 输出全局最优 $(T_i^*, K_i^*, f_i^*, \\mathrm{GCL})$，并传递李雅普诺夫稳定证书 $P_i^* = (Σ_i^*)^{-1}$。", { fontSize: 8.8 })
  ), { x: 1.26, y: 6.20, w: 11.12, h: 0.52, align: "left", valign: "middle", margin: 0 });

  slide.addText("图 3-1  面向 TSN 的单周期端到端时序因果链与 CUC–CNC 双共识联合调度架构。", {
    x: 0.55, y: 7.02, w: 12.23, h: 0.32, fontFace: "SimSun", fontSize: 11, color: "000000", align: "center", valign: "middle", margin: 0,
  });
}

// ============================================================================
// SLIDE 3: 传统“三步串行分开调度” vs 本文“三维非可分联合调度”机理对比图（图 1-1）
// ============================================================================
function buildSlide3_PainPointComparison(pres) {
  const slide = pres.addSlide();
  slide.background = { color: "FFFFFF" };

  // Left Panel
  addBox(slide, pres, 0.55, 0.30, 5.85, 6.48, "FFFFFF", "000000", 1.0, true);
  addBox(slide, pres, 0.75, 0.46, 5.45, 0.52, "EDEDED", "000000", 1.0, false);
  slide.addText("（a）传统“三步串行分开调度”（单段传输确定性思维）", {
    x: 0.75, y: 0.46, w: 5.45, h: 0.52, fontFace: CN_FONT, fontSize: 10.5, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });

  addBox(slide, pres, 1.00, 1.18, 4.95, 0.92, "FFFFFF", "000000", 1.0, false);
  slide.addText(joinRuns(
    rt("步骤 1（控制孤立设计）：\n", { fontSize: 9.4, bold: true }),
    rt("忽略真实算网拥塞，预先固定最短周期 $T_i$ 与零时延/标称增益 $K_0$，硬切严苛总时延预算（如 $1$ ms 周期仅容忍 $0.16$ ms 时延）", { fontSize: 8.7 })
  ), { x: 1.18, y: 1.24, w: 4.59, h: 0.80, align: "left", valign: "middle", margin: 0 });
  addArrowV(slide, pres, 3.475, 2.10, 0.34, "000000", 1.2, false, false);
  slide.addText("单向硬塞时延预算（无反向调节）", { x: 3.60, y: 2.15, w: 2.48, h: 0.24, fontFace: CN_FONT, fontSize: 8.1, color: "595959", margin: 0 });

  addBox(slide, pres, 1.00, 2.44, 4.95, 0.86, "FFFFFF", "000000", 1.0, false);
  slide.addText(joinRuns(
    rt("步骤 2（算力静态切分）：\n", { fontSize: 9.4, bold: true }),
    rt("工程师凭经验均分或保守预留计算预算，不感知网络瓶颈与控制稳定裕度差异", { fontSize: 8.7 })
  ), { x: 1.18, y: 2.50, w: 4.59, h: 0.74, align: "left", valign: "middle", margin: 0 });
  addArrowV(slide, pres, 3.475, 3.30, 0.34, "000000", 1.2, false, false);
  slide.addText("扣减计算耗时后剩余窄时延窗", { x: 3.60, y: 3.35, w: 2.48, h: 0.24, fontFace: CN_FONT, fontSize: 8.1, color: "595959", margin: 0 });

  addBox(slide, pres, 1.00, 3.64, 4.95, 0.86, "FFFFFF", "000000", 1.0, false);
  slide.addText(joinRuns(
    rt("步骤 3（TSN 被动排表）：\n", { fontSize: 9.4, bold: true }),
    rt("汇聚链路在极窄残余时延窗下求解 GCL，一旦窗口冲突即直接宣告调度无解", { fontSize: 8.7 })
  ), { x: 1.18, y: 3.70, w: 4.59, h: 0.74, align: "left", valign: "middle", margin: 0 });

  addArrowV(slide, pres, 3.475, 4.50, 0.38, "C00000", 1.2, false, false);
  addBox(slide, pres, 0.85, 4.88, 5.25, 1.64, "FCE4D6", "C00000", 1.1, false);
  slide.addText(joinRuns(
    rt("三大工程失效死结：\n", { fontSize: 9.6, bold: true, color: "C00000" }),
    rt("1. 可行域坍缩：", { fontSize: 8.9, bold: true }), rt("保守内接矩形切分浪费互补弹性，高负载准入率骤降；\n", { fontSize: 8.7 }),
    rt("2. 时延-增益失配：", { fontSize: 8.9, bold: true }), rt("真实时延偏离预设点（偏大或偏小）均会引发闭环震荡；\n", { fontSize: 8.7 }),
    rt("3. 动态与变更脆弱：", { fontSize: 8.9, bold: true }), rt("算力混部抢占或产线换型重排时易诱发连锁失稳越界。", { fontSize: 8.7 })
  ), { x: 1.03, y: 4.94, w: 4.89, h: 1.52, align: "left", valign: "middle", paraSpaceAfter: 2, margin: 0 });

  // Right Panel
  addBox(slide, pres, 6.93, 0.30, 5.85, 6.48, "FFFFFF", "000000", 1.0, true);
  addBox(slide, pres, 7.13, 0.46, 5.45, 0.52, "D9E1F2", "000000", 1.0, false);
  slide.addText("（b）本文“网算控三维非可分联合调度”（应用确定性思维）", {
    x: 7.13, y: 0.46, w: 5.45, h: 0.52, fontFace: CN_FONT, fontSize: 10.5, bold: true, color: "000000", align: "center", valign: "middle", margin: 0,
  });

  // Top Control Node
  addBox(slide, pres, 8.20, 1.14, 3.30, 0.82, "FFFFFF", "000000", 1.05, false);
  slide.addText(joinRuns(
    rt("【控维自由度】\n", { fontSize: 9.4, bold: true, color: "1F4E79" }),
    rt("谐波周期 $T_i$、补偿增益 $K_i$、触发 $γ_i(k)$", { fontSize: 8.8 })
  ), { x: 8.34, y: 1.18, w: 3.02, h: 0.74, align: "center", valign: "middle", margin: 0 });

  // Generous 0.36" vertical <-> arrow
  addArrowV(slide, pres, 9.85, 1.96, 0.36, "000000", 1.15, false, true);

  // Central Coupled Core Box
  addBox(slide, pres, 7.45, 2.32, 4.80, 0.94, "FFF2CC", "000000", 1.15, false);
  slide.addText(joinRuns(
    rt("统一非可分闭环动力学与稳定标尺核心\n", { fontSize: 9.4, bold: true }),
    rt("增广矩阵 $A_{cl,i}(T_i, K_i, f_i, \\mathbf{s}_i)$  +  李雅普诺夫标尺 $V_i = z_i^T P_i^* z_i$", { fontSize: 8.8 })
  ), { x: 7.60, y: 2.36, w: 4.50, h: 0.86, align: "center", valign: "middle", margin: 0 });

  // Generous 0.36" vertical <-> arrows down to Compute & Network
  addArrowV(slide, pres, 8.36, 3.26, 0.36, "000000", 1.15, false, true);
  addArrowV(slide, pres, 11.34, 3.26, 0.36, "000000", 1.15, false, true);

  // Bottom-Left Compute Box & Bottom-Right Network Box (0.56" horizontal gap for clean <-> arrow!)
  addBox(slide, pres, 7.15, 3.62, 2.42, 0.82, "FFFFFF", "000000", 1.05, false);
  slide.addText(joinRuns(
    rt("【算维自由度】\n", { fontSize: 9.3, bold: true, color: "1F4E79" }),
    rt("速率 $f_i$ / 瞬时配额 $α_i(k)$", { fontSize: 8.6 })
  ), { x: 7.28, y: 3.66, w: 2.16, h: 0.74, align: "center", valign: "middle", margin: 0 });

  addBox(slide, pres, 10.13, 3.62, 2.42, 0.82, "FFFFFF", "000000", 1.05, false);
  slide.addText(joinRuns(
    rt("【网维自由度】\n", { fontSize: 9.3, bold: true, color: "1F4E79" }),
    rt("门控 $\\mathbf{s}_i$ / 弹性时隙 $β_i(k)$", { fontSize: 8.6 })
  ), { x: 10.26, y: 3.66, w: 2.16, h: 0.74, align: "center", valign: "middle", margin: 0 });

  addArrowH(slide, pres, 9.57, 4.03, 0.56, "000000", 1.15, false, true);

  // Connected Orthogonal Collector Bus into Bottom Green Summary Box (ZERO floating arrow!)
  addSegV(slide, pres, 8.36, 4.44, 0.18, "2E7D32", 1.15);
  addSegV(slide, pres, 11.34, 4.44, 0.18, "2E7D32", 1.15);
  addSegH(slide, pres, 8.36, 4.62, 11.34 - 8.36, "2E7D32", 1.15);
  addArrowV(slide, pres, 9.85, 4.62, 0.26, "2E7D32", 1.2, false, false);

  addBox(slide, pres, 7.20, 4.88, 5.30, 1.64, "E2EFDA", "2E7D32", 1.1, false);
  slide.addText(joinRuns(
    rt("三维协同增益（直接锚定端到端应用确定性）：\n", { fontSize: 9.6, bold: true, color: "1E5631" }),
    rt("1. 可行时延域扩张 2–6 倍：", { fontSize: 8.9, bold: true }), rt("$1$ ms 周期容忍时延由 $0.16$ ms 扩至 $0.98$ ms；\n", { fontSize: 8.7 }),
    rt("2. 双向跨维互补：", { fontSize: 8.9, bold: true }), rt("以控让资源（重整定增益放宽时延）、以算补网、以网保控；\n", { fontSize: 8.7 }),
    rt("3. 全周期稳定闭环：", { fontSize: 8.9, bold: true }), rt("部署高准入、运行抗混部抢占、换型/故障零超差无感重构。", { fontSize: 8.7 })
  ), { x: 7.38, y: 4.94, w: 4.94, h: 1.52, align: "left", valign: "middle", paraSpaceAfter: 2, margin: 0 });

  slide.addText("图 1-1  传统“三步串行分开调度”与本文“网算控三维非可分联合调度”机理对比。", {
    x: 0.55, y: 7.02, w: 12.23, h: 0.32, fontFace: "SimSun", fontSize: 11, color: "000000", align: "center", valign: "middle", margin: 0,
  });
}

async function main() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.author = "BUPT Master Thesis";
  pres.title = "工业应用确定性网算控调度研究 - 核心原理与总体框架可编辑矢量图";

  buildSlide1_OverallFramework(pres);
  buildSlide2_Point1Architecture(pres);
  buildSlide3_PainPointComparison(pres);

  const outPath = "d:/毕业论文/figures/核心原理与总体框架图_可编辑矢量.pptx";
  await pres.writeFile({ fileName: outPath });
  console.log("Saved polished editable diagrams PPTX:", outPath);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
