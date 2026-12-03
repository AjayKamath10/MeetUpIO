"""
Tiny startup migration: add columns that `SQLModel.metadata.create_all` cannot.

`create_all` only creates missing tables; it never alters existing ones. Each entry
below is added to its table if the column is missing. Safe to run on every deploy.
"""
from typing import Dict, List, Tuple

from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncEngine

# table name -> [(column name, SQL type + options)]
# Keep new columns nullable (or give them a DEFAULT) so existing rows stay valid.
COLUMNS_TO_ADD: Dict[str, List[Tuple[str, str]]] = {
    "events": [
        # Feature additions append (name, "TYPE ...") tuples here.
        ("event_type", "VARCHAR(30)"),
        ("host_token", "VARCHAR(64)"),
        ("final_start", "TIMESTAMP"),
        ("final_end", "TIMESTAMP"),
        ("final_venue_name", "VARCHAR(300)"),
        ("final_venue_address", "VARCHAR(500)"),
        ("final_venue_maps_url", "VARCHAR(1000)"),
    ],
}


async def ensure_columns(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        for table, columns in COLUMNS_TO_ADD.items():
            existing = await conn.run_sync(
                lambda sync_conn: {c["name"] for c in inspect(sync_conn).get_columns(table)}
            )
            for name, ddl in columns:
                if name not in existing:
                    await conn.execute(text(f'ALTER TABLE {table} ADD COLUMN {name} {ddl}'))
                    print(f"[startup] Added column {table}.{name}")
