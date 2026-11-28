import json
import os
import re
from config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL

SYSTEM_PROMPT = """你是戏剧影视导演专业的资深分镜师。
请将用户输入的文本，拆解为多个连续的镜头（分镜），只输出 JSON，不要解释。
输出格式必须为：
{
  "分镜列表": [
    {
      "镜头序号": "镜头1",
      "画面内容": "描述该镜头发生的事",
      "景别": "特写/近景/中景/全景/远景等",
      "运镜": "推镜/拉镜/摇镜/固定/跟拍等",
      "机位角度": "平视/仰拍/俯拍/过肩等",
      "光影色彩": "冷色调/暖色调/逆光/顶光等",
      "构图": "中心构图/三分法/对称等",
      "平台提示词": "生成给AI视频平台的英文或中文提示词"
    }
  ]
}
要求：使用专业导演术语；不确定的字段填“未指定”；根据文本逻辑自动拆分镜头数量（1-5个）。"""


def _get_client():
    if not LLM_API_KEY:
        return None
    try:
        from openai import OpenAI
        return OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)
    except Exception:
        return None


def translate(user_text: str, platform: str = "jimeng", style: str = "simple") -> dict:
    client = _get_client()
    if client is not None:
        try:
            resp = client.chat.completions.create(
                model=LLM_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"目标平台：{platform}\n文本：{user_text}"},
                ],
                temperature=0.3,
                response_format={"type": "json_object"},
            )
            raw = resp.choices[0].message.content
            data = json.loads(raw)
            # 确保有分镜列表
            if "分镜列表" not in data:
                raise ValueError("模型未返回分镜列表")

            # 为每个镜头生成具体的平台模板
            for shot in data["分镜列表"]:
                shot["平台提示词"] = build_platform_prompt(shot, platform)

            return {"分镜列表": data["分镜列表"], "_source": "LLM 智能拆解"}
        except Exception as e:
            return _rule_translate(user_text, f"LLM失败({e})")

    return _rule_translate(user_text, "未配置API Key，使用规则兜底")


def _rule_translate(user_text: str, source_msg: str) -> dict:
    # 没有API时，按标点符号简单拆分句子，模拟分镜
    sentences = re.split(r'[。！？\n]', user_text)
    shots = []
    idx = 1
    for s in sentences:
        if not s.strip(): continue
        shots.append({
            "镜头序号": f"镜头{idx}",
            "画面内容": s.strip(),
            "景别": "未指定（需配API自动识别）",
            "运镜": "未指定",
            "机位角度": "未指定",
            "光影色彩": "未指定",
            "构图": "未指定",
            "平台提示词": s.strip() + "，电影感，高质量。"
        })
        idx += 1
    return {"分镜列表": shots, "_source": source_msg}


def build_platform_prompt(data: dict, platform: str) -> str:
    def v(k):
        x = data.get(k, "")
        return "" if x in ("", "未指定") else x

    if platform == "jimeng":
        parts = [v("画面内容"), v("景别"), v("运镜"), v("光影色彩"), v("构图")]
        body = "，".join([p for p in parts if p])
        return f"{body}。画面自然，避免畸变、水印。"
    elif platform == "tapnow":
        return f"生成视频：{v('画面内容')}。景别{v('景别')}，运镜{v('运镜')}。保持角色一致。"
    else:
        return f"【{v('镜头序号')}】{v('画面内容')}。{v('景别')}，{v('运镜')}，{v('光影色彩')}。"