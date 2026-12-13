import os
import tempfile
from pathlib import Path

# Keep test runs out of the real log file. Must be set before src is imported.
os.environ.setdefault(
    "ETL_LOG_FILE", str(Path(tempfile.gettempdir()) / "etl_pipeline_tests.log")
)
