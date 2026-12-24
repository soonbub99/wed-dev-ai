import streamlit as st
import requests

API_URL =  "http://localhost:8000"

st.title("포켓몬 추가하기")

with st.form("add_form"):
    id = st.number_input("번호", min_value=1, value=1225)
    name = st.text_input("영어 이름")
    name_ko = st.text_input("한글 이름")
    type = st.text_input("타입", value="ice") # value : 처음부터 값을 넣고 시작
    attack = st.number_input("공격", min_value=0)
    speed = st.number_input("속도", min_value=0)
    add_button = st.form_submit_button("추가")

if add_button:
    response = requests.post(f"{API_URL}/pokemon", json={
        "id": id,
        "name": name,
        "name_ko": name_ko,
        "type": type,
        "attack": attack,
        "speed": speed
    })
    if response.status_code == 201:
        st.session_state["name_ko"] = name_ko
        st.switch_page("pages/1_상세보기.py")