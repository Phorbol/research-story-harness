# 按读者顺序试读与导出

复用 [argument-architect 的项目与补丁](../../argument-architect/references/runtime.md) 和 [plan 格式](../../argument-architect/schemas/plan.schema.json)。只讨论一段文字时直接用原稿，不必建库。

在已有 plan 中，按预期阅读顺序排列 paragraphs。每个 unit_id 对应一个可单独移动的正文单元。可选的 assumed 列出这类读者已经掌握的概念。对容易断裂的段落加入 reading，例如下面这个字段值。

```json
{
  "title": "低误差集中在样本较多的区域",
  "needs": ["独立测试集", "误差定义"],
  "adds": ["各区域的样本占比"],
  "panel_ids": ["F2a", "F2b"],
  "bridge": "平均误差给高频区域更大的权重，稀有区域的表现还需单独比较。"
}
```

needs 只写进入这一段前必须具备的知识。段内先定义再使用的量放进 adds。用同名短语指代同一概念，必要时按条件区分。title、panel_ids、bridge 可省。title 用于计划标题串读，实际图题和段落由 unit.text 承载。bridge 可作为起草候选，写入正文时由作者决定是否改写。panel_ids 沿用图件项目编号，程序不核验其内容。

在仓库根目录运行，以下命令假定已建示例项目。已有项目替换路径与 ID。

```bash
H=skills/argument-architect/scripts/academic_harness.py
P=work/storyboard
python3 "$H" --project "$P" reader-path Reading
python3 "$H" --project "$P" reader-path Reading --view titles
python3 "$H" --project "$P" reader-path Reading --view prose --through Width
python3 "$H" --project "$P" reader-path Reading --omit Position
python3 "$H" --project "$P" export "$P/ordered-v2.md" --order-plan Reading --clean
```

默认视图用于作者。gaps 给出缺的前提和后文首次声明它的单元。缺前提的段落暂不贡献新知识，先修最早一处再看下游。untracked 表示没有声明，stale 提醒复核变动。检查超出所选故事的主张和仅关联其他段落主张的证据。bridge_verbatim 只做逐字比对，改写后为 false 可完全合理。标题、过渡或信息增量都不自动写入正文。

试读者只接收 prose 输出，必要时附实际图面。through 到指定单元为止，omit 模拟移除单个单元，两者均不修改项目。试读输出没有作者意图和诊断字段，但原文自己的身份信息、交叉引用和预告会保留。先收取读者复述，再判断该补定义、改证据、调顺序还是删掉重复。不要把计划标题的连贯当成实际正文连贯。

正式重排用 put plan 保存新顺序，复核受影响的 unit 和过渡句，已登记正文走补丁。指定 --order-plan 时导出要求计划完整覆盖所有单元，且正文绑定对应计划与所列主张、证据。部分计划只用于试读。--clean 只清理展示，--final 仍执行原有审阅检查。不指定顺序时保留原导出行为。
