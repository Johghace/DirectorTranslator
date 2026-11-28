import streamlit as st
import pandas as pd
import json
import os

# 尝试从环境变量获取，如果没有就用空字符串
API_KEY = os.getenv("LLM_API_KEY", "")
BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1")
MODEL = os.getenv("LLM_MODEL", "deepseek-chat")

# 尝试从 Streamlit secrets 读取（云端部署时用），并做安全处理
try:
    if "LLM_API_KEY" in st.secrets:
        API_KEY = st.secrets["LLM_API_KEY"]
    if "LLM_BASE_URL" in st.secrets:
        BASE_URL = st.secrets["LLM_BASE_URL"]
    if "LLM_MODEL" in st.secrets:
        MODEL = st.secrets["LLM_MODEL"]
except Exception:
    # 本地没有 secrets.toml 文件时，忽略报错，继续使用环境变量或空值
    pass

# 设置网页标题和图标
st.set_page_config(page_title="导演术语转译工具", page_icon="🎬", layout="wide")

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
      "光影色彩": "冷色调/暖色调/逆光/顶光等",
      "平台提示词": "生成给AI视频平台的提示词"
    }
  ]
}
要求：使用专业导演术语；不确定的字段填“未指定”；根据文本逻辑自动拆分镜头数量（1-5个）。"""


def translate_text(user_text, platform):
    # 如果当前没有 API Key，直接走本地规则演示模式
    if not API_KEY:
        return _rule_translate(user_text, "未配置API Key，使用本地规则演示模式")

    try:
        from openai import OpenAI
        client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

        resp = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"目标平台：{platform}\n文本：{user_text}"},
            ],
            temperature=0.3,
            response_format={"type": "json_object"},
        )
        data = json.loads(resp.choices[0].message.content)
        shots = data.get("分镜列表", [])
        return {"分镜列表": shots, "_source": "大模型智能拆解"}
    except Exception as e:
        return _rule_translate(user_text, f"大模型调用失败({e})，转用规则兜底")


def _rule_translate(user_text, source_msg):
    import re
    sentences = re.split(r'[。！？\n]', user_text)
    shots = []
    idx = 1
    for s in sentences:
        if not s.strip(): continue
        shots.append({
            "镜头序号": f"镜头{idx}",
            "画面内容": s.strip(),
            "景别": "未指定",
            "运镜": "未指定",
            "光影色彩": "未指定",
            "平台提示词": s.strip() + "，电影感，高质量，避免畸变。"
        })
        idx += 1
    return {"分镜列表": shots, "_source": source_msg}


# ---------------- 网页界面设计 ----------------
st.title("🎬 自然语言 → 导演分镜智能转译工具")
st.markdown("欢迎使用！输入一段故事，AI 将自动为您拆解分镜并生成 AI 视频平台提示词。")

# 侧边栏
with st.sidebar:
    st.header("⚙️ 设置")
    platform = st.selectbox("目标平台", ["即梦 (Jimeng)", "TapNow", "通用结构化"])
    st.info("💡 提示：如果未配置 API Key，系统将使用「本地规则拆分」演示模式。")
    if not API_KEY:
        st.warning("当前未配置大模型 API Key，无法进行专业景别/运镜识别。")

# 主界面
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("1. 输入文本")
    user_input = st.text_area(
        "描述你的故事或画面（支持多句话）：",
        height=200,
        placeholder="例如：男主在街头奔跑，很焦急。突然他停下来，看着前方。特写他震惊的眼睛。"
    )

    generate_btn = st.button("🚀 生成分镜", type="primary", use_container_width=True)

with col2:
    st.subheader("2. 分镜结果")
    if generate_btn:
        if not user_input.strip():
            st.error("请先输入内容！")
        else:
            with st.spinner("AI 正在拆解分镜，请稍候..."):
                result = translate_text(user_input, platform)
                st.session_state['result'] = result

    # 如果已经有结果了，就展示出来
    if 'result' in st.session_state:
        res = st.session_state['result']
        st.caption(f"转译来源：{res['_source']}")

        shots = res.get("分镜列表", [])
        if shots:
            df_data = []
            for s in shots:
                df_data.append({
                    "镜头": s.get("镜头序号"),
                    "画面内容": s.get("画面内容"),
                    "景别": s.get("景别"),
                    "运镜": s.get("运镜"),
                    "光影": s.get("光影色彩")
                })
            st.dataframe(pd.DataFrame(df_data), use_container_width=True, hide_index=True)

            st.divider()
            st.subheader("3. 复制提示词")
            shot_options = [f"{s['镜头序号']}: {s['画面内容'][:10]}..." for s in shots]
            selected_shot_str = st.selectbox("选择要复制的镜头：", shot_options)
            selected_idx = shot_options.index(selected_shot_str)

            selected_prompt = shots[selected_idx].get("平台提示词")
            st.code(selected_prompt, language="text")

        else:
            st.info("未能生成有效分镜，请重试。")