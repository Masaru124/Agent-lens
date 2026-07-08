import aiosqlite
import bcrypt
import logging
from typing import Optional
from agentlens.config import settings

logger = logging.getLogger("agentlens.sqlite")

class SQLiteManager:
    def __init__(self):
        self.db_path = settings.SQLITE_PATH

    async def init_db(self, migration_path: str):
        async with aiosqlite.connect(self.db_path) as db:
            with open(migration_path, "r") as f:
                sql = f.read()
            await db.executescript(sql)
            await db.commit()
        logger.info("SQLite database initialized successfully.")

    async def verify_api_key(self, api_key: str) -> Optional[dict]:
        """
        Verify the API key against hashed keys in database.
        Returns the api_key record (with project_id, permissions, etc.) if valid, else None.
        """
        # Connect and fetch all api_keys
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT id, project_id, key_hash, permissions FROM api_keys") as cursor:
                rows = await cursor.fetchall()
                
        # Check the input key against each bcrypt hash.
        key_bytes = api_key.encode("utf-8")
        for row in rows:
            try:
                hash_bytes = row["key_hash"].encode("utf-8")
                if bcrypt.checkpw(key_bytes, hash_bytes):
                    # Update last used asynchronously in the background
                    async with aiosqlite.connect(self.db_path) as db_update:
                        await db_update.execute(
                            "UPDATE api_keys SET last_used = datetime('now') WHERE id = ?",
                            (row["id"],)
                        )
                        await db_update.commit()
                    return {
                        "id": row["id"],
                        "project_id": row["project_id"],
                        "permissions": row["permissions"]
                    }
            except Exception as e:
                logger.warning(f"Error checking key hash for row {row['id']}: {e}")
                
        # Direct fallback check against projects.api_key (plaintext API key support)
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT id, api_key FROM projects WHERE api_key = ?", (api_key,)) as cursor:
                project_row = await cursor.fetchone()
                if project_row:
                    return {
                        "id": f"master_{project_row['id']}",
                        "project_id": project_row["id"],
                        "permissions": "admin"
                    }
        return None

sqlite_manager = SQLiteManager()
