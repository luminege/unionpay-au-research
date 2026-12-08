"""
在澳华人跨境支付机会 & 银联App境外用户体验分析
数据：Apple App Store 公开评论（2022-2026，14个境外区）、各区评分、澳洲官方统计
工具：Python + SQLite(SQL) + Matplotlib
运行：python analysis.py   （在 scripts 目录下）
"""
import sqlite3, re
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

BASE = Path(__file__).resolve().parent.parent
DATA, OUT = BASE / "data", BASE / "out"
OUT.mkdir(exist_ok=True)

# 中文字体
for f in fm.findSystemFonts():
    if "NotoSansCJK" in f or "PingFang" in f or "SimHei" in f:
        fm.fontManager.addfont(f)
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "PingFang SC", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
BLUE, GREY, RED = "#1f4e9c", "#b8c2d1", "#c8102e"

# ---------- 1. 读数据 & 打标签 ----------
rev = pd.read_csv(DATA / "app_reviews_2022_2026.tsv", sep="\t", dtype=str)
rev["rating"] = rev["rating"].astype(int)
rev["year"] = rev["date"].str[:4].astype(int)
rev["text"] = (rev["title"].fillna("") + " " + rev["content"].fillna("")).str.lower()

# 关键词规则（多标签）：一条评论可以属于多个痛点
RULES = {
    "注册登录与身份验证": r"短信|验证码|sms|注册|註冊|register|sign up|登录|登陆|登入|sign in|人脸|面部|臉部|face|识别|識別|实名|實名|认证|verification|验证|驗證|密码|password|log in",
    "境外号码/证件/银行卡不兼容": r"international|country code|美国手机号|bangladesh|pakistan|malaysian|台胞证|身份證|香港.{0,4}卡|香港嘅銀行卡|境外|海外|overseas|oversea|foreigner|canada|in usa|國際|국 발행|한국 발행|인증문자|內地身份|国际版|local number",
    "优惠/补贴体验落差": r"国补|國補|补贴|補貼|优惠|優惠|券|卷|红包|discount|折扣|積點|积点|u計劃",
    "闪退/卡顿/故障": r"闪退|閃退|卡顿|卡半天|白屏|黑屏|加载|加載|\bload|崩潰|崩溃|bug|错误|錯誤|error|403|异常|異常|跳转|跳轉|不能用|用不了|用唔到|fails|crash|nothing works|反应|反應",
    "乘车码": r"乘车码|乘車|地铁|港鐵|巴士|transit|transport|深圳通|交通碼",
    "广告与打扰": r"广告|廣告|ads|弹窗|彈窗|签到|簽到|诱导|誘導|悬浮",
    "风控/资金安全": r"风控|風控|冻结|凍結|盗刷|到账|scam|骗|騙|限額|退款|危险|危險|扣款|多付|fraud|lost",
    "客服": r"客服|customer service",
}
tags = []
for i, r in rev.iterrows():
    for tag, pat in RULES.items():
        if re.search(pat, r["text"]):
            tags.append((i, tag))
tag_df = pd.DataFrame(tags, columns=["review_id", "tag"])
rev["review_id"] = rev.index

# 明确提到"境外使用场景"的评论（出境旅行、境外号码/卡、海外常住）
OVERSEAS = r"international|country code|美国手机号|bangladesh|pakistan|malaysian|境外|海外|overseas|oversea|foreigner|canada|in usa|泰国|赴日|在外常住|韩国|韓國|한국|香港.{0,4}卡|香港嘅銀行卡|台胞证|內地身份|tourcard|in mainland china|outside of mainland|local number|國際"
rev["overseas_scene"] = rev["text"].str.contains(OVERSEAS).astype(int)

ratings = pd.read_csv(DATA / "app_ratings_by_store.csv")
macro = pd.read_csv(DATA / "macro_indicators.csv")

# ---------- 2. 放进 SQLite，用 SQL 分析 ----------
con = sqlite3.connect(":memory:")
rev[["review_id", "store", "date", "year", "rating", "version", "title", "content", "overseas_scene"]].to_sql("reviews", con, index=False)
tag_df.to_sql("review_tags", con, index=False)
ratings.to_sql("app_ratings", con, index=False)

def q(sql):
    return pd.read_sql_query(sql, con)

results = {}

# Q1 样本概况：各区评论数 & 平均分
results["q1_by_store"] = q("""
SELECT store, COUNT(*) AS n_reviews, ROUND(AVG(rating), 2) AS avg_rating,
       ROUND(100.0 * SUM(CASE WHEN rating <= 2 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_negative
FROM reviews GROUP BY store ORDER BY n_reviews DESC;
""")

# Q2 痛点排行：每类痛点占全部评论的比例 & 该类平均分
results["q2_pain_points"] = q("""
SELECT t.tag,
       COUNT(DISTINCT t.review_id) AS n_reviews,
       ROUND(100.0 * COUNT(DISTINCT t.review_id) / (SELECT COUNT(*) FROM reviews), 1) AS pct_of_all,
       ROUND(AVG(r.rating), 2) AS avg_rating
FROM review_tags t JOIN reviews r ON t.review_id = r.review_id
GROUP BY t.tag ORDER BY n_reviews DESC;
""")

# Q3 只看"明确境外使用场景"的评论：它们的痛点结构
results["q3_overseas_pain_points"] = q("""
SELECT t.tag, COUNT(DISTINCT t.review_id) AS n_reviews,
       ROUND(100.0 * COUNT(DISTINCT t.review_id) / (SELECT COUNT(*) FROM reviews WHERE overseas_scene = 1), 1) AS pct_of_overseas
FROM review_tags t JOIN reviews r ON t.review_id = r.review_id
WHERE r.overseas_scene = 1
GROUP BY t.tag ORDER BY n_reviews DESC;
""")
results["q3b_overseas_count"] = q("SELECT SUM(overseas_scene) AS overseas_reviews, COUNT(*) AS total FROM reviews;")

# Q4 时间趋势：注册验证类 & 补贴类痛点占比按年变化
results["q4_trend"] = q("""
SELECT r.year,
       COUNT(DISTINCT r.review_id) AS total,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN t.tag = '注册登录与身份验证' THEN r.review_id END) / COUNT(DISTINCT r.review_id), 1) AS pct_login,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN t.tag = '优惠/补贴体验落差' THEN r.review_id END) / COUNT(DISTINCT r.review_id), 1) AS pct_subsidy
FROM reviews r LEFT JOIN review_tags t ON r.review_id = t.review_id
GROUP BY r.year ORDER BY r.year;
""")

# Q5 竞品评分对比：银联 vs 支付宝 vs 微信（各境外区）
results["q5_competitor"] = q("""
SELECT store,
       MAX(CASE WHEN app = 'unionpay' THEN avg_rating END) AS unionpay,
       MAX(CASE WHEN app = 'alipay'   THEN avg_rating END) AS alipay,
       MAX(CASE WHEN app = 'wechat'   THEN avg_rating END) AS wechat,
       MAX(CASE WHEN app = 'unionpay' THEN rating_count END) AS unionpay_n,
       MAX(CASE WHEN app = 'alipay'   THEN rating_count END) AS alipay_n
FROM app_ratings GROUP BY store ORDER BY unionpay_n DESC;
""")
results["q5b_weighted"] = q("""
SELECT app, SUM(rating_count) AS total_ratings,
       ROUND(SUM(avg_rating * rating_count) / SUM(rating_count), 2) AS weighted_avg
FROM app_ratings GROUP BY app ORDER BY weighted_avg;
""")

# ---------- 3. 市场规模测算（情景法） ----------
m = macro.set_index(["indicator", "period"])["value"]
students_2025 = m[("chinese_students_in_australia", "2025")]
students_2019 = m[("chinese_students_in_australia", "2019")]
visitors_2025 = m[("chinese_visitors", "2025")]
visitors_2019 = m[("chinese_visitors", "2019")]
visitor_spend_bn = m[("chinese_visitor_total_spend", "2025")]
living_cost = 29710          # 澳洲移民局学生签证生活费门槛（AUD/年，2024.5起）
cash_share = m[("cash_share_of_payments_au", "2025")]

student_living_bn = students_2025 * living_cost / 1e9
# 注意：TRA 的访客口径(<12个月)含部分短期教育访客，与长期留学生可能有少量重叠 -> 视为上限
total_bn = visitor_spend_bn + student_living_bn
electronic_bn = total_bn * (1 - cash_share)
scen = pd.DataFrame({
    "情景": ["保守", "中性", "乐观"],
    "银联渠道份额假设": [0.10, 0.20, 0.30],
})
scen["对应年交易规模(亿澳元)"] = (electronic_bn * scen["银联渠道份额假设"] * 10).round(1)
results["sizing_inputs"] = pd.DataFrame({
    "项目": ["中国访客消费(TRA, 2025)", "中国留学生人数(2025)", "人均生活费(移民局门槛)", "留学生生活消费(测算)",
             "合计华人消费池(上限)", "澳洲非现金支付占比(1-现金15%)", "可电子化支付规模"],
    "数值": [f"{visitor_spend_bn:.1f} 十亿澳元", f"{students_2025:,.0f} 人", f"{living_cost:,} 澳元/年",
             f"{student_living_bn:.1f} 十亿澳元", f"{total_bn:.1f} 十亿澳元", f"{1-cash_share:.0%}", f"{electronic_bn:.1f} 十亿澳元"],
})
results["sizing_scenarios"] = scen
results["recovery"] = pd.DataFrame({
    "群体": ["中国留学生", "中国访客"],
    "2019": [students_2019, visitors_2019], "2025": [students_2025, visitors_2025],
})
results["recovery"]["恢复率"] = (results["recovery"]["2025"] / results["recovery"]["2019"]).map("{:.0%}".format)

# ---------- 4. 输出表格 ----------
with pd.ExcelWriter(OUT / "analysis_tables.xlsx") as w:
    for k, v in results.items():
        v.to_excel(w, sheet_name=k[:31], index=False)
for k, v in results.items():
    print(f"\n=== {k} ===\n{v.to_string(index=False)}")

# ---------- 5. 图表 ----------
def save(fig, name):
    fig.tight_layout(); fig.savefig(OUT / name, dpi=200); plt.close(fig)

# 图1 痛点排行
d = results["q2_pain_points"].sort_values("pct_of_all")
fig, ax = plt.subplots(figsize=(7, 3.8))
colors = [RED if t in ("注册登录与身份验证", "境外号码/证件/银行卡不兼容") else GREY for t in d["tag"]]
ax.barh(d["tag"], d["pct_of_all"], color=colors)
for y, v in enumerate(d["pct_of_all"]): ax.text(v + 0.5, y, f"{v}%", va="center", fontsize=9)
ax.set_xlabel("提及该痛点的评论占比（%，可多选）"); ax.set_title(f"银联App境外区评论痛点分布（n={len(rev)}，2022–2026）", fontsize=11)
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig1_pain_points.png")

# 图2 竞品评分
d = results["q5_competitor"]
fig, ax = plt.subplots(figsize=(7, 3.6))
x = range(len(d)); w = 0.27
ax.bar([i - w for i in x], d["unionpay"], w, label="银联(云闪付)", color=RED)
ax.bar(list(x), d["alipay"], w, label="支付宝", color=GREY)
ax.bar([i + w for i in x], d["wechat"], w, label="微信", color=BLUE)
ax.set_xticks(list(x)); ax.set_xticklabels(d["store"].str.upper())
ax.set_ylim(0, 5); ax.set_ylabel("App Store 平均评分")
ax.set_title("同一App在各境外App Store区的评分对比", fontsize=11); ax.legend(frameon=False, ncol=3, fontsize=9)
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig2_competitor_ratings.png")

# 图3 恢复情况
d = results["recovery"]
fig, ax = plt.subplots(figsize=(6, 3.4))
x = range(len(d))
ax.bar([i - 0.18 for i in x], d["2019"] / 1e3, 0.36, label="2019", color=GREY)
ax.bar([i + 0.18 for i in x], d["2025"] / 1e3, 0.36, label="2025", color=BLUE)
for i, r in d.iterrows(): ax.text(i + 0.18, r["2025"] / 1e3 + 20, r["恢复率"], ha="center", fontsize=9)
ax.set_xticks(list(x)); ax.set_xticklabels(d["群体"]); ax.set_ylabel("千人")
ax.set_title("在澳中国客群规模：2025 vs 2019（标注为恢复率）", fontsize=11); ax.legend(frameon=False)
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig3_recovery.png")

# 图4 趋势
d = results["q4_trend"]
fig, ax = plt.subplots(figsize=(6.5, 3.4))
ax.plot(d["year"], d["pct_login"], marker="o", color=RED, label="注册登录与身份验证")
ax.plot(d["year"], d["pct_subsidy"], marker="o", color=BLUE, label="优惠/补贴体验落差")
ax.set_ylabel("占当年评论比例（%）"); ax.set_xticks(d["year"])
ax.set_title("两大痛点占比的年度变化", fontsize=11); ax.legend(frameon=False, fontsize=9)
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig4_trend.png")

# 抽样检查用：每条评论的标签
rev.merge(tag_df.groupby("review_id")["tag"].apply(" / ".join).reset_index(), on="review_id", how="left") \
   [["store", "date", "rating", "overseas_scene", "tag", "title", "content"]].to_csv(OUT / "reviews_tagged.csv", index=False, encoding="utf-8-sig")
print("\nDone ->", OUT)
