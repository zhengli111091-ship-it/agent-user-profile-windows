# Multi-Agent 用户画像分析平台（Mexico）

本项目用于墨西哥市场用户画像分析，统一接入三类数据源：
- App 安装与分类（applist）
- 用户埋点行为（tracking）
- 征信报告（credit）

系统在前端首页输入 `uid` 后，进入统一画像页，并按子模块异步拉取分析结果并渲染：
- App画像
- 行为画像
- 征信画像
- 综合画像

---

## 1. 当前架构总览

### 1.1 分层说明
- `app/api`：HTTP 路由层（FastAPI）
- `app/services`：编排与业务服务层（orchestrator / batch）
- `app/chains`：按子页面组织的分析链（App / Behavior / Credit / Comprehensive）
- `app/repositories`：数据读取与本地文件自动准备层
- `app/scripts`：数据拆分、join、清洗、图表数据构造等脚本工具
- `app/core`：配置、日志、模型调用客户端
- `app/ui`：前端页面模板（单页内联 React）
- `app/prompts`：LLM 提示词模板
- `app/schemas`：接口/结构化结果 schema

### 1.2 运行链路（输入 uid 到页面渲染）
1. 前端首页输入 `uid`
2. 前端跳转到分析页，展示 4 个模块卡片
3. 前端按模块调用 `/api/analyze-module?uid=...&module=...`
4. 后端 `AnalysisOrchestrator` 调用对应 `PageChain`
5. `PageChain` 从 `LocalUserRepository` 读取 uid 对应数据（若缺失则自动拆分/生成）
6. 子链产出 `structured_result + charts + summary`
7. 前端按模块状态渲染（成功/加载中/错误/429重试中）

---

## 2. 目录与文件作用

## 2.1 顶层目录
- `app/`：主应用代码
- `data/`：本地数据目录（含 merged 源文件与 `by_uid`）
- `outputs/`：输出目录（预留）
- `requirements.txt`：Python 依赖
- `.env`：运行时环境变量
- `key.json`：GCP/Vertex 凭证（你也可放在 `app/key.json`，见配置说明）

## 2.2 app 目录（核心）
- `app/main.py`
  - FastAPI 入口
  - 注入 `GOOGLE_APPLICATION_CREDENTIALS`
  - 注册 `/api` 路由
  - 默认启动端口 `5173`
- `app/api/analyze.py`
  - `/api/analyze`
  - `/api/analyze-file`
  - `/api/analyze-stream`
  - `/api/analyze-module`
- `app/services/orchestrator.py`
  - 模块级调度中心
  - 统一调用 App / Behavior / Credit / Comprehensive 的 page chain
  - 模块错误包装与 429 分类
- `app/core/config.py`
  - `.env` 配置读取
  - 模型名、温度、数据目录、日志等级等
- `app/core/model_client.py`
  - LLM 调用统一入口
  - `mock/real` 模式
  - JSON/text 两种调用
  - 行为模块支持独立温度配置
- `app/repositories/local_repository.py`
  - 本地数据读取主实现
  - applist 自动 join + by_uid 生成
  - tracking / credit 按 uid 自动拆分
  - 解析 csv/json，输出模块可消费的标准 dict

## 2.3 app/chains（按子页面组织）
- `app/chains/applist/`
  - `page_chain.py`：App模块入口链
  - `profile_chain.py`：当前为规则引擎（不走 LLM）
- `app/chains/behavior/`
  - `page_chain.py`：行为模块总链（双链并行）
  - `profile_chain.py`：行为画像 LLM JSON 链
  - `timeline_chain.py`：行为时间轴 LLM 文本链
  - `timeline_parser.py`：将时间轴文本转结构化 section/event
  - `csv_prompt_builder.py`：将 tracking csv 构造成高密度 prompt
- `app/chains/credit/`
  - `page_chain.py`：征信模块入口链
  - `profile_chain.py`：总链（data 清洗 + llm + 结构化）
  - `data_chain.py`：征信清洗、fallback、标签、摘要兜底
  - `llm_chain.py`：读取 credit prompt 并调用模型
- `app/chains/comprehensive/`
  - `page_chain.py`：综合模块入口链
  - `profile_chain.py`：融合 app/behavior/credit 结果并综合推理

## 2.4 app/scripts（数据准备与工具）
- `applist_joiner.py`
  - 将 `applist usage` 与 `applist label` 先 join 后按 uid 写入 `by_uid`
  - 支持缺 package 的行保留（未知分类兜底）
- `uid_csv_splitter.py`
  - 将 merged 大 csv 按 uid 拆成 `by_uid/<uid>.csv`
- `app_data_loader.py` / `behavior_data_loader.py` / `credit_data_loader.py`
  - 模块级数据读取适配
- `chart_builder.py`
  - 构建标准图表结构数据（前端读取 `charts`）
- `file_parser.py`
  - 上传 txt/csv 的 uid 解析
- `behavior_preprocessor.py` / `time_utils.py`
  - 行为数据预处理与时间工具

## 2.5 app/ui（前端）
- `app/ui/live_frontend.py`
  - 当前真实前端页面（首页 + 模块页 + 子组件渲染）
  - 包含四个主面板：`ComprehensivePanel / AppPanel / BehaviorPanel / CreditPanel`
  - 内置模块重试、429 重试提示、错误态渲染
- `app/ui/mock_frontend.py`
  - 备用/示例前端

## 2.6 prompts 与 schemas
- `app/prompts/*.md`
  - 行为、征信、综合等 prompt 模板
- `app/schemas/*.py`
  - 统一结构化结果定义，保证前后端契约稳定

---

## 3. 数据目录规范（`data/`）

推荐结构：

```text
data/
  applist/
    mex_17_withdraw_appdata_user_profile20260413.csv      # 用户安装行为主表（merged）
    Mexico_applist_label_new .csv                         # app 标签字典表
    by_uid/                                               # join+拆分后的 uid 小文件
  tracking/
    mex_17_withdraw_burydata_user_profile20260413.csv     # 埋点 merged 表
    by_uid/
  credit/
    mex17_withdraw_cdcdata_user_profile20260413.csv       # 征信 merged 表
    by_uid/
```

说明：
- `applist`：不是直接 split，而是先与 label 表 join，再输出 uid 文件。
- `tracking` / `credit`：按 uid 自动拆分。
- `by_uid` 目录可不手动维护，系统会在请求时自动生成。

---

## 4. 如何运行

### 4.1 安装依赖
```bash
pip install -r requirements.txt
```

### 4.2 配置环境变量（`.env`）
关键项：
- `MODEL_MODE=real`：真实模型
- `MODEL_NAME=gemini-3-flash-preview`（或你指定的模型）
- `APPLIST_DATA_DIR=data/applist/by_uid`
- `TRACKING_DATA_DIR=data/tracking/by_uid`
- `CREDIT_DATA_DIR=data/credit/by_uid`
- `REQUIRE_REAL_LLM=true`

### 4.3 凭证配置（Vertex/GCP）
项目入口 `app/main.py` 会设置：
- `GOOGLE_APPLICATION_CREDENTIALS=app/key.json`

如果你把 key 放在根目录，请二选一：
1. 复制到 `app/key.json`
2. 修改 `app/main.py` 的 `KEY_PATH`

### 4.4 启动服务
```bash
python3 -m app.main
```

默认地址：
- [http://127.0.0.1:5173](http://127.0.0.1:5173)

---

## 5. API 一览

- `GET /health`
  - 健康检查
- `POST /api/analyze`
  - body 传 `uid` 或 `uids`
  - 返回完整四模块结果
- `POST /api/analyze-file`
  - 上传 txt/csv 批量 uid
- `GET /api/analyze-stream?uid=...`
  - SSE 分阶段流式事件
- `GET /api/analyze-module?uid=...&module=app|behavior|credit|comprehensive`
  - 单模块分析（前端主用）

429 处理：
- 后端对限流标记 `rate_limited_429`
- 路由返回 HTTP 429
- 前端自动重试并显示“429重试中...”

---

## 6. 页面与子页面文件映射

## 6.1 首页（UID 输入）
- 前端：`/Users/boilli/Downloads/agent-user-profile/app/ui/live_frontend.py`（`App` 组件首页视图）
- 后端入口：`/Users/boilli/Downloads/agent-user-profile/app/main.py`（`GET /`）

## 6.2 统一分析页（四卡片）
四卡片状态/切换/重试逻辑：
- 前端：`/Users/boilli/Downloads/agent-user-profile/app/ui/live_frontend.py`
  - `TAB_MODULE_MAP`
  - `loadModuleForUid`
  - `ModuleStatusBoundary`

## 6.3 子页面与后端 chain 对照

1. `综合画像` 卡片
- API：`/api/analyze-module?module=comprehensive`
- 编排：`/Users/boilli/Downloads/agent-user-profile/app/services/orchestrator.py`
- Chain：
  - `/Users/boilli/Downloads/agent-user-profile/app/chains/comprehensive/page_chain.py`
  - `/Users/boilli/Downloads/agent-user-profile/app/chains/comprehensive/profile_chain.py`
- 前端面板：`ComprehensivePanel` in `/Users/boilli/Downloads/agent-user-profile/app/ui/live_frontend.py`

2. `App画像` 卡片
- API：`/api/analyze-module?module=app`
- Chain：
  - `/Users/boilli/Downloads/agent-user-profile/app/chains/applist/page_chain.py`
  - `/Users/boilli/Downloads/agent-user-profile/app/chains/applist/profile_chain.py`
- 数据来源：`applist by_uid`（由 joiner 自动生成）
- 前端面板：`AppPanel` in `/Users/boilli/Downloads/agent-user-profile/app/ui/live_frontend.py`
- 当前策略：规则引擎计算（不走 LLM）

3. `行为画像` 卡片
- API：`/api/analyze-module?module=behavior`
- Chain：
  - `/Users/boilli/Downloads/agent-user-profile/app/chains/behavior/page_chain.py`
  - `/Users/boilli/Downloads/agent-user-profile/app/chains/behavior/profile_chain.py`（LLM JSON）
  - `/Users/boilli/Downloads/agent-user-profile/app/chains/behavior/timeline_chain.py`（LLM 文本）
  - `/Users/boilli/Downloads/agent-user-profile/app/chains/behavior/timeline_parser.py`
- Prompt 组装：`/Users/boilli/Downloads/agent-user-profile/app/chains/behavior/csv_prompt_builder.py`
- 前端面板：`BehaviorPanel` in `/Users/boilli/Downloads/agent-user-profile/app/ui/live_frontend.py`

4. `征信画像` 卡片
- API：`/api/analyze-module?module=credit`
- Chain：
  - `/Users/boilli/Downloads/agent-user-profile/app/chains/credit/page_chain.py`
  - `/Users/boilli/Downloads/agent-user-profile/app/chains/credit/profile_chain.py`
  - `/Users/boilli/Downloads/agent-user-profile/app/chains/credit/data_chain.py`
  - `/Users/boilli/Downloads/agent-user-profile/app/chains/credit/llm_chain.py`
- Prompt 模板：`/Users/boilli/Downloads/agent-user-profile/app/prompts/credit_profile_prompt.md`
- 前端面板：`CreditPanel` in `/Users/boilli/Downloads/agent-user-profile/app/ui/live_frontend.py`

---

## 7. 模块当前“是否走 LLM”

- App画像：当前不走 LLM（后端规则引擎 + 实时渲染）
- 行为画像：走 LLM（双链）
- 征信画像：走 LLM（清洗后结构化输入）
- 综合画像：走 LLM（融合上游三模块）

---

## 8. 自动数据准备机制

### 8.1 App 数据
触发点：`LocalUserRepository` 初始化与 `get_applist_csv_path`
- 执行：`prepare_joined_applist_by_uid(...)`
- 文件：`/Users/boilli/Downloads/agent-user-profile/app/scripts/applist_joiner.py`
- 结果：`data/applist/by_uid/<uid>.csv`

### 8.2 行为数据
触发点：`get_tracking_csv_path`
- 执行：`ensure_uid_csv_exists(...)`
- 文件：`/Users/boilli/Downloads/agent-user-profile/app/scripts/uid_csv_splitter.py`
- 结果：`data/tracking/by_uid/<uid>.csv`

### 8.3 征信数据
触发点：`get_credit_file_path`
- 执行：`ensure_uid_csv_exists(...)`
- 文件：`/Users/boilli/Downloads/agent-user-profile/app/scripts/uid_csv_splitter.py`
- 结果：`data/credit/by_uid/<uid>.csv`

---

## 9. 常见问题与排查

### 9.1 浏览器空白页
现象：页面全白，后端日志 `GET / 200`
- 常见原因：CDN 资源加载失败（React/Tailwind/Babel）
- 排查：浏览器控制台查看报错
- 代码位置：`live_frontend.py` 的 `boot-fallback` 与全局 error 监听

### 9.2 模块报“Missing ... by_uid/<uid>.csv”
- 检查 merged 源文件是否包含该 uid
- 检查 `data/*/by_uid` 是否自动生成
- applist 特别注意 join 输入字段是否为空（`app_package` 缺失场景已做保留兜底）

### 9.3 429 RESOURCE_EXHAUSTED
- 含义：模型配额/限流
- 当前行为：
  - 后端返回 429
  - 前端自动重试并提示“429 限流，第 N 次重试中”
- 建议：降低并发请求、切换模型、提升配额

### 9.4 “模型没生效 / 模型名不对”
- 先看启动日志：`ModelClient real mode call ... model=...`
- 再核对：`.env -> MODEL_NAME`
- 注意：若终端已有环境变量，可能覆盖 `.env`

### 9.5 数值全 0 或账户为空
- 优先检查 csv 列名是否匹配解析规则（尤其 credit 字段）
- 再看 `LocalUserRepository._parse_credit_file` 对应字段映射

---

## 10. 开发建议（避免回归）

- 新功能优先落到 `app/chains/<module>/`，不要把业务逻辑塞到 UI。
- 页面改动时，先确保 `structured_result` 字段契约不破坏。
- 新增数据字段时，优先在 repository 清洗层统一，再传到 chain 与前端。
- 如果要新增模块，按以下最小模板：
  1. `app/chains/<new_module>/page_chain.py`
  2. `app/services/orchestrator.py` 注册模块
  3. `app/api/analyze.py` 支持 module 参数
  4. `app/ui/live_frontend.py` 增加卡片与 panel

---

## 11. 快速自检清单

1. 启动后访问 `http://127.0.0.1:5173`
2. 输入一个存在于三类数据中的 uid
3. 观察四卡片是否从“待分析/分析中”进入“已完成”
4. 查看终端是否出现：
   - `ModelClient real mode call skill=... model=...`
5. 任意模块点“重试当前子页面”，确认可重跑

