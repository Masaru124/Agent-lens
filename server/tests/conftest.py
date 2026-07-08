import os
import tempfile
import shutil
import pytest
import asyncio
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from agentlens.core.sqlite import sqlite_manager
from agentlens.core.clickhouse import ch_manager

# Mock ClickHouse to prevent connection retries during test execution
ch_manager.connect = MagicMock()
ch_manager.init_db = MagicMock()
ch_manager.insert = MagicMock()

@pytest.fixture(autouse=True)
def setup_test_db():
    # Create a unique temp folder for each test run to isolate database files and blobs
    test_dir = tempfile.mkdtemp()
    db_path = os.path.join(test_dir, "test_agentlens.db")
    
    # Configure path references
    sqlite_manager.db_path = db_path
    
    from agentlens.config import settings
    old_blob_path = settings.BLOB_STORAGE_PATH
    settings.BLOB_STORAGE_PATH = os.path.join(test_dir, "blobs")
    
    migration_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "migrations", "sqlite", "001_initial.sql")
    )
    # Run the SQLite migrations synchronously
    asyncio.run(sqlite_manager.init_db(migration_path))
    
    yield
    
    # Teardown the temp files
    shutil.rmtree(test_dir, ignore_errors=True)
    settings.BLOB_STORAGE_PATH = old_blob_path

@pytest.fixture
def client():
    from agentlens.main import app
    with TestClient(app) as c:
        yield c
