"""ERSS 검색 에이전트 채팅 UI.

실행: streamlit run app.py
"""
import streamlit as st

from erss_agent.agent import ERSSAgent
from erss_agent.config import Config

st.set_page_config(page_title="ERSS 검색 에이전트", page_icon="🔍", layout="wide")
st.title("ERSS 검색 에이전트")
st.caption("오디오 파라미터(acdb, qwsp), 바이너리, CL을 자연어로 검색하세요.")

missing = Config.validate()
if missing:
    st.error(f".env에 다음 설정이 누락되었습니다: {', '.join(missing)}")
    st.info("`.env.example`을 `.env`로 복사한 뒤 값을 채워주세요.")
    st.stop()

if "agent" not in st.session_state:
    st.session_state.agent = ERSSAgent()
if "history" not in st.session_state:
    st.session_state.history = []

for role, content in st.session_state.history:
    with st.chat_message(role):
        st.markdown(content)

if prompt := st.chat_input("예: SM-S931 최신 바이너리에서 acdb_cal.acdb 찾아줘"):
    st.session_state.history.append(("user", prompt))
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("ERSS 검색 중..."):
            try:
                answer = st.session_state.agent.chat(prompt)
            except Exception as exc:
                answer = f"오류가 발생했습니다: {exc}"
        st.markdown(answer)
    st.session_state.history.append(("assistant", answer))
