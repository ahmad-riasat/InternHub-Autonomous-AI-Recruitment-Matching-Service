import os
import time
from datetime import datetime, timezone
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING
from pymongo.operations import SearchIndexModel
from pymongo.errors import OperationFailure

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("DB_NAME", "internhub")
VECTOR_INDEX_NAME = os.getenv("VECTOR_INDEX_NAME", "vector_index")

if not MONGODB_URI:
    raise ValueError("MONGODB_URI not found in .env file!")

client = MongoClient(MONGODB_URI)
db = client[DB_NAME]


# @requires: db is connected to a writable MongoDB database
# @effects: drops all non-system collections in DB_NAME
def wipe_all_collections():
    print(f"1. Dropping all existing collections in `{DB_NAME}`...")
    existing = db.list_collection_names()
    for name in existing:
        if not name.startswith("system."):
            db.drop_collection(name)
            print(f"   - Dropped `{name}`")
    print("   Database is now completely empty.\n")


# @requires: DB_NAME has no conflicting existing collections
# @effects: creates all 8 normalized collections and their unique/secondary indexes
def init_clean_schema():
    print("2. Creating the 8 normalized collections and indexes...")

    # 1. student (PK: _id)
    db.create_collection("student")
    db.student.create_index([("email", ASCENDING)], unique=True)

    # 2. management (PK: _id)
    db.create_collection("management")
    db.management.create_index([("email", ASCENDING)], unique=True)

    # 3. company (PK: _id, independent login entity)
    db.create_collection("company")
    db.company.create_index([("contact_email", ASCENDING)], unique=True)
    db.company.create_index([("company_name", ASCENDING)])

    # 4. resume (PK: _id, FK: student_id -> student)
    db.create_collection("resume")
    db.resume.create_index([("student_id", ASCENDING)], unique=True)

    # 5. internship (PK: _id, FK: company_id -> company)
    db.create_collection("internship")
    db.internship.create_index([("company_id", ASCENDING)])
    db.internship.create_index([("status", ASCENDING)])

    # 6. applications (PK: _id, FKs: student_id, resume_id, job_id)
    db.create_collection("applications")
    db.applications.create_index([("student_id", ASCENDING), ("job_id", ASCENDING)], unique=True)
    db.applications.create_index([("job_id", ASCENDING)])

    # 7. notification_logs (deduplicated alerts)
    db.create_collection("notification_logs")
    db.notification_logs.create_index([("student_id", ASCENDING), ("job_id", ASCENDING)], unique=True)

    # 8. agent_traces (AI LangGraph reasoning logs)
    db.create_collection("agent_traces")
    db.agent_traces.create_index([("created_at", ASCENDING)])

    print("   All 8 collections and indexes created successfully.\n")


# @requires: `internship` collection exists on a MongoDB Atlas cluster supporting Vector Search
# @effects: creates the 768-dim cosine vector search index and polls until queryable (or times out safely)
def create_internship_vector_index():
    print(f"3. Creating Atlas Vector Search index `{VECTOR_INDEX_NAME}` on `internship`...")
    model = SearchIndexModel(
        definition={
            "fields": [
                {"type": "vector", "path": "embedding", "numDimensions": 768, "similarity": "cosine"},
                {"type": "filter", "path": "status"},
                {"type": "filter", "path": "min_cgpa"},
                {"type": "filter", "path": "target_semester"},
            ]
        },
        name=VECTOR_INDEX_NAME,
        type="vectorSearch",
    )
    try:
        db.internship.create_search_index(model=model)
        print(f"   Triggered `{VECTOR_INDEX_NAME}` creation on `internship`. Waiting until queryable...")
        for _ in range(20):
            idxs = list(db.internship.list_search_indexes(VECTOR_INDEX_NAME))
            if idxs and idxs[0].get("queryable") is True:
                print(f"   Vector Search index `{VECTOR_INDEX_NAME}` is READY!")
                return
            time.sleep(4)
        print("   Index is still building in Atlas background; it will be ready in ~1 minute.")
    except OperationFailure as e:
        print(f"   Note: {e}\n   (If quota is full, delete old Search indexes in Atlas Search UI and re-run.)")


if __name__ == "__main__":
    wipe_all_collections()
    init_clean_schema()
    create_internship_vector_index()
    print("\nFinal Collections:", sorted(db.list_collection_names()))