import sqlite3
import json
import requests
from fastapi import FastAPI, Request, HTTPException, Body
from fastapi.responses import JSONResponse

app = FastAPI(title="Flip PokeAPI Integration")

DB_PATH = "data.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS effect_entries (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            raw_id              TEXT    NOT NULL,
            user_id             TEXT    NOT NULL,
            pokemon_ability_id  INTEGER NOT NULL,
            effect              TEXT,
            language            TEXT,
            short_effect        TEXT
        )
    """)
    conn.commit()
    conn.close()


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.on_event("startup")
def on_startup():
    init_db()


@app.post("/api/v1/ability")
async def get_ability(payload: dict = Body(
    ...,
    example={
        "raw_id": "7dsa8d7sa9dsa",
        "user_id": "5199434",
        "pokemon_ability_id": "150"
    }
)):
    raw_id = payload.get("raw_id")
    user_id = payload.get("user_id")
    pokemon_ability_id = payload.get("pokemon_ability_id")

    if not raw_id or not user_id or not pokemon_ability_id:
        raise HTTPException(status_code=400, detail="raw_id, user_id, and pokemon_ability_id are required")

    # Fetch from PokeAPI
    poke_url = f"https://pokeapi.co/api/v2/ability/{pokemon_ability_id}"
    poke_response = requests.get(poke_url)

    if poke_response.status_code != 200:
        raise HTTPException(
            status_code=poke_response.status_code,
            detail=f"PokeAPI returned error for ability id '{pokemon_ability_id}'"
        )

    poke_data = poke_response.json()

    # Normalize: parse effect_entries
    effect_entries = poke_data.get("effect_entries", [])

    # Parse pokemon list
    pokemon_list = [p["pokemon"]["name"] for p in poke_data.get("pokemon", [])]

    # Store each effect entry into SQLite
    conn = get_db()
    cursor = conn.cursor()

    returned_entries = []

    for entry in effect_entries:
        effect = entry.get("effect")
        language = json.dumps(entry.get("language"))  # store as valid JSON string
        short_effect = entry.get("short_effect")

        cursor.execute("""
            INSERT INTO effect_entries (raw_id, user_id, pokemon_ability_id, effect, language, short_effect)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (raw_id, user_id, pokemon_ability_id, effect, language, short_effect))

        returned_entries.append({
            "effect": effect,
            "language": entry.get("language"),  # return original dict form
            "short_effect": short_effect
        })

    conn.commit()
    conn.close()

    return JSONResponse(content={
        "raw_id": raw_id,
        "user_id": user_id,
        "returned_entries": returned_entries,
        "pokemon_list": pokemon_list
    })
