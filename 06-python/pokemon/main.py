from fastapi import FastAPI
import sqlite3
from pydantic import BaseModel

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
