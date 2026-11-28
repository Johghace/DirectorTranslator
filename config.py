import os

# 推荐用环境变量，二选一
LLM_API_KEY = os.getenv("LLM_API_KEY", "")          # 例如 DeepSeek 的 key
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")

# 平台显示名 -> 内部键
PLATFORMS = {
    "即梦（简派·口语镜头流）": "jimeng",
    "TapNow（指令派）": "tapnow",
    "通用（结构化分镜）": "structured",
}

# 示例描述，点“示例”按钮随机填
EXAMPLES = [
    "女主站在雨里，镜头慢慢靠近她的脸，她抬头看天，很悲伤",
    "一个男人在昏暗的巷子里奔跑，镜头跟着他，画面很紧张",
    "清晨的湖边，老人坐在长椅上，远处有雾，镜头缓缓拉远",
    "女孩打开信封，手指微微发抖，眼睛慢慢睁大，特写",
    "教室后排，男生低头转笔，窗外阳光斜射进来，固定镜头",
    "夜里的便利店门口，两个人对视，霓虹灯反光，慢慢推近",
]