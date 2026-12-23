---
name: research-harness
description: 为科研论文写作与绘图建立或维护可执行本地项目，连接来源、主张、科学对象、视觉规格与正文，并执行渲染、定向修改及回归检查。适用于明确要求科研 harness 或跨稿件图表协作的任务。
---

# 科研项目 Harness

先确定本地项目要支持读者核查哪项判断，再把相应材料连到正文、图表与来源。已有稿件沿用自己的格式和后端。写作组织见 [academic-writing](../academic-writing/SKILL.md)。

| 工作对象 | 可复核的最小联系 | 修改后回读 |
|---|---|---|
| 原创研究 | 核心判断 → 对照与条件 → 原始结果及实际图表 | 检查同一条件与分母是否贯穿结果、图注和结论。 |
| 文献综合 | 综合判断 → 可比与相冲突的研究 → 各自的原文定位与适用条件 | 换入一篇相反研究，检验原判断是否需要限定、分组或撤回。 |
| 多章学位研究 | 总问题 → 子问题与章间关系 → 每章证据、来源及作者贡献 | 修改一章后回查使用其前提的章节、共用方法、总摘要与总讨论。 |

正文段落、已有项目笔记和证据表均可承载这些联系；需要复算、制图或连续修订时再建立可执行项目。复杂新图沿 [scientific-figure 的决策路径](../scientific-figure/SKILL.md#复杂新图的决策路径)确定表示与验收。正式交付或参考质量验收按[交付目标](references/delivery-target.md)确认用途、科学边界、实际刊载尺寸和载体。

## 从当前问题进入

- **主图和 Results 接不上**时，使用 [论文叙事与初读](../manuscript-storyboard/SKILL.md)。沿用已选故事的 panel ID 和原始证据，按读者第一次需要它们的位置安排图、公式和正文。

- **主线尚不清楚**：读[材料归纳与故事共构](references/story-discovery.md)，从现象、对照与困惑提出有依据的候选，不要求用户预先给图型。沿用 `story.json` 保存观察、候选与未决选择；脚本核查交接，宿主负责理解。
- **制作复杂新图**：沿上述视觉决策路径按需读取方法；[制作循环](references/visual-production-cycle.md)处理局部绘制与整合，[关系与编辑能力](references/relations-and-editability.md)处理共同输出、竞争分支、循环和最终载体编辑要求。
- **同一故事用于正文、论文图与汇报**：读[跨媒介叙事](references/cross-representation.md)，共享主张与证据，按媒介重新组织。直接给论文要求本地 PPTX 时走 `$ansatz-slide` 的[论文入口](../ansatz-slide/reference/paper-to-deck.md)，无需先建项目或索要逐页提纲。
- **已出现质量问题**：读[反馈到制作动作](references/feedback-to-practice.md)定位失败层；原尺寸的小字、公式与引线问题参见[原生尺寸迁移](references/native-size-transfer.md)。用户要求复现原图时保留实际原图并排对照，分别验收忠实重建与重新设计。

## 建立或修改项目

使用 Python 3.9+；将 `<skill>` 替换为本文件所在目录：

```bash
python3 <skill>/scripts/research.py init <project>
```

初始化不覆盖现有入口。真实项目先填研究问题与证据；依赖安装到隔离环境。需要固定正式交付目标、合成示例、后端选择、字段或命令时，读[项目契约](references/contract.md)。不从后端清单反推科学故事。

局部修改先确认允许改变与必须保持的内容，区分纯呈现、影响解释的呈现和科学内容修改；保留已接受的修正，只检查受影响层与已有不变量。`revise` 的保护项、版本和回滚边界见契约。

## 验收与交付

数据与文献来自用户资产或核实来源，未知保持未知。自动检查覆盖身份引用、文件、部分图种约束、保留项和导出绑定，不证明统计推断、机理、因果或文字论证。`render` 完成不等于科学或视觉通过；检查报告与人工记录分别呈现，代理自报不充当独立盲读。

实际查看当前导出及目标刊载尺寸，确认能反读出预期对象、关系和故事。保存源规格、数据与资产、生成程序、对象绑定、可编辑交付和图注；外部编辑无法回写源语义时标记为派生版本。

- [验收方法](references/evaluation.md)：检查覆盖、连续修改及真实任务验收；[首稿与盲评](references/first-draft-and-blind-review.md)：严格质量判断及首次完整稿保留。
- [最终导出检查](references/export-audit.md)：已出现的小字、碰撞或错位；[出版组件](references/publication-components.md)：物理尺寸、分面与源状态绑定。
- [冻结与独立迁移](references/independent-transfer.md)：仅在请求独立迁移验收时使用，区分自主首交与外部辅助。
- [真实数据范例](references/real-data-examples.md)与[来源依据](references/sources.md)：查找可运行案例、实际来源及未核查范围；可运行不等于视觉通过。
