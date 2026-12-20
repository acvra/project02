import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))            # чтобы видеть helpers
sys.path.insert(0, str(Path(__file__).parent.parent))     # чтобы видеть пакет skillshare

from helpers import make_db


@pytest.fixture
def db(tmp_path):
    """Новая тестовая база перед каждым тестом."""
    storage = make_db(tmp_path / "skillshare_test.db")
    yield storage
    storage.close()
