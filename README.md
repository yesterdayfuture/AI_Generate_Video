# AI Generate Video — AI 内容创作平台

基于大语言模型（LLM）和开源文生图/文生视频模型构建的 AI 内容创作平台。用户通过自然语言输入创作意图，系统自动进行脚本润色，并调度 AI 模型生成高质量图片或视频内容。

## 项目架构
![alt text](asset/image.png)
```
┌──────────────┐     ┌──────────────────────────────────────┐
│   浏览器      │────▶│  Nginx (:80)                         │
│   Vue 3 SPA  │     │  ├─ /          → 前端静态文件          │
└──────────────┘     │  ├─ /api/*     → FastAPI (:8000)      │
                     │  └─ /api/docs  → Swagger UI            │
                     └──────────────┬───────────────────────┘
                                    │
                     ┌──────────────▼───────────────────────┐
                     │  FastAPI (:8000)                      │
                     │  ├─ 用户认证 (JWT)                    │
                     │  ├─ 脚本管理 + LLM 润色               │
                     │  ├─ 工作流编排 + 执行结果管理           │
                     │  ├─ 任务提交 + SSE 实时日志            │
                     │  └─ 管理后台 (含用户/模型/提示词管理)   │
                     └──────┬──────────────┬────────────────┘
                            │              │
              ┌─────────────▼──┐   ┌──────▼──────────────┐
              │  PostgreSQL    │   │  Redis               │
              │  (用户/任务/    │   │  (Celery Broker +    │
              │   工作流元数据) │   │   Result Backend)    │
              └────────────────┘   └──────┬───────────────┘
                                          │
           ┌──────────────────────────────┼──────────────────┐
           │                              │                  │
   ┌───────▼────────┐   ┌───────────────▼──┐   ┌───────────▼──────┐
   │ Celery Worker  │   │ Celery Worker    │   │ MinIO            │
   │ (image_gen Q)  │   │ (video_gen Q)    │   │ (对象存储)        │
   │ OpenAI Images  │   │ OpenAI Chat API  │   │ 存放生成的图片/视频 │
   └────────────────┘   └──────────────────┘   └──────────────────┘
```

## 技术栈

### 前端
| 类别 | 技术 |
|------|------|
| 框架 | Vue 3 (Composition API) |
| 构建工具 | Vite 5 |
| 状态管理 | Pinia |
| 路由 | Vue Router 4 |
| UI 组件库 | Element Plus |
| HTTP 客户端 | Axios (JWT 拦截 + Token 自动刷新) |
| 可视化编辑 | 自研拖拽工作流编辑器 |
| 视觉风格 | 玻璃拟态 (Glassmorphism) + 渐变光效 + 科技感深色主题 |

### 后端
| 类别 | 技术 |
|------|------|
| Web 框架 | FastAPI (Python 3.10+) |
| 异步任务 | Celery + Redis |
| 数据库 | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 (异步) |
| 认证 | JWT (Access + Refresh Token) |
| 实时推送 | Server-Sent Events (SSE) |
| 对象存储 | MinIO |
| LLM 客户端 | OpenAI Python SDK (统一兼容协议) |
| API 文档 | Swagger UI / ReDoc (自动生成) |

### AI 模型对接
所有模型调用统一使用 **OpenAI Python SDK**，兼容任何 OpenAI API 协议的服务。

| 类型 | 默认模型 | 调用方式 |
|------|----------|----------|
| LLM 脚本润色 | DeepSeek Chat | `chat.completions.create()` |
| 文生图 | Z-Image / DALL-E 兼容 | `images.generate()` |
| 文生视频 | Wan 2.2 / Chat 兼容 | `chat.completions.create()` |

## 功能模块

| 模块 | 描述 |
|------|------|
| **用户管理** | 注册/登录 (JWT 双 Token)、个人资料、作品集空间 |
| **脚本创作** | 输入原始文本 → 调用 LLM 异步润色 → 生成导演脚本 |
| **多模态生成** | 选择脚本 + 模型 → 提交异步任务 → 生成图片/视频 |
| **工作流编排** | 可视化拖拽构建节点+连线，自定义生成流程，支持从列表页或编辑器直接执行 |
| **工作流执行结果** | 保存每次工作流运行快照、节点输出、最终结果和执行日志，支持查看详情、重新执行、删除、跳转原工作流 |
| **任务中心** | 实时查看任务进度，SSE 推送执行日志和状态变更，支持重新运行/取消/删除 |
| **模型管理** | 管理员可增删改查 AI 模型信息 (含 endpoint、api_key、默认参数) |
| **提示词管理** | 用户可增删改查个人提示词模板，支持公开/私有 |
| **管理后台** | 系统概览 (CPU/内存/磁盘)、用户管理 (含新增用户)、模型管理、提示词管理、任务审计 |
| **个人中心** | 账户信息展示、角色标识、在线状态脉冲点 |

## 默认账户

系统首次启动时会自动创建默认管理员账户（通过 `seed.py` 种子数据初始化）：

| 用户名 | 密码 | 邮箱 | 角色 |
|--------|------|------|------|
| `admin` | `admin123` | admin@ai-gen.com | 管理员 |

> ⚠️ 生产环境请立即在管理后台或通过 API 修改默认密码。

同时会自动初始化以下种子数据：
- 3 个默认 AI 模型（DeepSeek Chat、Z-Image、Wan 2.2）
- 3 个预设提示词模板（导演脚本风格、电影叙事风格、广告短片风格）

## 项目结构

```
AI_Generate_Video/
├── backend/
│   ├── app/
│   │   ├── core/                  # 核心配置
│   │   │   ├── config.py          # 全局配置 (Pydantic Settings)
│   │   │   ├── database.py        # SQLAlchemy 异步引擎
│   │   │   ├── security.py        # JWT 认证 + 密码哈希
│   │   │   └── seed.py            # 种子数据 (默认管理员 + 模型 + 提示词)
│   │   ├── models/                # 数据库模型
│   │   │   ├── user.py            # 用户
│   │   │   ├── script.py          # 脚本 (原始+润色)
│   │   │   ├── task.py            # 生成任务 + 日志
│   │   │   ├── workflow.py        # 工作流编排数据
│   │   │   ├── workflow_run.py    # 工作流执行结果快照 + 日志
│   │   │   └── model_info.py      # AI模型 + 提示词模板
│   │   ├── schemas/               # Pydantic 请求/响应模型
│   │   ├── services/              # 业务服务层
│   │   │   ├── llm_service.py     # LLM 润色 (OpenAI SDK)
│   │   │   ├── generation_service.py  # Celery 配置
│   │   │   ├── celery_tasks.py    # 异步生成任务 (OpenAI SDK)
│   │   │   └── storage_service.py # MinIO 存储
│   │   ├── api/v1/                # API 路由
│   │   │   ├── auth.py            # 认证 (注册/登录/刷新)
│   │   │   ├── users.py           # 用户资料
│   │   │   ├── scripts.py         # 脚本 CRUD + 润色
│   │   │   ├── generation.py      # 生成任务提交/查询/取消/重跑
│   │   │   ├── workflows.py       # 工作流 CRUD
│   │   │   ├── workflow_runs.py   # 工作流执行/结果/重新执行
│   │   │   ├── models.py          # 模型信息 + 提示词
│   │   │   └── admin.py           # 管理后台 (含新增用户接口)
│   │   └── main.py                # FastAPI 入口 + SSE 端点 (可直接 python 执行)
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/index.js           # Axios (JWT 拦截 + Token 刷新)
│   │   ├── stores/auth.js         # Pinia 认证状态 (刷新自动恢复)
│   │   ├── router/index.js        # 路由配置 + 守卫
│   │   ├── views/                 # 页面组件
│   │   │   ├── Login.vue          # 登录 (玻璃拟态)
│   │   │   ├── Register.vue       # 注册
│   │   │   ├── Home.vue           # 首页
│   │   │   ├── Scripts.vue        # 脚本列表
│   │   │   ├── ScriptDetail.vue   # 脚本详情 + 润色
│   │   │   ├── Generation.vue     # 内容生成
│   │   │   ├── Tasks.vue          # 任务中心 + SSE (实时日志面板)
│   │   │   ├── Workflows.vue      # 工作流列表 + 直接执行
│   │   │   ├── WorkflowEditor.vue # 可视化编辑器 + 运行入口
│   │   │   ├── WorkflowRuns.vue   # 工作流执行结果管理
│   │   │   ├── ModelsInfo.vue     # 大模型信息管理
│   │   │   ├── PromptsManager.vue # 提示词管理
│   │   │   ├── Admin.vue          # 管理后台 (含新增用户)
│   │   │   └── Profile.vue        # 个人中心
│   │   └── styles/global.css      # 全局样式 (深色科技感主题)
│   ├── package.json
│   └── vite.config.js
├── nginx/
│   └── nginx.conf                  # Nginx 配置 (网关 + 前端托管)
├── docker-compose.yml              # Docker 编排
└── README.md
```

## 本地启动

### 前置要求

- Python 3.10+
- Node.js 18+
- PostgreSQL 16+
- Redis 7+
- MinIO (可选，用于对象存储)

### 1. 克隆并配置环境变量

```bash
git clone <your-repo-url>
cd AI_Generate_Video

# 配置后端环境变量
cp backend/.env.example backend/.env
# 编辑 backend/.env，按需修改数据库密码、JWT 密钥、模型 API Key 等
```

### 2. 启动基础设施

确保 PostgreSQL、Redis、MinIO 已运行，或通过 Docker 启动：

```bash
docker-compose up -d postgres redis minio
```

### 3. 启动后端

```bash
cd backend

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 启动 FastAPI (自动建表 + 初始化种子数据)，两种方式任选其一：
# 方式一：直接执行（推荐）
python app/main.py

# 方式二：通过 uvicorn 命令
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

启动后会自动：
- 创建所有数据库表
- 初始化默认管理员账户 (`admin` / `admin123`)
- 初始化默认 AI 模型信息和提示词模板

### 4. 启动 Celery Worker (新终端)

```bash
cd backend
source .venv/bin/activate

# 启动图片生成 Worker
celery -A app.services.generation_service:celery_app worker -Q image_gen --concurrency=2 --loglevel=info -n image-worker@%h

# 启动视频生成 Worker (另开终端)
celery -A app.services.generation_service:celery_app worker -Q video_gen --concurrency=1 --loglevel=info -n video-worker@%h
```

### 5. 启动前端

```bash
cd frontend

npm install
npm run dev
```

### 6. 访问

| 地址 | 说明 |
|------|------|
| http://localhost:5173 | 前端开发服务器 |
| http://localhost:8000/api/docs | Swagger API 文档 |
| http://localhost:8000/api/redoc | ReDoc API 文档 |
| http://localhost:9001 | MinIO 控制台 (minioadmin/minioadmin) |

**默认登录账户**：`admin` / `admin123`

## Docker 启动 (一键部署)

### 前置要求

- Docker 20.10+
- Docker Compose 2.x
- NVIDIA GPU + nvidia-container-toolkit (可选，用于视频生成加速)

### 操作步骤

```bash
# 1. 配置环境变量
cp backend/.env.example backend/.env
# 编辑 backend/.env，将 localhost 改为对应的容器服务名:
#   DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/ai_generate_video
#   REDIS_URL=redis://redis:6379/0
#   CELERY_BROKER_URL=redis://redis:6379/1
#   CELERY_RESULT_BACKEND=redis://redis:6379/2
#   MINIO_ENDPOINT=minio:9000

# 2. 构建前端产物
cd frontend
npm install && npm run build
cd ..

# 3. 启动所有服务
docker-compose up -d --build

# 4. 查看服务状态
docker-compose ps

# 5. 查看日志
docker-compose logs -f backend
```

Docker 启动后访问 http://localhost 即可使用完整平台。

### 服务端口映射

| 服务 | 端口 |
|------|------|
| 应用入口 (Nginx) | 80 |
| FastAPI | 8000 |
| PostgreSQL | 5432 |
| Redis | 6379 |
| MinIO API | 9000 |
| MinIO Console | 9001 |

## 工作流说明

工作流模块用于将脚本、模型和生成任务编排为可复用的可视化流程：

- **可视化编排**：通过拖拽节点和连接线构建生成流程，支持从输出端口连接到输入端口。
- **直接执行**：可在工作流列表页或编辑器中直接运行指定工作流。
- **运行快照**：每次执行都会保存节点快照、连线快照、节点输出、最终结果和执行日志。
- **结果管理**：支持查看执行详情、删除运行记录、基于历史快照重新执行，并可跳转回原工作流继续编辑。

## API 概览

基于 OpenAPI 规范，启动后端后访问 `/api/docs` 查看完整交互式文档。

### 认证与用户
| 接口 | 说明 |
|------|------|
| `POST /api/v1/auth/register` | 用户注册 |
| `POST /api/v1/auth/login` | 用户登录 |
| `POST /api/v1/auth/refresh` | 刷新 Token |
| `GET /api/v1/users/me` | 获取当前用户信息 |
| `PATCH /api/v1/users/me` | 更新个人资料 |

### 脚本与生成
| 接口 | 说明 |
|------|------|
| `POST /api/v1/scripts` | 创建脚本 |
| `GET /api/v1/scripts` | 获取脚本列表 |
| `POST /api/v1/scripts/polish` | 异步润色脚本 (LLM) |
| `POST /api/v1/generation/submit` | 提交生成任务 |
| `GET /api/v1/generation` | 查询任务列表 |
| `POST /api/v1/generation/{id}/cancel` | 取消任务 |
| `POST /api/v1/generation/{id}/rerun` | 重新运行任务 |
| `DELETE /api/v1/generation/{id}` | 删除任务 |
| `GET /api/v1/tasks/{id}/stream` | SSE 实时日志 (EventSource) |

### 工作流、执行结果与模型
| 接口 | 说明 |
|------|------|
| `POST /api/v1/workflows` | 保存工作流 |
| `GET /api/v1/workflows` | 获取工作流列表 |
| `GET /api/v1/workflows/{id}` | 获取工作流详情 |
| `PATCH /api/v1/workflows/{id}` | 更新工作流 |
| `DELETE /api/v1/workflows/{id}` | 删除工作流 |
| `POST /api/v1/workflow-runs/{workflow_id}/run` | 执行指定工作流 |
| `GET /api/v1/workflow-runs` | 获取工作流执行结果列表 |
| `GET /api/v1/workflow-runs/{id}` | 获取执行结果详情 |
| `POST /api/v1/workflow-runs/{id}/rerun` | 基于历史快照重新执行 |
| `DELETE /api/v1/workflow-runs/{id}` | 删除执行记录 |
| `GET /api/v1/models-info` | 查看可用模型 |
| `CRUD /api/v1/models-info/prompts` | 提示词模板增删改查 |

### 管理后台 (需管理员权限)
| 接口 | 说明 |
|------|------|
| `POST /api/v1/admin/users` | 创建新用户 |
| `GET /api/v1/admin/users` | 用户列表 |
| `PATCH /api/v1/admin/users/{id}/toggle-active` | 启用/禁用用户 |
| `PATCH /api/v1/admin/users/{id}/change-role` | 修改用户角色 |
| `CRUD /api/v1/admin/models` | 模型管理 |
| `CRUD /api/v1/admin/prompts` | 提示词管理 |
| `GET /api/v1/admin/stats` | 系统监控数据 |

## 配置 AI 模型

### 方式一：通过管理后台配置（推荐）

1. 使用管理员账户登录
2. 进入「管理后台」→「大模型管理」
3. 新建或编辑模型，填写：
   - 模型名称（如 `deepseek-chat`）
   - 显示名称
   - 模型类型（`llm` / `image_gen` / `video_gen`）
   - API 端点（如 `https://api.deepseek.com`）
   - API Key
   - 默认参数（JSON 格式）

### 方式二：通过环境变量配置

编辑 `backend/.env`：

```bash
# LLM (兼容 OpenAI API 协议)
LLM_ENDPOINT=https://api.deepseek.com
LLM_MODEL=deepseek-chat

# 图片生成 (兼容 OpenAI Images API)
IMAGE_GEN_ENDPOINT=https://api.openai.com/v1
IMAGE_GEN_MODEL=dall-e-3

# 视频生成 (兼容 OpenAI Chat Completions API)
VIDEO_GEN_ENDPOINT=https://api.openai.com/v1
VIDEO_GEN_MODEL=wan2.2
```

### 支持的模型服务

任何兼容 OpenAI API 协议的服务均可接入：

| 服务 | 端点示例 | 适用场景 |
|------|----------|----------|
| DeepSeek | `https://api.deepseek.com` | LLM 脚本润色 |
| OpenAI | `https://api.openai.com/v1` | LLM / 图片 / 视频 |
| Ollama (本地) | `http://localhost:11434/v1` | 本地 LLM |
| 自建服务 | `http://your-host:port/v1` | 自定义模型 |

## 前端界面特色

- **玻璃拟态设计**：所有卡片采用半透明 + 模糊背景效果
- **深色科技感主题**：渐变背景 + 发光元素 + 脉冲动画
- **响应式布局**：适配桌面和移动端
- **实时反馈**：SSE 日志流、任务进度条、状态徽章
- **可视化工作流**：拖拽式节点编辑器，支持从输出端口连接到输入端口
- **执行结果管理**：工作流执行记录可查看、删除、重新执行，并支持跳回原工作流编辑

## 常见问题

### Q: 启动后端报 `ModuleNotFoundError: No module named 'app'`？
A: 使用 `python app/main.py` 启动已自动处理路径问题；若使用其他方式，请确保在 `backend/` 目录下执行。

### Q: Celery 任务报 `InvalidRequestError: expression 'User' failed to locate a name`？
A: 已在 `celery_tasks.py` 中预导入所有模型，确保 SQLAlchemy 注册表完整。若仍出现，请重启 Worker。

### Q: 生成的图片无法展示（AccessDenied）？
A: 检查 MinIO bucket 策略是否设置为公开读取（`storage_service.py` 已自动配置）。

### Q: LLM 调用返回 404？
A: 检查模型端点是否正确。DeepSeek 端点为 `https://api.deepseek.com`（不带 `/v1` 后缀，OpenAI SDK 会自动补全）。

### Q: 刷新页面后用户登录状态丢失？
A: 已在 `main.js` 中通过 `authStore.fetchUser()` 自动恢复，Token 过期时会自动刷新。

### Q: 执行工作流返回 `ResponseValidationError`？
A: 工作流执行结果中的 `nodes_snapshot` 和 `edges_snapshot` 是数组结构，后端 schema 已定义为 `List[Dict[str, Any]]`。如果仍出现该错误，请重启 FastAPI 后端服务，确保最新代码已加载。

### Q: 工作流点击执行后在哪里查看结果？
A: 可以进入「执行结果」页面查看所有运行记录；也可以在工作流列表中点击某个工作流的「执行结果」按钮，页面会自动按该工作流筛选。

## License

MIT
