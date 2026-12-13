---
name: feishu-bot-card
description: Use when sending a Feishu interactive card from a bot — alerts, progress boards, execution boards, task briefs, inspection results — or when a card renders blank. Separates webhook custom bots from app bots, whose card syntax and permissions differ enough to fail silently. Not for Feishu cloud docs.
---

# feishu-bot-card

## When to use

给飞书群发**交互卡片**（interactive card）。四类场景：**告警 / 进度看板 / 执行看板 / 任务简报 / 巡检**。

不是发云文档（→ lark-docs），不是 IM 机器人对话。

---

## 🔴 第一件事：分清两种机器人

| | webhook 自定义机器人 | app 应用机器人 |
|---|---|---|
| 端点 | `open.feishu.cn/open-apis/bot/v2/hook/<token>` | `open-apis/im/v1/messages`（需 tenant_access_token） |
| 鉴权 | 无（或签名校验） | `FEISHU_APP_ID` / `FEISHU_APP_SECRET` |
| 卡片回调 / 更新 / 流式 | ❌ | ✅ |
| 列表 / 表格 | ❌ | ✅ |
| **Card 2.0（指标卡/背景块/图标标签）** | ❌ | ✅ |
| 反引号 `code` / 正文字体颜色 | ❌ | ✅ |
| 换行 / 粗体 / 删除线 / 链接 | ✅ | ✅ |

**群里加的"自定义机器人"= webhook 型**，能力最弱。

### 决策树

```
有 app 凭证（~/.hermes/.env 的 FEISHU_APP_ID/SECRET）？
├─ 有 → 用 scripts/card_manager.py 的 *_v2 函数（Card 2.0）+ send_card()
└─ 无 → 只有群 webhook URL → 用 1.0 函数 + check-card.py 自查 + curl
```

---

## webhook 自定义机器人：语法支持实测（2026-09-02）

`{"tag":"markdown","content":"..."}` 元素里：

| 语法 | 写法 | 支持 |
|---|---|---|
| 换行 | `\n`（JSON 里字面量） | ✅ |
| 粗体 / 删除线 / 链接 / emoji | `**x**` / `~~x~~` / `[x](url)` | ✅ |
| 分隔线 | `{"tag":"hr"}` | ✅ |
| 反引号 / 正文字体颜色 | `` `code` `` / `<font>` | ❌ 原样显示 |
| 表格 / 列表 / 标题 | `\|`、`- `、`#` | ❌ |

视觉区分用 **粗体** 或 `【中文方括号】`。

---

## 四个场景卡：直接用 `scripts/card_manager.py`

2026-11-25 从 `~/.hermes/skills/ops/feishu-bot-card/` 搬入并升级。**发卡片优先用这套，不要手搓 JSON。**

### 版本选择

| | 1.0 函数（无 `_v2`） | 2.0 函数（`_v2`） |
|---|---|---|
| 能力 | div / fields / hr / note | 指标卡、背景块、表格、header 图标与标签 |
| 客户端 | 全兼容 | 需 ≥ 7.20（渲染不出来时回退 1.0） |
| webhook 机器人 | ✅ | ❌ |

**签名兼容性**：`execution` / `summary` 两版签名一致，可直接换函数名。
`progress` 的前 5 位参数两版一致（`title, steps, meta, template, table_data`），
但 v2 多出 `subtitle / tag_text / tag_color`，回退时要删掉这三个。

### 四个场景

| 场景 | 函数 | header | 结构 |
|---|---|---|---|
| 进度看板 | `build_progress_card_v2` | 状态自动推导 + `todo_colorful` | 单一焦点（百分比）+ 单块 Checklist + `div.fields` |
| 执行看板 | `build_execution_card_v2` | `turquoise` + `wiki-bitable_colorful` | 阶段描述 + 指标卡 + 对比表格 |
| 任务简报 | `build_summary_card_v2` | `green`（失败传 `red`）+ `done_outlined` | 结论高亮块 + 详情 + 链接 |
| **灵活卡** | `build_flex_card_v2` | 可指定 | 按 `blocks` 顺序拼装（见下） |

```python
build_progress_card_v2(title, steps, meta=None, template=None, table_data=None,
                       subtitle=None, tag_text=None, tag_color=None)
# steps = [{"name": "步骤名", "status": "done|running|waiting|failed"}, ...]
# template / tag_* 留空时由步骤状态推导：有 failed→红「失败」，全 done→绿「已完成」，否则蓝「进行中」
# 未知 status 一律按 waiting 处理，不会抛异常

build_execution_card_v2(title, stage_info, metrics=None, table_data=None,
                        template="turquoise", subtitle=None,
                        tag_text="执行中", tag_color=None)
# metrics = {"指标名": "值"} → 自动排成指标卡，数字颜色跟随 header

build_summary_card_v2(title, summary, details=None, table_data=None, links=None,
                      template="green", subtitle=None,
                      tag_text="已闭环", tag_color=None)
# summary 不要自带 ** 粗体，函数不额外包（两版一致）
# links 必须是可访问的真实链接，没有就省略，不要填占位 URL
```

### 第四个场景：灵活卡（小字典拼装）

三个固定场景覆盖不了的诉求，用 `build_flex_card_v2` 传一个**字典**，按插入顺序从上往下渲染：

```python
build_flex_card_v2(title, card, template="blue", subtitle=None,
                   tag_text="通知", tag_color=None,
                   icon_token="info_outlined", footer=None)
```

| 字典键 | 值 | 渲染成 |
|---|---|---|
| `summary` | 字符串 | 高亮结论块，底色/emoji 跟随 template |
| `metrics` | `{名: 值}` | 指标卡，数字色跟随 template |
| `text` | markdown | 普通文本 |
| `tree` | 树形字符串 | **自动套 `text` 代码块**保对齐 |
| `table` | `{columns, rows}` | 表格，空 rows 自动跳过 |
| `fields` | `{键: 值}` | label-value 两列 |
| `links` | `{名: url}` | 链接，>2 个自动换行 |

`summary` / `text` / `tree` 的值可以给 list 放多块，其余键给 list 无效。

```python
build_flex_card_v2(
    '存储空间提醒 · 示例用户',
    {
        "summary": "你占用 **39.2 TB**，集群已用 92%，剩 13T",
        "tree": "/data\n├─ team-a ─── 38 TB\n│  ├─ checkpoints ───── 9.4 TB\n└─ shared ── 1.2 TB",
    },
    template="orange", subtitle="11-25 15:02 UTC",
    tag_text="需关注", tag_color="orange",
    footer="📊 数据源: df 15:02 UTC",
)
```

🔴 树形图只能用 `tree` 键 —— 纯 markdown 的 `├─`/`────` 在非等宽字体下会错位。

### 场景字典：先查这张表

| 诉求关键词 | 用哪个 |
|---|---|
| 进度、到哪一步、卡住、清单 | `build_progress_card_v2` |
| 指标、对比、诊断、前后变化 | `build_execution_card_v2` |
| 完成、结论、收官、验收 | `build_summary_card_v2` |
| 资源提醒、公告、树形明细、其它 | `build_flex_card_v2` |
| 以上都拼不出 | 下一步：查官方组件清单 |

### 七种积木拼不出来怎么办

**别硬套，直接查官方组件清单**：

```bash
lark-cli skills read lark-im/references/card/lark-im-card-style.md   # 6 类意图 → 组件组合
lark-cli skills read lark-im/references/card/components/<tag>.md     # 单个组件字段
lark-cli skills list                                                  # 官方 skill 全清单
```

`lark-cli skills read` 读的是**内嵌在 CLI 二进制里的官方内容**，不需要把 skill 装到磁盘——
官方 skill 没装也能用。

需要落到磁盘时（可选）：

```bash
npx skills add larksuite/cli -g -y
```

装完出现在 `~/.claude/skills/lark-*`，本文档里的路径引用即可直接 Read。

### `table_data` 结构

```python
table_data = {
    "columns": [
        {"name": "item",   "display_name": "检查项", "data_type": "text"},
        {"name": "before", "display_name": "重启前", "data_type": "text"},
        {"name": "after",  "display_name": "重启后", "data_type": "text"},
    ],
    "rows": [
        {"item": "nvidia-smi 卡数", "before": "7", "after": "8"},
    ],
}
```

- `rows` 是**对象数组**，键名必须与 `columns[].name` 对应（不是二维数组）
- `rows` 为空时表格整块跳过，不会报错
- `data_type` 可选 `text` / `lark_md` / `number` / `options` / `persons` / `date`
- 字段全集见 `lark-im/references/card/components/table.md`

### `chat_id` 从哪来

```bash
lark-cli im +chat-search --query "<群名>"      # 解析出 oc_xxx
```
也可读 `~/.hermes/.env` 的 `FEISHU_HOME_CHANNEL`（值就是 `oc_` 开头的群 ID，可当测试群）。

### 完整示例

```python
import sys
sys.path.insert(0, '<skill-dir>/scripts')  # 本 skill 所在目录
from card_manager import (build_progress_card_v2, build_summary_card_v2,
                          send_card, patch_card)

chat_id = "oc_xxx"   # 见上节

# 1) 进度卡：进行中
card = build_progress_card_v2(
    '5090 节点故障处置',
    [{'name': 'cordon 节点', 'status': 'done'},
     {'name': '抓现场', 'status': 'running'}],
    {'节点': 'node-1'},
    subtitle='stream5090 · 11-25 15:50 UTC',
)
mid = send_card(chat_id, card)

# 2) 过程更新：原地 patch（不触发提醒）
card['body']['elements'][1]['content'] = "✅ **cordon 节点**\n✅ **抓现场**\n🔄 **重启节点**"
patch_card(mid, card)

# 3) 收尾：必须另发新消息（patch 不提醒）
send_card(chat_id, build_summary_card_v2(
    '节点恢复简报', '节点已恢复，8/8 GPU 全部识别，无需报障。',
    details='**根因**　GPU 固件 GSP 挂死，OS 重启后恢复。',
))
```

### 发到话题（thread）

`send_card` 只发到群主流。进话题用现成的封装：

```bash
python3 ~/.claude/skills/lark-topic/send.py "<话题名>" --card /tmp/card.json
```
底层是 `lark-cli im +messages-reply --message-id <话题根 om_> --reply-in-thread`（用 `+messages-send` 会新开话题）。

### P0–P7 怎么被满足

详细裁判基准见 `lark-im/references/card/lark-im-card-style.md`。三场景卡内置了其中四条：

| 原则 | 落地方式 |
|---|---|
| P1 唯一焦点 | 进度看板 = 百分比大数字；简报 = 结论高亮块 |
| P2 分组 | 焦点块 / 清单 / 字段 / 表格各成容器，**不用 hr 平铺** |
| P3 复杂度 | 视觉块 2–5 个，主色系 ≤3 |
| P6 语义一致 | 状态自动推导：blue=进行中、green=完成、red=失败 |

P4（对比）/ P5（对齐）/ P7（健壮）只做了基础处理，未逐条优化。

### 实测限制（2026-11-25 本租户）

| 字段 | 结果 |
|---|---|
| `column.corner_radius` | 🔴 报 `200621`，不要用 |
| `column_set.background_style` | 🔴 报错，不要用 |
| `markdown.lines` | 🔴 报 `200621`（**只有 `div` 有 `lines`**，markdown 没有） |
| `column.background_style` / `padding` / `vertical_spacing` | ✅ |
| `header.icon` / `text_tag_list` / `markdown.text_size` / `table` | ✅ |

> 官方 `lark-im-card-style.md` 的指标卡示例在 `column` 上写了 `corner_radius`，
> 照抄会撞 200621，**以本表为准**。

### 🔴 排查陷阱：API 的 `body.content` 不是实际渲染

`GET /open-apis/im/v1/messages/<id>` 对 2.0 卡和 table 会返回
`请升级至最新版本客户端，以查看内容`。**这是给旧客户端准备的替身文本，不代表用户看到的画面。**
判断渲染只能让真人看群消息。发送返回 `ok:true` 即已投递。

### patch 铁律

🔴 **patch 不触发飞书提醒**：过程用 `patch_card` 免刷屏；**完成 / 失败必须另外 `send_card` 一条新消息**。
进度卡与收尾简报用不同标题（`进度看板` vs `任务简报`），否则聊天里出现两条同名消息，用户分不清过程与结论。

### 凭证

`get_tenant_token()` 的优先级：**环境变量优先**（`FEISHU_APP_ID` / `FEISHU_APP_SECRET`），`~/.hermes/.env` 兜底。
⚠️ id 与 secret 必须来自同一个 app——只有 id 没 secret 时会拼出错配凭证，报认证失败但排查方向全错。
token 缓存 2 小时（提前 5 分钟刷新）。
消息署名是「白泽」，不是调用者本人。

---

## app 应用机器人（能力全）

1. 创建企业自建应用，拿 `app_id` / `app_secret`
2. 换 `tenant_access_token`（`open-apis/auth/v3/tenant_access_token/internal`）
3. 发 `open-apis/im/v1/messages?receive_id_type=chat_id`，body 带 `msg_type:interactive` + `content`
4. 卡片可用 Card 2.0

`scripts/card_manager.py` 已封装以上全部。

## 发送（webhook，无 app 凭证时）

```bash
curl -s -X POST "https://open.feishu.cn/open-apis/bot/v2/hook/<TOKEN>" \
  -H "Content-Type: application/json" \
  --data-raw '{"msg_type":"interactive","card":{...}}'
# 成功返回 {"code":0,"msg":"success"}
```

发文本：`{"msg_type":"text","content":{"text":"..."}}`。

**经中转的告警 webhook**：告警平台常把消息先发给自建 adapter（Grafana → adapter → 飞书），此时 webhook URL 指向 adapter，而不是直连飞书。debug 时先确认中转层，再看卡片本身。

---

## 🔴 排查：卡片发出去了但显示乱

1. **返回 success ≠ 渲染正确** —— 飞书对不支持的语法静默忽略，照样返回 `code:0`。必须真人看群。
2. **反引号/颜色没渲染** —— webhook 型不支持，换粗体/方括号。
3. **换行没生效** —— 检查 JSON 里是不是字面 `\n`。
4. **别在群里反复发测试** —— 用独立测试群，改完一次性发一条。
5. **`check-card.py` 只适用 1.0 卡**：
   ```bash
   python3 scripts/check-card.py /tmp/card.json
   ```
   2.0 卡（含 `schema: 2.0`）它会误判假通过，别用。

## 相关

- 飞书云文档 → lark-docs
- 卡片设计规范 → `lark-im/references/card/lark-im-card-style.md`
- 告警卡片实践 → grafana-feishu-adapter（baidu-ops，Go，`BuildCard` in feishu.go）
- 记忆：[[larkcc-feishu-bot]]、[[grafana-feishu-adapter-v3]]
