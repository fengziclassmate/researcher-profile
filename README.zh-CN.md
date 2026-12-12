[English](README.md) / [简体中文](README.zh-CN.md)

![科研人物档案，书页上的研究路径从交叉走向新的问题](docs/cover.svg)

# 科研人物档案

**输入姓名和单位，沿着论文找到自己的研究问题。** 看清研究者为什么换思路、哪些成果有本人贡献、目前在做什么，再对照其他团队的工作，判断自己的想法值不值得试。

[![离线测试](https://github.com/fengziclassmate/researcher-profile/actions/workflows/checks.yml/badge.svg)](https://github.com/fengziclassmate/researcher-profile/actions/workflows/checks.yml) [示范报告](#从哪个问题读起) / [安装](#在-codex-中安装) / [整理题录](#整理自己的题录) / [MIT](LICENSE)

## 在 Codex 中安装

把下行命令粘贴到 Codex，安装到个人技能目录。

```text
$skill-installer install https://github.com/fengziclassmate/researcher-profile/tree/main/skills/researcher-profile
```

在新会话里试一位你感兴趣的研究者。

```text
$researcher-profile 梁文锋，DeepSeek
```

读完可以直接追问：“如果我只有一台笔记本电脑，哪一步能先验证？找一篇最接近的外部论文，看看别人已经做到了哪里。”

<details>
<summary>只在单个项目中安装、更新已有版本，或解决同名技能重复显示</summary>

下载并解压[项目 ZIP](https://github.com/fengziclassmate/researcher-profile/archive/refs/heads/main.zip)，将其中的 [skills/researcher-profile](skills/researcher-profile) 整个目录复制到目标项目的 `.agents/skills/` 下。打开目标项目，确认入口是 `.agents/skills/researcher-profile/SKILL.md`，其旁有 `references`、`scripts` 和 `agents` 三个目录。

个人安装和项目安装任选其一。两个位置都有副本时，选择器可能显示两次。更新前保留自己的改动，比较新旧文件后，在原位置更换整个技能目录。若列表仍未更新，重新打开项目或重启 Codex。[官方技能目录说明](https://developers.openai.com/codex/skills/)

</details>

实时调研依赖宿主的联网检索能力。Google Scholar 受限时，技能会转查机构、原始论文与学科索引并说明覆盖范围。也可以指定只使用你提供的资料。生成报告无需额外技能或专用 API Key。仅使用离线脚本时需要 Python 3.10 或更高版本。

## 从哪个问题读起

| 示范 | 可以了解什么 |
|---|---|
| [梁文锋与 DeepSeek](examples/liang-wenfeng.zh-CN.md) | 分清创始人的主张与团队的贡献。从 2,000 条公开记录筛选终答正确、推理有错的解答，前两步能覆盖多少个标注的首错位置？ |
| [Geoffrey Hinton 与多伦多大学](examples/geoffrey-hinton.md)（英文） | 把一张手写的 3 故意标成 8，挑哪一张 3 会影响学习吗？沿三篇论文看负样本的设计如何变化。 |
| [从 Hinton 到 DeepSeek 的蒸馏问题](examples/comparison.md)（英文） | 学生模型从教师那里究竟拿到了什么？用笔记本电脑复算 200 份答案。 |

### 换个判分规则，结果会差多少？

我们在同一批公开的 SVAMP 教师输出上运行了两套判分规则。200 份回答中，**121 份**与参考算式规范化后一致，另有 **34 份**算式不同但数值相同。38 份数值不同，7 份超出判分规则的解析范围。

![200 份存档回答中，121 份算式一致，34 份仅数值一致，38 份数值不同，7 份未评分。](docs/svamp.svg)

如果只看算式是否一致，就会漏掉这 34 份数值相同的回答。要判断它们推理是否正确，还得检查每一步。[查看复算脚本、数据与判分边界](examples/comparison.md#reproduce-the-audit)

## 一份报告能帮我做什么

- **读懂科研思路。** 从关键论文的瓶颈、方法变化、前后承接和作者分工入手，列出优先阅读顺序和每篇要回答的问题。
- **判断方向。** 追踪带日期的论文、项目和可用资源。把本人公开计划、从技术路线推导的可能方向、读者自己的假设分开写。
- **筛选自己的选题。** 查最接近的外部工作，指出应收窄或放弃的想法。再给出能独立启动的验证、资源条件和会推翻假设的结果。

完整调研默认尝试读完可访问的作者目录，聚焦代表作核实原文。想要逐条索引就加上“附完整文献目录”。只问某个方法时，按专题选文。更新时附上一次的报告或快照。报告会注明资料覆盖和证据缺口，候选选题仍需进一步查新。

## 整理自己的题录

这一步可选。下载完整仓库后，在仓库根目录运行以下命令。第一次可以直接试六条虚构记录。换成自己的文件时，替换 CSV、姓名单位、来源名、快照日期和输出目录。

```sh
python skills/researcher-profile/scripts/analyze_publications.py evals/fixtures/sample.csv --label "Alex Chen, Example University" --source-id lab-cv --as-of 2026-01-15 --lang zh --out work/codex/first
```

打开 `work/codex/first/catalog.md` 可查看全部六条题录。第一次导入时“人工纳入”为零，表示还未做归属判断。复制本次生成的 `review-template.json` 填写复核依据。用 `catalog.json` 对照下一次更新。脚本支持保存的 Scholar 网页、CSV 和 JSON 数组，全程离线。[导入、复核与更新指南](skills/researcher-profile/references/catalog.md)

## 验证与贡献

在仓库根目录运行 `python -B -m unittest discover -s tests -v`。离线测试只用虚构记录，研究判断通过[独立试跑](evals/evaluation.md)评估。[参与贡献](CONTRIBUTING.md) / [版本记录](https://github.com/fengziclassmate/researcher-profile/releases)

项目原创内容采用 [MIT 许可证](LICENSE)。外部论文和数据集遵循各自的使用条款。
