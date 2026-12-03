import hashlib
import json
import logging

from redis import Redis, RedisError

from app import config

log = logging.getLogger(__name__)
client = Redis.from_url(
    config.REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=0.25,
    socket_timeout=0.25,
)

PREFIX = "fancylab:v1:"  # namespace


def digest(*parts):
    # 序列化后算摘要
    data = json.dumps(parts, ensure_ascii=False, separators=(",", ":"))
    # sha256作为键的一部分
    return hashlib.sha256(data.encode()).hexdigest()


# 封装redis函数
def call(method, *args, **kwargs):
    try:
        return method(*args, **kwargs)
    except RedisError as exc:
        log.warning("Redis unavalaible: %s", type(exc).__name__)
        return None


def page_key(group: str, *params):
    # 这个键存一张列表的当前版本
    version_key = f"{PREFIX}version:{group}"
    version = call(client.get, version_key)
    if version is None:
        from uuid import uuid4

        # nx=True键不存在才写
        call(client.set, version_key, uuid4().hex, nx=True)
        version = call(client.get, version_key)
    if version is not None:
        # 版本+分页条件筛选
        return f"{PREFIX}page:{group}:{version}:{digest(*params)}"

def invalidate_pages(group: str):
    from uuid import uuid4
    # 换一个随机的版本，后续就不会查询旧的页面
    call(client.set, f"{PREFIX}version:{group}", uuid4().hex)
