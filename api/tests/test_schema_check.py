from sqlalchemy import text

from app.db import engine
from app.schema_check import missing_columns


async def test_reports_what_is_missing():
    async with engine.connect() as conn:
        assert await missing_columns(conn) == []
        await conn.execute(text("ALTER TABLE agencies DROP COLUMN paid_until"))
        assert await missing_columns(conn) == ["agencies.paid_until"]
        await conn.rollback()
