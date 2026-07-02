from abc import ABC, abstractmethod
from atlassian import Confluence
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
import os
from dotenv import load_dotenv

class DataSource(ABC):
    @abstractmethod
    def fetch_data(self, **kwargs) -> list[dict]:
        pass

class ConfluenceSource(DataSource):
    def __init__(self):

        load_dotenv()
        url = os.getenv("CONFLUENCE_URL", "https://example.atlassian.net")
        username = os.getenv("CONFLUENCE_USERNAME", "user")
        api_token = os.getenv("CONFLUENCE_API_TOKEN", "token")
        self.confluence = Confluence(url=url, username=username, password=api_token)

    def fetch_data(self, space_key: str, limit: int = 50) -> list[dict]:
        pages = self.confluence.get_all_pages_from_space(space=space_key, start=0, limit=limit)
        documents = []
        for page in pages:
            doc = {
                "id": page["id"],
                "title": page["title"],
                "content": page["body"]["storage"]["value"], # Assuming storage format
                "metadata": {"source": "confluence", "page_id": page["id"], "title": page["title"]}
            }
            documents.append(doc)
        return documents

class SlackSource(DataSource):
    def __init__(self):
        token = os.getenv("SLACK_BOT_TOKEN", "xoxb-token")
        self.client = WebClient(token=token)

    def fetch_data(self, channel_id: str) -> list[dict]:
        try:
            result = self.client.conversations_history(channel=channel_id)
            messages = result["messages"]
            documents = []
            for msg in messages:
                if "text" in msg:
                    doc = {
                        "id": msg.get("ts"), # Use timestamp as ID
                        "text": msg["text"],
                        "metadata": {"source": "slack", "channel_id": channel_id, "ts": msg.get("ts")}
                    }
                    documents.append(doc)
            return documents
        except SlackApiError as e:
            print(f"Error fetching conversations: {e}")
            return []

# Wrapper functions to maintain compatibility with existing tests and simple API usage
def ingest_confluence(space_key: str, limit: int = 50):
    source = ConfluenceSource()
    return source.fetch_data(space_key=space_key, limit=limit)

def ingest_slack(channel_id: str):
    source = SlackSource()
    # return source.fetch_data(channel_id=channel_id)
    return []
