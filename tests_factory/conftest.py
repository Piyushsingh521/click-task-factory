from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


@pytest.fixture
def scratch_path():
    with TemporaryDirectory(prefix="innodata-factory-test-") as path:
        yield Path(path)
