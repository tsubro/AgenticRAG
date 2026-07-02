import pytest
from unittest.mock import MagicMock, patch
from app.vector_store import VectorStore

@pytest.fixture
def mock_chroma_client():
    with patch("app.vector_store.chromadb.PersistentClient") as mock:
        yield mock

def test_add_documents(mock_chroma_client):
    # Setup
    mock_collection = MagicMock()
    mock_chroma_client.return_value.get_or_create_collection.return_value = mock_collection
    
    store = VectorStore(path="./test_db")
    documents = [
        {"id": "1", "text": "Doc 1", "metadata": {"source": "confluence"}},
        {"id": "2", "text": "Doc 2", "metadata": {"source": "slack"}}
    ]
    
    # Action
    store.add_documents(documents)
    
    # Assertions
    mock_collection.upsert.assert_called()
    call_args = mock_collection.upsert.call_args
    assert len(call_args.kwargs['ids']) == 2
    assert len(call_args.kwargs['documents']) == 2
    assert len(call_args.kwargs['metadatas']) == 2

def test_search(mock_chroma_client):
    # Setup
    mock_collection = MagicMock()
    mock_chroma_client.return_value.get_or_create_collection.return_value = mock_collection
    mock_collection.query.return_value = {
        "documents": [["Result 1", "Result 2"]],
        "metadatas": [[{"source": "confluence"}, {"source": "slack"}]]
    }
    
    store = VectorStore(path="./test_db")
    
    # Action
    results = store.search("query", n_results=2)
    
    # Assertions
    assert len(results) == 2
    assert results[0]["text"] == "Result 1"
    mock_collection.query.assert_called()
