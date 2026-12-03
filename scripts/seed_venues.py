"""
Load venues_data.csv into the `venues` table (replaces all existing venues).

Usage (PowerShell, from the repo root):
    $env:DATABASE_URL = "postgresql+asyncpg://..."   # omit to use the .env / default database
    .\\venv\\Scripts\\python scripts\\seed_venues.py
"""

import asyncio
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import insert
from sqlmodel import SQLModel, delete

from app.core.db import engine, async_session
from app.models.venue import Venue

DATA_FILE = os.path.join(os.path.dirname(__file__), "venues_data.csv")
BATCH = 1000


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

    with open(DATA_FILE, "r", encoding="utf-8", newline="") as f:
        rows = [
            {
                "name": r["name"],
                "category": r["category"],
                "subtype": r["subtype"] or None,
                "address": r["address"] or None,
                "lat": float(r["lat"]),
                "lng": float(r["lng"]),
                "confidence": float(r["confidence"]) if r["confidence"] else None,
                "source": r["source"],
            }
            for r in csv.DictReader(f)
        ]

    async with async_session() as session:
        await session.execute(delete(Venue))
        await session.commit()
        print(f"Cleared venues. Inserting {len(rows)} ...")
        for i in range(0, len(rows), BATCH):
            await session.execute(insert(Venue), rows[i:i + BATCH])
            await session.commit()
            print(f"  {min(i + BATCH, len(rows))}/{len(rows)}")

    print(f"\nSeed complete. Total venues: {len(rows)}")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
