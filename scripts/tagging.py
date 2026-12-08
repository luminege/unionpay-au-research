"""评论痛点的关键词规则分类（多标签）。

一条评论可以命中多个标签；也可以一个都不命中，比如纯情绪化的「垃圾」。
规则是透明、可复现的基线方法，它的准确性由 validate.py 做抽样复核。
"""
import re

RULES = {
    "注册登录与身份验证": r"短信|验证码|sms|注册|註冊|register|sign up|登录|登陆|登入|sign in|log in|人脸|面部|臉部|face|识别|識別|实名|實名|认证|verification|验证|驗證|密码|password",
    "境外号码/证件/银行卡不兼容": r"international|country code|美国手机号|bangladesh|pakistan|malaysian|台胞证|身份證|香港.{0,4}卡|香港嘅銀行卡|境外|海外|overseas|oversea|foreigner|canada|in usa|國際|한국 발행|인증문자|內地身份|国际版|local number",
    "优惠/补贴体验落差": r"国补|國補|补贴|補貼|优惠|優惠|券|卷|红包|discount|折扣|積點|积点|u計劃",
    "闪退/卡顿/故障": r"闪退|閃退|卡顿|卡半天|白屏|黑屏|加载|加載|\bload|崩潰|崩溃|bug|错误|錯誤|error|403|异常|異常|跳转|跳轉|不能用|用不了|用唔到|fails|crash|nothing works|反应|反應",
    "乘车码": r"乘车码|乘車|地铁|港鐵|巴士|transit|transport|深圳通|交通碼",
    "广告与打扰": r"广告|廣告|ads|弹窗|彈窗|签到|簽到|诱导|誘導|悬浮",
    "风控/资金安全": r"风控|風控|冻结|凍結|盗刷|到账|scam|骗|騙|限額|退款|危险|危險|扣款|多付|fraud|lost",
    "客服": r"客服|customer service",
}
TAGS = list(RULES)

# 明确涉及境外使用场景：出境旅行、境外号码/证件/卡、海外常住
OVERSEAS = r"international|country code|美国手机号|bangladesh|pakistan|malaysian|境外|海外|overseas|oversea|foreigner|canada|in usa|泰国|赴日|在外常住|韩国|韓國|한국|香港.{0,4}卡|香港嘅銀行卡|台胞证|內地身份|tourcard|in mainland china|outside of mainland|local number|國際"


def tag_text(text: str) -> list[str]:
    """返回一条评论命中的全部痛点标签（按 TAGS 顺序）。"""
    if not isinstance(text, str):
        return []
    t = text.lower()
    return [tag for tag, pat in RULES.items() if re.search(pat, t)]


def is_overseas(text: str) -> bool:
    return isinstance(text, str) and re.search(OVERSEAS, text.lower()) is not None
