from openai import OpenAI

from app import config
from app.common.exception import ServiceException
from app.schemas.agent import ChaeRequest, ChatMessage
from app.services import kb_service

SYSTEM_PROMPT = """
你是智能实验室预约系统的助手，回答要简洁。
如果下面提供了实验室资料，请依据资料回答，不要编造资料里没有的时间、规则、设备。
你目前查不到真实的实验室空闲、设备库存、预约记录。
如果用户问现在哪些实验室能约、某台设备此刻有没有空，请说明去「实验室列表」查看。 
除了实验室相关的问题之外，不要回复无关的问题。 
"""


def getClient():
    if not config.AGENT_KEY:
        raise ServiceException("未在后端设置API KEY")
    if not config.AGENT_URL:
        raise ServiceException("未在后端设置AGENT URL")
    return OpenAI(api_key=config.AGENT_KEY, base_url=config.AGENT_URL)


def chat(data: ChaeRequest):
    if not data.messages:
        raise ServiceException("错误的请求")
    history = []
    history.append(ChatMessage(role="system", content=SYSTEM_PROMPT).model_dump())
    # 历史校验和记忆构造
    for message in data.messages:
        if message.role in ("user", "assistant") and message.content.strip():
            history.append(message.model_dump())
    if len(history) == 1:
        raise ServiceException("无对话内容")

    question = next(
        (item["content"] for item in reversed(history) if item["role"] == "user"), ""
    )
    knowledge = kb_service.local_search(question)
    print(knowledge)
    if knowledge:
        history.append(
            ChatMessage(
                role="system", content="\n\n以下为检索到的实验室资料: \n" + knowledge
            ).model_dump()
        )
    client = getClient()
    try:
        res = client.chat.completions.create(model=config.AGENT_MODEL, messages=history)
        content = res.choices[0].message.content
    except Exception:
        raise ServiceException("模型调用失败")

    if not content or not content.strip():
        raise ServiceException("模型无返回")
    return content
