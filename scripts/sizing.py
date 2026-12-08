"""在澳中国客群潜在消费规模：情景法 + 单因素敏感性。

这是指示性估算（indicative estimate），不是实际市场规模：
- 学生签证生活费门槛（29,710 澳元/年）是最低资金要求，不等于实际支出
- TRA 访客口径（停留 <12 个月）包含部分教育目的访客，和留学生统计可能重叠
- 澳洲整体的非现金支付比例不一定等于中国客群的比例
所以每个假设都单独列出，并给出区间，不给单一的精确数字。
"""
from dataclasses import dataclass, replace

# 输入数据（来源见 data/macro_indicators.csv）
VISITOR_SPEND_AUD = 11.2e9      # TRA：2025 年中国访客在澳消费
STUDENTS = 196_957              # 教育部 PRISMS：2025 年中国留学生人数
VISA_LIVING_COST = 29_710       # 移民局：学生签证生活费资金门槛（AUD/年）
EDU_VISITOR_SHARE = 0.24        # TRA：中国访客中教育目的的占比


@dataclass(frozen=True)
class Scenario:
    name: str
    living_cost_per_student: float   # 留学生人均年生活支出
    overlap_deduction: float         # 从访客消费中扣除的重叠比例
    non_cash_share: float            # 可电子化支付比例
    note: str


SCENARIOS = [
    Scenario("保守", VISA_LIVING_COST * 10 / 12, EDU_VISITOR_SHARE, 0.80,
             "学生一年只按在澳 10 个月计；扣除全部教育目的访客的消费；非现金比例 80%"),
    Scenario("中性", VISA_LIVING_COST, EDU_VISITOR_SHARE / 2, 0.85,
             "生活费取签证门槛；重叠扣一半；非现金比例取 RBA 2025 年全国值 85%"),
    Scenario("乐观", VISA_LIVING_COST * 1.2, 0.0, 0.90,
             "悉尼和墨尔本生活成本高于全国门槛，上浮 20%；不扣重叠；非现金比例 90%"),
]


def estimate(s: Scenario) -> dict:
    if not (0 <= s.overlap_deduction <= 1 and 0 < s.non_cash_share <= 1):
        raise ValueError(f"情景 {s.name} 的比例参数不在 0–1 之间")
    visitor = VISITOR_SPEND_AUD * (1 - s.overlap_deduction)
    student = STUDENTS * s.living_cost_per_student
    pool = visitor + student
    return {
        "情景": s.name,
        "访客消费(亿澳元)": round(visitor / 1e8, 1),
        "留学生生活消费(亿澳元)": round(student / 1e8, 1),
        "潜在消费规模(亿澳元)": round(pool / 1e8, 1),
        "可电子化支付(亿澳元)": round(pool * s.non_cash_share / 1e8, 1),
        "假设说明": s.note,
    }


def sensitivity(base: Scenario = SCENARIOS[1]) -> list[dict]:
    """单因素敏感性：其他参数固定在中性情景，一次只改一个参数取保守值或乐观值。"""
    lo, hi = SCENARIOS[0], SCENARIOS[2]
    base_val = estimate(base)["可电子化支付(亿澳元)"]
    rows = []
    for field, label in [("living_cost_per_student", "留学生人均生活支出"),
                         ("overlap_deduction", "访客与留学生重叠扣除"),
                         ("non_cash_share", "非现金支付比例")]:
        low = estimate(replace(base, **{field: getattr(lo, field)}))["可电子化支付(亿澳元)"]
        high = estimate(replace(base, **{field: getattr(hi, field)}))["可电子化支付(亿澳元)"]
        rows.append({"参数": label, "保守取值结果": low, "中性": base_val, "乐观取值结果": high,
                     "摆幅(亿澳元)": round(high - low, 1)})
    return sorted(rows, key=lambda r: -r["摆幅(亿澳元)"])


def channel_capture(electronic_bn: float, shares=(0.10, 0.20, 0.30)) -> list[dict]:
    """银联渠道份额没有公开数据，只做假设性情景。"""
    return [{"银联渠道份额假设": f"{s:.0%}", "对应年交易规模(亿澳元)": round(electronic_bn * s, 1)} for s in shares]
