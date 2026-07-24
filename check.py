#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
shuorenhua check.py — 机械检测中文文本里的 AI 味/博主腔记号。
无依赖,纯 stdlib。它不判断"写得好不好",只数可数的记号密度,给你一个可复现的分。

用法:
    python3 check.py 文章.md
    cat 文章.md | python3 check.py
    python3 check.py --json 文章.md      # 机器可读,可进 CI / git hook
"""
import sys, re, json

# 每类:名字, 正则, 每命中扣几分, 说明
CHECKS = [
    ("破折号堆砌", r"——", 2, "能用逗号句号括号就别用;一段最多一个真话锋转"),
    ("不是X而是Y", r"不是[^。！？\n]{1,25}?(而是|[,，]\s*是)", 5, "空转对称金句,去掉不丢信息就删"),
    ("不仅而且", r"不仅[^。！？\n]{1,25}?(而且|[,，]\s*还)", 3, "凑数连接词"),
    ("综上总之", r"(综上所述|综上|总而言之|总之说来|总之,)", 3, "结论直接下,别用总结词铺"),
    ("首先其次", r"首先[，,、].{0,40}其次", 3, "别用序号词硬排"),
    ("博主腔开头", r"(今天给大家|这篇(分享|文章)|干货满满|记得收藏|我来(介绍|讲讲|带你))", 5, "博主套话开头,删"),
    ("时代腔", r"(在.{1,8}的今天|随着.{1,10}的(发展|到来|普及)|让我们一起)", 4, "空洞时代腔"),
    ("宝子姐妹", r"(宝子们|姐妹们冲|集美们|家人们)", 4, "平台黑话"),
    ("鸡汤收尾", r"(愿你被(温柔|世界)|要(勇敢|努力)做(自己|你)|奔赴(山海|热爱))", 4, "抽象口号收尾"),
    ("过渡语收尾", r"(说到底[,，]|所以总结一下|我想了想[,，]|归根结底[,，])", 3, "过渡语卸力,直接跳判断"),
    ("营销emoji", r"[🔥❗💥🚀💯🎉👏‼️✨]", 1, "营销 emoji"),
    ("堆术语", r"(赋能|抓手|闭环|链路|颗粒度|抓手|对齐颗粒度|方法论)", 1, "为显专业堆黑话(真术语可留)"),
]

def strip_quoted(text: str) -> str:
    """剥掉引用/示例/代码,只留真正在'用'的正文。
    引号里的、代码块里的坏例子是'提及'不是'使用',不该算 AI 味。
    这样一篇讲 AI 味的文章(满是引用示例)不会被自己误判。"""
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)      # 围栏代码块
    text = re.sub(r"`[^`]*`", " ", text)                          # 行内代码
    text = re.sub(r"<table>.*?</table>", " ", text, flags=re.DOTALL | re.IGNORECASE)  # 对照表(常放before示例)
    # 各种成对引号内的内容
    for a, b in [('"', '"'), ("'", "'"), ("“", "”"), ("‘", "’"),
                 ("「", "」"), ("『", "』"), ("《", "》")]:
        text = re.sub(re.escape(a) + r"[^" + re.escape(a + b) + r"\n]{0,80}?" + re.escape(b), " ", text)
    return text

def analyze(text: str):
    text = strip_quoted(text)
    hits, penalty = [], 0
    for name, pat, w, note in CHECKS:
        found = re.findall(pat, text)
        n = len(found)
        if n:
            hits.append({"记号": name, "次数": n, "扣分": n * w, "说明": note})
            penalty += n * w
    # 破折号密度:按段落额外提示
    paras = [p for p in text.split("\n") if p.strip()]
    dash_paras = sum(1 for p in paras if p.count("——") >= 2)
    score = max(0, 100 - penalty)
    verdict = "干净" if score >= 90 else ("尚可" if score >= 70 else "AI味重")
    return {"score": score, "verdict": verdict, "penalty": penalty,
            "hits": sorted(hits, key=lambda x: -x["扣分"]),
            "多破折号段落数": dash_paras}

def main():
    args = [a for a in sys.argv[1:] if a != "--json"]
    as_json = "--json" in sys.argv
    text = open(args[0], encoding="utf-8").read() if args else sys.stdin.read()
    r = analyze(text)
    if as_json:
        print(json.dumps(r, ensure_ascii=False, indent=2)); return
    print(f"说人话检测: {r['score']}/100  [{r['verdict']}]  共扣 {r['penalty']} 分")
    if not r["hits"]:
        print("  没查到明显记号。机械检查过了,剩下靠你自己逐句问:删了丢信息吗?")
        return
    for h in r["hits"]:
        print(f"  -{h['扣分']:>3}  {h['记号']}×{h['次数']}  {h['说明']}")
    if r["多破折号段落数"]:
        print(f"  提示: {r['多破折号段落数']} 个段落破折号≥2,考虑拆成逗号或句号")
    sys.exit(0 if r["score"] >= 70 else 1)

if __name__ == "__main__":
    main()
