# Flip Data Engineer Test: FastAPI PokeAPI Integration

A FastAPI backend that extracts specific Pokemon ability data from [PokeAPI](https://pokeapi.co/), normalizes the effect entries, and stores them in an SQLite database.

## Features
- **FastAPI**: High-performance asynchronous API.
- **SQLite**: Local database to store normalized effect entries built-in.
- **Dockerized**: Easy to run and deploy using Docker Compose.

## Prerequisites
- Docker & Docker Compose
- Python 3.9+ (if running locally without Docker)

## How to Run

### Using Docker (Recommended)
```bash
docker-compose up --build
```
The API will be accessible at `http://localhost:8000`.
API documentation (Swagger UI) is available at `http://localhost:8000/docs`.

### Local Execution
```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

## API Usage

**POST** `/api/v1/ability`

Example Request Body:
```json
{
  "raw_id": "7dsa8d7sa9dsa",
  "user_id": "5199434",
  "pokemon_ability_id": "150"
}
```

## Database Verification
Data is stored locally in `data.db`. You can query it using sqlite3:
```bash
sqlite3 data.db "SELECT * FROM effect_entries;"
```
