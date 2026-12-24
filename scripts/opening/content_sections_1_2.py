# -*- coding: utf-8 -*-
"""Cover page, basic info table, Section 1 (立题依据 + 主要参考文献), and Section 2 (研究内容和目标 >=2500字)."""

import os
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx_helpers import (
    set_run_style,
    set_para_format,
    clear_cell_keep_header,
    add_sub_heading,
    add_body_para,
    add_ref_para,
    add_figure,
    add_three_line_table,
)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FIG_1_1 = os.path.join(ROOT, "figures", "report", "docx_fig_1_1_serial_vs_joint.png")
FIG_2_1 = os.path.join(ROOT, "figures", "report", "docx_fig_2_1_framework.png")


def fill_cover_and_info_table(doc):
    """Fill known BUPT cover fields with centered continuous underlines, plus Table [24] title & type."""
    body = doc._body._body
    top_children = list(body)

    # Cover fields [11..18]: uniform 3-tab stops (left @ 3040, center @ 5440, right @ 7840; ind @ 1240)
    # Fits 16-char 14pt research direction cleanly on 1 line, centered symmetrically on A4 paper.
    cover_fills = {
        11: ("学    号：", "2025140191"),
        12: ("姓    名：", "王奕凯"),
        13: ("学生类别：", "专业学位"),
        14: ("学    院：", "信息与通信工程学院"),
        15: ("学科/专业：", "信息与通信工程"),
        16: ("研究方向：", "面向工业应用确定性的网算控协同机制研究"),
        17: ("导师姓名：", ""),
        18: ("攻读学位：", "硕士"),
    }
    for idx, (label, val) in cover_fills.items():
        p_el = top_children[idx]
        pPr = p_el.find(qn("w:pPr"))
        ind = pPr.find(qn("w:ind"))
        if ind is not None:
            pPr.remove(ind)
        pPr.append(parse_xml(f'<w:ind {nsdecls("w")} w:left="940"/>'))
        old_tabs = pPr.find(qn("w:tabs"))
        if old_tabs is not None:
            pPr.remove(old_tabs)
        pPr.append(
            parse_xml(
                f'<w:tabs {nsdecls("w")}>'
                f'  <w:tab w:val="left" w:pos="2740"/>'
                f'  <w:tab w:val="center" w:pos="5440"/>'
                f'  <w:tab w:val="right" w:pos="8140"/>'
                f'</w:tabs>'
            )
        )
        for r in list(p_el.findall(qn("w:r"))):
            p_el.remove(r)
        from docx.text.paragraph import Paragraph
        p = Paragraph(p_el, doc._body)
        r_lbl = p.add_run(label)
        set_run_style(r_lbl, font_half_pts=28, east_asia="宋体", ascii_font="Times New Roman")
        r_t0 = p.add_run("\t")
        set_run_style(r_t0, font_half_pts=28, east_asia="宋体", ascii_font="Times New Roman")
        r_val = p.add_run(f"\t{val}\t")
        set_run_style(r_val, font_half_pts=28, east_asia="宋体", ascii_font="Times New Roman", underline=True)

    # Cover date [21]: 2026 年 12 月    日
    p_date_el = top_children[21]
    for r in list(p_date_el.findall(qn("w:r"))):
        p_date_el.remove(r)
    from docx.text.paragraph import Paragraph
    p_date = Paragraph(p_date_el, doc._body)
    r_d = p_date.add_run("2026  年  12  月      日")
    set_run_style(r_d, font_half_pts=28, east_asia="宋体", ascii_font="Times New Roman")

    # Table [24]: Row 0 tc[1] = 题目; Row 1 tc[3] = 类型
    tbl_info = doc.tables[0]
    tr0_tcs = tbl_info.rows[0]._tr.findall(qn("w:tc"))
    p_title = Paragraph(tr0_tcs[1].find(qn("w:p")), doc._body)
    for r in list(p_title._p.findall(qn("w:r"))):
        p_title._p.remove(r)
    set_para_format(p_title, align="center", first_line_dxa=0, before_dxa=0, after_dxa=0, line_val=280, line_rule="auto")
    r_ti = p_title.add_run("工业应用确定性网算控调度研究")
    set_run_style(r_ti, font_half_pts=21, bold=True, east_asia="宋体")

    tr1_tcs = tbl_info.rows[1]._tr.findall(qn("w:tc"))
    p_type = Paragraph(tr1_tcs[3].find(qn("w:p")), doc._body)
    for r in list(p_type._p.findall(qn("w:r"))):
        p_type._p.remove(r)
    set_para_format(p_type, align="center", first_line_dxa=0, before_dxa=0, after_dxa=0, line_val=280, line_rule="auto")
    r_ty = p_type.add_run("应用基础研究")
    set_run_style(r_ty, font_half_pts=21, bold=False, east_asia="宋体")


def fill_section_1_rationale(doc):
    """Fill Table 1 (body[26]): 一、立题依据（附主要参考文献目录）（不少于800字）."""
    cell = doc.tables[1].rows[0].cells[0]
    clear_cell_keep_header(cell)

    add_sub_heading(cell, "1.1 选题背景与迫切工程痛点", level=1)
    add_body_para(
        cell,
        "随着新型工业化与智能制造数字化转型的深入推进，传统五层金字塔式工业自动化架构（ISA-95）正加速向扁平化的“云—边—端”融合体系演进。在传统车间控制系统中，精密运动控制长期依赖“一机一专控、专网专用”的封闭模式：控制算法固化在贴近现场机台的专用硬件可编程逻辑控制器（PLC）内，底层通信采用 EtherCAT、PROFINET IRT 等私有协议。此类架构虽在单机内部实现了硬实时闭环，但面临硬件算力扩展受限、异构协议难以互通、产线柔性换型改造成本高昂等突出瓶颈。"
    )
    add_body_para(
        cell,
        "工业互联网产业联盟与中国信息通信研究院发布的《新型工业网络体系架构蓝皮书（2025年）》[1] 和《工业互联网面向应用的确定性技术总体框架蓝皮书》[2] 明确指出，新一代车间工业系统呈现出**“确定承载”**与**“控网算集成”**两大演进趋势：在计算与控制面，现场专用硬件 PLC 的控制逻辑（如精密伺服进给轴位置外环、多轴机械臂协同控制）上移收敛至车间级通用多核边缘服务器，以实时容器或虚拟化 PLC（vPLC）形态集中承载数十条闭环回路，并与机器视觉检测等工业智能任务共享边缘算力池 [1, 19]；在网络转发面，基于标准以太网演进的 IEEE 802.1 时间敏感网络（TSN）依托 IEEE 802.1AS 亚微秒级时钟同步与 IEEE 802.1Qbv 时间感知整形器（TAS）周期性门控列表（GCL），在多跳共享以太网上隔离背景流量冲突并提供确定性转发通道 [3–6]。参照 IEC/IEEE 60802 工业自动化标准 [3]，典型闭环控制报文长 64~256 B、谐波控制周期 1~8 ms；结合边缘工控典型场景与文献 [1, 19, 22]，边缘单次控制计算耗时约 0.15~2.5 ms，物理定位跟踪容差约 0.02~2.0 mm。"
    )
    add_body_para(
        cell,
        "在此背景下，工业系统确定性的内涵正从**单段网络的“传输确定性”演进至端到端闭环的“应用确定性（Application-oriented Determinism, AoD）”**[1, 2]。工业现场真正考核的并非某段网线延迟了零点几毫秒，而是经由“传感采样—上行传输—边缘计算—下行下发—物理执行”全链条闭环后，被控对象的物理跟踪误差能否严格受控于工艺容差上限之内并保持指数收敛裕度。然而，当前工程实践仍普遍沿用**“先定控、再分算、后排网”的三步串行分开调度模式**[1]：先忽略资源竞争独立定死短周期 $T_i$ 与理想零时延增益 $K_i$，再静态预估计算预算，最后将残余时间机械切分为固定网络传输时延预算交由 TSN 排表。如图 1-1 所示，由于网、算、控三维变量在物理动力学与资源负载上呈**强非可分耦合**，串行分开调度会在产线全生命周期内引发三重系统性困境：① **投产部署期**，保守内接时延预算切分堵死了“以算补网、以网补算”弹性，导致高负载下门控排表极易无解，且固定控制增益与真实排表时延 $\\tau_i$ 失配极易诱发“网络零丢包达标、物理机台超调震荡”；② **常态运行期**，通用边缘节点混部 AI 任务抢占算力与突发流挤压带宽时，平稳回路机械周期发包挤兑紧缺资源，致使受外力冲击的危急回路超差；③ **换型与异常期**，在线新增回路或链路故障改道面临“全部固定导致碎片阻塞难以准入”与“全局重排引发相位跳变震荡”的两难矛盾。"
    )

    add_figure(
        cell,
        FIG_1_1,
        "图 1-1  传统“三步串行分开调度”与本文“网算控三维非可分联合调度”机理对比。",
        width_cm=15.4,
    )

    add_sub_heading(cell, "1.2 研究目的、科学意义与应用前景", level=1)
    add_body_para(
        cell,
        "本课题立足信息与通信工程学科视角，将物理受控对象的线性状态空间动力学引入算网资源调度模型作为上层业务 SLA 精确映射器，构建贯穿工业系统**“投产部署期—常态运行期—换型与异常期”**的网算控三维非可分联合调度理论与方法体系。"
    )
    add_body_para(
        cell,
        "**（1）科学理论意义**：第一，突破传统分段时延预算可分离假设，从单周期内输入时延离散增广状态矩阵与稳态协方差界层面揭示采样周期、时延补偿增益、边缘计算速率配额与多跳 TSN 门控偏移之间的非可分互济机理，阐明三维联合调度较串行分开调度大幅扩张可行域的数学本质；第二，针对混合整数门控组合约束与矩阵指数非凸半定约束交织难题，建立对齐 IEEE 802.1Qcc 标准的共识 ADMM 交替分解机制，并以静态期导出的正定李雅普诺夫矩阵 $P_i^* = (\\Sigma_i^*)^{-1}$ 为统一理论接口，贯通运行期毫秒级二阶锥凸化规划与变更期控制裕度感知无扰重配模型。"
    )
    add_body_para(
        cell,
        "**（2）国民经济与智能制造应用前景**：第一，无需盲目升级昂贵的万兆工业交换机或超配边缘服务器，仅通过软件定义跨维协同即可在既有算网硬件上显著提升车间确定性控制业务承载容量；第二，确保每套 TSN 门控表与算力配额均配备严格相位匹配的控制器增益，并在混部算力争用、柔性产线不停产换型及局部故障自愈全过程中守住物理工艺零超差底线，直接服务于我国高端装备制造与新型工业网络车间级升级改造需求。"
    )

    add_sub_heading(cell, "1.3 国内外研究现状及发展趋势", level=1)
    add_body_para(
        cell,
        "近十年国内外围绕确定性网络调度、边缘算网编排及网络化控制开展了系列探索，整体呈现从单域优化向双域及多域融合演进的态势，主要分为四类脉络："
    )
    add_body_para(
        cell,
        "**（1）面向传输确定性的纯网维 TSN 门控调度**：802.1Qbv 全网 GCL 综合属强 NP-hard 问题 [5, 9]。Craciunas 等 [5] 建立了基于 SMT/OMT 的帧级门控防冲突与队列隔离约束体系；Dürr 与 Nayak [6] 提出中间交换机零等待（No-Wait）分组调度模型，仅允许报文在源端网卡等待从而省去中间队列隔离开销；Falk 等 [7]、Gavriluţ 等 [8] 及国内任丰原 [9]、李宗辉 [10]、蔡岳平 [11] 等团队进一步拓展了联合路由与混合流量低复杂度排表。**局限性**：此类研究均将控制流视为周期 $T_i$ 与网络时延上限固定的刚性黑盒，汇聚链路冲突时既无权调配边缘计算速率置换时延，也无法协同调整控制参数。"
    )
    add_body_para(
        cell,
        "**（2）边缘计算与 TSN 的“算 + 网”两维协同编排**：Pop 等 [12] 将分布式控制建模为有向无环图（DAG），联合编排边缘处理器任务时间窗与交换机 GCL 时隙以消除网卡空等。**局限性**：“控”仍被排除在优化环外并退化为静态总时延上限常数，无法量化时延变化对物理跟踪误差的影响，更无法利用增益重整定消解算网瓶颈。"
    )
    add_body_para(
        cell,
        "**（3）网络化控制系统（NCS）与云雾自动化的“通 + 控”协同设计**：Åström 等 [13] 与 Cervin 等（Jitterbug）[14] 奠定了单周期内输入时延分段零阶保持离散化与二次型性能评估基础；张先明与韩清龙等 [15] 系统总结了时延依赖 LMI 镇定方法；关新平与陈彩莲团队 [16–18] 引入全环路信息年龄（AoI）实现信道调度与控制律联合设计；庞智博、金杰等 [19] 提出云雾自动化（Cloud-Fog Automation）架构，Lyu 等 [20] 验证了含历史指令补偿的时延感知控制；Girard [21] 提出动态事件触发控制（ETC）按需削减通信。**局限性**：控制界工作普遍将底层网络简化为抽象带宽或单跳随机信道，忽略了多跳 802.1Qbv 异构谐波门控防冲突、源端门控消抖及多容器 CPU 速率竞争等细粒度约束。"
    )
    add_body_para(
        cell,
        "**（4）控制性能驱动的雾 + TSN 排表与在线增量重配置前沿对标**：最贴近本文的静态工作是 DTU 团队 Barzegaran 与 Pop [22]（*IEEE Access*, 2021），其离线用 Jitterbug 对预先设计好的固定控制器扫描经验退化曲线，再用约束规划排门控表。**但该工作将采样周期 $T_i$ 与反馈增益 $K_i$ 固定在优化环外（伪三维单向适配）**，排表时延稍大即因固定增益相位失配而误判不可行。在动态变更侧，Raagaard 等 [23] 与 Nayak 等 [24]（*IEEE TII*, 2018）研究了 TSN 在线增量流调度，但完全不感知在运控制回路的实时李雅普诺夫值与门控相位跳变冲击，高负载下易诱发在运机台震荡越界。表 1-1 总结了代表性工作与本文方案的核心差距。"
    )

    add_three_line_table(
        cell,
        "表 1-1  国内外代表性研究工作与本文研究方案多维对比",
        ["代表性研究工作", "多跳 802.1Qbv 门控", "边缘算力切分", "周期 $T_i$ 优选", "时延增益重整定", "运行期抗混部扰动", "无扰增量重配", "多维耦合方式"],
        [
            ["Craciunas [5], Dürr [6]", "支持", "不支持", "固定", "无关", "不支持", "不支持", "纯网维独立排表"],
            ["Pop 等 [12]（雾+TSN）", "支持", "任务窗", "固定", "无关", "不支持", "不支持", "算网两维，缺控"],
            ["Nayak 等 [24]（增量TSN）", "支持", "不支持", "固定", "无关", "不支持", "仅网络层重排", "缺控制无扰保护"],
            ["Lu [17], Wang [18], Lyu [20]", "抽象信道", "弱化", "部分", "LMI/AoI", "单侧抗扰", "不支持", "缺多跳门控与算力池"],
            ["Barzegaran & Pop [22]", "支持", "任务窗", "固定", "固定查表", "不支持", "不支持", "控制固定（非真三维）"],
            ["**本文全周期方案**", "**可变周期GCL**", "**速率配额**", "**谐波优选**", "**增广补偿LMI**", "**一步CLF-SOCP**", "**安全半径+无扰**", "**网算控三维同步寻优**"],
        ],
        col_widths_dxa=[1660, 1080, 920, 880, 1020, 980, 980, 1440],
        col_aligns=["left", "center", "center", "center", "center", "center", "center", "left"],
        font_half_pts=18,
    )

    add_sub_heading(cell, "主要参考文献", level=1)
    refs = [
        "[1] 工业互联网产业联盟. 新型工业网络体系架构蓝皮书（2025年）[R]. 北京: 中国信息通信研究院, 2025.",
        "[2] 工业互联网产业联盟. 工业互联网面向应用的确定性技术总体框架蓝皮书[R]. 北京: 中国信息通信研究院, 2023.",
        "[3] IEC/IEEE 60802. Time-Sensitive Networking Profile for Industrial Automation[S]. Geneva: IEC/IEEE, 2024.",
        "[4] IEEE Std 802.1Qcc-2018. Bridges and Bridged Networks—Amendment 31: Stream Reservation Protocol (SRP) Enhancements and Performance Improvements[S]. New York: IEEE, 2018.",
        "[5] Craciunas S S, Oliver R S, Chmelík M, et al. Scheduling real-time communication in IEEE 802.1Qbv time sensitive networks[C]//Proc. 24th Int. Conf. Real-Time Networks and Systems (RTNS). ACM, 2016: 183-192.",
        "[6] Dürr F, Nayak N G. No-wait packet scheduling for IEEE time-sensitive networks (TSN)[C]//Proc. 24th Int. Conf. Real-Time Networks and Systems (RTNS). ACM, 2016: 203-212.",
        "[7] Falk J, Dürr F, Rothermel K. Exploring practical limitations of joint routing and scheduling for TSN with ILP[C]//Proc. IEEE 24th Int. Conf. Embedded and Real-Time Computing Systems and Applications (RTCSA). IEEE, 2018: 136-146.",
        "[8] Gavriluţ V, Zhao L, Raagaard M L, et al. AVB-aware routing and scheduling of time-triggered traffic for TSN[J]. IEEE Access, 2018, 6: 75229-75243.",
        "[9] 张彤, 冯佳琦, 马延滢, 等. 时间敏感网络流量调度综述[J]. 计算机研究与发展, 2022, 59(4): 747-764.",
        "[10] 李宗辉, 杨思琪, 喻敬海, 等. 时间敏感网络中确定性传输技术综述[J]. 软件学报, 2022, 33(11): 4334-4355.",
        "[11] 蔡岳平, 姚宗辰, 李天驰. 时间敏感网络标准与研究综述[J]. 计算机学报, 2021, 44(7): 1379-1397.",
        "[12] Pop P, Raagaard M L, Craciunas S S, et al. Design optimisation of cyber-physical distributed systems using IEEE time-sensitive networks[J]. IET Cyber-Physical Systems: Theory & Applications, 2016, 1(1): 86-94.",
        "[13] Åström K J, Wittenmark B. Computer-Controlled Systems: Theory and Design[M]. 3rd ed. Prentice Hall, 1997.",
        "[14] Cervin A, Henriksson D, Lincoln B, et al. How does control timing affect performance? Analysis and simulation of timing using Jitterbug and TrueTime[J]. IEEE Control Systems Magazine, 2003, 23(3): 16-30.",
        "[15] Zhang X M, Han Q L, Ge X, et al. Networked control systems: A survey of trends and techniques[J]. IEEE/CAA Journal of Automatica Sinica, 2020, 7(1): 1-17.",
        "[16] 关新平, 陈彩莲, 杨博, 等. 工业网络系统的感知-传输-控制一体化: 挑战和进展[J]. 自动化学报, 2019, 45(1): 25-36.",
        "[17] Lu X, Xu Q, Wang X, et al. Full-loop AoI-based joint design of control and deterministic transmission for industrial CPS[J]. IEEE Transactions on Industrial Informatics, 2023, 19(11): 10727-10738.",
        "[18] Wang X, Zhang J, Chen C, et al. Trust-AoI-aware codesign of scheduling and control for edge-enabled IIoT systems[J]. IEEE Transactions on Industrial Informatics, 2024, 20(2): 2833-2842.",
        "[19] Jin J, Yu K, Kua J, et al. Cloud-fog automation: Vision, enabling technologies, and future research directions[J]. IEEE Transactions on Industrial Informatics, 2024, 20(2): 1039-1054.",
        "[20] Lyu H, Bengtsson A, Nilsson S, et al. Latency-aware control for wireless cloud-fog automation: Framework and case study[J]. IEEE Transactions on Automation Science and Engineering, 2025, 22: 5400-5410.",
        "[21] Girard A. Dynamic triggering mechanisms for event-triggered control[J]. IEEE Transactions on Automatic Control, 2015, 60(7): 1992-1997.",
        "[22] Barzegaran M, Pop P. Communication scheduling for control performance in TSN-based fog computing platforms[J]. IEEE Access, 2021, 9: 50782-50797.",
        "[23] Raagaard M L, Pop P, Gutiérrez M, et al. Runtime reconfiguration of time-sensitive networking (TSN) schedules for fog computing[C]//Proc. IEEE Fog World Congress (FWC). IEEE, 2017: 1-6.",
        "[24] Nayak N G, Dürr F, Rothermel K. Incremental flow scheduling and routing in time-sensitive software-defined networks[J]. IEEE Transactions on Industrial Informatics, 2018, 14(5): 2066-2075.",
        "[25] Korst J, Aarts E, Lenstra J K, et al. Periodic multiprocessor scheduling[C]//Proc. PARLE '91, LNCS 505. Springer, 1991: 166-178.",
        "[26] Van Loan C F. Computing integrals involving the matrix exponential[J]. IEEE Transactions on Automatic Control, 1978, 23(3): 395-404.",
        "[27] Boyd S, El Ghaoui L, Feron E, et al. Linear Matrix Inequalities in System and Control Theory[M]. Philadelphia: SIAM, 1994.",
        "[28] Chilali M, Gahinet P. H-infinity design with pole placement constraints: An LMI approach[J]. IEEE Transactions on Automatic Control, 1996, 41(3): 358-367.",
        "[29] Lobo M S, Vandenberghe L, Boyd S, et al. Applications of second-order cone programming[J]. Linear Algebra and its Applications, 1998, 284(1-3): 193-228.",
        "[30] Boyd S, Parikh N, Chu E, et al. Distributed optimization and statistical learning via the alternating direction method of multipliers[J]. Foundations and Trends in Machine Learning, 2011, 3(1): 1-122.",
        "[31] Diamond S, Takapoui R, Boyd S. A general system for heuristic minimization of convex functions over non-convex sets[J]. Optimization Methods and Software, 2018, 33(1): 165-193.",
    ]
    for r_txt in refs:
        add_ref_para(cell, r_txt)


def fill_section_2_contents_and_goals(doc):
    """Fill Table 2 (body[28]): 二、研究内容和目标（重点阐述内容，不少于2500字）."""
    cell = doc.tables[2].rows[0].cells[0]
    clear_cell_keep_header(cell)

    add_sub_heading(cell, "2.1 研究目标与预期效果", level=1)
    add_body_para(
        cell,
        "本课题围绕车间级“边缘虚拟化算力池 + 多跳确定性交换网 + 多异构物理受控设备”闭环场景，致力于打破通信、计算与控制孤立割裂的传统串行预算切分模式，建立一套以**端到端应用确定性（稳态跟踪精度 $3\\sigma$ 容差要求、连续时间指数收敛衰减率 $\\chi_i$ 与执行器抗饱和界）**为直接考核目标的全生命周期网算控三维非可分联合调度理论与算法体系。课题的具体研究目标与预期效果体现在以下三个递进层面："
    )
    add_body_para(
        cell,
        "**（1）投产部署期目标与预期效果**：针对周期性标称控制业务集的初始上线组态问题，建立面向应用确定性的多跳 TSN 网算控协同配置模型与共识 ADMM 交替求解算法，彻底消除“网络排得下但控制相位失配震荡”的隐患。预期在相同多核边缘服务器算力上限 $F_{\\max}$ 与瓶颈汇聚链路带宽配额下，将单回路可容忍闭环时延预算较传统固定增益串行方案拓宽 2~6 倍，使车间网络与边缘算力池可准入承载的异构控制回路数量提升 30% 以上。"
    )
    add_body_para(
        cell,
        "**（2）常态运行期目标与预期效果**：针对业务运行中混部非实时工业 AI 任务突发抢占算力池 $F_{\\mathrm{avail}}(k)$、突发业务流（如高优报警与视觉抓拍流）挤占共享链路可用带宽 $B_{\\mathrm{avail}}(k)$ 以及机械负载随机外力冲击三重并发扰动，构建承接静态基准李雅普诺夫矩阵的单控制周期在线三维动态联合调度器。预期实现单控制周期求解耗时低于 1 ms 的亚毫秒级实时同步决策，在 30%~50% 突发算力受挤压及外力冲击工况下显著压低应用确定性超差违约率与均方根跟踪误差（RMSE），同时通过平稳回路按需跳过传输显著降低平均通信与计算开销。"
    )
    add_body_para(
        cell,
        "**（3）换型与异常期目标与预期效果**：针对柔性制造产线不停产在线接入新工位控制回路或局部链路/节点异常引发存量流紧急改道两类离散结构变更事件，构建控制安全裕度感知与最小门控更新增量重配机制。预期在百毫秒级时间内完成在线增量重排，在保障正常在运存量回路切换过渡期**零超差、零失稳震荡**且全网交换机门控表（GCL）表项改动率最小化的前提下，大幅提升新业务在线准入成功率与故障自愈恢复率。"
    )

    add_sub_heading(cell, "2.2 总体研究架构与全生命周期三阶段闭环递进逻辑", level=1)
    add_body_para(
        cell,
        "本文严格遵循**“网、算、控三维决策变量在同一非可分闭环模型中双向耦合、同步寻优”**的方法论主线，按照工业控制系统全生命周期演进规律规划了三个层层递进、前后衔接的核心研究点（分别对应硕士学位论文第 3、4、5 章；全书共六章：第 1 章绪论、第 2 章网算控耦合机理与基础模型、第 3~5 章三大递进研究点、第 6 章总结与展望）。总体研究内容与底层车间物理承载系统的映射架构如图 2-1 所示，三阶段核心技术要素与跨章耦合接口对照如表 2-1 所示。"
    )

    add_figure(
        cell,
        FIG_2_1,
        "图 2-1  本文主要研究内容与工业网算控系统全生命周期映射框架。",
        width_cm=15.4,
    )

    add_three_line_table(
        cell,
        "表 2-1  全生命周期三个递进研究点核心要素与跨章衔接关系对照",
        ["对比维度", "研究点一（第 3 章）：面向应用确定性的 TSN 网算控协同配置", "研究点二（第 4 章）：随机扰动下网算控动态联合调度", "研究点三（第 5 章）：业务与拓扑变更下网算控无扰增量重配"],
        [
            ["**所处阶段**", "阶段一：投产部署期（全局从零建表）", "阶段二：常态运行期（原位毫秒抗扰）", "阶段三：换型与异常期（不停产无扰增量重配）"],
            ["**面向工况**", "周期性标称控制业务集，多跳 TSN 与边缘 vPLC 算力池", "业务集与路由不变，混部 AI 算力争用、突发流与外力冲击", "柔性产线在线新增控制回路，或局部链路/节点异常存量流改道"],
            ["**三维同步变量**", "【控】周期 $T_i$、补偿增益 $K_i$；【算】速率配额 $f_i$；【网】多跳门控偏移 $\\mathbf{s}_i$", "【控】触发指示 $\\gamma_i(k)$、控制量 $u_i(k)$；【算】瞬时算力 $\\alpha_i(k)$；【网】动态带宽 $\\beta_i(k)$", "【控】过渡/新稳态增益 $(K_i^{\\mathrm{trans}}, K_i^{\\mathrm{new}})$；【算】配额微调 $\\Delta f_i$；【网】更新指示 $\\eta_i$、相位微调 $\\Delta\\mathbf{s}_i$"],
            ["**非可分载体**", "共嵌于闭环增广矩阵 $\\mathcal{A}_{\\mathrm{cl},i}(T_i, K_i, f_i, \\mathbf{s}_i)$ 的双 LMI 与可变周期 Korst 约束", "基于基准评价函数 $V_i(\\tilde{e})=\\tilde{e}^\\top P_i^* \\tilde{e}$ 的一步 CLF 衰减与触发-资源乘积容量约束", "基于实时李雅普诺夫值 $V_i(z(k_{\\mathrm{sw}}))$ 导出的安全时延偏移半径 $\\bar{\\Delta}_i(V_i)$ 与切换过渡周期无越界约束"],
            ["**求解方法**", "对齐 802.1Qcc 的 CUC–CNC 共识 ADMM（离线 SDP 误差映射表 + MISOCP）", "有效变量凸化重构 + 基准时延一阶灵敏度展开 $\\to$ 单步紧凑 SOCP", "控制裕度预筛冻结 + 改动稀疏惩罚增量 MISOCP + SDP 增益精修"],
            ["**跨章衔接**", "向第 4、5 章输出基准 $(T_i^*, \\tau_i^*, K_i^*)$、最优误差映射表 $J_i^*$ 与李雅普诺夫矩阵 $P_i^*=(\\Sigma_i^*)^{-1}$", "以 $P_i^*$ 在线抗扰，并向第 5 章实时上报各存量回路当前李雅普诺夫值 $V_i(z(k))$", "依实时 $V_i(z(k_{\\mathrm{sw}}))$ 低扰动调整接纳变更，完成后回写 $(K_i^{\\mathrm{new}}, P_i^{\\mathrm{new}})$ 交回第 4 章"],
        ],
        col_widths_dxa=[1220, 2580, 2580, 2580],
        col_aligns=["center", "left", "left", "left"],
        font_half_pts=18,
    )

    add_body_para(
        cell,
        "三个研究点并非孤立并列的三个局部场景，而是以**正定李雅普诺夫矩阵 $P_i^* = (\\Sigma_i^*)^{-1}$ 与最优控制误差映射表 $J_i^*(T_i, \\vartheta_i)$** 为核心数学接口构成完整闭环：首先，全网多跳 TSN 门控排表与异构谐波周期优选涉及离散整数防冲突组合约束，求解耗时在秒级，无法在运行中每毫秒重新排表，因此必须由**研究点一**在部署期确立全局最优静态基准 $(T_i^*, \\tau_i^*, K_i^*, \\mathbf{s}_i^*)$ 及刻画闭环收敛特性的李雅普诺夫矩阵 $P_i^*$；其次，TSN 虽消除了网线队列冲突，却无法消除通用边缘服务器上的混部算力争用与机械负载冲击，**研究点二**在原拓扑与周期基准内直接调用 $P_i^*$ 构建一步李雅普诺夫衰减指标，实施亚毫秒级逐周期弹性调度以抵御连续高频随机微扰；最后，当遭遇新工位在线接入或链路故障断路等离散结构变更时，原路径微调无法接纳拓扑/流集变化，而全网重跑点一又会打乱在运设备门控相位，**研究点三**读取点二实时监测的李雅普诺夫状态 $V_i(z(k_{\\mathrm{sw}}))$ 界定每条存量回路的安全调整范围，在不停产前提下完成增量重排并将刷新后的新基准 $(K_i^{\\mathrm{new}}, P_i^{\\mathrm{new}})$ 闭环交回点二继续常态运行。"
    )

    add_sub_heading(cell, "2.3 具体研究内容详述", level=1)

    add_sub_heading(cell, "2.3.1 研究内容一：面向应用确定性的 TSN 网算控协同配置研究（第 3 章）", level=2)
    add_body_para(
        cell,
        "针对产线部署期 $N$ 条异构闭环回路共享车间多跳 IEEE 802.1Qbv TSN 网络与单台多核边缘服务器（vPLC 资源池）的全局准入与静态配置问题，重点开展四方面研究：（1）**端到端时序约束与边缘算力建模**：基于中间交换机零等待（No-Wait）转发机制建立从传感采样起点、上行多跳门控传输、边缘容器确定性计算速率配额求解到下行多跳门控传输的端到端时序关系；利用下行首跳 TSN 门控定时开启特性吸收边缘 CPU 执行耗时波动，使部署期闭环总时延 $\\tau_i$ 成为零抖动精确常数，并将非线性计算耗时约束 $t_i^{\\mathrm{c}} \\ge c_i / f_i$ 重构为旋转二阶锥约束。（2）**单周期内输入时延离散建模与增益整定**：针对 $0 < \\tau_i < T_i$ 引起的单控制周期内新旧指令分段作用效应，推导增广离散状态空间模型；引入利用本地已知上一周期指令、零额外通信开销的时延补偿型增广状态反馈 $u_i(k) = -K_{x,i}x_i(k) - K_{u,i}u_i(k-1)$，通过无附加结构保守性的 Schur 补线性化将稳态协方差界、跨周期公平衰减率 $\\gamma_i^{\\mathrm{stab}}(T_i) = e^{-\\chi_i T_i}$ 及执行器功率界转化为凸半定规划（SDP），离线构建所有固定增益退化曲线的最优下包络——最优控制误差曲线 $J_i^*(T_m, \\vartheta)$，并严格证明协方差上界之逆 $P_i^* = (\\Sigma_i^*)^{-1}$ 构成合格的跨章李雅普诺夫稳定证书。（3）**面向可变周期的多跳门控无冲突线性约束**：将固定周期下的经典 Korst 模最大公约数（GCD）周期窗口无冲突充要定理推广至控制周期 $T_i$ 作为离散决策变量的场景，通过单整数商变量与周期独热选择变量 $b_{i,m}$ 的 Big-M 耦合建立紧凑混合整数线性防冲突约束，并引入固定偏移保护伪流隔离非实时背景业务。（4）**基于 CUC–CNC 共识 ADMM 的联合求解算法**：针对门控整数变量与控制矩阵指数 $e^{A_i(T_i-\\tau_i)}$ 紧耦合难题，设计对齐 IEEE 802.1Qcc 架构的 CUC（并行查表更新期望周期与时延）与 CNC（求解集中式 MISOCP 编排算力与门控）双侧交替协调算法，通过时延乘子 $\\lambda_i$ 与周期乘子 $\\mu_i$ 双向反馈，实现“以控让资源、以算补网、以网补算”的全局协同寻优。"
    )

    add_sub_heading(cell, "2.3.2 研究内容二：随机扰动下网算控动态联合调度研究（第 4 章）", level=2)
    add_body_para(
        cell,
        "针对产线常态运行期面临的物理工况外力冲击、通用边缘节点混部工业 AI 推理任务突发抢占算力池 $F_{\\mathrm{avail}}(k)$ 以及车间突发业务流（如高优报警与视觉抓拍流）挤占共享链路可用带宽 $B_{\\mathrm{avail}}(k)$ 三重实时随机扰动，重点开展三方面研究：（1）**含按需触发与动态时延的误差演化建模**：在每个控制周期同步引入控维闭环触发开关 $\\gamma_i(k) \\in \\{0,1\\}$ 与在线控制量 $u_i(k)$、算维瞬时算力配额 $\\alpha_i(k)$ 及网维动态传输带宽 $\\beta_i(k)$；当 $\\gamma_i(k)=0$ 时平稳回路跳过本周期网络传输并由执行器维持本地预测保持输入，当 $\\gamma_i(k)=1$ 时定量刻画 $\\alpha_i(k)$ 对在线计算时延与有限步迭代求解截断误差上界 $\\varepsilon_i(\\alpha_i)$ 的双重作用。（2）**基于李雅普诺夫衰减约束的在线联合调度模型**：直接以研究点一输出的 $V_i(\\tilde{e}_i(k)) = \\tilde{e}_i(k)^\\top P_i^* \\tilde{e}_i(k)$ 作为实时稳定性评价函数，将运行态应用确定性转化为一步条件期望李雅普诺夫值以不低于 $\\sigma_i = 1 - e^{-2\\chi_i T_i^*}$ 速率衰减的不等式约束，联立触发-算力乘积容量约束 $\\sum_i \\gamma_i \\alpha_i \\le F_{\\mathrm{avail}}(k)$ 与触发-带宽乘积容量约束 $\\sum_i \\gamma_i \\beta_i \\le B_{\\mathrm{avail}}(k)$，自然实现“平稳低误差回路按需休眠让出资源，高危紧迫回路获得集中算网保障以抑制超差”的跨回路实时互济。（3）**基于变量替换凸化与一阶展开的快速求解算法**：引入有效资源辅助变量替换 $\\tilde{\\alpha}_i = \\gamma_i \\alpha_i, \\tilde{\\beta}_i = \\gamma_i \\beta_i$ 将非凸离散-连续乘积与倒数时延约束精确化为线性容量约束与旋转二阶锥，并围绕静态基准时延 $\\tau_i^*$ 对输入矩阵 $\\Gamma_{i,0}(T_i^*, \\tau_i)$ 作一阶泰勒灵敏度展开，将原问题紧致转化为单步凸二阶锥规划（SOCP）配合李雅普诺夫紧迫度排序取整，保障亚毫秒级在线执行。"
    )

    add_sub_heading(cell, "2.3.3 研究内容三：业务与拓扑变更下网算控无扰增量重配研究（第 5 章）", level=2)
    add_body_para(
        cell,
        "针对产线长期连续生产中柔性换型新增控制回路集合 $\\mathcal{N}_{\\mathrm{new}}$ 在线准入以及局部链路/边缘节点故障迫使受波及回路集合 $\\mathcal{N}_{\\mathrm{aff}}$ 紧急切换备用路径两类离散结构变更事件，重点开展三方面研究：（1）**门控相位平移冲击分析与安全偏移半径推导**：定量剖析切换生效时刻 $k_{\\mathrm{sw}}$ 未受故障直接波及的在运存量回路 $i \\in \\mathcal{N}_{\\mathrm{keep}}$ 发生门控相位平移 $\\Delta\\mathbf{s}_i$ 与算力微调 $\\Delta f_i$ 时引发的单周期过渡时延 $\\tau_i^{\\mathrm{trans}}$ 动力学效应；读取研究点二实时上报的李雅普诺夫状态值 $V_i(z_i(k_{\\mathrm{sw}}))$，结合安全不变集阈值 $\\bar{V}_i^{\\mathrm{safe}}$ 推导出关于当前李雅普诺夫值单调递减的安全时延偏移容忍半径 $\\bar{\\Delta}_i(V_i(k_{\\mathrm{sw}}))$。（2）**基于安全偏移半径与最小改动的增量重配模型**：引入存量回路二元更新指示变量 $\\eta_i \\in \\{0,1\\}$，通过耦合约束 $|\\tau_i^{\\mathrm{new}} - \\tau_i^{\\mathrm{old}}| \\le \\bar{\\Delta}_i(V_i)\\eta_i$ 自动将刚受外力扰动的高危紧迫存量回路保持固定为 $\\eta_i = 0$（零相位扰动保护），仅允许平稳低误差存量回路在安全半径内适度平移门控窗口或让出部分算力以拼出连续可行空间，同时在目标函数中对 $\\eta_i$、$\\|\\Delta\\mathbf{s}_i\\|_1$ 与 $|\\Delta f_i|$ 施加稀疏惩罚以最小化全网交换机 GCL 更新信令开销。（3）**控制裕度预筛加速与无扰增益切换（Bumpless Transfer）**：先按实时李雅普诺夫值与链路相关性预筛冻结无关存量整数变量以压缩增量 MISOCP 求解规模至百毫秒级，再对发生时延微调的回路同步求解过渡周期补偿增益 $K_i^{\\mathrm{trans}}$ 与新稳态增益 $K_i^{\\mathrm{new}}$，消除切换瞬态冲击并将刷新后的李雅普诺夫矩阵 $P_i^{\\mathrm{new}}$ 更新并反馈至研究点二。"
    )

    add_sub_heading(cell, "2.4 拟解决的关键科学问题", level=1)
    add_body_para(
        cell,
        "**（1）异构时间尺度下“网—算—控”三维变量与端到端“应用确定性”的非可分闭环耦合表征问题**：离散谐波采样周期 $T_i$ 同时改变连续系统矩阵指数离散化尺度、过程白噪声积分协方差以及网络超帧门控冲突密度，而算力配额 $f_i$ 与门控偏移 $\\mathbf{s}_i$ 决定的环路时延 $\\tau_i$ 又与补偿增益 $K_i$ 乘积耦合于闭环转移矩阵 $\\mathcal{A}_{\\mathrm{cl},i}$ 内部。如何在不引入块对角结构附加保守性的前提下建立精确凸化表征，界定并释放三维协同的真实宽广可行域，是本课题的首要科学问题。"
    )
    add_body_para(
        cell,
        "**（2）多跳门控混合整数防冲突约束与矩阵指数非凸半定约束交织下的共识分解协调求解问题**：多跳 TSN 异构可变周期门控排表具有强 NP-hard 组合优化特征，而时延耦合闭环稳定性约束含超越矩阵指数与半定矩阵不等式，单一求解器无法直接处理。如何构建对齐工业标准 CUC/CNC 控制面的共识分裂与对偶乘子双向反馈机制，使底层算网资源拥塞边际开销与上层控制精度边际退化率在交替迭代中严密协同收敛而非退化为单向串行启发式，是本课题的核心算法科学问题。"
    )
    add_body_para(
        cell,
        "**（3）运行期随机资源微扰与结构变更期门控相位在线切换下的实时闭环李雅普诺夫安全保障问题**：在运行期毫秒级混部算力波动下，离散通信触发开关与连续资源分配呈非凸双线性乘积耦合；在结构变更在线切换瞬间，存量门控偏移微调会打破原有稳态时序相位。如何以静态期导出的统一李雅普诺夫矩阵 $P_i^*$ 作为安全不变集评价指标，一方面实现亚毫秒级凸化在线抗扰决策，另一方面精确标定存量回路可承受的最大相位平移半径并实现切换过渡周期的无扰增益切换，是保障全周期零超差闭环的关键科学问题。"
    )
