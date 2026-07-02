import pytest
from unittest.mock import MagicMock, patch
from app.ingestion import ingest_confluence, ingest_slack

@pytest.fixture
def mock_confluence():
    with patch("app.ingestion.Confluence") as mock:
        yield mock

@pytest.fixture
def mock_slack():
    with patch("app.ingestion.WebClient") as mock:
        yield mock

def test_ingest_confluence(mock_confluence):
    # Setup mock return values
    mock_instance = mock_confluence.return_value
    mock_instance.get_all_pages_from_space.return_value = [
        {"id": "1", "title": "Page 1", "body": {"storage": {"value": "Content 1"}}},
        {"id": "2", "title": "Page 2", "body": {"storage": {"value": "Content 2"}}}
    ]
    
    # Call the function
    documents = ingest_confluence(space_key="TEST", limit=2)
    
    # Assertions
    assert len(documents) == 2
    assert documents[0]["title"] == "Page 1"
    assert documents[0]["content"] == "Content 1"
    mock_instance.get_all_pages_from_space.assert_called()

def test_ingest_slack(mock_slack):
    # Setup mock return values
    mock_instance = mock_slack.return_value
    mock_instance.conversations_history.return_value = {
        "messages": [
            {"text": "Message 1", "ts": "123456.78"},
            {"text": "Message 2", "ts": "123457.89"}
        ]
    }
    
    # Call the function
    documents = ingest_slack(channel_id="C12345")
    
    # Assertions
    assert len(documents) == 2
    assert documents[0]["text"] == "Message 1"
    mock_instance.conversations_history.assert_called_with(channel= "C12345")
