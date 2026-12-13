#!/usr/bin/env python3
"""
飞书 webhook 卡片发送前自查。
用途：webhook 自定义机器人对不支持的语法【静默忽略】——返回 code:0 success 但显示乱。
      发到生产群前先跑这个，把不支持的语法揪出来。

用法:
    python3 check-card.py /tmp/card.json

退出码: 0 = 全部合规, 1 = 发现不支持语法
"""
import json
import re
import sys

# webhook 型实测支持: 换行 \n、**粗体**、~~删除线~~、[链接](url)、emoji、{"tag":"hr"}
UNSUPPORTED = [
    ("反引号 `code`", lambda c: "`" in c),
    ("正文字体颜色 <font>", lambda c: "<font" in c),
]
# 按行首判断的 markdown 块语法
BLOCK_PREFIXES = ("|", "- ", "* ", "> ", "#", "1. ", "2. ")


def check(path):
    try:
        card = json.load(open(path, encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"🔴 JSON 非法: {e}")
        return 1

    # 兼容裸 card 或 {"msg_type","card"} 包壳
    body = card.get("card", card)
    hdr = body.get("header", {})
    elems = body.get("elements", [])
    problems = []

    # Card 2.0 在 body.elements，本脚本只看顶层 elements，会误判成空卡并通过
    if body.get("schema") == "2.0" or "body" in body:
        print(f"文件: {path}")
        print("  ⏭️  Card 2.0 卡片，本脚本只校验 webhook 兼容的 1.0 结构，跳过。")
        return 0

    # --- header ---
    title = hdr.get("title", {})
    tcontent = title.get("content", "")
    if title.get("tag") != "plain_text":
        problems.append(f"header.title.tag = {title.get('tag')!r}，应为 plain_text（不吃 markdown）")
    if "**" in tcontent or "`" in tcontent or "[" in tcontent:
        problems.append(f"抬头含 markdown 标记，不会渲染: {tcontent[:50]!r}")
    tpl = hdr.get("template")
    KNOWN_TPL = ("red", "orange", "green", "blue", "grey", "turquoise", "wathet",
                 "yellow", "violet", "purple", "carmine", "indigo", "default")
    if tpl not in KNOWN_TPL + (None,):
        problems.append(f"header.template = {tpl!r}，不认识（见 header.md 的 13 色枚举）")

    # --- elements ---
    n_md = n_hr = 0
    bold = newline = emoji = 0
    for i, e in enumerate(elems):
        tag = e.get("tag")
        if tag == "hr":
            n_hr += 1
            continue
        if tag != "markdown":
            # 1.0 的合法元素：div(fields) / note / hr / img / action
            if tag in ("div", "note", "img", "action", "column_set", "table"):
                continue
            problems.append(f"元素[{i}] tag={tag!r}，未知的 1.0 元素")
            continue
        n_md += 1
        c = e.get("content", "")
        for name, pred in UNSUPPORTED:
            if pred(c):
                found = re.findall(r"`[^`]*`", c)[:3] if "`" in name else None
                problems.append(f"元素[{i}] 用了{name}（不渲染）{found or ''}")
        for ln in c.split("\n"):
            s = ln.strip()
            if s.startswith(BLOCK_PREFIXES):
                problems.append(f"元素[{i}] 用了块语法（不渲染）: {s[:40]!r}")
                break
        bold += c.count("**") // 2
        newline += c.count("\n")
        emoji += len(re.findall(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2705\u26A0\uFE0F\u25CF]", c))

    # --- 简报卡片专项：未执行项是否独立成段 ---
    alltext = "\n".join(e.get("content", "") for e in elems if e.get("tag") == "markdown")
    has_gap = bool(re.search(r"未执行|未测|未验证|未跑", alltext))
    has_pass = bool(re.search(r"【通过】", alltext))

    # --- 输出 ---
    print(f"文件: {path}")
    print(f"  元素 = {len(elems)} (markdown {n_md} / hr {n_hr})")
    print(f"  抬头 template = {tpl!r}  title.tag = {title.get('tag')!r}")
    print(f"  粗体 {bold} 处 / 换行 {newline} 处 / emoji {emoji} 个")
    if has_pass and not has_gap:
        print("  ⚠️  有【通过】但没提未执行项 —— 简报会误导（用户靠它区分好没好）")

    if problems:
        print("\n🔴 发现 {} 处问题:".format(len(problems)))
        for p in problems:
            print(f"    - {p}")
        print("\n→ 改用 **粗体** 或 【中文方括号】 做视觉区分。详见 SKILL.md 支持实测表。")
        return 1

    print("\n✅ 全部在 webhook 支持范围内，可发送。")
    print("   注：返回 code:0 success ≠ 渲染正确，飞书静默忽略。首次发新格式请让用户截图确认。")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(check(sys.argv[1]))
