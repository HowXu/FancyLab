# FancyLab：从零手打 Redis

这是一份参考实现，不是已经接好的功能。按 0 → 4 做，每做完一节再做下一节。MySQL 仍保存用户、实验室、设备和预约；Redis 不参与授权判断、预约冲突检查或数据库事务。

## 0. 跑通一个 Redis

在宿主机运行（仅供本机开发，不要把无密码端口暴露到公网）：

```sh
docker run -d --name fancylab-redis \
  -p 127.0.0.1:6379:6379 -v fancylab-redis-data:/data \
  redis:7-alpine redis-server --appendonly yes
docker exec fancylab-redis redis-cli PING        # PONG
docker exec fancylab-redis redis-cli SET practice hello EX 30
docker exec fancylab-redis redis-cli GET practice
docker exec fancylab-redis redis-cli TTL practice # 约 30 秒，过期后为 -2
```

再次使用只需 `docker start fancylab-redis`，停止用 `docker stop fancylab-redis`。已存在同名容器时不要再 `run`。宿主机的后端使用 `redis://127.0.0.1:6379/0`；如果后端也在容器里，把 Redis 加入后端所在的用户自定义网络，然后改用 `redis://fancylab-redis:6379/0`。容器内的 `localhost` 指它自己。

```sh
cd backend
uv add redis
```

在本地后端的环境配置加入 `REDIS_URL=redis://127.0.0.1:6379/0`。创建 `backend/app/services/redis_store.py`：

```python
import hashlib
import json
import logging
import os

from redis import Redis
from redis.exceptions import RedisError

log = logging.getLogger(__name__)
client = Redis.from_url(os.environ['REDIS_URL'], decode_responses=True,
                        socket_connect_timeout=0.25, socket_timeout=0.25)
PREFIX = 'fancylab:v1:'


def digest(*parts):
    data = json.dumps(parts, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(data.encode()).hexdigest()


def call(method, *args, **kwargs):
    try:
        return method(*args, **kwargs)
    except RedisError as exc:
        log.warning('Redis unavailable: %s', type(exc).__name__)
        return None
```

`app.config` 在正常应用启动时负责加载 `backend/.env`；单独在 REPL 测这个模块时先 `from app import config` 或先导出 `REDIS_URL`。一个进程复用一个客户端。不要在请求里建连接，也不要在启动时强制 `PING`，否则缓存故障可能拖垮整个应用。

## 1. 单条实验室详情：先查缓存，再查 MySQL

文件：`backend/app/services/lab_service.py`。新增 `from app.services import redis_store as rs`。替换 `get_lab`：

```python
def get_lab(db: Session, lab_id: int):
    key = f'{rs.PREFIX}lab:{lab_id}'
    cached = rs.call(rs.client.get, key)
    if cached is not None:
        return LabResponse.model_validate_json(cached)
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise ServiceException('实验室不存在')
    result = LabResponse.model_validate(lab)
    rs.call(rs.client.set, key, result.model_dump_json(), ex=60)
    return result
```

在同文件 `update_lab`、`delete_lab` 的 `db.commit()` **之后**各加一行；`create_lab` 不必清详情，因为这里只缓存找到的记录。

```python
    rs.call(rs.client.delete, f'{rs.PREFIX}lab:{lab_id}')
```

验证：从 `/docs` 或前端登录，选一个真实的测试实验室 ID，连续请求 `GET /api/labs/{lab_id}`。假设 ID 是 1：

```sh
docker exec fancylab-redis redis-cli GET fancylab:v1:lab:1
docker exec fancylab-redis redis-cli TTL fancylab:v1:lab:1
```

第一次写入 JSON；第二次命中时 TTL 继续倒数，不回到 60。管理员改名后、再次读详情之前，键应该不存在。停 Redis 后仍能读到 MySQL 的数据。缓存不是强一致的：并发读写或写库后 Redis 不可用时，旧值可能留到 TTL 到期。不要用它决定能不能预约。

## 2. 分页：不枚举旧键，用版本隔离旧页

实验室列表的参数是 `page / page_size / status / keywords`；设备列表是 `page / page_size / keywords / lab_id`。漏掉过滤条件会把 A 页返回给 B 请求。一次写入可能改变总数和排序，不能只删「第一页」。

在 `redis_store.py` 追加：

```python
def page_key(group, *params):
    version_key = f'{PREFIX}version:{group}'
    version = call(client.get, version_key)
    if version is None:
        # 新库或版本键被逐出时也不能重新命中历史页。
        from uuid import uuid4
        call(client.set, version_key, uuid4().hex, nx=True)
        version = call(client.get, version_key)
    if version is not None:
        return f'{PREFIX}page:{group}:{version}:{digest(*params)}'


def invalidate_pages(group):
    from uuid import uuid4
    call(client.set, f'{PREFIX}version:{group}', uuid4().hex)
```

在 `lab_service.get_lab_page_list` 开头插入：

```python
    key = rs.page_key('labs', page, page_size, status, keywords)
    cached = rs.call(rs.client.get, key) if key else None
    if cached is not None:
        return PageResponse.model_validate_json(cached)
```

保留原 SQL，把末尾 `return PageResponse(...)` 改为 `result = PageResponse(...)`，然后：

```python
    if key:
        rs.call(rs.client.set, key, result.model_dump_json(), ex=45)
    return result
```

在 `equipment_service.py` 也导入 `rs`。在 `get_equipment_page_list` 原查询前使用同一段读缓存代码，只替换第一行：

```python
    key = rs.page_key('equipment', page, page_size, keywords, lab_id)
```

该函数已有一个 `result` 列表，其末行 `return PageResponse(list=result, total=total)` 换为：

```python
    response = PageResponse(list=result, total=total)
    if key:
        rs.call(rs.client.set, key, response.model_dump_json(), ex=45)
    return response
```

在下列函数 `db.commit()` 后加对应调用，保留第一节的详情失效代码：

| 文件与函数 | 加入的代码 |
|---|---|
| `lab_service.create_lab` | `rs.invalidate_pages('labs')` |
| `lab_service.update_lab`、`delete_lab` | 各加 `rs.invalidate_pages('labs')` 和 `rs.invalidate_pages('equipment')` |
| `equipment_service.create_equipment`、`update_equipment`、`delete_equipment` | `rs.invalidate_pages('equipment')` |

设备页里包含 `lab_name`，所以实验室改名需要同时失效设备页。版本本身不设 TTL，旧页 45 秒后自行消失。`PageResponse.list` 的类型目前是 `Any`，命中时元素会是字典；这里面向 HTTP 返回 JSON，不要把命中结果当 ORM 对象拿去写库。

验证：从页面分别切换页码、关键词和实验室，比较 `total` 和列表，并检查不同键。改一个测试实验室名称，确认设备页显示新名称，且版本值变化：

```sh
docker exec fancylab-redis redis-cli --scan --pattern 'fancylab:v1:page:*'
docker exec fancylab-redis redis-cli MGET fancylab:v1:version:labs fancylab:v1:version:equipment
```

Redis 停机时两个列表都应该能翻页；写库成功而失效通知失败时，恢复后可能看到短暂旧页。

## 3. 知识库：只缓存检索文本，不缓存 Agent 回答

`backend/app/services/kb_service.py` 的 `search` 有三条正常路径：本地向量、纯 BM25、远程向量加重排。远程失败时原函数仍会返回降级结果；不能在外层盲目缓存所有返回值。保留 `local_search` 和原来的异常处理，只修改 `search`。导入 `from app.services import redis_store as rs`。

1. 保留 `question.strip()` 和空问题判断；把原来的 `if config.KB_SEARCH_MODE == "local": return local_search(question)` 删除。保留 `docs = read_chunks(KB_DIR)` 和空文档判断，在其后插入：

```python
    mode = ('local' if config.KB_SEARCH_MODE == 'local' else
            'remote' if _remote is not None else 'bm25')
    key = rs.PREFIX + 'kb:' + rs.digest(
        'rank-v1', mode, config.EMBED_MODEL, config.RERANK_MODEL,
        config.FLOW_URL, docs, question,
    )
    cached = rs.call(rs.client.get, key)
    if cached is not None:
        return cached
    if mode == 'local':
        result = local_search(question)
        if result:
            rs.call(rs.client.set, key, result, ex=300)
        return result
    cacheable = True
```

2. 在原 `except (httpx.HTTPError, ValueError, TimeoutError) as exc:` 块内加 `cacheable = False`。保留日志和降级排名。在 `search` 的末尾用以下代码替换原 `return`：

```python
    result = '\n\n'.join(docs[i] for i in ranking[:2])
    if cacheable and result:
        rs.call(rs.client.set, key, result, ex=300)
    return result
```

`docs` 进入摘要，知识库文件变更就会换键。本地嵌入模型或排名算法变更时手动递增 `rank-v1`。只缓存公共知识库片段，不要在这里缓存面向某个用户的工具调用、聊天记录、预约或令牌。

验证：在 `backend/` 执行 `uv run python -c 'from app.services.kb_service import search; print(search("开放时间")); print(search("开放时间"))'`。这是无远程客户端的单进程冒烟检查（remote 模式时走 BM25）。用 `docker exec fancylab-redis redis-cli --scan --pattern 'fancylab:v1:kb:*'` 检查键；要验证没有重复计算，可给 `bm25` 临时加调用计数，换一个新问题连续查两次，计数应只增加一次。远程路径在 `retrieval_client()` 上下文中验证；模拟重排抛 `httpx.TimeoutException` 时应有降级结果，但新问题不写入缓存。停 Redis 后搜索按原有策略工作。

## 4. 登录：固定窗口失败计数

这是限流练习，不是账号封禁。按用户名（去除两端空白并大小写折叠后取摘要）计数，五次密码错误后，窗口内的后续请求返回 HTTP 429。成功后清计数。账号级限流可能误伤被人反复尝试的账号；实际部署应再考虑网关限流、监控和账号名的数据库排序规则。仅对登录做，不改注册或 JWT 校验。

文件：`backend/app/services/auth_service.py`。导入 `from fastapi import HTTPException` 和 `from app.services import redis_store as rs`。在函数外加：

```python
LOGIN_FAILURE = '''
local n = redis.call('INCR', KEYS[1])
if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return n
'''
```

把 `login` 换为：

```python
def login(db: Session, data: LoginRequest):
    key = rs.PREFIX + 'login-fail:' + rs.digest(data.username.strip().casefold())
    failures = rs.call(rs.client.get, key)
    if failures is not None and int(failures) >= 5:
        raise HTTPException(status_code=429, detail='尝试过于频繁，请稍后再试')

    user = db.query(User).filter(User.username == data.username).first()
    if not user or not verify_password(data.password, user.password):
        rs.call(rs.client.eval, LOGIN_FAILURE, 1, key, 60)
        raise ServiceException(message='Wrong account or password')
    if user.status != 1:
        raise ServiceException(message='The account is banned')

    rs.call(rs.client.delete, key)
    token = create_access_token(user.id)
    return LoginResponse(token=token, user=UserResponse.model_validate(user))
```

Lua 让首个失败的 `INCR` 和 `EXPIRE` 一起完成，不会留下永不过期的计数；后续失败不续期。这个实现不串行化并发密码验证，已经在途的请求可能多于五个。Redis 故障时本练习选择放行到**原有的密码和账号状态校验**，不是免密登录。若限流是强制安全要求，不能把这种降级策略直接用于生产。

验证：用专门的本地测试账号在 `/docs` 请求 `POST /api/sessions`。先错两次再正确登录，键应消失；再错五次，第六次即使密码正确也应得到 HTTP 429。一分钟后正确密码可登录。可用下面的命令找计数键，然后用 `TTL 键名` 看剩余秒数：

```sh
docker exec fancylab-redis redis-cli --scan --pattern 'fancylab:v1:login-fail:*'
```

## 收尾检查

依次检查冷缓存、命中、写库后的失效、TTL 到期和 Redis 停机。失效测试用专门创建的实验室和设备；不要在已有业务数据上尝试删除，也不要用 `FLUSHALL` 清缓存。运行后端测试时设置 `REDIS_URL`，给测试环境单独的 Redis 实例或数据库编号，不要连开发缓存。
