# 官方门户首页信息监控系统开发规划文档

版本：v0.1  
项目阶段：MVP 开发规划  
运行环境：Ubuntu 服务器  
目标用户：公司内部管理员 / 信息监控人员  
核心目标：对官方门户首页进行注册、分块、人工标注、定时监控，并维护本地消息列表。

---

# 1. 项目概述

## 1.1 项目定位

本项目是一个面向公司内部使用的官方门户首页信息监控系统。

系统用于批量注册官方门户网站首页，通过浏览器自动访问页面、截图、页面分块，并由管理员在可视化界面中对页面块进行优先级标注。之后系统会按照已确认的页面块配置，定时访问这些门户首页，提取各优先级信息块中的可见消息，并在本地维护消息列表、历史快照、变化状态和失败记录。

第一版系统不追求全自动理解页面语义，而是采用：

> 系统自动分块 + 管理员人工标注 + 自动监控消息变化

的方式建立稳定、可控、可复用的信息监控框架。

---

## 1.2 项目长期方向

第一版是公司内部工具，但架构设计需要保留后续扩展能力，使其逐步演进为一个通用的官方信息监控框架。

后续可扩展方向包括：

- 栏目页监控
- 详情页正文抓取
- 多语言标题翻译
- AI 摘要
- P1/P2 新增消息机器人提醒
- 多用户权限
- Excel/CSV 导出
- 按国家、行业、机构类型筛选
- 代理/VPN 支持
- 大规模门户批量监控
- 页面改版后的半自动恢复

---

## 1.3 第一版核心目标

第一版 MVP 的核心目标是：

1. 支持导入约 20 个官方门户首页 URL。
2. 支持自动访问门户首页并截图。
3. 支持将首页自动切分为多个视觉 block。
4. 支持管理员把 block 拖入 P1/P2/P3/Ignore 四个等级框。
5. 支持保存页面 profile 和完整证据包。
6. 支持手动检查和每日固定时间自动检查。
7. 支持从已标注的 block 中提取标题、链接或可见文字。
8. 支持本地消息列表查看。
9. 支持识别新增、消失、标题变化。
10. 支持失败记录、运行日志、失败截图和错误日志。

---

# 2. 已确认的产品边界

## 2.1 使用场景

| 项目 | 决策 |
|---|---|
| 使用对象 | 公司内部 |
| 系统性质 | 信息监控工具 |
| 长期方向 | 可复用的信息监控框架 |
| 第一版规模 | 约 20 个网站 |
| 第一版重点地区 | 中国、欧盟、东南亚 |
| 第一版重点行业 | 机械设备、标准认证 |
| 第一版输出 | 本地消息列表 |
| 后续输出 | P1/P2 新增消息机器人提醒 |

---

## 2.2 第一版监控范围

| 项目 | 决策 |
|---|---|
| 页面范围 | 严格只监控门户首页 |
| 同一官网多页面 | 第一版不允许 |
| 栏目页监控 | 后续扩展 |
| 详情页正文抓取 | 第一版不做 |
| 多语言处理 | 第一版不关心 |
| 自动摘要 | 第一版不做 |
| 自动翻译 | 第一版不做 |
| 机器人提醒 | 第一版不发送，但预留字段 |

---

## 2.3 第一版质量策略

第一版优先级：

1. 尽快跑通完整流程。
2. 保证监控消息列表稳定性。
3. 分块算法先做到可用，不追求完美。
4. 标注页面先做核心拖拽交互，不做复杂编辑。
5. 对失败情况做完整记录，不强行绕过复杂网站问题。

---

# 3. 系统整体流程

## 3.1 完整业务流程

%%%text
导入门户首页 URL
    ↓
门户管理页查看待注册网站
    ↓
批量访问首页
    ↓
保存截图、HTML、分块 JSON
    ↓
进入标注页面
    ↓
管理员拖动 block 到 P1/P2/P3/Ignore
    ↓
进入注册确认页
    ↓
确认并保存 portal profile
    ↓
门户状态变为 active
    ↓
手动检查或每日自动检查
    ↓
按 profile 定位 block
    ↓
提取 block 内消息
    ↓
和上一次快照对比
    ↓
生成新增、持续存在、消失、标题变化状态
    ↓
本地 Web 后台查看消息列表、失败记录、运行日志
%%%

---

## 3.2 第一版核心用户路径

### 路径 A：首次导入和注册门户

1. 管理员进入门户管理页。
2. 上传 Excel 或手动添加 URL。
3. 系统生成门户列表。
4. 管理员点击“批量注册”或单个网站“注册”。
5. 系统访问网站首页，保存截图和 HTML。
6. 系统自动分块。
7. 管理员进入标注页面。
8. 管理员将 block 拖入 P1/P2/P3/Ignore。
9. 管理员点击保存，进入确认页。
10. 管理员确认后，系统保存 profile。
11. 门户状态变为 active。

---

### 路径 B：日常监控

1. 系统每天固定时间自动运行监控任务。
2. 系统按 active 门户逐个访问首页。
3. 每个网站失败时重试 1 次。
4. 每个网站之间设置访问间隔。
5. 系统保存本次截图、HTML 和消息快照。
6. 系统提取 P1/P2/P3 block 中的消息。
7. 系统和上一次快照进行 diff。
8. 系统保存新增、消失、标题变化等状态。
9. 管理员在本地 Web 后台查看消息列表。

---

### 路径 C：失败处理

1. 某网站访问失败。
2. 系统记录失败阶段、失败原因、错误日志。
3. 如果能截图，则保存失败截图。
4. 系统重试 1 次。
5. 若仍失败，则记录本次任务失败。
6. 连续失败多次后，该门户标记为异常。
7. 管理员在失败记录页查看并决定是否重新注册或暂停。

---

# 4. 用户角色

## 4.1 管理员

第一版只有一个角色：管理员。

管理员可以：

- 导入门户 URL
- 手动添加门户
- 触发页面注册
- 重新截图
- 重新分块
- 拖拽标注 block 等级
- 确认 profile
- 手动触发监控
- 查看消息列表
- 查看失败记录
- 查看运行日志

第一版不做登录和权限系统。

---

# 5. 核心概念定义

## 5.1 Portal

Portal 指一个被监控的官方门户首页。

第一版中，一个官网只允许注册一个首页 URL。

示例：

%%%text
https://www.gov.cn/
https://eur-lex.europa.eu/
https://asean.org/
%%%

---

## 5.2 Snapshot

Snapshot 指某次访问门户页面后保存的一组证据和结果。

包括：

- 页面截图
- HTML
- block JSON
- 消息列表
- 抓取时间
- 成功或失败状态
- 错误日志

---

## 5.3 Block

Block 指门户首页上的一个视觉页面块。

Block 不等于单个 HTML 元素，而是一个视觉上相对独立、后续可以作为监控区域的页面栏目。

示例：

- 首页横幅
- 最新新闻
- 通知公告
- 标准发布
- 快速入口
- 侧边栏
- 页脚

---

## 5.4 Priority

Block 的监控优先级。

第一版固定为四类：

| 等级 | 含义 | 是否监控 |
|---|---|---|
| P1 | 核心信息源 | 是 |
| P2 | 重要展示源 | 是 |
| P3 | 辅助信息源 | 是 |
| Ignore | 不监控 | 否 |

---

## 5.5 Profile

Profile 是一个门户首页经过人工确认后的页面地图。

Profile 记录：

- 门户 URL
- 注册截图
- block 列表
- 每个 block 的位置
- 每个 block 的优先级
- 每个 block 是否监控
- 每个 block 的 DOM 候选定位信息
- 证据包路径

Profile 是后续监控的基础。

---

## 5.6 Item

Item 指从某个 block 中提取到的一条消息。

Item 可以有链接，也可以没有链接。

示例：

- 新闻标题 + 链接
- 公告标题 + 链接
- 横幅文字 + 链接
- 无链接的紧急提示文字

---

# 6. 功能模块规划

## 6.1 门户管理模块

### 功能目标

管理所有待注册、已注册、已激活、失败、异常的门户网站。

### 页面字段

| 字段 | 说明 |
|---|---|
| 门户名称 | 手动填写或从 Excel 导入 |
| URL | 首页 URL |
| 国家/地区 | 可选字段 |
| 备注 | 可选字段 |
| 启用状态 | enabled / disabled |
| 注册状态 | pending / captured / annotated / active / failed |
| 最近检查时间 | 最近一次监控任务时间 |
| 最近检查结果 | success / failed |
| 连续失败次数 | 整数 |
| 操作 | 注册、标注、检查、查看消息、查看失败 |

### 操作

- 上传 Excel 导入
- 手动添加 URL
- 编辑门户名称和备注
- 启用 / 停用
- 触发注册
- 进入标注
- 立即检查
- 查看消息
- 查看失败记录

---

## 6.2 页面注册模块

### 功能目标

对一个门户首页进行首次访问、截图、保存 HTML、生成 block。

### 输入

- portal_id
- url

### 输出

- screenshot_path
- html_path
- raw_blocks_json_path
- capture_status
- error_log

### 注册流程

%%%text
获取 portal
    ↓
Playwright 打开 URL
    ↓
处理常见 Cookie 弹窗
    ↓
等待页面加载
    ↓
保存截图
    ↓
保存 HTML
    ↓
采集 DOM 元素 bounding box
    ↓
运行分块算法
    ↓
保存 block JSON
    ↓
门户状态更新为 captured
%%%

### 必须支持

- 重新截图
- 重新分块
- 失败记录
- 失败截图
- 错误日志

---

## 6.3 自动分块模块

### 功能目标

将页面截图和 DOM 结构转化为可供管理员标注的视觉 block。

### 第一版分块原则

1. 尽量一个视觉栏目一个 block。
2. 不切得过细。
3. 不把每个链接单独切成 block。
4. 导航、页脚可以被识别为 block，但可由管理员拖入 Ignore。
5. 优先保证 block 边框和截图位置一致。
6. 第一版不做人工合并、拆分、手动画框。

### 分块输入

- 页面 HTML
- 页面截图尺寸
- viewport 尺寸
- DOM 可见元素列表
- 每个元素的 bounding box
- 元素文本
- 元素 tag
- 元素 class/id
- 元素 role
- 元素链接数量

### 分块输出

%%%json
{
  "portal_id": "example_gov",
  "snapshot_id": "snapshot_001",
  "blocks": [
    {
      "block_id": "B01",
      "bbox": {
        "x": 0,
        "y": 0,
        "width": 1440,
        "height": 120
      },
      "auto_label": "header_or_navigation",
      "dom_candidates": ["header", "nav"],
      "monitorability_score": 0.1,
      "confidence": 0.82
    }
  ]
}
%%%

### 分块算法第一版策略

第一版采用 DOM + bounding box 的规则式分块。

基本步骤：

1. 获取所有可见元素。
2. 过滤不可见、过小、透明、display none 的元素。
3. 优先选择语义容器：
   - header
   - nav
   - main
   - section
   - article
   - aside
   - footer
   - role=banner
   - role=navigation
   - role=main
   - role=complementary
4. 对候选容器计算：
   - 面积
   - 链接数量
   - 文本长度
   - 日期样式文本数量
   - 子元素数量
   - 是否包含列表结构
5. 过滤过大且缺乏语义的容器。
6. 合并相邻、重叠、同级的视觉块。
7. 为 block 生成 B01/B02/B03 编号。
8. 保存 block bbox 和 DOM 候选信息。

---

## 6.4 标注模块

### 功能目标

让管理员在可视化页面中快速完成 block 优先级分配。

### 页面布局

%%%text
┌──────────────────────────────────────────────┬──────────────────────┐
│ 门户首页截图                                  │ P1 核心信息           │
│                                              │ [拖入 block]          │
│ [B01] 顶部导航                                ├──────────────────────┤
│ [B02] 首页横幅                                │ P2 重要展示           │
│ [B03] 新闻栏目                                │ [拖入 block]          │
│ [B04] 标准发布                                ├──────────────────────┤
│ [B05] 侧边栏                                  │ P3 辅助信息           │
│                                              │ [拖入 block]          │
│                                              ├──────────────────────┤
│                                              │ Ignore 不监控         │
│                                              │ [拖入 block]          │
└──────────────────────────────────────────────┴──────────────────────┘
%%%

### 第一版交互

- 截图上显示 block 边框。
- 每个 block 显示编号，例如 B01。
- block 可以从截图上拖到右侧等级框。
- block 可以从一个等级框重新拖到另一个等级框。
- P1/P2/P3 默认开启监控。
- Ignore 默认不监控。
- 支持重新截图。
- 支持重新分块。
- 支持保存标注并进入确认页。

### 第一版不做

- 不做 block 合并。
- 不做 block 拆分。
- 不做手动画框。
- 不做预提取消息预览。
- 不强制给 block 命名。

---

## 6.5 注册确认模块

### 功能目标

防止误保存，让管理员在激活监控前确认标注结果。

### 确认页显示内容

| 字段 | 说明 |
|---|---|
| 门户名称 | 当前门户 |
| URL | 首页 URL |
| 截图时间 | 注册截图时间 |
| 总 block 数 | 自动分块数量 |
| P1 数量 | P1 block 数 |
| P2 数量 | P2 block 数 |
| P3 数量 | P3 block 数 |
| Ignore 数量 | 不监控 block 数 |
| 是否激活监控 | 确认后 active |

### 操作

- 确认激活
- 返回修改
- 放弃本次标注

---

## 6.6 Profile 管理模块

### 功能目标

保存人工确认后的监控配置。

### Profile 内容

%%%json
{
  "portal_id": "example_gov",
  "url": "https://www.example.gov/",
  "registered_at": "2026-06-23T09:00:00+08:00",
  "screenshot_path": "evidence/example_gov/register/full.png",
  "html_path": "evidence/example_gov/register/page.html",
  "blocks": [
    {
      "block_id": "B03",
      "priority": "P1",
      "monitor_enabled": true,
      "bbox": {
        "x": 120,
        "y": 520,
        "width": 760,
        "height": 360
      },
      "dom_candidates": [
        "section.news",
        "div.latest-news"
      ],
      "admin_label": null,
      "auto_label": "possible_news_list"
    }
  ]
}
%%%

---

## 6.7 监控模块

### 功能目标

基于 active profile 定时访问门户首页，并提取 P1/P2/P3 block 中的消息。

### 监控方式

| 项目 | 决策 |
|---|---|
| 手动检查 | 支持 |
| 自动检查 | 每天固定时间 |
| 每次任务 | 一次性跑完约 20 个网站 |
| 网站间隔 | 需要 |
| 失败重试 | 1 次 |
| 失败处理 | 记录失败原因、时间、截图、错误日志 |
| 页面结构变化 | 第一版标记失败，等待重新注册 |
| 历史保留 | 每站最近 20 次证据包 |

### 监控流程

%%%text
读取 active portals
    ↓
创建 run 记录
    ↓
逐个门户执行 monitor
    ↓
Playwright 打开首页
    ↓
处理 Cookie 弹窗
    ↓
保存截图和 HTML
    ↓
按 profile 定位 block
    ↓
提取 block 内消息
    ↓
保存 snapshot
    ↓
和上一次 snapshot 对比
    ↓
生成 item_events
    ↓
更新 run 统计
%%%

---

## 6.8 消息抽取模块

### 功能目标

从已标注的 P1/P2/P3 block 中提取可见消息。

### 第一版抽取对象

- a 标签文本和 href
- block 内可见文本
- 无链接但有文本的消息

### 第一版保存字段

| 字段 | 说明 |
|---|---|
| title | 标题或可见文本 |
| url | 链接，可为空 |
| portal_id | 所属门户 |
| block_id | 所属 block |
| priority | P1/P2/P3 |
| captured_at | 本次抓取时间 |
| first_seen_at | 首次发现时间 |
| status | 当前状态 |

### 无链接消息处理

如果 block 内存在无链接但有意义的文本，系统也保存。

无链接 item 的 key 可以使用：

%%%text
portal_id + block_id + normalized_text
%%%

有链接 item 的 key 使用：

%%%text
portal_id + block_id + normalized_title + normalized_url
%%%

### 第一版不做

- 不进入详情页。
- 不提取正文。
- 不做摘要。
- 不做翻译。
- 不做复杂时间解析。
- 不做强 URL 规范化。

---

## 6.9 Diff 模块

### 功能目标

比较本次 snapshot 和上一次 snapshot，判断消息变化。

### 第一版变化类型

| 状态 | 定义 |
|---|---|
| new | 上一次没有出现，这一次出现 |
| existing | 上一次出现，这一次也出现 |
| disappeared | 上一次出现，这一次没有出现 |
| title_changed | URL 相同但标题发生变化 |

### 新增定义

第一版采用：

> 上一次没有出现，这一次出现。

这意味着系统关注的是首页当前展示变化，而不是全历史唯一消息库。

### 去重规则

第一版采用：

%%%text
title + url 完全相同
%%%

如果 url 为空，则使用：

%%%text
title + block_id
%%%

### 标题变化规则

当 URL 相同但标题不同，记录为 title_changed。

如果 URL 为空，第一版不尝试判断标题变化，只按文本是否出现处理。

---

## 6.10 消息列表模块

### 功能目标

在本地 Web 后台查看监控结果。

### 页面要求

默认显示最新一次监控结果，并支持切换历史快照。

### 筛选项

- 按门户筛选
- 按优先级筛选
- 按状态筛选
- 按时间筛选

### 展示字段

| 字段 | 说明 |
|---|---|
| 状态 | new / existing / disappeared / title_changed |
| 优先级 | P1/P2/P3 |
| 门户 | 门户名称 |
| block | block_id |
| 标题 | title |
| URL | url |
| 抓取时间 | captured_at |
| 首次发现 | first_seen_at |

### 分组展示

默认按优先级分组：

1. P1 核心信息
2. P2 重要展示
3. P3 辅助信息

---

## 6.11 失败记录模块

### 功能目标

记录和展示访问、截图、分块、抽取、diff 过程中的失败。

### 失败字段

| 字段 | 说明 |
|---|---|
| portal_id | 所属门户 |
| run_id | 所属任务 |
| failed_at | 失败时间 |
| stage | 失败阶段 |
| error_type | 错误类型 |
| error_message | 错误信息 |
| screenshot_path | 失败截图 |
| html_path | 失败 HTML，如有 |
| log_path | 错误日志路径 |
| retry_count | 已重试次数 |
| resolved | 是否已处理 |

### 失败阶段

- capture
- cookie_handling
- screenshot
- block_detection
- annotation
- monitoring
- block_location
- item_extraction
- diff
- storage

---

## 6.12 运行日志模块

### 功能目标

记录每次监控任务的整体运行情况。

### 展示字段

| 字段 | 说明 |
|---|---|
| run_id | 任务 ID |
| started_at | 开始时间 |
| finished_at | 结束时间 |
| total_portals | 总网站数 |
| success_count | 成功数量 |
| failed_count | 失败数量 |
| new_count | 新增消息数 |
| disappeared_count | 消失消息数 |
| title_changed_count | 标题变化数 |
| duration_seconds | 总耗时 |

---

# 7. 数据库设计

第一版使用 SQLite。

后续如规模扩大，可迁移到 PostgreSQL。

---

## 7.1 portals 表

保存门户网站基础信息。

%%%sql
CREATE TABLE portals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    portal_key TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    region TEXT,
    notes TEXT,
    enabled BOOLEAN DEFAULT 1,
    status TEXT DEFAULT 'pending',
    last_registered_at TEXT,
    last_checked_at TEXT,
    last_check_status TEXT,
    consecutive_failures INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
%%%

### status 枚举

| 状态 | 含义 |
|---|---|
| pending | 已导入，未注册 |
| captured | 已截图和分块，待标注 |
| annotated | 已标注，未激活 |
| active | 已激活，可监控 |
| failed | 注册或监控失败 |
| disabled | 已停用 |

---

## 7.2 registration_snapshots 表

保存注册阶段证据包。

%%%sql
CREATE TABLE registration_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    portal_id INTEGER NOT NULL,
    captured_at TEXT NOT NULL,
    screenshot_path TEXT,
    html_path TEXT,
    raw_blocks_path TEXT,
    status TEXT NOT NULL,
    error_message TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (portal_id) REFERENCES portals(id)
);
%%%

---

## 7.3 blocks 表

保存已确认的页面 block。

%%%sql
CREATE TABLE blocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    portal_id INTEGER NOT NULL,
    block_key TEXT NOT NULL,
    admin_label TEXT,
    auto_label TEXT,
    priority TEXT NOT NULL,
    monitor_enabled BOOLEAN DEFAULT 1,
    bbox_x REAL NOT NULL,
    bbox_y REAL NOT NULL,
    bbox_width REAL NOT NULL,
    bbox_height REAL NOT NULL,
    dom_candidates_json TEXT,
    monitorability_score REAL,
    confidence REAL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(portal_id, block_key),
    FOREIGN KEY (portal_id) REFERENCES portals(id)
);
%%%

### priority 枚举

- P1
- P2
- P3
- Ignore

---

## 7.4 profiles 表

保存门户当前激活 profile。

%%%sql
CREATE TABLE profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    portal_id INTEGER NOT NULL,
    profile_version INTEGER NOT NULL DEFAULT 1,
    profile_json_path TEXT NOT NULL,
    activated_at TEXT NOT NULL,
    is_active BOOLEAN DEFAULT 1,
    created_at TEXT NOT NULL,
    FOREIGN KEY (portal_id) REFERENCES portals(id)
);
%%%

---

## 7.5 runs 表

保存每次监控任务。

%%%sql
CREATE TABLE runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_type TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    total_portals INTEGER DEFAULT 0,
    success_count INTEGER DEFAULT 0,
    failed_count INTEGER DEFAULT 0,
    new_count INTEGER DEFAULT 0,
    disappeared_count INTEGER DEFAULT 0,
    title_changed_count INTEGER DEFAULT 0,
    duration_seconds REAL,
    created_at TEXT NOT NULL
);
%%%

### run_type

- manual
- scheduled

### status

- running
- success
- partial_failed
- failed

---

## 7.6 page_snapshots 表

保存监控阶段每次门户页面快照。

%%%sql
CREATE TABLE page_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    portal_id INTEGER NOT NULL,
    captured_at TEXT NOT NULL,
    screenshot_path TEXT,
    html_path TEXT,
    items_json_path TEXT,
    status TEXT NOT NULL,
    error_message TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES runs(id),
    FOREIGN KEY (portal_id) REFERENCES portals(id)
);
%%%

---

## 7.7 items 表

保存消息当前和历史信息。

%%%sql
CREATE TABLE items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_key TEXT NOT NULL,
    portal_id INTEGER NOT NULL,
    block_id INTEGER NOT NULL,
    priority TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    current_status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(item_key),
    FOREIGN KEY (portal_id) REFERENCES portals(id),
    FOREIGN KEY (block_id) REFERENCES blocks(id)
);
%%%

---

## 7.8 snapshot_items 表

保存某次 snapshot 中出现的 item。

%%%sql
CREATE TABLE snapshot_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_id INTEGER NOT NULL,
    item_id INTEGER,
    portal_id INTEGER NOT NULL,
    block_id INTEGER NOT NULL,
    priority TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT,
    position INTEGER,
    raw_text TEXT,
    item_key TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (snapshot_id) REFERENCES page_snapshots(id),
    FOREIGN KEY (item_id) REFERENCES items(id),
    FOREIGN KEY (portal_id) REFERENCES portals(id),
    FOREIGN KEY (block_id) REFERENCES blocks(id)
);
%%%

---

## 7.9 item_events 表

保存每次变化事件。

%%%sql
CREATE TABLE item_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    snapshot_id INTEGER NOT NULL,
    item_id INTEGER,
    portal_id INTEGER NOT NULL,
    block_id INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    old_title TEXT,
    new_title TEXT,
    old_url TEXT,
    new_url TEXT,
    created_at TEXT NOT NULL,
    notified_at TEXT,
    notification_status TEXT,
    FOREIGN KEY (run_id) REFERENCES runs(id),
    FOREIGN KEY (snapshot_id) REFERENCES page_snapshots(id),
    FOREIGN KEY (item_id) REFERENCES items(id),
    FOREIGN KEY (portal_id) REFERENCES portals(id),
    FOREIGN KEY (block_id) REFERENCES blocks(id)
);
%%%

### event_type

- new
- existing
- disappeared
- title_changed

### 机器人提醒预留字段

- notified_at
- notification_status

第一版不发送机器人提醒，但保留字段。

---

## 7.10 failures 表

保存失败记录。

%%%sql
CREATE TABLE failures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER,
    portal_id INTEGER NOT NULL,
    failed_at TEXT NOT NULL,
    stage TEXT NOT NULL,
    error_type TEXT,
    error_message TEXT,
    screenshot_path TEXT,
    html_path TEXT,
    log_path TEXT,
    retry_count INTEGER DEFAULT 0,
    resolved BOOLEAN DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES runs(id),
    FOREIGN KEY (portal_id) REFERENCES portals(id)
);
%%%

---

# 8. 文件存储结构

第一版采用 SQLite + 本地文件证据包。

推荐目录结构：

%%%text
portal-monitor/
  data/
    portal_monitor.sqlite

    evidence/
      portals/
        {portal_key}/
          registration/
            {timestamp}/
              screenshot.png
              page.html
              raw_blocks.json
              profile.json

          monitoring/
            {timestamp}/
              screenshot.png
              page.html
              items.json
              error.log

    logs/
      app.log
      scheduler.log
      monitor.log

    imports/
      portals.xlsx
%%%

---

## 8.1 历史保留策略

每个门户保留最近 20 次 monitoring 证据包。

保留对象：

- screenshot.png
- page.html
- items.json
- error.log

注册阶段 evidence 默认不清理。

---

# 9. 后端 API 设计

后端使用 FastAPI。

---

## 9.1 Portal API

### 获取门户列表

%%%http
GET /api/portals
%%%

返回：

%%%json
{
  "items": [
    {
      "id": 1,
      "name": "中国政府门户",
      "url": "https://www.gov.cn/",
      "status": "active",
      "last_checked_at": "2026-06-23T09:00:00+08:00",
      "last_check_status": "success",
      "consecutive_failures": 0
    }
  ]
}
%%%

---

### 手动添加门户

%%%http
POST /api/portals
%%%

请求：

%%%json
{
  "name": "欧盟法律库",
  "url": "https://eur-lex.europa.eu/",
  "region": "EU",
  "notes": "重点关注法规"
}
%%%

---

### Excel 导入门户

%%%http
POST /api/portals/import
%%%

请求：

- multipart/form-data
- file: xlsx

---

### 启用 / 停用门户

%%%http
PATCH /api/portals/{portal_id}/enabled
%%%

请求：

%%%json
{
  "enabled": true
}
%%%

---

## 9.2 Registration API

### 注册门户页面

%%%http
POST /api/registration/{portal_id}/capture
%%%

功能：

- 访问 URL
- 截图
- 保存 HTML
- 自动分块
- 保存 raw_blocks

---

### 重新截图

%%%http
POST /api/registration/{portal_id}/recapture
%%%

---

### 重新分块

%%%http
POST /api/registration/{portal_id}/redetect-blocks
%%%

---

### 获取注册分块结果

%%%http
GET /api/registration/{portal_id}/blocks
%%%

返回：

%%%json
{
  "portal_id": 1,
  "screenshot_url": "/static/evidence/...",
  "blocks": [
    {
      "block_key": "B01",
      "bbox": {
        "x": 0,
        "y": 0,
        "width": 1440,
        "height": 120
      },
      "auto_label": "header_or_navigation"
    }
  ]
}
%%%

---

## 9.3 Annotation API

### 保存临时标注

%%%http
POST /api/annotation/{portal_id}
%%%

请求：

%%%json
{
  "assignments": [
    {
      "block_key": "B03",
      "priority": "P1",
      "admin_label": null
    },
    {
      "block_key": "B04",
      "priority": "P2",
      "admin_label": null
    }
  ]
}
%%%

---

### 获取确认摘要

%%%http
GET /api/annotation/{portal_id}/summary
%%%

返回：

%%%json
{
  "portal_id": 1,
  "total_blocks": 8,
  "P1": 2,
  "P2": 1,
  "P3": 2,
  "Ignore": 3
}
%%%

---

### 确认激活 profile

%%%http
POST /api/annotation/{portal_id}/activate
%%%

---

## 9.4 Monitor API

### 手动检查所有 active 门户

%%%http
POST /api/monitor/run
%%%

请求：

%%%json
{
  "scope": "all"
}
%%%

---

### 手动检查单个门户

%%%http
POST /api/monitor/run
%%%

请求：

%%%json
{
  "scope": "portal",
  "portal_id": 1
}
%%%

---

### 获取运行记录

%%%http
GET /api/runs
%%%

---

### 获取运行详情

%%%http
GET /api/runs/{run_id}
%%%

---

## 9.5 Message API

### 获取消息列表

%%%http
GET /api/messages?portal_id=1&priority=P1&status=new
%%%

返回：

%%%json
{
  "items": [
    {
      "id": 1,
      "portal_name": "欧盟法律库",
      "priority": "P1",
      "status": "new",
      "title": "Example regulation update",
      "url": "https://example.com/news/1",
      "captured_at": "2026-06-23T09:00:00+08:00"
    }
  ]
}
%%%

---

### 获取快照消息

%%%http
GET /api/snapshots/{snapshot_id}/items
%%%

---

## 9.6 Failure API

### 获取失败记录

%%%http
GET /api/failures
%%%

### 标记失败已处理

%%%http
PATCH /api/failures/{failure_id}/resolved
%%%

---

# 10. 前端页面设计

前端建议使用 React + Vite。

---

## 10.1 门户管理页

路径：

%%%text
/portals
%%%

功能：

- 展示门户列表
- 上传 Excel
- 手动添加 URL
- 查看注册状态
- 触发注册
- 进入标注
- 立即检查
- 查看消息
- 查看失败

表格字段：

| 字段 | 说明 |
|---|---|
| 名称 | portal.name |
| URL | portal.url |
| 地区 | region |
| 状态 | status |
| 最近检查 | last_checked_at |
| 最近结果 | last_check_status |
| 失败次数 | consecutive_failures |
| 操作 | 注册、标注、检查、消息、失败 |

---

## 10.2 标注页面

路径：

%%%text
/portals/:portalId/annotate
%%%

左侧：

- 页面截图
- SVG 或 Canvas overlay
- block 边框
- block 编号 B01/B02/B03
- 支持拖拽 block

右侧：

- P1 核心信息
- P2 重要展示
- P3 辅助信息
- Ignore 不监控

顶部操作：

- 重新截图
- 重新分块
- 保存标注
- 返回门户列表

第一版交互要求：

- block 可以被拖到任意等级框。
- 已分配 block 可以重新拖动。
- 等级框中显示 block 编号。
- 未分配 block 应有明显状态。
- 保存前检查是否所有 block 都有等级；如果没有，可以提示但不强制。

---

## 10.3 注册确认页

路径：

%%%text
/portals/:portalId/confirm
%%%

显示：

- 门户名称
- URL
- 截图时间
- block 总数
- P1/P2/P3/Ignore 数量
- 是否激活监控

操作：

- 确认激活
- 返回修改

---

## 10.4 消息列表页

路径：

%%%text
/messages
%%%

功能：

- 默认显示最新一次监控结果
- 支持切换历史快照
- 按门户筛选
- 按优先级筛选
- 按状态筛选
- 按时间筛选

展示方式：

- 按 P1/P2/P3 分组
- 每组内按门户、block、位置排序

状态标签：

- new
- existing
- disappeared
- title_changed

---

## 10.5 失败记录页

路径：

%%%text
/failures
%%%

功能：

- 查看失败网站
- 查看失败阶段
- 查看错误信息
- 查看失败截图
- 查看错误日志
- 标记已处理

---

## 10.6 运行日志页

路径：

%%%text
/runs
%%%

功能：

- 查看每次任务
- 查看成功数、失败数、新增数、消失数、标题变化数
- 查看任务耗时
- 进入 run 详情

---

# 11. 技术栈规划

## 11.1 后端

| 模块 | 技术 |
|---|---|
| API 服务 | FastAPI |
| 浏览器自动化 | Playwright Python |
| 数据库 | SQLite |
| ORM | SQLAlchemy |
| 数据校验 | Pydantic |
| 定时任务 | APScheduler 或 cron |
| 日志 | Python logging |
| Excel 导入 | openpyxl / pandas |
| 静态文件服务 | FastAPI StaticFiles |

---

## 11.2 前端

| 模块 | 技术 |
|---|---|
| 前端框架 | React |
| 构建工具 | Vite |
| 拖拽 | dnd-kit |
| 截图 overlay | SVG overlay 或 Konva |
| 表格 | TanStack Table 或 Ant Design Table |
| 请求 | axios / fetch |
| UI 组件 | Ant Design / shadcn-like 自建组件 |

---

## 11.3 部署

第一版部署在 Ubuntu 服务器。

推荐方式：

- 后端 FastAPI 使用 uvicorn 或 gunicorn + uvicorn worker。
- 前端 build 后由 Nginx 或 FastAPI 静态服务提供。
- Playwright 安装 Chromium 依赖。
- SQLite 文件保存在 data 目录。
- 定时任务由 APScheduler 或系统 cron 触发。

第一版代码形态：

> 单机脚本 + 简单 Web 后台，后续 Docker 化。

---

# 12. 页面分块策略详细说明

## 12.1 分块目标

分块目标不是识别每一个 HTML 元素，而是识别页面上的视觉栏目。

理想结果：

- News 列表是一个 block
- Announcement 列表是一个 block
- Hero 横幅是一个 block
- Quick links 是一个 block
- Footer 是一个 block

---

## 12.2 候选元素采集

Playwright 页面加载后，通过 JS 采集可见元素。

采集字段：

%%%json
{
  "tag": "section",
  "id": "latest-news",
  "className": "news-list",
  "role": null,
  "text": "Latest News ...",
  "linkCount": 5,
  "bbox": {
    "x": 100,
    "y": 500,
    "width": 700,
    "height": 320
  },
  "visible": true
}
%%%

---

## 12.3 元素过滤规则

过滤以下元素：

- 宽度小于 40px
- 高度小于 30px
- 面积过小
- display none
- visibility hidden
- opacity 近似为 0
- 完全在 viewport 外
- 空文本且无链接
- 纯装饰图标

---

## 12.4 优先候选容器

优先考虑：

- header
- nav
- main
- section
- article
- aside
- footer
- div[role]
- ul/ol 的父容器
- class/id 中含 news、notice、announcement、press、standard、publication、regulation、banner、carousel、slider、quick-link 等关键词的元素

---

## 12.5 合并和去重

需要处理：

1. 父子元素重叠。
2. 多个小元素组成一个视觉栏目。
3. 大容器包裹多个栏目。
4. 横向并列栏目。
5. 侧边栏和主内容区域。

第一版简单规则：

- 如果父元素包含多个链接和明显标题，优先保留父元素。
- 如果父元素太大且包含多个候选子 section，则保留子 section。
- 如果两个 block 重叠面积超过 70%，保留更具体、更小、更有文本结构的 block。
- 如果一个 block 覆盖整个页面高度超过 80%，通常不保留，除非是 body/main 的唯一有效容器。
- block 按 y 坐标排序生成编号。

---

# 13. 消息抽取策略详细说明

## 13.1 block 定位

第一版监控时，优先使用注册阶段保存的 DOM 候选定位 block。

如果无法通过 DOM 找到，则第一版直接标记失败，等待重新注册。

第一版暂不做视觉 fallback。

---

## 13.2 有链接消息抽取

在 block 内查找 a 标签。

提取：

- a.innerText
- a.href
- a 在 block 内的位置
- 周围文本

过滤：

- 文本为空
- href 为空
- href 为 javascript:
- href 为 #
- 文本过短且不像有效标题
- 重复链接

---

## 13.3 无链接消息抽取

如果 block 内没有有效 a 标签，或存在明显文本内容，则提取 block 的可见文本。

处理方式：

- 将文本按换行、列表项、视觉段落拆分。
- 过滤过短文本。
- 过滤纯导航词。
- 保存为无链接 item。

第一版可简单处理为：

> 每个无链接 block 保存一条综合文本 item。

后续再优化为多条文本消息。

---

## 13.4 item 排序

item position 根据元素在 block 内的视觉位置决定：

1. y 坐标从上到下
2. x 坐标从左到右

---

# 14. Diff 策略详细说明

## 14.1 基础 item_key

有链接：

%%%text
item_key = hash(portal_id + block_id + normalized_title + normalized_url)
%%%

无链接：

%%%text
item_key = hash(portal_id + block_id + normalized_title)
%%%

---

## 14.2 本次与上次对比

对于每个 portal：

1. 找到上一次成功 snapshot。
2. 获取上一次 snapshot_items。
3. 获取本次 snapshot_items。
4. 建立 item_key 集合。
5. 计算：
   - 本次有，上次没有：new
   - 本次有，上次有：existing
   - 上次有，本次没有：disappeared
6. 对 URL 相同但 title 不同的情况，额外生成 title_changed。

---

# 15. 错误处理策略

## 15.1 失败重试

每个网站失败后重试 1 次。

重试仍失败：

- 记录 failure
- 增加 consecutive_failures
- 当前 snapshot 标记 failed
- run 记录 failed_count +1

---

## 15.2 Cookie 弹窗处理

系统尝试点击常见按钮文本：

- Accept
- Agree
- I agree
- Continue
- OK
- Got it
- Allow all
- 接受
- 同意
- 确认
- 我知道了

失败时不阻塞，继续截图。

如果弹窗遮挡导致分块失败，由管理员重新截图或手动处理。

---

## 15.3 验证码和自动化检测

第一版不处理验证码，不绕过反爬。

遇到：

- CAPTCHA
- Access denied
- Bot detection
- Cloudflare verification

处理：

- 记录失败
- 保存截图
- 标记为 failed
- 等待人工判断

---

## 15.4 页面结构变化

第一版策略：

> 如果 profile 中 block 无法定位，直接标记失败，等待重新注册。

后续扩展可加入：

- bbox fallback
- 文本锚点 fallback
- 重新分块但不自动覆盖 profile
- 进入待复核状态

---

# 16. 定时任务设计

## 16.1 第一版调度

支持两种触发方式：

1. 手动触发
2. 每天固定时间自动触发

默认建议：

%%%text
每天 09:00 自动运行一次
%%%

---

## 16.2 调度实现方式

第一版可选：

### 方案 A：APScheduler

优点：

- 集成在 FastAPI 应用内
- 易于管理
- 可在 Web 后台触发任务

缺点：

- 服务重启时要注意任务状态

### 方案 B：cron + CLI

优点：

- 稳定
- 简单

缺点：

- Web 后台和任务状态关联稍复杂

建议第一版：

> FastAPI 内部保留手动触发接口，同时提供 CLI 脚本，自动任务可先用 cron 调用 CLI。

---

# 17. 大模型 API 规划

第一版使用大模型 API，但不作为关键路径。

## 17.1 第一版用途

大模型只用于辅助：

- block 自动命名
- block 等级建议

默认关闭，管理员标注仍是最终结果。

---

## 17.2 第一版不使用大模型做什么

- 不用于页面分块主流程
- 不用于每次监控
- 不用于消息摘要
- 不用于翻译
- 不用于判断新增
- 不用于正文抓取

---

## 17.3 预留字段

blocks 表可预留：

- auto_label
- monitorability_score
- confidence

后续可加：

- llm_suggested_label
- llm_suggested_priority
- llm_reason

---

# 18. MVP 开发里程碑

## Milestone 1：项目骨架和数据库

目标：

- FastAPI 项目启动
- SQLite 初始化
- 基础 models
- 前端 Vite 项目启动
- 门户管理页雏形

交付物：

- 后端服务可运行
- 前端页面可打开
- 数据库可创建
- portals 表可读写

---

## Milestone 2：门户导入和管理

目标：

- 支持 Excel 导入 URL
- 支持手动添加 URL
- 门户列表页可查看状态

交付物：

- Excel 导入接口
- 手动添加接口
- 门户列表页面
- 门户状态字段

---

## Milestone 3：页面截图和证据包采集

目标：

- 点击注册后，Playwright 能访问网页
- 保存截图和 HTML
- 失败时保存错误记录

交付物：

- browser_service
- screenshot 保存
- html 保存
- failures 表写入
- 重新截图按钮

---

## Milestone 4：自动分块

目标：

- 从 DOM 和 bounding box 生成 block
- 保存 raw_blocks.json
- 前端可在截图上显示 block 边框

交付物：

- block_detector
- raw_blocks.json
- block overlay
- block 编号显示
- 重新分块按钮

---

## Milestone 5：拖拽标注

目标：

- 管理员可把 block 拖入 P1/P2/P3/Ignore
- 支持重新分配
- 保存标注结果

交付物：

- AnnotationPage
- PriorityDropZone
- dnd-kit 集成
- 保存标注 API

---

## Milestone 6：确认页和 profile 激活

目标：

- 显示标注摘要
- 确认后生成 profile
- 门户状态变为 active

交付物：

- ConfirmProfilePage
- profiles 表
- blocks 表写入
- profile_json 保存

---

## Milestone 7：消息抽取

目标：

- 按 profile 定位 block
- 提取 block 中的标题、链接、文本
- 保存 snapshot_items

交付物：

- monitor_service
- item_extractor
- page_snapshots
- snapshot_items

---

## Milestone 8：Diff 和事件

目标：

- 对比本次和上次 snapshot
- 生成 new、existing、disappeared、title_changed

交付物：

- diff_service
- items 表更新
- item_events 表写入

---

## Milestone 9：消息列表页

目标：

- 本地 Web 后台显示消息
- 支持按门户、优先级、状态筛选
- 默认显示最新一次，可切换历史

交付物：

- MessageListPage
- Message API
- 筛选功能
- P1/P2/P3 分组展示

---

## Milestone 10：失败记录和运行日志

目标：

- 查看失败记录
- 查看运行任务统计
- 标记失败已处理

交付物：

- FailureListPage
- RunLogPage
- Failure API
- Run API

---

## Milestone 11：定时任务和历史清理

目标：

- 每天固定时间自动运行
- 每个门户保留最近 20 次证据包
- 支持手动立即检查

交付物：

- scheduler
- run_monitor_once CLI
- 历史清理逻辑
- 手动检查按钮

---

# 19. 第一版不做清单

为了避免 MVP 膨胀，以下功能第一版明确不做：

- 不做栏目页监控
- 不做详情页正文抓取
- 不做翻译
- 不做摘要
- 不做强 URL 去重
- 不做复杂时间解析
- 不做 block 合并
- 不做 block 拆分
- 不做手动画框
- 不做预提取消息预览
- 不做复杂用户权限
- 不做登录
- 不做验证码处理
- 不做反爬对抗
- 不做代理实际配置
- 不做机器人提醒发送
- 不做 Excel/CSV 导出
- 不做全自动优先级判断

---

# 20. 后续扩展规划

## 20.1 机器人提醒

第一版预留：

- notified_at
- notification_status

后续支持：

- P1/P2 新增消息提醒
- Telegram Bot
- 企业微信机器人
- 飞书机器人
- 邮件提醒

---

## 20.2 栏目页监控

后续将 portal 扩展为 site，site 下可有多个 monitored_page。

示例：

%%%text
site: 中国政府网
  page: 首页
  page: 政策页
  page: 国务院文件页
%%%

---

## 20.3 详情页正文抓取

后续对 P1/P2 新增消息进入详情页，抓取：

- 正文
- 发布时间
- 发布机构
- 附件链接
- PDF 文件链接
- 原文快照

---

## 20.4 多语言处理

后续支持：

- 自动识别标题语言
- 自动翻译成中文
- 保留原文标题
- 多语言关键词分类

---

## 20.5 大模型增强

后续大模型可用于：

- block 语义识别
- block 自动命名
- 重要性建议
- 消息摘要
- 多语言翻译
- 法规/标准/新闻分类
- 变化影响分析

---

## 20.6 页面改版恢复

后续支持：

- bbox fallback
- 文本锚点 fallback
- 自动重新分块
- 新旧 profile 对比
- 管理员半自动确认新版 profile

---

## 20.7 数据导出

后续支持：

- Excel 导出
- CSV 导出
- 按门户导出
- 按时间导出
- 按 P1/P2/P3 导出

---

# 21. 推荐第一批测试网站

第一版约 20 个网站，建议选择覆盖中国、欧盟、东南亚，并包含标准、法规、政府门户、监管机构等不同页面结构。

建议测试集：

| 类型 | 网站 |
|---|---|
| 中国政府门户 | https://www.gov.cn/ |
| 中国法律法规库 | https://flk.npc.gov.cn/ |
| 中国标准信息服务 | https://std.samr.gov.cn/ |
| 国家标准全文公开 | https://openstd.samr.gov.cn/ |
| 中国市场监管总局 | https://www.samr.gov.cn/ |
| 中国商务部 | https://www.mofcom.gov.cn/ |
| 中国海关总署 | https://www.customs.gov.cn/ |
| 欧盟法律库 | https://eur-lex.europa.eu/ |
| 欧盟委员会 | https://commission.europa.eu/ |
| 欧盟协调标准 | https://single-market-economy.ec.europa.eu/single-market/goods/european-standards/harmonised-standards_en |
| ASEAN 门户 | https://asean.org/ |
| ASEAN 法律文件 | https://asean.org/legal-instruments/ |
| 新加坡政府门户 | https://www.gov.sg/ |
| 新加坡法规库 | https://sso.agc.gov.sg/ |
| 新加坡企发局 | https://www.enterprisesg.gov.sg/ |
| 马来西亚政府门户 | https://www.malaysia.gov.my/ |
| 马来西亚标准局 | https://www.jsm.gov.my/ |
| 印尼政府门户 | https://www.indonesia.go.id/ |
| 泰国政府门户 | https://www.thaigov.go.th/ |
| 越南政府门户 | https://vietnam.gov.vn/ |

---

# 22. 项目成功标准

MVP 完成标准为：

1. 20 个网站能导入系统。
2. 20 个网站能完成首页截图和分块。
3. 管理员能在 Web 页面中拖拽 block 到 P1/P2/P3/Ignore。
4. 系统能保存 profile 和完整注册证据包。
5. active 门户能被手动检查。
6. active 门户能每日固定时间自动检查。
7. 系统能保存每次截图和 HTML。
8. 系统能从 P1/P2/P3 block 中提取本地消息列表。
9. 系统能识别新增、消失、标题变化。
10. 系统能在本地 Web 页面展示消息列表。
11. 系统能展示失败记录。
12. 系统能展示运行日志。
13. 每个门户最多保留最近 20 次监控证据包。
14. 第一版可以稳定运行在 Ubuntu 服务器上。

---

# 23. 风险与应对

## 23.1 分块不准确

风险：

- 页面结构复杂
- 大块包含多个栏目
- 小块切得过碎

第一版应对：

- 允许管理员将无用 block 拖入 Ignore
- 支持重新分块
- 后续再加入合并、拆分、手动画框

---

## 23.2 消息抽取不完整

风险：

- block 内信息不在 a 标签中
- 标题由 JS 动态渲染
- 轮播内容隐藏
- 无日期、无链接

第一版应对：

- 有链接保存链接消息
- 无链接保存文本消息
- 不强求日期
- 后续再做 extract_mode 和预览

---

## 23.3 网站访问失败

风险：

- 网络不稳定
- 地区访问限制
- Cookie 弹窗
- 验证码
- 自动化检测

第一版应对：

- 失败重试 1 次
- 保存失败截图和错误日志
- 验证码不处理
- 代理/VPN 架构预留

---

## 23.4 页面改版

风险：

- 原 profile 失效
- block selector 找不到
- 页面布局变化

第一版应对：

- 标记失败
- 等待重新注册
- 后续加入 profile health 和自动恢复

---

## 23.5 数据膨胀

风险：

- 每次保存截图和 HTML
- 长期运行文件过多

第一版应对：

- 每个门户保留最近 20 次监控证据包
- 注册证据包默认保留
- 后续支持归档和压缩

---

# 24. 建议开发顺序总结

推荐按以下顺序开发：

1. 项目骨架和数据库
2. 门户导入和管理
3. Playwright 截图和 HTML 保存
4. 自动分块和 block overlay
5. 拖拽标注页面
6. 注册确认和 profile 激活
7. 按 profile 抽取消息
8. Diff 新增/消失/标题变化
9. 消息列表页
10. 失败记录页
11. 运行日志页
12. 定时任务
13. 历史证据包清理
14. 大模型辅助命名/建议等级，默认关闭

---

# 25. 最终结论

第一版系统的核心不是做一个“完全自动理解网页”的 AI 工具，而是建立一套稳定的人机协作流程：

> 系统负责访问网页、截图、分块、保存证据、定时监控；管理员负责判断哪些页面块重要；系统再按照管理员确认的页面地图进行长期监控。

这套设计的最大优点是：

1. 可实现。
2. 可解释。
3. 可人工修正。
4. 可逐步扩展。
5. 适合官方门户这种结构复杂、语言多样、页面风格不统一的网站群。

MVP 成功后，后续可以逐步引入：

- 栏目页
- 详情页
- 摘要
- 翻译
- 机器人提醒
- 大模型语义理解
- 自动改版恢复
- 多用户协作

第一版最重要的目标是：

> 让管理员能够在 20 个官方门户首页上完成可视化 block 注册，并让系统每天稳定产出本地消息变化列表。