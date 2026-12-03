<p align="center"><img src="./frontend/src/assets/imgs/logo.png" width="96" height="96" alt="FancyLab Logo"></p>
<h1 align="center">FancyLab</h1>
<p align="center">基于 LangGraph 与混合检索的实验室预约助手</p>
<p align="center">
  <img alt="Vue 3" src="https://img.shields.io/badge/Vue-3-42B883?logo=vuedotjs&logoColor=white">
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white">
  <img alt="LangGraph" src="https://img.shields.io/badge/LangGraph-1C3C3C?logo=langgraph&logoColor=white">
  <img alt="MySQL 8.4" src="https://img.shields.io/badge/MySQL-8.4-4479A1?logo=mysql&logoColor=white">
  <img alt="Redis 7" src="https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white">
  <img alt="Docker Compose" src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white">
</p>

<table align="center">
  <tr>
    <td align="center"><img src="./screenshots/home.png" width="400" alt="系统首页"><br>首页</td>
    <td align="center"><img src="./screenshots/labs.png" width="400" alt="实验室与设备"><br>实验室与设备</td>
  </tr>
  <tr>
    <td align="center"><img src="./screenshots/reservations.png" width="400" alt="我的预约"><br>我的预约</td>
    <td align="center"><img src="./screenshots/assistant.png" width="400" alt="预约助手"><br>预约助手</td>
  </tr>
</table>

## FancyLab

FancyLab 是面向学生和管理员的实验室与设备预约系统。在本系统有完整的具有应用场景的流程适配: 学生可以查询开放时段、预约设备和取消待审核申请；管理员负责用户、实验室、设备管理和预约审核。

FastAPI 后端使用 bcrypt 校验密码、JWT 鉴权，提交预约时检查设备状态和时段冲突，并定期取消已过期的待审核申请。Redis 缓存实验室详情和分页查询，写入后按键或分页版本使旧缓存失效，登录失败通过 Lua 脚本按账号限流。

内置预约助手由 LangGraph 编排：通过 Tool Calling 查询开放实验室和设备、检索规则，并以当前用户身份提交预约。RAG 知识库按标题切分 Markdown 并保留来源，支持两种检索方式：远程模式用 RRF 融合 BM25 关键词排名与向量排名，再调用 Rerank API 重排；远程服务不可用时沿用已有排名。本地模式使用 Sentence Transformers 和 ChromaDB，按内容指纹增量更新文档向量。

Vue 前端通过 SSE 接收工具调用进度和回答片段，用 Marked 渲染 Markdown、DOMPurify 过滤 HTML。Nginx 转发 API 并关闭代理缓冲，让流式回答能逐段显示。

## 技术栈

| 类别 | 组件 | 应用 |
| --- | --- | --- |
| 前端 | Vue 3、TypeScript、Vue Router、Element Plus | 实验室目录、预约表单和管理页面。Axios 调用业务 API，原生 `fetch` 封装读取助手的流式响应。 |
| 后端 | Python、FastAPI、Pydantic、REST API | 提供 HTTP 接口、校验请求和响应；使用 bcrypt 校验密码，JWT 标识登录用户。 |
| 数据 | MySQL 8.4、SQLAlchemy、PyMySQL | 保存用户、实验室、设备和预约记录；MySQL 是预约与审核状态的准据。 |
| 缓存 | Redis 7、redis-py | 缓存实验室详情及实验室、设备分页。数据变更后刷新相应分页版本；登录失败则按账号计数，达到阈值后限流。 |
| Agent | LangGraph、LangChain、BM25、向量检索、RAG | 编排查询和预约工具；从 Markdown 知识库选出规则片段。可选远程嵌入与重排，也可在本地使用 ChromaDB 和 Sentence Transformers。 |
| Build | Vite、pnpm、uv、Docker Compose、Nginx | 按锁文件安装依赖；Nginx 提供静态页面并反代 API，关闭代理缓冲以支持 SSE。 |

## 运行和构建

### Docker Compose

宿主机只需 Linux、Docker Engine 和 Compose v2.20+。

**首次配置**：在仓库根目录复制配置模板,已有 `.env` 时保留原文件。

```sh
(umask 077; cp -n .env.example .env)
```

编辑根目录 `.env`，分别填写 `MYSQL_PASSWORD` 和 `JWT_SECRET_KEY`。建议每个值单独运行一次 `openssl rand -hex 32` 生成,其余配置沿用示例即可.需要 AI 对话时可以填入 `AGENT_KEY`、`AGENT_URL` 和 `AGENT_MODEL`，远程检索和重排另填 Embedding API 需要的 `FLOW_KEY`。

```sh
docker compose up -d --build --wait
docker compose ps -a
```

即可打开 **<http://127.0.0.1:8080>** 注册账号。

Compose 启动独立的 MySQL 和 Redis。后端建表后，`seed` 服务首次导入 8 个实验室和 32 条设备记录，再开放前端。

```sh
docker compose logs --tail=50 backend seed   # 启动排错
docker compose exec redis redis-cli PING     # 预期 PONG
docker compose down                         # 停止服务，保留数据卷
```

MySQL、Redis 和上传文件分别保存在命名卷中。

### 本地开发

后端需要 Python 3.13+、uv，以及**宿主机可访问**的 MySQL 和 Redis。先检查 `backend/.env` 里的 `DATABASE_URL`、`REDIS_URL`，确认指向自己的开发实例，并提前创建连接串中指定的数据库。

```sh
# 后端默认 http://127.0.0.1:8000
cd backend
uv sync --locked
uv run uvicorn app.main:app --reload
```

前端建议使用 Node.js 24.12+ 和 pnpm 12.3.4。开发时 Vite 将 `/api` 和 `/uploads` 转发到本机后端。

```sh
# 前端默认 http://localhost:5173
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

## Build：构建项目

```sh
# 仓库根目录
docker compose build backend frontend

# 仅构建前端静态文件
cd frontend
pnpm install --frozen-lockfile
pnpm build
```

## 项目结构

```text
FancyLab/
├── backend/
│   ├── app/            # api 路由、services 业务逻辑、models 数据模型、schemas 接口类型
│   ├── data/kb/        # 预约规则、开放时间和安全规范等知识库文档
│   ├── tests/          # 接口和服务测试
│   └── pyproject.toml  # Python 依赖及可选的本地检索依赖
├── frontend/
│   ├── src/            # views 页面、components 组件、api 请求和 router 路由
│   └── package.json    # 前端依赖、开发与构建命令
├── deploy/             # 容器部署所用的配置和初始化脚本
├── scripts/            # 示例实验室与设备的 SQL 数据
├── screenshots/        # 截图
├── .env.example        # Compose 环境配置模板
├── compose.yaml        # 服务编排、健康检查和数据卷
└── Dockerfile          # 前后端镜像构建目标
```

[`deploy`](./deploy/):

- [`nginx.conf`](./deploy/nginx.conf) 在**构建前端镜像时**被 Dockerfile 复制进去，负责 Vue 页面刷新回退、`/api/` 和 `/uploads/` 的转发，以及 SSE 代理设置。
- [`seed.sh`](./deploy/seed.sh) 在**部署时**由 Compose 的一次性 `seed` 容器执行。它检查数据库中的导入记录，未导入时才执行 [`scripts/equipments_data.sql`](./scripts/equipments_data.sql)，无需手动运行。

演示截图中实验室封面图片的来源、作者和许可见[素材署名](./MEDIA-CREDITS.md)。

## 联系方式

[dev@howxu.cn](mailto:dev@howxu.cn)
