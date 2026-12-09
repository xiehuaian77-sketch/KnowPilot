# Changelog

## 0.1.0 — 2026-12-09

### 知识库

- 新增持久化表 `knowledge_bases`（迁移 `0028_knowledge_bases`）。生成器在未启用团队功能时把 `0007` 做成了空操作，这一版补上真正的表，并把文档行和对话上的知识库字段接上。
- 后台可以创建、列出、删除知识库，并上传 UTF-8 文本。对话检索会搜索这些知识库并在结果里带来源标记。

### 范围

- 移除计费、定价、营销落地组件，以及组织/团队的前端入口和对应文案。简体中文与英文目录键保持一致。

### 安全扫描

- CI 的 Security Scan 在 `backend` 目录里执行 `uv run --with pip-audit pip-audit`。之前的步骤在仓库根目录找虚拟环境，所以安装失败。

初始版本。

- 由 [vstorm-co/full-stack-ai-agent-template](https://github.com/vstorm-co/full-stack-ai-agent-template) v0.2.24 生成具体项目（不再保留 cookiecutter 占位符），并改名为 KnowPilot。
- 知识库：文档上传、解析、切块、嵌入，PostgreSQL + pgvector。
- 对话问答：Pydantic AI 工具调用、检索引用；网页搜索默认关闭，可用 DuckDuckGo 或可选的 Tavily。
- 用户认证与后台：用户、知识库、对话、模型配置。模型密钥只从环境变量读取。
- 管理员账号由 `ADMIN_EMAIL` / `ADMIN_PASSWORD` 创建，不再内置 `admin123`。
- 前端默认简体中文，可切换英语。
- 去掉计费、营销落地页、Telegram / Slack。
- Docker Compose（开发与生产）、GitHub Actions（lint、测试、构建）。
