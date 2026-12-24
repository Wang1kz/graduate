# -*- coding: utf-8 -*-
"""
研究点一（论文第 3 章）：《面向应用确定性的 TSN 网算控协同配置》仿真与求解模块包
=============================================================================
模块划分（一一对应第 3 章各节，纯 Python 自研、逐行可公开审查）：
  - scenario.py     : §3.1 多跳汇聚 TSN 拓扑（5 台交换机）、链路参数与三类异构控制回路库
  - control_cuc.py  : §3.2 单周期输入时延增广离散化、双 LMI SDP 增益整定、CUC 离线制表与查表更新
  - cnc_misocp.py   : §3.3-3.4 CNC 算力旋转二阶锥 + 扩展 Korst 单整数复用无冲突 MISOCP 编排
  - admm_solver.py  : §3.4 对齐 IEEE 802.1Qcc 的双共识 ADMM 算法、集中式一体化基准与对比基线 B1-B4
  - tsn_sim.py      : §3.5 微秒级 IEEE 802.1Qbv 多队列/GCL/保护带离散事件 + 连续物理电机独立闭环仿真器
"""
import os

# Windows 下 Conda SciPy 与 PySCIPOpt 各自携带 libiomp5md.dll，需在导入前声明兼容
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

