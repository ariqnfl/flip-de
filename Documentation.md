# Flip Data Engineer Test: FastAPI PokeAPI Integration

This repository contains the solution for the Flip Data Engineer Test. It implements a FastAPI backend that extracts specific Pokemon ability data from [PokeAPI](https://pokeapi.co/), normalizes the effect entries, and stores them in an SQLite database.

## 🚀 Approach & Justification

Per the requirements and to achieve maximum simplicity, performance, and maintainability, the following approach was taken:

### 1. Framework: FastAPI
The test explicitly requested **FastAPI in Python 3.9+**. 
* **Why:** FastAPI is one of the fastest Python web frameworks available. It natively supports asynchronous asynchronous programming (`async/await`) which is perfect for I/O bound operations like making external HTTP requests to a third-party API (PokeAPI).

### 2. Simplicity First: No ORM & Raw SQL
To maintain a high degree of simplicity and transparency, no complex Object-Relational Mapping (ORM) tools like SQLAlchemy or complex Pydantic models were used for this layer.
* **Why:** Using raw `sqlite3` string queries removes unnecessary overhead for simple `INSERT` and `SELECT` operations. It ensures that the application footprint remains extremely lightweight (a single `main.py` file) while directly demonstrating an understanding of relational database operations and table schemas.

### 3. Database: SQLite
* **Why:** SQLite is a serverless, zero-configuration database. It allows this test application to run natively without requiring a separate database server. The file `data.db` is generated dynamically upon the first startup. It provides a simple testing environment out of the box.

### 4. Normalization Strategy
The raw PokeAPI response contains a nested list of `effect_entries`. 
* **Why:** To fit a normalized relational database schema, we flatten this list so that each entry becomes its own row in the `effect_entries` table. The `language` object is safely inserted as a JSON string to preserve its nested `name` and `url` attributes natively.

---

## 🛠️ How to Run

### Method 1: Using Docker (Recommended)
This approach containerizes the application and requires no Python environment setup on your host machine.

1. Make sure you have Docker and Docker Compose installed.
2. Open a terminal in the root directory of this project.
3. Run the following command:
   ```bash
   docker-compose up --build
   ```
4. The application will be available at `http://localhost:8000`. 
5. The SQLite database `data.db` will be securely bound to your project folder using Docker volumes, meaning your data persists even if the container stops.

### Method 2: Running Locally (Python & pip)
1. Ensure you have Python 3.9+ installed.
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the FastAPI application using Uvicorn:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```
4. The application will be available at `http://localhost:8000`.

---

## 🧪 Testing the Endpoint

You can test the endpoint using the built-in Swagger UI provided by FastAPI:
1. Open your browser and go to: [http://localhost:8000/docs](http://localhost:8000/docs)
2. Expand the `POST /api/v1/ability` endpoint.
3. Click **"Try it out"**.
4. Paste the following JSON input into the Request Body block:

```json
{
  "raw_id": "7dsa8d7sa9dsa",
  "user_id": "5199434",
  "pokemon_ability_id": "150"
}
```
5. Click **"Execute"**. You should receive a `200 OK` response returning the flat structure and the list of Pokemon names.

---

## 🗄️ Checking the Database

Since we are using SQLite, the data is saved in a local file named `data.db`. You can query and verify the normalized data using the `sqlite3` command-line tool.

1. Open your terminal in the project directory.
2. Run the following command to see all stored records:
   ```bash
   sqlite3 data.db "SELECT * FROM effect_entries;"
   ```
3. Because the `language` field is stored safely as a JSON string, you can even query against it natively using SQLite's JSON functions:
   ```bash
   sqlite3 data.db "SELECT * FROM effect_entries WHERE json_extract(language, '$.name') = 'en';"
   ```
   *This will return only the English effect entries.*


---

# Data Ingestion Architecture

This diagram illustrates the architecture integrating our FastAPI application as the primary ingestion engine, utilizing an AWS S3 Data Lake for staging, PostgreSQL as the Operational Data Store (ODS), and Snowflake implementing a full Medallion Architecture (Bronze, Silver, Gold) powered by dbt for transformations.

```mermaid
flowchart TD
    %% -- Data Source --
    PokeAPI["PokeAPI (JSON)"]
    
    %% -- Ingestion Engine --
    FastAPI["Our FastAPI App\n(Data Ingestion & Normalization)"]
    PokeAPI -->|"REST API Call"| FastAPI

    %% -- Operational Data Store (ODS) --
    subgraph ODS ["Operational Data Store (ODS)"]
        Postgres[("PostgreSQL\n(Application DB)")]
    end
    FastAPI -->|"Insert Normalized Records"| Postgres

    %% -- Staging --
    subgraph Staging ["Staging / Data Lake"]
        S3[("AWS S3\n(Raw JSON/Parquet Files)")]
    end
    FastAPI -->|"Upload Raw Data"| S3

    %% -- Data Warehouse (Medallion Architecture) --
    subgraph DWH ["Snowflake Data Warehouse"]
        Bronze[("Bronze Layer\n(Raw Variant Tables)")]
        Silver[("Silver Layer\n(Conformed & Cleansed)")]
        Gold[("Gold Layer\n(Aggregated Data Marts)")]
    end

    S3 -->|"Snowpipe / COPY INTO"| Bronze
    Postgres -->|"Python Script / CDC / Replication (e.g., Fivetran)"| Bronze
    
    Bronze -- "dbt: Clean & Parse Variant" --> Silver
    Silver -- "dbt: Aggregations & Joins" --> Gold

    %% -- Consumption --
    subgraph Consumption ["Analytics"]
        Dashboards["BI Dashboards\n(Tableau / Metabase)"]
    end
    Gold --> Dashboards

    %% Styling
    classDef default fill:#f9f9f9,stroke:#333,stroke-width:2px;
    classDef aws fill:#ff9900,stroke:#232f3e,stroke-width:2px,color:white;
    classDef pg fill:#336791,stroke:#2b5478,stroke-width:2px,color:white;
    classDef sf fill:#29b5e8,stroke:#1d8cce,stroke-width:2px,color:white;
    
    class S3 aws;
    class Postgres pg;
    class Bronze,Silver,Gold sf;
```

## Architecture Flow

1. **Ingestion (FastAPI):** Our custom FastAPI application acts as the data producer. It fetches JSON from PokeAPI, normalizes it, and routes it to two destinations.
2. **ODS (PostgreSQL):** Used as the primary operational database to serve back normalized real-time transactions to users.
3. **Staging (AWS S3):** Used as a cheap, scalable Data Lake to store immutable historical raw data exactly as we received it.
4. **Data Warehouse (Snowflake & Medallion Architecture):**
   - **Ingestion to Bronze:** Raw files from S3 and CDC streams from PostgreSQL are landed into Snowflake's Bronze Layer (e.g. keeping JSON in a `VARIANT` column to preserve all nesting).
   - **Bronze to Silver:** We utilize `dbt` to flatten the raw variant column, cleanse the data, handle nulls, cast to formal strict data types, and enforce primary keys.
   - **Silver to Gold:** Further transformations via `dbt` are used to build specific reporting tables, analytical views, and dimensional models (Star Schema) tailored for end-user metrics.
5. **Consumption:** BI tools directly query the Gold Layer for analytics without having to parse complex JSON or affect the operational PostgreSQL database.
