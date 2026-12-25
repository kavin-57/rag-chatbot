"""
test_api.py
-----------
Unit tests for the RAG Chatbot API endpoints.

Run with:  pytest tests/ -v
"""

import pytest


@pytest.fixture(scope="module", autouse=True)
def start_app(client):
    """Make the shared client (see conftest.py) available as a module name."""
    globals()["client"] = client


class TestHealth:
    def test_health_200(self):
        r = client.get("/api/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "healthy"
        assert "ollama_running" in data
        assert "total_documents" in data

    def test_health_has_model(self):
        data = client.get("/api/health").json()
        assert "model" in data


class TestModelInfo:
    def test_model_info_200(self):
        r = client.get("/api/model/info")
        assert r.status_code == 200
        data = r.json()
        assert "model_name" in data
        assert "available_models" in data


class TestChat:
    def test_chat_missing_question(self):
        r = client.post("/api/chat", json={})
        assert r.status_code == 422

    def test_chat_empty_question(self):
        r = client.post("/api/chat", json={"question": ""})
        assert r.status_code == 422

    def test_chat_valid_question(self):
        """Even without documents, the API should return a valid response."""
        r = client.post("/api/chat", json={"question": "Hello, what is this about?"})
        assert r.status_code == 200
        data = r.json()
        assert "answer" in data
        assert "sources" in data
        assert "model" in data


class TestDocuments:
    def test_list_documents_200(self):
        r = client.get("/api/documents")
        assert r.status_code == 200
        data = r.json()
        assert "total_chunks" in data
        assert "total_documents" in data
        assert isinstance(data["documents"], list)


class TestUpload:
    def test_upload_no_files(self):
        r = client.post("/api/upload")
        assert r.status_code == 422  # FastAPI requires files parameter

    def test_upload_txt_file(self):
        content = b"This is a test document about machine learning. " * 20
        files = [("files", ("test.txt", content, "text/plain"))]
        r = client.post("/api/upload", files=files)
        assert r.status_code == 200
        data = r.json()
        assert data["chunks_added"] > 0
        assert "test.txt" in data["files"]

    def test_unsupported_file_type(self):
        files = [("files", ("test.xyz", b"content", "application/octet-stream"))]
        r = client.post("/api/upload", files=files)
        assert r.status_code == 400


class TestDelete:
    def test_delete_all(self):
        r = client.delete("/api/documents")
        assert r.status_code == 200
        data = r.json()
        assert "message" in data

    def test_delete_nonexistent(self):
        r = client.delete("/api/documents/nonexistent.txt")
        assert r.status_code == 404


class TestRoot:
    def test_root_serves_html(self):
        r = client.get("/")
        assert r.status_code == 200
        assert "text/html" in r.headers["content-type"]