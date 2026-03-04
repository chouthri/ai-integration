"""Oracle database connection and session management"""

import os
import oracledb
from contextlib import contextmanager
from typing import Generator
import logging
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Set TNS_ADMIN at module load time so oracledb can locate tnsnames.ora
if settings.ORACLE_WALLET_LOCATION:
    os.environ["TNS_ADMIN"] = settings.ORACLE_WALLET_LOCATION

# Initialize Oracle connection pool
_pool = None


def init_pool():
    """Initialize Oracle connection pool"""
    global _pool
    try:
        pool_params = dict(
            user=settings.ORACLE_USER,
            password=settings.ORACLE_PASSWORD,
            dsn=settings.ORACLE_DSN,
            min=settings.ORACLE_POOL_MIN,
            max=settings.ORACLE_POOL_MAX,
            increment=1,
            ping_interval=60,
        )
        if settings.ORACLE_WALLET_LOCATION:
            pool_params["config_dir"] = settings.ORACLE_WALLET_LOCATION
            pool_params["wallet_location"] = settings.ORACLE_WALLET_LOCATION
        if settings.ORACLE_WALLET_PASSWORD:
            pool_params["wallet_password"] = settings.ORACLE_WALLET_PASSWORD
        _pool = oracledb.create_pool(**pool_params)
        logger.info(f"Oracle connection pool initialized with {settings.ORACLE_POOL_MIN}-{settings.ORACLE_POOL_MAX} connections")
    except Exception as e:
        logger.error(f"Failed to initialize Oracle connection pool: {e}")
        raise


def close_pool():
    """Close Oracle connection pool"""
    global _pool
    if _pool:
        _pool.close()
        _pool = None
        logger.info("Oracle connection pool closed")


@contextmanager
def get_db_connection() -> Generator[oracledb.Connection, None, None]:
    """Context manager for database connections"""
    if _pool is None:
        init_pool()

    connection = _pool.acquire()
    try:
        yield connection
    except Exception as e:
        connection.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        _pool.release(connection)


@contextmanager
def get_db_cursor() -> Generator[oracledb.Cursor, None, None]:
    """Context manager for database cursor with automatic commit"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            yield cursor
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database operation failed: {e}")
            raise
        finally:
            cursor.close()


async def execute_query(query: str, params: dict = None) -> list:
    """Execute SELECT query and return results"""
    with get_db_cursor() as cursor:
        cursor.execute(query, params or {})
        columns = [col[0] for col in cursor.description]
        results = []
        for row in cursor.fetchall():
            results.append(dict(zip(columns, row)))
        return results


async def execute_update(query: str, params: dict = None) -> int:
    """Execute INSERT/UPDATE/DELETE query and return affected rows"""
    with get_db_cursor() as cursor:
        cursor.execute(query, params or {})
        return cursor.rowcount
