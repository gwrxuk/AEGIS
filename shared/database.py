"""
AEGIS Database Utilities
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base

from .config import DatabaseConfig

Base = declarative_base()


class Database:
    """Async database connection manager"""
    
    def __init__(self, config: DatabaseConfig):
        self.config = config
        self.engine = create_async_engine(
            config.async_url,
            echo=False,
            pool_size=10,
            max_overflow=20,
        )
        self.session_factory = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
    
    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get a database session"""
        async with self.session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
    
    async def close(self):
        """Close database connections"""
        await self.engine.dispose()


# Singleton instance
_db_instance: Database | None = None


def get_database(config: DatabaseConfig | None = None) -> Database:
    """Get or create database instance"""
    global _db_instance
    if _db_instance is None:
        if config is None:
            config = DatabaseConfig.from_env()
        _db_instance = Database(config)
    return _db_instance

