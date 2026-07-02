import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
from app.main import app

client = TestClient(app)

@pytest.fixture
def mock_search_logic():
    with patch("app.main.perform_rag_search") as mock:
        yield mock

def test_search_endpoint(mock_search_logic):
    # Setup
    mock_search_logic.return_value = {
        "answer": "This is the answer",
        "sources": ["Doc 1"]
    }
    
    # Action
    response = client.post("/search", json={"query": "test query"})
    
    # Assertions
    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "This is the answer"
    assert len(data["sources"]) == 1
    mock_search_logic.assert_called_with("test query")

def test_ingest_endpoint():
    with patch("app.main.trigger_ingestion") as mock_ingest:
        response = client.post("/ingest")
        assert response.status_code == 202
        mock_ingest.assert_called()
