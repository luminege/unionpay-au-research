"""
在澳华人跨境支付机会 & 银联App境外用户体验分析
数据：Apple App Store 公开评论（2022-2026，14个境外区）、各区评分、澳洲官方统计
工具：Python + SQLite(SQL) + Matplotlib
运行：python analysis.py   （在 scripts 目录下）
"""
import sqlite3, sys
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tagging import tag_text, is_overseas
import sizing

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
def load(name, **kw):
    path = DATA / name
    if not path.exists():
        raise SystemExit(f"缺少数据文件：{path}")
    return pd.read_csv(path, **kw)

rev = load("app_reviews_2022_2026.tsv", sep="\t", dtype=str)
required = {"store", "date", "rating", "title", "content"}
if missing := required - set(rev.columns):
    raise SystemExit(f"评论数据缺少字段：{missing}")
rev["rating"] = pd.to_numeric(rev["rating"], errors="coerce")
rev = rev.dropna(subset=["rating", "date"]).reset_index(drop=True)
rev["rating"] = rev["rating"].astype(int)
rev["year"] = rev["date"].str[:4].astype(int)
rev["text"] = rev["title"].fillna("") + " " + rev["content"].fillna("")
rev["review_id"] = rev.index

tag_df = pd.DataFrame([(i, t) for i, txt in rev["text"].items() for t in tag_text(txt)],
                      columns=["review_id", "tag"])
rev["overseas_scene"] = rev["text"].map(is_overseas).astype(int)

ratings = load("app_ratings_by_store.csv")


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

# ---------- 3. 潜在消费规模（指示性估算，情景法） ----------
results["sizing_scenarios"] = pd.DataFrame([sizing.estimate(sc) for sc in sizing.SCENARIOS])
results["sizing_sensitivity"] = pd.DataFrame(sizing.sensitivity())
base_e = results["sizing_scenarios"].loc[1, "可电子化支付(亿澳元)"] * 1e8
results["channel_capture_base"] = pd.DataFrame(sizing.channel_capture(base_e / 1e8))
results["recovery"] = pd.DataFrame({"群体": ["中国留学生", "中国访客"],
                                    "2019": [260075, 1439000], "2025": [196957, 1040140]})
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
ax.bar([i - w for i in x], d["unionpay"], w, label="银联App（中国区名为云闪付）", color=RED)
ax.bar(list(x), d["alipay"], w, label="支付宝", color=GREY)
ax.bar([i + w for i in x], d["wechat"], w, label="微信", color=BLUE)
ax.set_xticks(list(x)); ax.set_xticklabels([f"{st.upper()}\n银联 n={n}" for st, n in zip(d["store"], d["unionpay_n"])], fontsize=8)
ax.set_ylim(0, 5); ax.set_ylabel("App Store 平均评分")
ax.set_title("各境外App Store区评分对比（n=银联App评分人数，样本量差异大，仅作方向参考）", fontsize=10); ax.legend(frameon=False, ncol=3, fontsize=9)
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
