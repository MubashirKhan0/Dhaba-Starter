import asyncio

from dhaba.api import app  # noqa: F401  top-level "app" for Vercel
from dhaba.app import run

if __name__ == "__main__":
    asyncio.run(run())
