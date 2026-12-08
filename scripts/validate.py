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


def compare(df, pred, truth):
    return evaluate(pd.DataFrame({"program_tags": df[pred], "manual_tags": df[truth]}))


if __name__ == "__main__":
    from tagging import tag_text
    path = BASE / "data" / "validation_sample.csv"
    if not path.exists():
        raise SystemExit(f"找不到复核样本：{path}")
    df = pd.read_csv(path)
    # 用当前规则重新给样本打程序标签
    df["program_tags"] = [" | ".join(tag_text(f"{a} {b}")) for a, b in zip(df["title"], df["content"])]
    df.to_csv(path, index=False, encoding="utf-8-sig")
    rows = []
    for pred, truth, label in [("program_tags", "final_tags", "程序 vs 讨论后最终标签"),
                               ("claude_tags", "final_tags", "AI 第二标注者 vs 讨论后最终标签"),
                               ("claude_tags", "author_tags_initial", "AI vs 作者初次标注（讨论前）")]:
        per_tag, summary = compare(df, pred, truth)
        rows.append({"对比": label, **summary})
        if pred == "program_tags":
            per_tag.to_csv(BASE / "out" / "validation_result.csv", index=False, encoding="utf-8-sig")
            print(per_tag.to_string(index=False))
    out = pd.DataFrame(rows)
    print(out.to_string(index=False))
    out.to_csv(BASE / "out" / "validation_summary.csv", index=False, encoding="utf-8-sig")
