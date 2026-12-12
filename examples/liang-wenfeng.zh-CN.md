# 梁文锋与 DeepSeek（深度求索）

```text
$researcher-profile 梁文锋，DeepSeek
```

**一道题答对了，如果只够再查两步，你会查开头还是结尾？**

在 [ProcessBench 表 2](https://aclanthology.org/2025.acl-long.50.pdf#page=5) 里，MATH 和 Omni-MATH 各选了 500 份终答正确的解答，专家仍在其中 94 份和 259 份找到了推理错误。这是多个模型的分层抽样结果，不能拿来估计 DeepSeek 的出错率。它却能解释，为什么读完 R1 的答题成绩，还值得追问模型究竟学会了检查什么。

梁文锋在[访谈](https://hub.baai.ac.cn/view/42544)里提出，要靠研究新结构，在有限资源下提高模型能力。沿着他和团队的工作，可以看到两种分配算力的选择。一种让模型更快地写出解答，另一种让模型多花时间找错。**速度容易测，真正难的是证明多花的计算能抓住原本会漏掉的错误。**

## 哪些选择能追溯到梁文锋本人

梁文锋是[浙江大学信电学院 2002 级本科校友](https://www.zju.edu.cn/2024/0622/c76679a3063471/page.htm)，后在浙大读研，2023 年[创立深度求索](https://www.gdwc.gov.cn/downpc/bmdh/jd/zb/gzdt/content/post_2006810.html)。从幻方量化到大模型，他在《暗涌》[两次访谈](https://hub.baai.ac.cn/view/42544)中说得最具体的是，已有的算力和工程师队伍让团队有条件做多轮对照实验。谈及多头潜在注意力（MLA），他把最初的想法归给一位年轻研究员，团队随后花了几个月才跑通。

梁共同署名的 [DeepSeek-V2 论文图 3](https://arxiv.org/html/2405.04434v5) 解释了当时要解决的问题。生成越长，保存历史信息的键值缓存越大。MLA 把键和值联合压缩，V2 相比 DeepSeek 67B 的缓存量减少了 93.3%。这是整套模型之间的比较。[附录 A](https://arxiv.org/html/2405.04434v5#A1) 将梁列入研发组，并特别指出 Huazuo Gao 和 Wangding Zeng 在 MLA 架构上的关键贡献。访谈提到的研究员没有具名。

与北京大学合作的[条件记忆研究](https://aclanthology.org/2026.acl-long.226/)则问，遇到熟悉的词组，能不能直接查表，省下逐层计算？ACL 2026 论文把模块称为 DSE，同题[预印本第二版](https://arxiv.org/html/2601.07372v2)称为 Engram。两版作者名单有差异，均列出梁文锋和 Xin Cheng，未单列梁的具体分工。

2026 年 7 月，梁与 Xin Cheng 等人[共同署名的 DSpark 预印本](https://arxiv.org/html/2607.05147v1)把问题推进到在线服务。小模型先起草一串词元，调度器根据草稿置信度和当前负载决定送给大模型核验的长度。在 V4-Flash 预览版线上测试中，总吞吐量相当时，单用户生成速度比 MTP-1 快 60% 至 85%（图 7）。这里核验的是大模型能否接受草稿，哪怕整段都接受，数学推导依然可能错。

## 从奖励答案到检查证明

```mermaid
flowchart TD
    A["DeepSeekMath / GRPO"] -->|采用组内相对奖励| B["R1-Zero / 规则评分"]
    B -->|加入示例与其他训练阶段| C["R1 / 提高可读性"]
    B -.->|问题延伸| D["DeepSeekMath-V2 / 自我验证"]
    D -->|读者可独立检验| E["只检查两步，能发现多少首错？"]
```

从结果评分到证明验证，是按问题归纳的研究路线。最后一项是本文提出的抽查实验。

1. **能否少训练一个模型？** 2024 年的 [DeepSeekMath §4.1](https://arxiv.org/html/2402.03300v3) 提出 GRPO。同一道题生成多份答案，以组内平均奖励为基线，省去单独训练价值模型的开销。这篇论文已比较结果监督与逐步监督，后续工作仍需选择哪种反馈更可靠。
2. **只奖励结果和格式，能走多远？** R1-Zero 直接在 V3 基座上做强化学习。团队担心模型学会钻神经网络评分器的空子，改用规则评分。AIME 2024 单次作答正确率从 15.6% 提高到 77.9%（[修订版图 1](https://arxiv.org/html/2501.12948v2)，[初稿](https://arxiv.org/html/2501.12948v1)报 71.0%）。训练中还上调了生成长度上限，不能把涨幅全部归给算法。为改善可读性和语言混杂，R1 又加回了示例微调。
3. **证明题连标准数值都没有，怎么给分？** [DeepSeekMath-V2 §2、§3](https://arxiv.org/html/2511.22570v1) 让验证器指出漏洞，再检查批评是否有据，生成器据此修改证明。论文报告的 IMO 2025 六题解出五题，经过多轮生成、验证和专家复核，不能与单次作答直接比较。

梁是 [R1 的《Nature》论文通讯作者](https://doi.org/10.1038/s41586-025-09422-z)。[技术报告 §7](https://arxiv.org/pdf/2501.12948v2#page=11) 将他列入贡献者，另列 18 位核心贡献者。Junxiao Song 提出并实现首版 GRPO，Peiyi Wang 和 Daya Guo 对 R1-Zero 的创建贡献相同。两篇 DeepSeekMath 均未列梁署名，连接这三项工作的是论文明确沿用的算法。

**近期信号。** 团队在 [2026 年 10 月发布说明](https://api-docs.deepseek.com/zh-cn/news/news261017/)中称，V4.1-Flash-1017 已在项目开发训练中使用自反馈强化学习。[11 月的更新](https://api-docs.deepseek.com/zh-cn/updates/)开放了搜索等应用接口。前者值得跟踪，后者只说明工具可用。我的推测是，若能独立检验反馈质量，自查也可能改善长任务。若固定总计算量后，自查的收益不及多生成几份候选，这个判断就要下调。

## 先用普通电脑查两步

“终答会误导评分”已有[干预实验](https://arxiv.org/html/2606.01462v2)支持。[ProcessBench 图 3](https://aclanthology.org/2025.acl-long.50.pdf#page=5) 已报告首错偏早，[另一团队的预印本表 22](https://arxiv.org/html/2610.16661v1) 还测了按位置猜一步。把问题收窄成一次边界检验，**只看终答正确却推理有错的解答，查前两步比随机查两步多覆盖多少首错？**

我用 [ProcessBench 固定版本](https://huggingface.co/datasets/Qwen/ProcessBench/tree/3bdcd5371ed567559a78f559c01c13a6deee7604)（Apache-2.0）的两个 JSON 文件复算，每份 1,000 条。记步数为 `n = len(steps)`，筛选 `final_answer_correct` 为真、首错下标 `label >= 0` 且 `n >= 4` 的记录，让首尾两组互不重叠。首错从 0 编号，查前两步看 `label < 2`，查末两步看 `label >= n - 2`。均匀抽两个不同位置，每份覆盖首错的概率为 `2/n`，取样本均值即可。

| 文件 | 前两步 | 末两步 | 随机两步的期望 |
|---|---:|---:|---:|
| `math.json` | 33/88（37.5%） | 10/88（11.4%） | 32.6% |
| `omnimath.json` | 95/255（37.3%） | 30/255（11.8%） | 28.8% |

看完结果再把门槛提高到八步，前两步只覆盖 7/30 和 26/116，比随机分别多 2.7 和 2.5 个百分点。这个探索性结果提示，长解答尤其不能只盯开头。数据只标首错，抽中那个位置也不保证审阅者能认出来。各步字数不同，固定抽查步数也不能保证耗时相同。

<details>
<summary>用 Python 标准库复算这张表</summary>

下载固定版本的 [math.json](https://huggingface.co/datasets/Qwen/ProcessBench/resolve/3bdcd5371ed567559a78f559c01c13a6deee7604/math.json) 和 [omnimath.json](https://huggingface.co/datasets/Qwen/ProcessBench/resolve/3bdcd5371ed567559a78f559c01c13a6deee7604/omnimath.json)，在两份文件所在目录运行。

```python
import json
from pathlib import Path
from statistics import mean

for name in ("math", "omnimath"):
    rows = json.loads(Path(name + ".json").read_text(encoding="utf-8"))
    for minimum in (4, 8):
        cases = [
            (row["label"], len(row["steps"])) for row in rows
            if row["final_answer_correct"] and row["label"] >= 0
            and len(row["steps"]) >= minimum
        ]
        start = sum(label < 2 for label, n in cases)
        end = sum(label >= n - 2 for label, n in cases)
        random_rate = mean(2 / n for label, n in cases)
        print(name, minimum, len(cases), start, end, f"{random_rate:.1%}")
```

</details>

**下一步**可在尚未参与计算的 `olympiadbench.json` 上锁定八步门槛。针对终答正确、推理有错且至少八步的解答，预设目标为每百份比随机抽两步多覆盖五处首错。达不到就放弃固定查开头的策略。要测实际纠错率，还得另备盲审者或固定版本的评分模型，并加入无错解答测误报。

## 先读哪三处

先看 [R1 §7](https://arxiv.org/pdf/2501.12948v2#page=11) 分清谁做了什么，再看 [DeepSeekMath-V2 §2.1](https://arxiv.org/html/2511.22570v1) 追问谁来检查批评，最后对照 [ProcessBench 表 2、图 3](https://aclanthology.org/2025.acl-long.50.pdf#page=5) 判断自己的抽查策略能检验什么。

截至 2026 年 12 月 12 日，按中英文姓名和单位检索，Google Scholar 作者检索页受限，未确认个人主页，未取得分页记录。[DBLP 同名页](https://dblp.org/pid/59/9456.html)还收录医疗物联网论文，归属未定，未纳入。本文核读上述 6 项团队工作、3 项外部研究及访谈与公告，R1 和条件记忆各按一项讨论。未复现模型训练或线上测速。
