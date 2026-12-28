import requests
import streamlit as st

API_URL = "http://localhost:8000"

st.title("대화하기")

if "name_ko" not in st.session_state:
    st.info("메인에서 포켓몬 이름을 입력해 주세요")
    st.page_link("app.py", label="메인으로 가기")
    st.stop()

name_ko = st.session_state["name_ko"]
st.subheader(f"대화 상대 : {name_ko}")

if st.session_state.get("chat_name") != name_ko:
    st.session_state["chat_name"] = name_ko
    st.session_state["chat_messages"] = []
    st.session_state["interaction_id"] = None

for message in st.session_state["chat_messages"]:
    with st.chat_message(message["role"]):
        st.write(message["text"])

text = st.chat_input("말을 걸어 보세요")
if text:
    with st.chat_message("user"):
        st.write(text)
    response = requests.post(f"{API_URL}/chat", json={
        "name_ko": name_ko,
        "message": text,
        "interaction_id": st.session_state["interaction_id"],
    })
    if response.status_code == 200:
        result = response.json()
        with st.chat_message("assistant"):
            st.write(result["answer"])
        st.session_state["chat_messages"].append({"role": "user", "text": text})
        st.session_state["chat_messages"].append({"role": "assistant", "text": result["answer"]})
        st.session_state["interaction_id"] = result["interaction_id"]
    else:
        st.error("대화하지 못했어요. 서버 터미널을 확인해 주세요")
