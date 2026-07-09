import clickhouse_connect
import time
import logging
from agentlens.config import settings

logger = logging.getLogger("agentlens.clickhouse")

class ClickHouseClientManager:
    def __init__(self):
        self.client = None

    def connect(self):
        # clickhouse-connect uses HTTP. If CLICKHOUSE_PORT is 9000 (which is native), we map to 8123.
        port = settings.CLICKHOUSE_PORT
        if port == 9000:
            port = 8123
            
        retries = 10
        for i in range(retries):
            try:
                self.client = clickhouse_connect.get_client(
                    host=settings.CLICKHOUSE_HOST,
                    port=port,
                    username=settings.CLICKHOUSE_USER,
                    password=settings.CLICKHOUSE_PASSWORD,
                    database=settings.CLICKHOUSE_DATABASE
                )
                logger.info("Connected to ClickHouse successfully.")
                return
            except Exception as e:
                logger.warning(f"Failed to connect to ClickHouse (attempt {i+1}/{retries}): {e}")
                time.sleep(2)
        raise ConnectionError("Could not connect to ClickHouse after multiple retries.")

    def init_db(self, migration_path: str):
        if not self.client:
            self.connect()
        try:
            with open(migration_path, "r") as f:
                sql = f.read()
            # Split queries by semicolon to execute one-by-one
            queries = [q.strip() for q in sql.split(";") if q.strip()]
            for query in queries:
                self.client.command(query)
            logger.info("ClickHouse tables initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize ClickHouse tables: {e}")
            raise e

    def insert(self, table: str, data: list, column_names: list):
        if not self.client:
            self.connect()
        self.client.insert(table, data, column_names=column_names)

    def query(self, query_str: str, parameters: dict = None):
        if not self.client:
            self.connect()
        return self.client.query(query_str, parameters=parameters)

    def query_as_dicts(self, query_str: str, parameters: dict = None):
        res = self.query(query_str, parameters=parameters)
        return [dict(zip(res.column_names, row)) for row in res.result_rows]

ch_manager = ClickHouseClientManager()
