from fastapi import FastAPI
import sqlite3
from pydantic import BaseModel
from dotenv import load_dotenv
from google import genai
import json
import uuid
from langchain.tools import tool
from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import InMemorySaver
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_google_genai import GoogleGenerativeAIEmbeddings

load_dotenv(override=True)
client = genai.Client()

MODEL = "gemini-3.5-flash-lite"
EMBED_MODEL = "gemini-embedding-001"

embeddings = GoogleGenerativeAIEmbeddings(model=EMBED_MODEL)

app = FastAPI()

# check_same_thread : 서버가 여러 요청을 나눠 처리해도 같은 연결을 쓰게 하도록
conn = sqlite3.connect("../app.db", check_same_thread=False)
conn.row_factory = sqlite3.Row

@app.get("/")
def home():
    return {"message": "포켓몬 도감 API"}

# 목록 조회하기 : GET /pokemon
@app.get("/pokemon")
def read_pokemon_list(limit: int = 10):
    cur = conn.cursor()
    cur.execute("SELECT * FROM pokemon LIMIT ?", [limit])
    result = []
    for row in cur.fetchall():
        result.append(dict(row))
    return result

# 하나 조회하기 : GET / pokemon / 포켓몬명
@app.get("/pokemon/{name_ko}")
def read_pokemon(name_ko: str):
    cur = conn.cursor()
    cur.execute("SELECT * FROM pokemon WHERE name_ko = ?", [name_ko])
    row = cur.fetchone()
    pokemon = dict(row)

    # type 추가하기
    cur.execute("SELECT type FROM pokemon_types WHERE pokemon_id = ?", [pokemon["id"]])
    types = []
    for row in cur.fetchall():
        types.append(row["type"])

    pokemon["type"] = ", ".join(types)
    return pokemon


class Pokemon(BaseModel):
    id: int
    name: str
    name_ko: str
    type: str
    attack: int
    speed: int

# 추가하기 POST / pokemon
@app.post("/pokemon", status_code=201) # 성공했을 때에 대한 상태코드 지정가능함
def create_pokemon(pokemon: Pokemon):
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO pokemon(id, name, name_ko, attack, speed)
    VALUES(?, ?, ?, ?, ?)
    """, (pokemon.id, pokemon.name, pokemon.name_ko, pokemon.attack, pokemon.speed))
    cur.execute("""
    INSERT INTO pokemon_types(pokemon_id, type)
    VALUES(?, ?)
    """, (pokemon.id, pokemon.type))
    conn.commit()
    return {"message": "추가 완료", "name": pokemon.name_ko}

# 수정하기 PUT /pokemon/번호
@app.put("/pokemon/{pokemon_id}")
def update_pokemon(pokemon_id: int, pokemon: Pokemon):
    cur = conn.cursor()
    cur.execute("""
    UPDATE pokemon SET name = ?, name_ko = ?, attack = ?, speed = ?
    WHERE id = ?
    """, (pokemon.name, pokemon.name_ko, pokemon.attack, pokemon.speed, pokemon_id))
    # 타입 바꾸기 -> 예전 타입들은 지우고 보낸 새로운 타입으로 추가
    cur.execute("DELETE FROM pokemon_types WHERE pokemon_id = ?",[pokemon_id])
    cur.execute("INSERT INTO pokemon_types (pokemon_id, type) VALUES (?, ?)", (pokemon_id, pokemon.type))
    conn.commit()
    return {"message": "수정 완료", "name": pokemon.name_ko}

# 삭제하기 DELETE /pokemon/번호
@app.delete("/pokemon/{pokemon_id}")
def delete_pokemon(pokemon_id: int):
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM pokemon WHERE id = ?", [pokemon_id])
        conn.commit()
    except Exception as e:
        print(e)
    return {"message": "삭제 완료"}

class ChatRequest(BaseModel): # 포켓몬 한글이름, 내가 하는 말, 앞 대화 번호
     name_ko: str
     message: str
     interaction_id: str | None = None

@tool
def find_pokemon(name_ko: str) -> str:
    """포켓몬 도감에서 한 마리를 찾아 분류, 타입, 능력치, 도감 설명을 알려 준다. name_ko는 한국어 이름 (예 : 피카츄, 꼬부기)"""
    conn = sqlite3.connect("../app.db")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT id, name_ko, category, hp, attack, defense, speed, description FROM pokemon WHERE name_ko = ?",
                [name_ko])
    row = cur.fetchone()
    if row is None:
        return f"{name_ko} : 도감에 없음"
    pokemon = dict(row)
    cur.execute("SELECT type FROM pokemon_types WHERE pokemon_id = ?", [pokemon["id"]])
    pokemon["types"] = []
    for type_row in cur.fetchall():
        pokemon["types"].append(type_row["type"])
    return json.dumps(pokemon, ensure_ascii=False)

@tool
def list_pokemon(type_name: str, min_speed: int) -> str:
    """타입이 같고 속도가 min_speed 이상인 포켓몬을 빠른 순서로 10마리까지 알려 준다. type_name은 영어 소문자 (예 : fire, water)"""
    conn = sqlite3.connect("../app.db")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("""
    SELECT p.name_ko, MAX(p.speed) AS speed FROM pokemon p
    JOIN pokemon_types t ON p.id = t.pokemon_id
    WHERE t.type = ? AND p.speed >= ?
    GROUP BY p.name_ko
    ORDER BY speed DESC
    LIMIT 10
    """, [type_name, min_speed])
    result = []
    for row in cur.fetchall():
        result.append(dict(row))
    return json.dumps(result, ensure_ascii=False)

@tool
def search_description(question: str) -> str:
    """도감 설명에서 질문과 뜻이 비슷한 포켓몬 2마리를 찾아 알려 준다. 이름 대신 생김새, 특징, 행동으로 물을 때 사용 (예 : 불을 뿜는 포켓몬)"""
    # 노트북에서 저장한 백터 저장소 불러옴
    store = InMemoryVectorStore.load("../pokemon_store.json", embeddings)
    found = []
    for doc, score in store.similarity_search_with_score(question, k=3):
        found.append({"name_ko": doc.metadata["name_ko"],
                      "description": doc.page_content,
                      "score": score})
    return json.dumps(found, ensure_ascii=False)

memory = InMemorySaver() # 대화 번호마다 앞 대화를 기억함 (서버를 다시 키면 지워짐)

# 대화하기 POST / chat
@app.post("/chat")
def chat(request: ChatRequest):
    cur = conn.cursor()
    cur.execute("SELECT * FROM pokemon WHERE name_ko = ?", [request.name_ko])
    row = cur.fetchone()
    pokemon = dict(row)

    role = f"""
    너는 포켓몬 {pokemon["name_ko"]}야. 분류는 {pokemon["category"]}야.
    도감 설명 : {pokemon["description"]}
    - 그 포켓몬이 된 것처럼 반말로 두세 문장만 말해
    - 다른 포켓몬이나 도감 내용이 필요하면 도구로 찾아보고 답해
    - 도구로도 찾을 수 없는 내용은 지어내지 말고 모른다고 말해
    """
    agent = create_agent(ChatGoogleGenerativeAI(model=MODEL), 
                         tools=[find_pokemon, list_pokemon, search_description],
                         system_prompt=role, checkpointer=memory)

    chat_id = request.interaction_id
    if chat_id is None: # 첫 질문일 시 uuid로 새 번호 만들기
        chat_id = str(uuid.uuid4())

    result = agent.invoke({"messages": [{"role": "user", "content": request.message}]},
                          {"configurable": {"thread_id": chat_id}})

    return {"answer": result["messages"][-1].text, "interaction_id": chat_id}

# 폴더는 cd pokemon
# 서버 실행 uv run uvicorn main:app --reload
# 화면 실행 uv run streamlit run app.py 