import streamlit as st
import requests

API_URL =  "http://localhost:8000"

st.title("이름 바꾸기")

if "name_ko" not in st.session_state:
    st.info("메인에서 포켓몬을 입력한 뒤 상세보기에서 [이름 바꾸기]를 눌러 주세요")
    st.page_link("app.py", label="메인으로 가기")
    st.stop()

name_ko = st.session_state["name_ko"]
pokemon = requests.get(f"{API_URL}/pokemon/{name_ko}").json()
new_name_ko = st.text_input("한글 이름", value=pokemon["name_ko"])

if st.button("수정"):
    response = requests.put(f"{API_URL}/pokemon/{pokemon["id"]}", json={
       "id": pokemon["id"],
       "name": pokemon["name"],
       "name_ko": new_name_ko,
       "type": pokemon["type"],
       "attack": pokemon["attack"],
       "speed": pokemon["speed"]
    })
    if response.status_code == 200:
        st.session_state["name_ko"] = new_name_ko
        st.switch_page("pages/1_상세보기.py")

