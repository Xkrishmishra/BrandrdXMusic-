import asyncio
import sys
import os

sys.dont_write_bytecode = True

if __name__ == "__main__":
    from BrandrdXMusic import app
    from BrandrdXMusic.core.bot import BrandrdXMusic
    asyncio.run(BrandrdXMusic().start())
