# 在澳华人跨境支付机会与银联App境外用户体验研究

个人研究项目（2026.12）。用公开数据回答两个问题：在澳中国客群的支付市场有多大；境外用户用银联 App 时，主要卡在哪里。

## 主要发现

1. 在澳中国客群每年可以通过电子方式支付的消费，大约在 107 亿到 164 亿澳元之间，中性估计约 134 亿澳元。
2. 在 239 条评论里，最常见的问题是「无法使用/注册登录不便」，占 28.9%。在明确涉及境外用户或境外场景的 24 条评论中，有 13 条（54%）也是这个问题。也就是说，境外用户最先卡住的是注册登录这一步，而不是商户不收银联卡。
3. 在 8 个境外 App Store 区，银联 App 的评分都低于支付宝和微信。但各区评分人数差别很大，这一点只能看作方向参考。

## 图表

![评论痛点分布](out/fig1_pain_points.png)

![各区评分对比](out/fig2_competitor_ratings.png)

![在澳中国客群恢复情况](out/fig3_recovery.png)

## 一、市场规模

### 测算过程（中性情景）

| 步骤 | 数值 | 依据 |
| --- | --- | --- |
| ① 中国访客在澳消费（2025） | 112 亿澳元 | Tourism Research Australia (n.d.) |
| ② 扣除与留学生重叠的部分（12%） | 98.6 亿澳元 | 中国访客中 24% 以教育为目的，可能与留学生数据重复，中性情景扣一半（Tourism Research Australia, n.d.） |
| ③ 中国留学生人数（2025） | 196,957 人 | Department of Education (n.d.) |
| ④ 人均年生活费 | 29,710 澳元 | 学生签证生活费门槛（Navitas, n.d.） |
| ⑤ 留学生生活消费 = ③ × ④ | 58.5 亿澳元 | 不含学费 |
| ⑥ 潜在消费规模 = ② + ⑤ | 157.1 亿澳元 | |
| ⑦ 非现金支付比例 | 85% | 现金约占 15%（Reserve Bank of Australia, 2026） |
| ⑧ 可电子化支付规模 = ⑥ × ⑦ | **133.5 亿澳元** | |

### 三种情景

②、④、⑦ 三项是假设值，各取保守、中性、乐观三档分别计算：

| 情景 | ② 重叠扣除 | ④ 人均生活费 | ⑦ 非现金比例 | ⑧ 可电子化支付 |
| --- | --- | --- | --- | --- |
| 保守 | 24% | 24,758 澳元（一年按在澳 10 个月计） | 80% | 107.1 亿澳元 |
| 中性 | 12% | 29,710 澳元 | 85% | 133.5 亿澳元 |
| 乐观 | 0% | 35,652 澳元（悉尼、墨尔本生活成本较高，上浮 20%） | 90% | 164.0 亿澳元 |

如果每次只改一个假设，影响最大的是重叠扣除，结果上下相差约 23 亿；人均生活费相差约 18 亿；非现金比例相差约 16 亿。

需要说明的几点：
- 29,710 澳元是办签证要求的最低生活费，不是实际花费，实际可能更高，也可能更低。
- 学费没有计入。
- 银联能拿到其中多少没有公开数据。如果按中性情景的 10%、20%、30% 来算，分别是每年 13.4 亿、26.7 亿、40.0 亿澳元，只能当作参考。

## 二、评论分析

数据是银联 App 在 14 个境外 App Store 区的全部公开评论，时间为 2022 年 1 月到 2026 年 12 月，共 239 条，抓取于 2026 年 12 月 8 日。

这个 App（App ID 600273928）在中国区叫「云闪付」，在澳洲等境外区叫「UnionPay APP」，二者是同一个 App。

方法是用关键词规则给每条评论打标签（`scripts/tagging.py`），再用 SQL 统计。一条评论可以有多个标签，所以各标签的占比加起来会超过 100%。

标签一共 7 个：无法使用/注册登录不便、境外用户与场景、优惠/补贴体验落差、闪退/卡顿/故障、广告与打扰、风控/资金安全、客服。这套标签是人工复核讨论后修订过的，见第三部分。

两个容易误读的地方：
- 54% 指的是 24 条境外场景评论里，提到无法使用或注册登录不便的比例，不是全体银联用户里遇到这个问题的比例。
- 有 17.6% 的评论在谈国内的「国补」活动，说明境外区的评论者里有不少是内地用户。因此涉及境外场景的评论单独分析。

## 三、分类准确性

随机抽取 40 条评论（random_state=42）进行人工复核。第一轮复核发现部分标签边界不清，据此修订了标签定义：
- 「无法使用/注册登录不便」：验证失败和验证流程繁琐都算在内。
- 「境外用户与场景」：涉及境外号码、证件、银行卡或境外使用场景的评论。

修订后，程序标签与人工标签对比，精确率 0.78，召回率 0.81，40 条中 28 条完全一致。其中两类误差较大：
- 「风控/资金安全」精确率 0.33。部分评论为情绪表达，并非代表真实的资金问题，所以 7.1% 占比可能偏高。
- 「闪退/卡顿/故障」召回率 0.40。「加载太久」这类表述没有被识别出来，所以这一类占比可能偏低。

明细见 `data/validation_sample.csv`，汇总见 `out/validation_summary.csv`。

## 四、局限性

银联 App 与支付宝、微信的产品定位不同，微信首先是一款社交软件，三者的用户基数和使用频率并不在同一量级。各区评分人数也相差悬殊：澳洲区银联 App 只有 35 个评分，微信有 13,754 个；新西兰区银联 App 仅有 11 个。此外，打分用户不一定是跨境支付的实际用户。因此，评分对比只能提示可能存在的体验差距，不能据此直接判断三款 App 的体验优劣。

## 参考文献

Apple. (2026). *App Store customer reviews and ratings: UnionPay APP (ID 600273928), Alipay, WeChat* [Data set]. Retrieved December 8, 2026, from https://itunes.apple.com/au/rss/customerreviews/id=600273928/json

Department of Education. (2025, December 12). *Future flows: Chinese students to Australia*. Australian Government. https://www.education.gov.au/download/19948/future-flows-chinese-students-australia/43365/document/docx

Department of Education. (2026, September 25). *International student monthly summary and data tables*. Australian Government. https://www.education.gov.au/international-education-data-and-research/international-student-monthly-summary-and-data-tables

Department of Education. (n.d.). *International students studying in Australia between 2005 and 2025*. Australian Government. Retrieved December 8, 2026, from https://www.education.gov.au/international-education-data-and-research/international-students-studying-australia-between-2005-and-2025

Navitas. (n.d.). *Financial capacity guidelines*. Retrieved December 8, 2026, from https://www.navitas.com/study/apply/genuine-student/financial-capacity/

Reserve Bank of Australia. (2023, June). Consumer payment behaviour in Australia. *Bulletin*. https://www.rba.gov.au/publications/bulletin/2023/jun/consumer-payment-behaviour-in-australia.html

Reserve Bank of Australia. (2026, May). Consumer payment behaviour in Australia. *Bulletin*. https://rba.gov.au/publications/bulletin/2026/may/consumer-payment-behaviour-in-australia.html

Tourism Research Australia. (n.d.). *Visitor economy profile 2025: China*. Australian Trade and Investment Commission. Retrieved December 8, 2026, from https://www.tra.gov.au/content/dam/austrade-assets/global/wip/tra/documents/market-profiles/tra-market-profiles-china-2025.pdf

UnionPay International. (2025, April 1). *UnionPay expands payment network in Australia with MyDeal integration, enhancing payment convenience for Australian shoppers* [Press release]. AAP. https://aapnews.aap.com.au/news/cision20250401AE54667

各项指标的统计口径与获取日期见 `data/macro_indicators.csv`。

## 运行

```bash
pip install -r requirements.txt
cd scripts
python analysis.py     # 生成图表和汇总表
python validate.py     # 计算复核指标
cd .. && pytest -q     # 单元测试
```

## 文件说明

- `data/`：原始数据、指标来源表、复核样本
- `scripts/`：`tagging.py` 分类规则；`sizing.py` 规模测算；`analysis.py` 用 SQL 统计并出图；`validate.py` 复核指标
- `tests/`：单元测试
- `out/`：图表和汇总表

## 局限和下一步

- 会主动写评论的多是不满意的用户，所以这些评论只能用来判断有哪些痛点、哪个更突出，不能用来衡量整体满意度。
- 明确涉及境外场景的评论只有 24 条，结论只能看方向。
- 下一步想在悉尼的中国留学生里做一份小问卷，验证「注册是第一道坎」这个判断。
