from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncConnection

from app.models import Base


async def missing_columns(conn: AsyncConnection) -> list[str]:
    """What app/models.py expects and the database doesn't have, as "table.column"."""

    def check(sync_conn) -> list[str]:
        db, missing = inspect(sync_conn), []
        for table in Base.metadata.sorted_tables:
            exists = db.has_table(table.name)
            have = {c["name"] for c in db.get_columns(table.name)} if exists else set()
            missing += [f"{table.name}.{c.name}" for c in table.columns if c.name not in have]
        return missing

    return await conn.run_sync(check)
