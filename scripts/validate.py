"""抽样复核：程序标签 vs 人工标签。

- 样本：从 239 条评论中按 random_state=42 随机抽取 40 条（data/validation_sample.csv）
- 规则在抽样之前就已确定，复核过程中没有根据样本调整，避免高估准确率
- 指标：逐标签的精确率（程序打上的标签有多少是对的）和召回率（真实存在的痛点有多少被程序找到），
  以及整体微平均和整条评论标签完全一致的比例
"""
from pathlib import Path
import pandas as pd
from tagging import TAGS

BASE = Path(__file__).resolve().parent.parent


def split(x) -> set:
    return {t.strip() for t in str(x).split("|") if t.strip()} if pd.notna(x) else set()


def evaluate(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    prog, man = df["program_tags"].map(split), df["manual_tags"].map(split)
    rows, TP, FP, FN = [], 0, 0, 0
    for tag in TAGS:
        tp = sum(tag in p and tag in m for p, m in zip(prog, man))
        fp = sum(tag in p and tag not in m for p, m in zip(prog, man))
        fn = sum(tag not in p and tag in m for p, m in zip(prog, man))
        TP, FP, FN = TP + tp, FP + fp, FN + fn
        rows.append({"标签": tag, "人工判定条数": tp + fn, "程序命中条数": tp + fp, "一致": tp,
                     "精确率": round(tp / (tp + fp), 2) if tp + fp else None,
                     "召回率": round(tp / (tp + fn), 2) if tp + fn else None})
    summary = {"样本量": len(df),
               "微平均精确率": round(TP / (TP + FP), 2),
               "微平均召回率": round(TP / (TP + FN), 2),
               "标签完全一致的评论占比": round(sum(p == m for p, m in zip(prog, man)) / len(df), 2)}
    return pd.DataFrame(rows), summary


if __name__ == "__main__":
    path = BASE / "data" / "validation_sample.csv"
    if not path.exists():
        raise SystemExit(f"找不到复核样本：{path}")
    per_tag, summary = evaluate(pd.read_csv(path))
    print(per_tag.to_string(index=False))
    print(summary)
    per_tag.to_csv(BASE / "out" / "validation_result.csv", index=False, encoding="utf-8-sig")
