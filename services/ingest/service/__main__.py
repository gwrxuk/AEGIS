"""
Ingest Service Entry Point
"""
import asyncio
import os
import sys

# Add parent directories to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server import serve

if __name__ == "__main__":
    asyncio.run(serve())

