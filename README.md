# 在澳华人跨境支付机会与银联App境外用户体验研究

个人研究项目（2026.12）。用公开数据测算在澳中国客群的消费池，并分析银联 App 在 14 个境外 App Store 区的 239 条评论，提炼境外用户的痛点。

## 目录
- `data/`：原始数据（App 评论、各区评分、澳洲官方统计指标及来源）
- `scripts/analysis.py`：全部分析代码，Python + SQLite（SQL）+ Matplotlib
- `out/`：输出的图表、汇总表（analysis_tables.xlsx）、带标签的评论明细（reviews_tagged.csv）

## 运行
```
pip install pandas matplotlib openpyxl
cd scripts && python analysis.py
```

## 主要结论
- 在澳中国客群的年消费池约 171 亿澳元，其中可电子化支付的部分约 145 亿澳元
- 银联 App 在 8 个境外区的加权评分为 1.88 分，支付宝为 3.01 分，微信为 3.99 分
- 在明确提到境外场景的评论中，75% 涉及境外号码、证件或银行卡不兼容，54% 涉及验证失败

## 用到的 SQL 写法
- `GROUP BY` + `COUNT` / `AVG`：分组统计
- `CASE WHEN`：条件计数，以及把多行数据转成多列（行转列）
- `JOIN`：把评论表和标签表关联起来
- 子查询：计算占比时的分母
