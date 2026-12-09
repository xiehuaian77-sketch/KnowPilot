# KnowPilot

基于 RAG 与 AI Agent 的智能知识库问答平台，支持文档管理、引用溯源、工具调用与后台管理。

[English](#english)

## 功能

- **知识库**：上传 PDF、Word、Markdown、纯文本，解析、切块并写入 PostgreSQL（pgvector）。
- **问答**：Pydantic AI 代理检索知识库，回答中带引用。
- **工具调用**：检索是内置工具；网页搜索默认关闭。可打开无需密钥的 DuckDuckGo，或配置可选的 Tavily。
- **账号**：邮箱密码注册登录。管理员由环境变量创建，没有内置的 `admin123`。
- **后台**：用户、知识库、对话、模型配置、系统健康。API 密钥只放在环境变量里。
- **界面**：默认简体中文，可切换英语。

本仓库由 [vstorm-co/full-stack-ai-agent-template](https://github.com/vstorm-co/full-stack-ai-agent-template) **v0.2.24** 生成具体项目后再改造，不是 cookiecutter 模板本身。上游 MIT 版权保留在 `LICENSE`，说明见 `NOTICE`。KnowPilot 不使用上游标志作为自己的品牌。上游在 0.2.23 修复了 GHSA-jrqg-57x3-wh29、GHSA-7rgw-jvf3-92vp、GHSA-7r79-qjfv-2x4j。

已去掉计费、定价页、营销站、组织/团队，以及 Telegram / Slack。知识库存在 `knowledge_bases` 表（迁移 `0028`），向量在 pgvector。缓存使用 Valkey（Redis 协议兼容）。

## 架构

```
浏览器 → Next.js 15（简体中文 / English）
            → FastAPI（JWT、知识库、对话、后台）
                 → Pydantic AI（OpenAI 兼容接口：OpenAI / Ollama / vLLM）
                 → PostgreSQL 16 + pgvector
                 → Valkey（缓存与限流）
```

文档在 API 进程内解析和嵌入（未启用 Celery）。向量存在同一套 PostgreSQL 里。

## 目录

```
KnowPilot/
├── backend/          FastAPI、Alembic、pytest、Dockerfile
├── frontend/         Next.js 15、Vitest、Playwright
├── docker-compose.yml
├── docker-compose.dev.yml
├── docker-compose.prod.yml
├── nginx/            生产反代示例
├── .github/workflows/ci.yml
├── LICENSE           MIT（Vstorm 2025 + Huai An Xie 2026）
├── NOTICE            上游归属
└── CHANGELOG.md
```

## 快速开始

需要 Python 3.12、[uv](https://docs.astral.sh/uv/)、Node 22 或 [Bun](https://bun.sh/)、Docker。

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local
```

**先改 `backend/.env`。** `ADMIN_PASSWORD=replace-this-password` 只是占位符，进程会告警。`SECRET_KEY` 和 `API_KEY` 同样要换掉。不要把 `.env` 提交进 git。

### 本地（数据库在 Docker，API 在本机）

```bash
docker compose up -d db redis
cd backend
uv sync --dev
uv run knowpilot db upgrade
uv run python -m app.core.bootstrap
uv run knowpilot server run --reload
```

另一个终端：

```bash
cd frontend
bun install
bun run dev
```

- 前端：http://localhost:3000
- API：http://localhost:8000
- OpenAPI：http://localhost:8000/docs
- SQLAdmin：http://localhost:8000/admin （使用 `ADMIN_EMAIL` / `ADMIN_PASSWORD`）

### 用 Ollama（免费、本机）

```bash
ollama pull qwen2.5
ollama pull nomic-embed-text
```

`backend/.env`：

```bash
OPENAI_COMPATIBLE_BASE_URL=http://localhost:11434/v1
OPENAI_COMPATIBLE_API_KEY=ollama
AI_MODEL=qwen2.5
EMBEDDING_MODEL=nomic-embed-text
EMBEDDING_DIM=768
```

容器里的后端访问宿主机 Ollama 时，把地址改成 `http://host.docker.internal:11434/v1`。也可以把同一组变量填进后台「模型配置」；嵌入模型的变更需要重启进程。密钥不要写进后台，只放环境变量。

要用 OpenAI，把 `OPENAI_COMPATIBLE_BASE_URL` 设为 `https://api.openai.com/v1`，并填入你自己的密钥和模型名。测试不需要真实密钥。

## 环境变量

完整列表见 `backend/.env.example` 与 `frontend/.env.example`。

| 变量 | 作用 |
| --- | --- |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | 首次启动创建管理员。密码请马上更换。 |
| `SECRET_KEY` | JWT 签名。`openssl rand -hex 32` |
| `POSTGRES_*` | 数据库。Compose 开发默认用户 `postgres`。 |
| `OPENAI_COMPATIBLE_BASE_URL` | OpenAI 或兼容服务的 `/v1` 根地址 |
| `OPENAI_COMPATIBLE_API_KEY` | 可空（本地服务）。不要提交真实密钥 |
| `AI_MODEL` | 对话模型在该服务上的名字 |
| `EMBEDDING_MODEL` / `EMBEDDING_DIM` | 嵌入模型。`0` 表示用内置维度表 |
| `WEB_SEARCH_ENABLED` | `true` 时使用 DuckDuckGo，无需密钥 |
| `TAVILY_API_KEY` | 可选。设置后改用 Tavily，不再走 DuckDuckGo |
| `NEXT_PUBLIC_API_URL` / `NEXT_PUBLIC_WS_URL` | 浏览器能访问到的 API 与 WebSocket |
| `BACKEND_URL` | Next 服务端转发用，Compose 里是 `http://app:8000` |

## 开发命令

```bash
# 后端
cd backend
uv run ruff check app tests cli
uv run ruff format app tests cli --check
uv run ty check
uv run pytest tests/ -q

# 前端
cd frontend
bun run lint
bun run type-check
bun run test:run
bun run build

# 依赖审计
cd backend && uv export --no-dev --format requirements-txt | uvx pip-audit -r /dev/stdin
cd frontend && bun audit
```

## Docker

开发与生产文件都包含后端、前端、PostgreSQL（pgvector）和 Valkey。

```bash
cp backend/.env.example backend/.env   # 先改密码和密钥
docker compose up -d --build           # 默认：开发向的 compose
# 或
docker compose -f docker-compose.dev.yml up -d --build
docker compose -f docker-compose.prod.yml --env-file backend/.env up -d --build
```

容器入口会执行数据库迁移和 `python -m app.core.bootstrap`。健康检查：`GET /api/v1/health`。

生产文件不把数据库端口暴露到宿主机。网络可以访问外网，这样后端可以连 Ollama 或 OpenAI。生产环境请把 `COOKIE_SECURE` 留在默认的 `true`，并用 `nginx/nginx.conf` 提供 HTTPS。

常用 Make 目标：`make dev`、`make seed`、`make prod`、`make help`。

## 测试

后端 pytest 使用模拟的 LLM（`pydantic_ai.models.test.TestModel`）和模拟的检索，不调用付费 API。没有数据库时，迁移往返测试会跳过。前端 Vitest 不需要后端；Playwright 只检查首页和登录表单。

## English

KnowPilot is a personal knowledge-base Q&A app: document ingest, cited chat, tool calling, and an admin console. It was generated from the MIT-licensed template `vstorm-co/full-stack-ai-agent-template` v0.2.24 and then rebranded. See `NOTICE`.

Stack: FastAPI, Next.js 15, PostgreSQL 16 with pgvector, Valkey, Pydantic AI against any OpenAI-compatible endpoint (OpenAI, Ollama, vLLM).

```bash
cp backend/.env.example backend/.env   # change ADMIN_PASSWORD and SECRET_KEY
docker compose up -d --build
```

Admin credentials come only from `ADMIN_EMAIL` and `ADMIN_PASSWORD`. The old `admin123` default is gone. Tests mock the model and do not need a paid API key. For a free local model, point `OPENAI_COMPATIBLE_BASE_URL` at Ollama (`http://localhost:11434/v1`) and set `AI_MODEL` / `EMBEDDING_MODEL` to models you have pulled.

Default UI language is Simplified Chinese; English is available from the language switcher.
