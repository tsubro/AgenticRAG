from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from apscheduler.schedulers.background import BackgroundScheduler
from contextlib import asynccontextmanager
import os
from app.vector_store import VectorStore
from app.ingestion import ingest_confluence, ingest_slack
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# Initialize Vector Store
vector_store = VectorStore()

# Initialize Scheduler
scheduler = BackgroundScheduler()

def scheduled_ingestion():
    """
    Scheduled task to run every 12 hours.
    Fetches data from configured sources and updates the vector store.
    """
    print("Running scheduled ingestion...")
    # Example configuration - in production, these would come from a DB or config file
    confluence_space = os.getenv("CONFLUENCE_SPACE_KEY", "DS")
    slack_channel = os.getenv("SLACK_CHANNEL_ID", "C12345")

    try:
        # Ingest Confluence
        confluence_docs = ingest_confluence(space_key=confluence_space)
        # Adapt format for vector store (text field)
        for doc in confluence_docs:
            doc["text"] = f"Title: {doc['title']}\nContent: {doc['content']}"
        vector_store.add_documents(confluence_docs)
        print(f"Ingested {len(confluence_docs)} Confluence pages.")

        # Ingest Slack
        # slack_docs = ingest_slack(channel_id=slack_channel)
        # vector_store.add_documents(slack_docs)
        # print(f"Ingested {len(slack_docs)} Slack messages.")
        
    except Exception as e:
        print(f"Error during scheduled ingestion: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start scheduler
    scheduler.add_job(scheduled_ingestion, 'interval', hours=12)
    scheduler.start()
    yield
    # Shutdown scheduler
    scheduler.shutdown()

app = FastAPI(lifespan=lifespan)

class SearchRequest(BaseModel):
    query: str

def perform_rag_search(query: str):
    # 1. Retrieve relevant documents
    results = vector_store.search(query, n_results=3)
    
    if not results:
        return {"answer": "I couldn't find any relevant information in the knowledge base.", "sources": []}

    context_text = "\n\n".join([doc["text"] for doc in results])
    
    # 2. Call LLM
    llm = ChatGroq(
        temperature=0,
        model_name="llama3-8b-8192",
        api_key=os.getenv("GROQ_API_KEY")
    )
    
    prompt = ChatPromptTemplate.from_template(
        """Answer the question based only on the following context:
        {context}
        
        Question: {question}
        """
    )
    
    chain = prompt | llm | StrOutputParser()
    answer = chain.invoke({"context": context_text, "question": query})
    
    return {
        "answer": answer,
        "sources": [doc["metadata"] for doc in results]
    }

def trigger_ingestion():
    # Run immediately in background
    scheduled_ingestion()

@app.post("/search")
def search(request: SearchRequest):
    try:
        result = perform_rag_search(request.query)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ingest", status_code=202)
def ingest(background_tasks: BackgroundTasks):
    background_tasks.add_task(trigger_ingestion)
    return {"status": "Ingestion triggered"}
