# 工作文件与调用约定

输入为 UTF-8 JSON。所有工作文件留在独立目录，原卷只读。参照 [可运行的双题合并样例](../assets/example.json) 的三个顶层对象，将它们分别保存为 inventory.json、review.json 和 plan.json。示例中的 Practice 题为自编测试，不得当成真题或资料来源。运行 `python3 scripts/selftest.py` 会在临时目录生成其所需的两份合成素材并自动清理。

## 选题与证据

- **inventory.selected** 是独立导出的唯一 ID 数组，例如 `["fma-2016-q18","bpho-2022-r1-q1l"]`。ID 要能追溯到卷和子问。不得从完成后的 review 反推原清单。
- **review.sources[]** 每条有 id、kind、title、locator、evidence、url 或 file。kind 取 book（竞赛书）、official（主办方解答）、textbook、training、paper。locator 写版本、章节或页码，evidence 简述核实了什么。用真实 URL。若确实无法查阅在线竞赛书，记录 book_access_note 及已做的替代核查，在交付时明示。
- **review.questions[]** 每道写 id、source（与 PDF 右侧标注相同）、model、conditions、solution、check、refs 和 links。另保留原卷文件与页、图像定位、答案出处和必要的边界反例。links 中每项含 cluster 和 insight。一题可连多个簇。确实无可迁移判断时写具体 skip 理由，仍需完整求解。资料缺失写在 review.pending 数组中，不能用 skip 消掉漏题。
- **review.clusters[]** 每条写 id、signature（规范化必要条件、推理、判断）、reason（归并依据与选例原因）、representative（代表题 ID）、refs（可追溯的证据 ID 数组）。有公认名时用 name_ref 指向 refs 内核名的资料。若 extension 为 true，另填 transfer 与 example_check，representative 改用外部例题的简短出处，refs 至少两条可独立核查的证据。
- **review.decisions[]** 每条写 candidate、decision（merge、split、exclude 或 keep）、targets（最终簇 ID 数组）、reason。记录容易混淆的取舍与反例。脚本验证覆盖、关联、重复签名和重复标题，无法代替物理语义去重、读书或独立解题。

## 页面计划

- **plan.pages[]** 每条 id 等于簇 ID。topic 用知识树的二级规范 ID（如 05.03），不能填显示名。输入用实际 taxonomy JSON，结构见样例 plan.taxonomy。优先 `--taxonomy`，其次计划内的 taxonomy，最后在项目中找 `website-production/src/data/pocket_cosmos_physics_taxonomy_v1.json`。核对 `src/topic-practice/catalog.ts` 的展示编号。当前根节点 16、14、15 显示为 14、15、16。若站点变更，在树文件顶层提供 display_codes 映射。按真实树的 order 和 name_en 渲染。没有足够材料的节点留空并说明原因，不虚构知识点。
- **标题与推导**。title、conclusion、conditions、proof（两段英文字符串）、diagram。可加 equation 或 note，两者互斥，另可加 proof_math。正文数学用单个美元符号包围，独立公式不加美元符号。JSON 中反斜杠写两次。分式分子分母用花括号。字形缺失须修正，不能静默替换变量。
- **示意图**。内置 angular-area、tipping、rod、cutout、pulley 分别对应角速度图、滑动与倾覆、碗中杆、挖孔圆盘和有质量滑轮。其他关系使用对象 `{"file":"model.pdf","page":1,"clip":[0,0,192,130]}`。可使用紧裁的 PDF、SVG 或清晰 PNG。优先用矢量图，精确绘制受力和几何，不拉伸图像。自制推导图只放推导区。新稿的质心标注用 rod-cm 或 tipping-cm。原版 rod 和 tipping 保留给旧稿复刻。cutout 的 C 是孔心，保留原名。
- **独立速查区**。可选页面字段 `quick_reference`，例如 `{"title":"Moments of inertia for uniform bodies","file":"inertia.pdf","page":1}`。file 是只含表格内容的紧裁矢量 PDF，也可指定 clip。排版器在 Answer 后添加 Quick Reference 及右侧主题，表格按正文宽度等比放置。保持表中文字可读，表格不要自带重复标题或通栏黑线。未提供时沿用原布局。
- **例题**。source 写短出处。question 指向本地原卷。选择题 choice 写不带括号的字母。answer 是短段落和可选的 `{"math":"..."}` 对象组成的数组。题号只在右侧出现一次。
- **页脚**。优先传 `--framework` 指向原 A4 框架或同版讲义，否则自动查找 `website-production/pdf_export/framework.pdf`。只取最下方品牌，不携带原页码。缺模板时用 `--draft-footer` 生成明确说明的预览，不能声称与定稿一致。

## 原题坐标

question.file 和 diagram.file 相对 plan.json 所在目录解析，也接受本地绝对路径。page 从 1 开始。clip 为原始未旋转 PDF 的 [左, 上, 右, 下]，单位 pt。先用 PyMuPDF 的 get_text('words') 与渲染图核对字框和插图。若原题跨页，先在工作副本中只拼接相关原题区域，保留题干、公共条件、图与选项。

- **单块**。指定 file、page、clip、remove（开头要去掉的原题号原文，如 `21.` 或 `l)`）。无编号则省略 remove。可加指向官方原卷页的 HTTPS url。去号后脚本校验其他文字未变，并对齐新首字。
- **选择题**。增加 options_top，填入题干及其配图区域的下界 y 值，在首选项之前。脚本按第一个选项上方 5 pt 分离，重新对齐选项并间隔 8 pt。默认选项为 (A) 至 (E)，其他形式显式传 labels 数组。原题按同一比例排版，常规放大上限 1.055。
- **图与选项并排**。只在原版布局过高且图、选项可安全分开时加 side。split 是题干与图间的空白 y，stem_end 是题干裁切底边，diagram 是原卷中的图框，choice_right 是选项区域右界，scale 是原图倍率，center 为图中心距 L 的距离。实测参数见 [转动版布局记录](../assets/rotation-baseline.json) 最后一条。换试卷必须重新测量。
- **扫描件、双栏或复杂片段**。先在局部工作副本上精确裁去重复编号，保留原有文字、数据和图，按阅读顺序紧裁拼接，再用 `"trimmed":true`。该模式不再自动删号和拆选项，必须逐项视觉比对。勿使用白色遮盖把私密信息或其他题目留在 PDF 隐藏内容中。

## 审稿检查

audit.py 检查 proof 两段是否完整，提示可疑的质心混写和一题一页的情况。提示只用于定位。逐一核实物理含义，检查嵌入的矢量图、速查表和原题符号映射。脚本无法判定推导是否证明结论，或一个候选是否值得单列。

## 复现与故障处理

推荐 Python 3.9–3.12，在本地隔离环境运行 `python3 -m pip install -r scripts/requirements.txt`。对已有审定稿只改版式时运行

```sh
python3 scripts/render.py "$WORK/plan.json" "$WORK/reprint.pdf" \
  --layout-only --taxonomy "$TREE" --framework "$FRAME" --preview-dir "$WORK/previews"
```

输出路径必须是新文件。脚本会先验证再写出。页数、栏头、黑线、页脚、选项和裁切失败时先定位问题页。只改该页内容或坐标，不改全局样式来掩盖问题。无原卷时优先使用题库中可核验的原题切片，不能以同名网题补齐。新内容仍须运行完整审查。
