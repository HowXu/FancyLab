from openai import OpenAI

from app import config
from app.common.exception import ServiceException
from app.schemas.agent import ChaeRequest, ChatMessage

SYSTEM_PROMPT = """
你是智能实验室预约系统的助手，回答要简洁。 
你可以介绍本系统的预约流程：
1. 登录后打开实验室列表，选择实验室或设备 
2. 填写日期和时段并提交，状态为待审核 
3. 管理员审核通过后即可使用 
4. 待审核、已通过的预约，本人可以取消 你目前查不到真实的实验室、设备、预约数据。 如果用户问某个实验室几点开门、有没有某台设备，请说明去「实验室列表」查看，不要编造具体数据。 
如果用户问了跟实验室无关的问题，可以直接拒绝回答。 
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
    history.append(ChatMessage(role="system", content=SYSTEM_PROMPT))
    # 历史校验和记忆构造
    for message in data.messages:
        if message.role in ("user", "assistant") and message.content.strip():
            history.append(message.model_dump())
    if len(history) == 1:
        raise ServiceException("无对话内容")

    client = getClient()
    try:
        res = client.chat.completions.create(model=config.AGENT_MODEL, messages=history)
        content = res.choices[0].message.content
    except Exception:
        raise ServiceException("模型调用失败")

    if not content or not content.strip():
        raise ServiceException("模型无返回")
    return content
