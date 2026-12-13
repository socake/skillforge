"""飞书机器人卡片生成与发送。

两套版本并存：
- 1.0 函数（build_*_card）：div/fields/hr/note，webhook 自定义机器人也能渲染。
- 2.0 函数（build_*_card_v2）：Card 2.0，指标卡/背景块/表格，只有 app 机器人可用，
  客户端需 >= 7.20。渲染不出来时回退 1.0。

2.0 不支持 note 标签，脚注统一用 text_size=notation 的灰色 markdown。
"""
import json
import os
import time
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

_TZ = ZoneInfo("Asia/Shanghai")


def _now(fmt="%Y-%m-%d %H:%M:%S"):
    """统一用北京时间。机器 TZ 可能是 UTC，直接用 time.strftime 会让群里的
    「更新于」比实际早 8 小时，用户会误判进度卡是否新鲜。"""
    return datetime.now(_TZ).strftime(fmt)


# token 有效期 2h，缓存下来避免每次 send/patch 都换一次（进度卡按秒级 patch 时
# 每轮两次 HTTPS 往返，还容易撞飞书换 token 频控）。
_TOKEN_CACHE = {"token": None, "exp": 0.0}


def get_tenant_token(force=False):
    now = time.time()
    if not force and _TOKEN_CACHE["token"] and _TOKEN_CACHE["exp"] > now + 300:
        return _TOKEN_CACHE["token"]

    app_id = os.environ.get("FEISHU_APP_ID")
    app_secret = os.environ.get("FEISHU_APP_SECRET")
    if not app_id or not app_secret:
        env_path = os.path.expanduser("~/.hermes/.env")
        if os.path.exists(env_path):
            with open(env_path) as fh:
                for line in fh:
                    line = line.strip()
                    if line.startswith("export "):
                        line = line[7:]
                    if "=" not in line or line.startswith("#"):
                        continue
                    k, v = line.split("=", 1)
                    v = v.strip().strip('"').strip("'")
                    if k.strip() == "FEISHU_APP_ID" and not app_id:
                        app_id = v
                    if k.strip() == "FEISHU_APP_SECRET" and not app_secret:
                        app_secret = v
    if not app_id or not app_secret:
        raise ValueError("FEISHU_APP_ID / FEISHU_APP_SECRET 未找到（环境变量与 ~/.hermes/.env 都没有）")

    req_data = json.dumps({"app_id": app_id, "app_secret": app_secret}).encode()
    req = urllib.request.Request(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        data=req_data,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        res = json.loads(resp.read().decode())
    # 只取字段不判 code 时，secret 轮换会变成 KeyError，堆栈完全掩盖真实原因。
    if res.get("code") != 0:
        raise RuntimeError(f"获取 tenant_access_token 失败: code={res.get('code')} msg={res.get('msg')}")
    token = res.get("tenant_access_token")
    if not token:
        raise RuntimeError(f"响应缺少 tenant_access_token: {res}")
    _TOKEN_CACHE["token"] = token
    _TOKEN_CACHE["exp"] = now + int(res.get("expire", 7200))
    return token


def _post(path, payload, method="POST"):
    token = get_tenant_token()
    req = urllib.request.Request(
        f"https://open.feishu.cn/open-apis{path}",
        data=json.dumps(payload, ensure_ascii=False).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode(errors="replace")[:500]
        raise RuntimeError(f"飞书 HTTP {exc.code}: {body}") from exc


def send_card(chat_id, card_dict):
    res = _post(
        "/im/v1/messages?receive_id_type=chat_id",
        {"receive_id": chat_id, "msg_type": "interactive", "content": json.dumps(card_dict, ensure_ascii=False)},
    )
    if res.get("code") != 0:
        raise RuntimeError(f"发送失败: code={res.get('code')} msg={res.get('msg')}")
    mid = (res.get("data") or {}).get("message_id")
    if not mid:
        raise RuntimeError(f"发送成功但无 message_id: {res}")
    return mid


def patch_card(message_id, card_dict):
    res = _post(
        f"/im/v1/messages/{message_id}",
        {"content": json.dumps(card_dict, ensure_ascii=False)},
        method="PATCH",
    )
    if res.get("code") != 0:
        raise RuntimeError(f"更新失败: code={res.get('code')} msg={res.get('msg')}")
    return True


# ============================== Card 1.0 ==============================

def build_progress_card(title, steps, meta=None, template="blue", table_data=None):
    """进度看板 1.0（webhook 兼容）。table_data 在 webhook 型机器人下不渲染，
    需要表格请用 v2（app 机器人）。"""
    fields = []
    if meta:
        for k, v in meta.items():
            fields.append({"is_short": True, "text": {"tag": "lark_md", "content": f"**{k}**\n{v}"}})

    elements = []
    if fields:
        elements.append({"tag": "div", "fields": fields})
        elements.append({"tag": "hr"})

    step_lines = ["**📋 任务执行清单**\n"]
    for s in steps or []:
        st = _norm_status(s.get("status"))
        name = s.get("name") or "—"
        if st == "done":
            step_lines.append(f"✅ **{name}**")
        elif st == "running":
            step_lines.append(f"🔄 **{name}**")
        elif st == "failed":
            step_lines.append(f"❌ **{name}**")
        else:
            step_lines.append(f"⏳ {name}")
    if len(step_lines) == 1:
        step_lines.append("<font color='grey'>（暂无步骤）</font>")

    elements.append({"tag": "div", "text": {"tag": "lark_md", "content": "\n".join(step_lines)}})

    if table_data:
        elements.append({"tag": "hr"})
        elements.append(_build_table_element(table_data))

    elements.append({"tag": "hr"})
    elements.append({
        "tag": "note",
        "elements": [{"tag": "plain_text", "content": f"🤖 白泽 (Hermes) · 更新于 {_now('%H:%M:%S')}"}],
    })
    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": title}, "template": template},
        "elements": elements,
    }


def build_execution_card(title, stage_info, metrics=None, table_data=None, template="turquoise"):
    """执行看板 1.0（webhook 兼容）。"""
    elements = []
    if stage_info:
        elements.append({"tag": "div", "text": {"tag": "lark_md", "content": stage_info}})
        elements.append({"tag": "hr"})
    if metrics:
        fields = []
        for k, v in metrics.items():
            fields.append({"is_short": True, "text": {"tag": "lark_md", "content": f"**{k}**\n{v}"}})
        elements.append({"tag": "div", "fields": fields})
        elements.append({"tag": "hr"})
    if table_data:
        elements.append(_build_table_element(table_data))
        elements.append({"tag": "hr"})
    elements.append({
        "tag": "note",
        "elements": [{"tag": "plain_text", "content": f"📊 数据源: SRE 实时探针 · 采样时间 {_now('%H:%M:%S')}"}],
    })
    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": title}, "template": template},
        "elements": elements,
    }


def build_summary_card(title, summary, details=None, table_data=None, links=None, template="green"):
    """任务简报 1.0（webhook 兼容）。summary 由调用方自带格式，这里不再包粗体。"""
    elements = [
        {"tag": "div", "text": {"tag": "lark_md", "content": f"**🟢 核心结论**\n{summary}"}},
        {"tag": "hr"},
    ]
    if details:
        elements.append({"tag": "div", "text": {"tag": "lark_md", "content": details}})
        elements.append({"tag": "hr"})
    if table_data:
        elements.append(_build_table_element(table_data))
        elements.append({"tag": "hr"})
    if links:
        fields = []
        for name, url in links.items():
            fields.append({"is_short": True, "text": {"tag": "lark_md", "content": f"🔗 [{_esc(name)}]({_esc_url(url)})"}})
        elements.append({"tag": "div", "fields": fields})
        elements.append({"tag": "hr"})
    elements.append({
        "tag": "note",
        "elements": [{"tag": "plain_text", "content": f"✅ 验收闭环 · 归档时间: {_now()}"}],
    })
    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": title}, "template": template},
        "elements": elements,
    }


def _build_table_element(table_data):
    rows = table_data.get("rows") or []
    if not rows:
        return None
    return {
        "tag": "table",
        # page_size 合法区间 [1,10]；空表在上面已跳过，min(0,8)=0 会让整条消息失败
        "page_size": max(1, min(len(rows), 8)),
        "row_height": "low",
        "header_style": {"text_align": "left", "bold": True, "background_style": "grey"},
        "columns": table_data.get("columns", []),
        "rows": rows,
    }


# ============================== Card 2.0 ==============================

_STATUS_ICONS = {"done": "✅", "running": "🔄", "failed": "❌", "waiting": "⏳"}


def _norm_status(status):
    """未知状态一律按 waiting 处理。1.0 用 else 兜底、2.0 曾经用下标直接取，
    同一个输入两版行为不同（一个显示 ⏳、一个 KeyError），这是回退会炸的根源。"""
    return status if status in _STATUS_ICONS else "waiting"


def _esc(text):
    return str(text).replace("]", r"\]")


def _esc_url(url):
    # url 里出现 ) 会让 markdown 链接提前闭合
    return str(url).replace(")", "%29")


def _v2_shell(title, subtitle, template, icon_token, tag_text, tag_color, elements):
    header = {
        "title": {"tag": "plain_text", "content": title},
        "template": template,
        "icon": {"tag": "standard_icon", "token": icon_token},
        "text_tag_list": [{
            "tag": "text_tag",
            "text": {"tag": "plain_text", "content": tag_text},
            "color": tag_color,
        }],
    }
    if subtitle:
        header["subtitle"] = {"tag": "plain_text", "content": subtitle}
    return {
        "schema": "2.0",
        "config": {"update_multi": True, "width_mode": "default"},
        "header": header,
        "body": {
            "direction": "vertical",
            "padding": "12px 12px 20px 12px",
            "vertical_spacing": "12px",
            "elements": elements,
        },
    }


def _v2_focus(value, sub):
    """单一焦点块：大数字 + 灰色说明。P1 要求 body 内只有一个最强焦点，
    原来的三指标卡并列（3/5、60%、当前步骤）互相抢焦点，且 3/5 与 60% 是同一数据。"""
    return {
        "tag": "column_set",
        "flex_mode": "none",
        "columns": [{
            "tag": "column", "width": "weighted", "weight": 1,
            "background_style": "grey-50", "padding": "12px",
            "vertical_spacing": "2px",
            "elements": [
                {"tag": "markdown", "content": f"## {value}", "text_align": "center"},
                {"tag": "markdown", "content": f"<font color='grey'>{sub}</font>",
                 "text_align": "center", "text_size": "notation"},
            ],
        }],
    }


def _v2_fields(pairs):
    """label-value 用 div.fields（规范 §7），不要用 column_set 模拟。"""
    return {
        "tag": "div",
        "fields": [
            {"is_short": True, "text": {"tag": "lark_md", "content": f"**{k}**\n{v}"}}
            for k, v in pairs.items()
        ],
    }


def _v2_footnote(text):
    return {"tag": "markdown", "content": f"<font color='grey'>{text}</font>", "text_size": "notation"}


def _derive_state(steps):
    """由步骤聚合推导 header 状态：失败必须上浮，否则用户要翻到清单底部才知道出事。"""
    total = len(steps)
    done = sum(1 for s in steps if s["status"] == "done")
    failed = any(s["status"] == "failed" for s in steps)
    if failed:
        return "red", "失败", "red"
    if total and done == total:
        return "green", "已完成", "green"
    return "blue", "进行中", "blue"


def build_progress_card_v2(title, steps, meta=None, template=None, table_data=None,
                           subtitle=None, tag_text=None, tag_color=None):
    """进度看板 2.0：单一焦点（百分比）+ 单块 Checklist + div.fields。

    签名前 5 位与 1.0 完全一致（title, steps, meta, template, table_data），
    回退时只删 subtitle/tag_* 即可，位置参数不会错位。
    template / tag_* 默认由步骤状态推导，全 done 自动变绿、有失败自动变红。
    """
    normed = [{"name": str(s.get("name") or "—")[:40], "status": _norm_status(s.get("status"))}
              for s in (steps or [])]
    total = len(normed)
    done = sum(1 for s in normed if s["status"] == "done")
    pct = int(done * 100 / total) if total else 0
    running = next((s["name"] for s in normed if s["status"] == "running"), None)

    d_template, d_text, d_color = _derive_state(normed)
    template = template or d_template
    tag_text = tag_text or d_text
    tag_color = tag_color or d_color

    els = [_v2_focus(f"{pct}%", f"{done}/{total} 已完成" + (f" · 当前：{running}" if running else ""))]

    if normed:
        lines = []
        for s in normed:
            icon = _STATUS_ICONS[s["status"]]
            lines.append(f"{icon} **{s['name']}**" if s["status"] != "waiting" else f"{icon} {s['name']}")
        # 步骤收进单个 markdown，避免 N 个步骤 = N 个视觉块（P3 上限 5）
        els.append({"tag": "markdown", "content": "\n".join(lines)})
    else:
        els.append({"tag": "markdown", "content": "<font color='grey'>（暂无步骤）</font>"})

    if meta:
        els.append(_v2_fields(meta))
    if table_data:
        t = _build_table_element(table_data)
        if t:
            els.append(t)
    els.append(_v2_footnote(f"🤖 白泽 (Hermes) · 更新于 {_now('%H:%M:%S')}"))
    return _v2_shell(title, subtitle, template, "todo_colorful", tag_text, tag_color, els)


def build_execution_card_v2(title, stage_info, metrics=None, table_data=None,
                            template="turquoise", subtitle=None,
                            tag_text="执行中", tag_color=None):
    """执行看板 2.0：阶段描述 + 指标卡 + 对比表格（table 必须在 body 根节点）。"""
    tag_color = tag_color or template
    els = []
    if stage_info:
        els.append({"tag": "markdown", "content": stage_info})

    if metrics:
        cols = []
        for k, v in metrics.items():
            cols.append({
                "tag": "column", "width": "weighted", "weight": 1,
                "background_style": "grey-50", "padding": "12px", "vertical_spacing": "2px",
                "elements": [
                    # 指标色跟随 header，避免 header 变红时数字还是蓝的（P6 语义一致）
                    {"tag": "markdown", "content": f"## <font color='{template}'>{v}</font>",
                     "text_align": "center"},
                    {"tag": "markdown", "content": f"<font color='grey'>{k}</font>",
                     "text_align": "center", "text_size": "notation"},
                ],
            })
        els.append({"tag": "column_set", "flex_mode": "none", "horizontal_spacing": "12px", "columns": cols})

    if table_data:
        t = _build_table_element(table_data)
        if t:
            els.append(t)
    els.append(_v2_footnote(f"📊 数据源: SRE 实时探针 · 采样时间 {_now('%H:%M:%S')}"))
    return _v2_shell(title, subtitle, template, "wiki-bitable_colorful", tag_text, tag_color, els)


def build_summary_card_v2(title, summary, details=None, table_data=None, links=None,
                          template="green", subtitle=None,
                          tag_text="已闭环", tag_color=None, footer=None):
    """任务简报 2.0：结论高亮块（唯一焦点）+ 详情 + 链接。

    summary 由调用方自带格式，这里不包粗体——1.0 也不包，两边保持一致，
    否则入参已带 ** 时会渲染成 ****text****。
    """
    tag_color = tag_color or template
    bg = {"red": "red-50", "orange": "orange-50", "yellow": "yellow-50"}.get(template, "green-50")
    # emoji 与措辞跟随语义：绿卡说「核心结论」，橙/红卡说「需要关注」
    emoji = {"red": "🔴", "orange": "🟠", "yellow": "🟡", "blue": "🔵"}.get(template, "🟢")
    focus_label = "核心结论" if template in ("green", "blue", "turquoise") else "需要关注"
    els = [{
        "tag": "column_set", "flex_mode": "none",
        "columns": [{
            "tag": "column", "width": "weighted", "weight": 1,
            "background_style": bg, "padding": "12px", "vertical_spacing": "4px",
            "elements": [
                {"tag": "markdown", "content": f"{emoji} **{focus_label}**", "text_size": "notation"},
                {"tag": "markdown", "content": summary},
            ],
        }],
    }]
    if details:
        els.append({"tag": "markdown", "content": details})
    if table_data:
        t = _build_table_element(table_data)
        if t:
            els.append(t)
    if links:
        cols = [{
            "tag": "column", "width": "weighted", "weight": 1,
            "elements": [{"tag": "markdown", "content": f"🔗 [{_esc(name)}]({_esc_url(url)})"}],
        } for name, url in links.items()]
        # bisect 是两等分；列数可变时用 flow 自动换行
        els.append({"tag": "column_set", "flex_mode": "flow" if len(cols) > 2 else "bisect",
                    "horizontal_spacing": "12px", "columns": cols})
    els.append(_v2_footnote(footer or f"✅ 验收闭环 · 归档时间 {_now()}"))
    return _v2_shell(title, subtitle, template, "done_outlined", tag_text, tag_color, els)


# ---------------- 灵活卡：按 blocks 顺序拼装 ----------------
# 三个固定场景（进度/执行/简报）覆盖不了所有诉求（资源提醒、巡检报告、公告…）。
# 与其为每种再加一个硬编码函数，不如提供语义化积木，调用方按顺序拼。

def _v2_summary_block(text, template):
    bg = {"red": "red-50", "orange": "orange-50", "yellow": "yellow-50"}.get(template, "green-50")
    emoji = {"red": "🔴", "orange": "🟠", "yellow": "🟡", "blue": "🔵"}.get(template, "🟢")
    label = "核心结论" if template in ("green", "blue", "turquoise") else "需要关注"
    return {
        "tag": "column_set", "flex_mode": "none",
        "columns": [{
            "tag": "column", "width": "weighted", "weight": 1,
            "background_style": bg, "padding": "12px", "vertical_spacing": "4px",
            "elements": [
                {"tag": "markdown", "content": f"{emoji} **{label}**", "text_size": "notation"},
                {"tag": "markdown", "content": text},
            ],
        }],
    }


def _v2_metrics_block(data, color):
    cols = [{
        "tag": "column", "width": "weighted", "weight": 1,
        "background_style": "grey-50", "padding": "12px", "vertical_spacing": "2px",
        "elements": [
            {"tag": "markdown", "content": f"## <font color='{color}'>{v}</font>", "text_align": "center"},
            {"tag": "markdown", "content": f"<font color='grey'>{k}</font>",
             "text_align": "center", "text_size": "notation"},
        ],
    } for k, v in data.items()]
    return {"tag": "column_set", "flex_mode": "none", "horizontal_spacing": "12px", "columns": cols}


def _v2_links_block(data):
    cols = [{
        "tag": "column", "width": "weighted", "weight": 1,
        "elements": [{"tag": "markdown", "content": f"🔗 [{_esc(n)}]({_esc_url(u)})"}],
    } for n, u in data.items()]
    return {"tag": "column_set", "flex_mode": "flow" if len(cols) > 2 else "bisect",
            "horizontal_spacing": "12px", "columns": cols}


_FLEX_KEYS = ("summary", "metrics", "text", "tree", "table", "fields", "links")


def _render_flex_block(key, val, template):
    if key == "summary":
        return _v2_summary_block(val, template)
    if key == "metrics":
        return _v2_metrics_block(val or {}, template)
    if key == "text":
        return {"tag": "markdown", "content": val or ""}
    if key == "tree":
        # 树形图必须走 text 代码块，否则 ├─ 和 ──── 在非等宽字体下错位
        return {"tag": "markdown", "content": f"```text\n{val or ''}\n```"}
    if key == "table":
        return _build_table_element(val or {})
    if key == "fields":
        return _v2_fields(val or {})
    if key == "links":
        return _v2_links_block(val or {})
    raise ValueError(f"未知积木 {key!r}，支持：{', '.join(_FLEX_KEYS)}")


def build_flex_card_v2(title, card, template="blue", subtitle=None,
                       tag_text="通知", tag_color=None, icon_token="info_outlined", footer=None):
    """灵活卡（Card 2.0）：传一个**小字典**，键是积木类型，值是内容。

    字典保持插入顺序，按你写的顺序从上往下渲染。同一个键可以给 list 来放多块
    （只对 summary / text / tree 有意义；metrics/table/fields/links 给 list 无效）。

    card = {
        "summary": "一句话结论",              # 高亮块，底色/emoji 跟随 template
        "metrics": {"GPU": "8/8"},           # 指标卡，数字色跟随 template
        "text": "markdown 文本",             # 普通文本
        "tree": "├─ ...",                    # 树形图（自动套 text 代码块保对齐）
        "table": {"columns": [...], "rows": [...]},
        "fields": {"键": "值"},              # label-value 两列
        "links": {"文档": "https://..."},
    }

    示例（单人资源提醒）：
        build_flex_card_v2(
            'PFS 空间提醒 · 黄舒翮',
            {
                "summary": "你占用 **39.2 TB**，集群已用 92%",
                "tree": "/data\\n├─ team-a ─── 38 TB",
            },
            template="orange", subtitle="11-25 15:02 UTC",
            tag_text="需关注", tag_color="orange",
            footer="📊 数据源: df 15:02 UTC",
        )

    ⚠️ 这 7 种积木拼不出你要的样式时，别硬套——去读官方组件清单：
        lark-cli skills read lark-im/references/card/lark-im-card-style.md
        lark-cli skills read lark-im/references/card/components/<tag>.md
    """
    tag_color = tag_color or template
    els = []
    for key, val in (card or {}).items():
        # 同一积木放多块：只有 summary/text/tree 支持 list 展开
        items = val if isinstance(val, list) and key in ("summary", "text", "tree") else [val]
        for v in items:
            blk = _render_flex_block(key, v, template)
            if blk:
                els.append(blk)
    if footer:
        els.append(_v2_footnote(footer))
    return _v2_shell(title, subtitle, template, icon_token, tag_text, tag_color, els)
