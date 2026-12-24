import streamlit as st
import requests
import pandas as pd

API_URL =  "http://localhost:8000"

st.title("포켓몬 도감")

try:
    requests.get(API_URL)
except requests.exceptions.ConnectionError:
    st.error("서버가 꺼져 있어요. 다른 터미털에서  uv run uvicorn main:app --reload 먼저 실행해 주세요")
    st.stop() # 여기서 멈취! 아래 코드를 실행하지 않음

st.header("포켓몬 찾기")
name = st.text_input("이름으로 찾기", placeholder="예: 피카츄").strip()

if name: # 이름을 입력했으면
    st.session_state["name_ko"] = name # 다른 페이지에서도 쓸 수 있게 저장
    st.switch_page("pages/1_상세보기.py") # 다른 페이지로 이동


st.header("도감 목록")
response = requests.get(f"{API_URL}/pokemon")
pokemon_df = pd.DataFrame(response.json())
st.dataframe(pokemon_df)
st.bar_chart(pokemon_df, x="name_ko", y="speed")