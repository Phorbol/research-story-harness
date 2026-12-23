# 从实际比较起草与返工

多节 Results 源材料充足时走这条制作路径。复用 argument-architect 的项目、来源、主张、正文与阅读顺序。普通润色不必建库。每轮用新目录，先留存第一份完整输出。

当后面的判断需要前面的结果时，按[整篇短稿](whole-paper.md)先定材料顺序。启用 destination 时，所有节的 finding 都会作为正文收尾。

## 先选证据，再写解释

写 `finding` 时，想想读者读完这一节能作出什么先前做不到的判断。按实际起草方式放置观察和推论。

- 设置了 `destination`，或本节有非空的 `expectations` 时，观测写入 `body` 或整篇模式下的 `series`，`finding` 用作节尾判断。合看本节和直接依赖的结果，写出它们共同支持的、最值得读者记住的认识。[两幅图合读](contribution.md)时可以指出按两种指标选模型会作出不同选择。
- 两者都没有时，程序还把 `finding` 记作证据的 `observation`，正文不会自动追加这句话。这里填可直接核对的结果，在 `body` 中写出结果和相应解释。

先查原图、表、反例与选择条件。用独立的 evidence.json 记录具体实验。以下是结构示意，替换所有内容。

```json
{
  "author":"author-A", "story":"要改变的判断", "scope":"适用对象和条件",
  "paper":"paper.pdf", "citation":"版本和公开来源",
  "sections":[
    {"id":"A", "question":"目前需要区分哪两种解释？",
     "comparison":"交代实际比较的两组、观察量与条件，写成能直接用在论文中的一句话。",
     "finding":"写出本节带来的具体发现，保留影响判断的条件", "locator":"图号和页码",
     "exceptions":[{"text":"与总体趋势相反的子组观察及其对结论的限制，写成正文。","locator":"表号和行"}]}
  ]
}
```

按实际问题增减节数，无具体反例时 exceptions 用空数组。除了支持主要发现的图，也搜索原文中不符趋势或未检出的结果。可登记 assumed 和各节 needs、adds、panel_ids。数值的对象、条件与原图出处写清楚，自动生成的 claim 不包含七字段数值断言。完整定量审阅按现有契约另做。

```bash
H=skills/argument-architect/scripts/academic_harness.py
python3 "$H" prepare-results evidence.json > draft.json
python3 "$H" --project v1 compose-results draft.json
python3 "$H" --project v1 reader-path Reading --view prose
python3 "$H" --project v2 compose-results edits.json --previous v1
```

在填 body 之前，按顺序只读上一节 finding、exceptions 和下一节 comparison。设想前一节结果完全相同但下一项实验相反，哪种解释还能成立？把未决的那一点写成下一节的 why。不要在前一节末尾替后文预判方向。读者想看的直接对照缺失时，先按[整篇短稿](whole-paper.md)截断前文，再只用直接前提试写。首节 why 交代起点。why 与 comparison 连起来构成实际首段，保留合适标点。title 为不带编号前缀的成句图文标题，body 给出观察、依据和推断，允许多段。跨实验合写时，按[整篇短稿](whole-paper.md)把共同背景留在 body（可为 ""），series 生成的对读段落紧接其后。locator 覆盖所用各组，观测中写明相应图表。每条 exception 在观测后直接成段，不在 body 重复。image 相对输入文件指定 PNG 或 JPEG，caption 为完整图注。没有图时两者留空。先看 Results.md 和 figures 下的图，再交出分节试读材料，计划和修改理由不随稿投递。

## 先写到可以分辨两种解释的地方

机制论文中，先找一处会改变结论的歧义。从末节回查，读者第一次听到这个假说时，手上有什么现象值得解释？把这个现象和仍然讲得通的解释放回那里。原文讨论里的理论动机可以前移，区分作者提出的解释与自己事后推演的预期，不把后见之明伪装成预注册。

在这样的节里，先用 why 写出上述困惑。把两种解释在**同一比较**下各会看到什么，写成自然衔接的正文句，放入 expectations 数组。把实际比较写入 comparison。在 evidence.json 中先放入 expectations 即可暂时留空 finding，生成 draft.json 后逐节写。先不要写这一节的结果段。运行下列命令，读到揭晓结果的前一刻。

```bash
python3 "$H" rehearse draft.json B
```

例子仅说明写法。假设某种材料升温后电阻变小，接触电阻也可能随温度变化。若主要改变来自接触，四端测量中的降幅应明显缩小。若样品内部电阻改变，排除引线和接触贡献后仍会出现下降。此时读者知道为什么要比较同一试样的两端和四端测量。若两种机制都能解释相同幅度，先寻找能拉开差异的对照，或把结论降到二者都允许的范围。

命令只给上一节实际落点和本节开头，隐藏本节标题、观测、图和后文。试着把相反的观测接下去，判断结尾是否会变。若不会，换比较、改写开头或合并段落。同一问题延续多节时，只在改变推断的地方用这个结构，别制造虚假的二选一。

再把实际观测写进 body，并把对应的主图放在本节。图上应能直接找到刚才区分两种预期的量。把证据改变了哪项判断、哪种解释仍成立写进 finding。compose-results 沿用试写原句，依次排入观测、反例、图和最后判断。body 不重复结论。此时证据条目记录的是观测，主张才使用判断。下一节从这一落点出发。修改正文会继承预期，若改了比较就连同预期和判断一起重写。无竞争解释的节省略 expectations，仍按普通路径输出。

## 只修改发生变化的部分

edits.json 以节 ID 为键，例如 `{"A":{"reason":"更换对照","why":"…","comparison":"…","body":"…","image":"revised.png","caption":"…"}}`。可修改 title、question、locator、finding、expectations 和整篇模式的 open_question。series 只改点名的实验和对象，例如 `{"D":{"reason":"核准读数","series":{"复测":{"甲":"甲复测为 12（表二）。"}}}}`，其余观测保留。若比较单位划错，回到原始材料重新分组并另存起草文件。未动的正文与图沿用首稿。图号沿用原顺序。新增反例用 append_exceptions。科学纠错用 correct 数组，每项包含 before 原句、text 改句、locator、reason，逐条核对。不要通过新建无关项目绕开历史。变更前后见 changes.json。此路径生成独立的未审工作稿，若项目已用其他编辑器继续修改，先协调版本再处理。

## 读者的判断独立交接

先分节发稿，读者每节写下目前能判断什么、下一问和首次回读的原句，再给下一节。之后把原始出处和 changes.json 给读者核查。是否解决问题取决于实际读到的比较，尤其复看被缩短、转移或纠正的反例。读者认可不能替代材料审阅。最终导出的决定和失效条件见[运行方法](../../argument-architect/references/runtime.md)。
