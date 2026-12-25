import os
import tempfile

# Set before the app is imported: tests upload and delete documents,
# so they must never use the real data folders.
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="rag-tests-")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    # "with" runs the startup code that creates the vector store.
    with TestClient(app) as test_client:
        yield test_client
