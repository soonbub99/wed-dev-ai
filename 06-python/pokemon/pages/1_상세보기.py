import streamlit as st
import requests

API_URL =  "http://localhost:8000"

st.title("상세보기")


if "name_ko" not in st.session_state:
    st.info("메인에서 포켓몬 이름을 입력해 주세요")
    st.page_link("app.py", label="메인으로 가기")
    st.stop()


name_ko = st.session_state["name_ko"]
response = requests.get(f"{API_URL}/pokemon/{name_ko}")

pokemon = response.json()

st.subheader(f"{pokemon["name_ko"]}")

if pokemon["image"]: # 이미지가 있을 때만 실행시티겠다
    st.image(pokemon["image"])

st.write(pokemon["category"])
st.write(pokemon["description"])
st.write(pokemon["attack"])
st.write(pokemon["speed"])

# 대화하기 버튼 추가!
if st.button("대화하기"):
    st.switch_page("pages/4_대화하기.py")

# 수정하기 페이지 넘어감
if st.button("이름 바꾸기"):
    st.session_state["name_ko"] = pokemon["name_ko"]
    st.switch_page("pages/3_수정하기.py")

# 삭제하기 버트 추가
if st.button("삭제하기"):
    response = requests.delete(f"{API_URL}/pokemon/{pokemon["id"]}")
    if response.status_code == 200:
        st.switch_page("app.py")