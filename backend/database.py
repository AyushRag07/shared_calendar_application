
import os
from dotenv import load_dotenv
from pymongo import AsyncMongoClient

load_dotenv()

client = None
db = None


async def connect_db():
    global client, db

    mongodb_url = os.getenv("MONGODB_URL")
    database_name = os.getenv("DATABASE_NAME")

    if not mongodb_url or not database_name:
        raise ValueError("MongoDB configuration missing")

    client = AsyncMongoClient(mongodb_url)

    await client.admin.command("ping")

    db = client[database_name]

    print("MongoDB connected successfully")


async def close_db():
    global client, db

    if client:
        await client.close()
        client = None
        db = None

    print("MongoDB connection closed")


def get_database():
    if db is None:
        raise RuntimeError("Database is not connected")

    return db
