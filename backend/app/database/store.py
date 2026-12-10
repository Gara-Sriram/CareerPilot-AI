import json
import sqlite3
from contextlib import contextmanager

from pymongo import ASCENDING, MongoClient
from pymongo.errors import DuplicateKeyError

COLLECTIONS = (
    "users",
    "student_profiles",
    "resumes",
    "skills",
    "jobs",
    "saved_jobs",
    "roadmaps",
    "roadmap_versions",
    "interview_sessions",
    "interview_answers",
    "interview_results",
    "applications",
    "agent_memory",
    "agent_runs",
    "agent_events",
)


class Store:
    def __init__(self, path, mongo_url="", mongo_db="careerpilot"):
        self.path = path
        self.client = (
            MongoClient(mongo_url, serverSelectionTimeoutMS=5000) if mongo_url else None
        )
        self.mongo = self.client[mongo_db] if self.client is not None else None
        if self.mongo is not None:
            for collection in COLLECTIONS:
                self.mongo[collection].create_index(
                    [("owner", ASCENDING), ("key", ASCENDING)], unique=True
                )
                self.mongo[collection].create_index(
                    [("owner", ASCENDING), ("data.created_at", -1)]
                )
        else:
            with self.connection() as db:
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("""CREATE TABLE IF NOT EXISTS records (
                    bucket TEXT, owner TEXT, key TEXT, data TEXT,
                    PRIMARY KEY (bucket, owner, key))""")

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def get(self, bucket, owner, key="current"):
        if self.mongo is not None:
            row = self.mongo[bucket].find_one({"owner": owner, "key": key})
            return row["data"] if row else None
        with self.connection() as db:
            row = db.execute(
                "SELECT data FROM records WHERE bucket=? AND owner=? AND key=?",
                (bucket, owner, key),
            ).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, bucket, owner, data, key="current", create=False):
        if self.mongo is not None:
            query = {"owner": owner, "key": key}
            try:
                if create:
                    self.mongo[bucket].insert_one({**query, "data": data})
                else:
                    self.mongo[bucket].update_one(
                        query, {"$set": {"data": data}}, upsert=True
                    )
            except DuplicateKeyError:
                if create:
                    return False
                self.mongo[bucket].update_one(query, {"$set": {"data": data}})
            return True
        with self.connection() as db:
            verb = "INSERT OR IGNORE" if create else "INSERT OR REPLACE"
            return bool(
                db.execute(
                    f"{verb} INTO records VALUES (?, ?, ?, ?)",
                    (bucket, owner, key, json.dumps(data)),
                ).rowcount
            )

    def list(self, bucket, owner, limit=100, offset=0):
        if self.mongo is not None:
            rows = (
                self.mongo[bucket]
                .find({"owner": owner})
                .sort([("data.created_at", -1), ("key", -1)])
                .skip(offset)
                .limit(limit)
            )
            return [row["data"] for row in rows]
        with self.connection() as db:
            rows = db.execute(
                """SELECT data FROM records WHERE bucket=? AND owner=?
                ORDER BY json_extract(data, '$.created_at') DESC, key DESC LIMIT ? OFFSET ?""",
                (bucket, owner, limit, offset),
            ).fetchall()
        return [json.loads(row[0]) for row in rows]

    def get_roadmap_version(self, owner, version):
        if self.mongo is not None:
            row = self.mongo.roadmap_versions.find_one(
                {"owner": owner, "data.version": version}
            )
            return row["data"] if row else None
        with self.connection() as db:
            row = db.execute(
                """SELECT data FROM records WHERE bucket='roadmap_versions'
                AND owner=? AND json_extract(data, '$.version')=?""",
                (owner, version),
            ).fetchone()
        return json.loads(row[0]) if row else None

    def remove(self, bucket, owner, key=None):
        if self.mongo is not None:
            query = {"owner": owner}
            if key is not None:
                query["key"] = key
            return self.mongo[bucket].delete_many(query).deleted_count
        with self.connection() as db:
            if key is None:
                return db.execute(
                    "DELETE FROM records WHERE bucket=? AND owner=?", (bucket, owner)
                ).rowcount
            return db.execute(
                "DELETE FROM records WHERE bucket=? AND owner=? AND key=?",
                (bucket, owner, key),
            ).rowcount

    def export(self, owner):
        return {
            bucket: self.list(bucket, owner, limit=100_000)
            for bucket in COLLECTIONS
            if bucket != "users"
        }

    def clear(self, owner):
        for bucket in COLLECTIONS:
            if bucket != "users":
                self.remove(bucket, owner)
