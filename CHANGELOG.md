# Changelog

## 0.1.0 — 2026-12-09

初始版本。

- 由 [vstorm-co/full-stack-ai-agent-template](https://github.com/vstorm-co/full-stack-ai-agent-template) v0.2.24 生成具体项目（不再保留 cookiecutter 占位符），并改名为 KnowPilot。
- 知识库：文档上传、解析、切块、嵌入，PostgreSQL + pgvector。
- 对话问答：Pydantic AI 工具调用、检索引用；网页搜索默认关闭，可用 DuckDuckGo 或可选的 Tavily。
- 用户认证与后台：用户、知识库、对话、模型配置。模型密钥只从环境变量读取。
- 管理员账号由 `ADMIN_EMAIL` / `ADMIN_PASSWORD` 创建，不再内置 `admin123`。
- 前端默认简体中文，可切换英语。
- 去掉计费、营销落地页、Telegram / Slack。
- Docker Compose（开发与生产）、GitHub Actions（lint、测试、构建）。
