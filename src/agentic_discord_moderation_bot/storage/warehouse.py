import os
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

import duckdb
from dotenv import load_dotenv


@contextmanager
def open_warehouse() -> Generator[duckdb.DuckDBPyConnection, None, None]:
    """Open the warehouse with the Reader database available as oltp."""
    load_dotenv()
    reader_path = Path(os.getenv("READER_DB_PATH") or "data/reader.sqlite3")
    warehouse_path = Path(os.getenv("WAREHOUSE_DB_PATH") or "data/warehouse.duckdb")

    with duckdb.connect(warehouse_path) as warehouse:
        warehouse.execute("ATTACH ? AS oltp (TYPE sqlite, READ_ONLY)", [str(reader_path)])
        yield warehouse
