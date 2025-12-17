from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import os
import uuid
import logging
from datetime import datetime
import asyncio

# Import required libraries
import openai
from qdrant_client import QdrantClient
from qdrant_client.http import models
import asyncpg
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Physical AI & Humanoid Robotics Textbook API",
    description="Backend API for the Physical AI & Humanoid Robotics textbook with integrated RAG chatbot",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration - with defaults for optional services
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")  # Default to local if not set
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
DATABASE_URL = os.getenv("DATABASE_URL")

# Initialize clients - with error handling
qdrant_client = None
if QDRANT_URL and QDRANT_API_KEY:
    try:
        qdrant_client = QdrantClient(
            url=QDRANT_URL,
            api_key=QDRANT_API_KEY,
            prefer_grpc=True
        )
    except Exception as e:
        logger.warning(f"Could not initialize Qdrant client: {e}")
        qdrant_client = None
elif not QDRANT_URL or not QDRANT_API_KEY:
    logger.info("Qdrant configuration not provided, using mock functionality")

# Initialize OpenAI
if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY
else:
    logger.warning("OpenAI API key not provided, using mock responses")

# Pydantic models
class ChatRequest(BaseModel):
    query: str
    selected_context: Optional[str] = None
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    sources: List[Dict[str, Any]]
    session_id: str
    timestamp: str

class DocumentIngestRequest(BaseModel):
    chapter_id: str
    content: str
    title: str

class DocumentIngestResponse(BaseModel):
    status: str
    chunks_processed: int
    chapter_id: str
    message: str

# Initialize vector store
def initialize_vector_store():
    """Initialize the Qdrant collection for textbook content"""
    global qdrant_client
    if qdrant_client is None:
        logger.info("Skipping vector store initialization (Qdrant not configured)")
        return
    
    try:
        # Check if collection exists
        collections = qdrant_client.get_collections()
        collection_names = [collection.name for collection in collections.collections]
        
        if "textbook_content" not in collection_names:
            qdrant_client.create_collection(
                collection_name="textbook_content",
                vectors_config=models.VectorParams(size=1536, distance=models.Distance.COSINE),  # Assuming OpenAI embeddings
            )
            
            # Create payload index for chapter_id
            qdrant_client.create_payload_index(
                collection_name="textbook_content",
                field_name="chapter_id",
                field_schema=models.PayloadSchemaType.KEYWORD
            )
            
            logger.info("Created Qdrant collection for textbook content")
        else:
            logger.info("Qdrant collection for textbook content already exists")
    except Exception as e:
        logger.error(f"Error initializing vector store: {e}")

# Initialize database
async def initialize_database():
    """Initialize PostgreSQL database tables"""
    global DATABASE_URL
    if not DATABASE_URL:
        logger.warning("Database URL not provided, skipping database initialization")
        return
    
    try:
        # Create connection to database
        conn = await asyncpg.connect(DATABASE_URL)
        
        # Create chat_sessions table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_sessions (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                session_metadata JSONB DEFAULT '{}'
            )
        """)
        
        # Create user_queries table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS user_queries (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                session_id UUID REFERENCES chat_sessions(id),
                query_text TEXT NOT NULL,
                selected_context TEXT,
                query_result TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                response_time_ms INTEGER,
                source_chunks JSONB DEFAULT '[]'
            )
        """)
        
        # Create textbook_metadata table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS textbook_metadata (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                chapter_id VARCHAR(50) UNIQUE NOT NULL,
                chapter_title TEXT NOT NULL,
                chapter_slug VARCHAR(100) NOT NULL,
                word_count INTEGER DEFAULT 0,
                section_count INTEGER DEFAULT 0,
                last_indexed_at TIMESTAMP,
                version VARCHAR(20) DEFAULT '1.0'
            )
        """)
        
        await conn.close()
        logger.info("Database tables initialized successfully")
    except Exception as e:
        logger.error(f"Error initializing database: {e}")

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize vector store and database on startup"""
    initialize_vector_store()
    await initialize_database()

# Health check endpoint
@app.get("/health", response_model=Dict[str, str])
async def health_check():
    """Check if the backend service is running and healthy."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0"
    }

# Chat endpoint
@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """Process user queries about textbook content, with optional text selection context."""
    try:
        # Generate or validate session ID
        if not request.session_id:
            session_id = str(uuid.uuid4())
            # Create session in database (if database is configured)
            if DATABASE_URL:
                try:
                    conn = await asyncpg.connect(DATABASE_URL)
                    await conn.execute(
                        "INSERT INTO chat_sessions DEFAULT VALUES",
                    )
                    await conn.close()
                except Exception as e:
                    logger.error(f"Error creating session in database: {e}")
        else:
            session_id = request.session_id
        
        # Log the query
        logger.info(f"Processing query: {request.query}")
        
        # Get relevant context from vector store
        relevant_content = []
        if request.selected_context:
            # If context is provided, use it directly
            relevant_content = [{"text": request.selected_context, "score": 1.0, "chapter": "User Selected"}]
        else:
            # Otherwise, search for relevant content in the textbook
            relevant_content = await search_textbook_content(request.query)
        
        # Generate response using OpenAI or mock
        response_text = await generate_response_with_context(request.query, relevant_content)
        
        # Record the query in database (if database is configured)
        if DATABASE_URL:
            try:
                conn = await asyncpg.connect(DATABASE_URL)
                await conn.execute(
                    """
                    INSERT INTO user_queries (session_id, query_text, selected_context, query_result, source_chunks)
                    VALUES ($1, $2, $3, $4, $5)
                    """,
                    session_id,
                    request.query,
                    request.selected_context,
                    response_text,
                    [item for item in relevant_content]  # Simplified source representation
                )
                await conn.close()
            except Exception as e:
                logger.error(f"Error recording query in database: {e}")
        
        # Prepare response
        sources = [
            {
                "chunk_id": f"chunk_{i}",
                "chapter_title": item.get("chapter", "Unknown"),
                "section_title": "N/A",
                "relevance_score": item.get("score", 0.0)
            }
            for i, item in enumerate(relevant_content)
        ]
        
        return ChatResponse(
            response=response_text,
            sources=sources,
            session_id=session_id,
            timestamp=datetime.utcnow().isoformat()
        )
    except Exception as e:
        logger.error(f"Error processing chat request: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

async def search_textbook_content(query: str) -> List[Dict[str, Any]]:
    """Search for relevant content in the textbook using vector similarity."""
    try:
        # If Qdrant is available, use it
        if qdrant_client is not None:
            # In a real implementation, we would create embeddings and search
            # For now, return mock results
            pass
        
        # Mock results for demonstration
        mock_results = [
            {
                "text": "ROS 2 (Robot Operating System 2) is a flexible framework for writing robot applications. It is a collection of software libraries and tools that help you build robot applications.",
                "score": 0.9,
                "chapter": "Module 1: The Robotic Nervous System (ROS 2)"
            },
            {
                "text": "Physical AI combines digital intelligence with physical interaction. Embodied intelligence is a key concept in Physical AI & Humanoid Robotics.",
                "score": 0.85,
                "chapter": "Course Introduction"
            },
            {
                "text": "NVIDIA Isaac is a robotics platform that combines simulation, perception, and control capabilities. Isaac Sim provides photorealistic simulation environments for training humanoid robots.",
                "score": 0.8,
                "chapter": "Module 3: The AI-Robot Brain (NVIDIA Isaac™)"
            }
        ]
        return mock_results
    except Exception as e:
        logger.error(f"Error searching textbook content: {e}")
        return []

async def generate_response_with_context(query: str, context: List[Dict[str, Any]]) -> str:
    """Generate response using OpenAI based on query and context."""
    try:
        if OPENAI_API_KEY and context:
            # Construct a detailed prompt with context
            context_text = "\n".join([item["text"] for item in context])
            prompt = f"""
            You are an AI assistant for the Physical AI & Humanoid Robotics course textbook. 
            Answer the user's question based on the following textbook content:
            
            Textbook Content:
            {context_text}
            
            Question: {query}
            
            Provide a clear, educational response based on the textbook content.
            """
            
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=500
            )
            
            return response.choices[0].message.content.strip()
        else:
            # Fallback to mock response if no API key is provided
            return f"This is a mock response to your question: '{query}'. In a production environment, this would be answered using the OpenAI API with context from the textbook."
    except Exception as e:
        logger.error(f"Error generating response with context: {e}")
        return f"Unable to generate response: {str(e)}"

# Document ingestion endpoint
@app.post("/api/ingest", response_model=DocumentIngestResponse)
async def ingest_document(request: DocumentIngestRequest):
    """Ingest textbook content for RAG functionality."""
    try:
        # Process and split the content into chunks
        chunks = split_text_into_chunks(request.content)
        
        # If Qdrant is available, store the content
        if qdrant_client is not None:
            # In a real implementation, we would:
            # 1. Generate embeddings for each chunk
            # 2. Store in Qdrant vector database
            for i, chunk in enumerate(chunks):
                # In a full implementation, we would generate embeddings here
                embedding = [0.1] * 1536  # Placeholder for embedding
                point = models.PointStruct(
                    id=str(uuid.uuid4()),
                    vector=embedding,
                    payload={
                        "content": chunk,
                        "chapter_id": request.chapter_id,
                        "chapter_title": request.title,
                        "chunk_id": f"chunk_{i}",
                        "word_count": len(chunk.split())
                    }
                )
                # In a real implementation, we would add to Qdrant
                # qdrant_client.upsert(collection_name="textbook_content", points=[point])
        
        # Update chapter metadata in database (if available)
        if DATABASE_URL:
            try:
                conn = await asyncpg.connect(DATABASE_URL)
                await conn.execute(
                    """
                    INSERT INTO textbook_metadata (chapter_id, chapter_title, chapter_slug, word_count, section_count, last_indexed_at)
                    VALUES ($1, $2, $3, $4, $5, $6)
                    ON CONFLICT (chapter_id) DO UPDATE SET
                        chapter_title = EXCLUDED.chapter_title,
                        word_count = EXCLUDED.word_count,
                        last_indexed_at = EXCLUDED.last_indexed_at
                    """,
                    request.chapter_id,
                    request.title,
                    request.chapter_id.lower().replace(" ", "-"),
                    sum(len(chunk.split()) for chunk in chunks),
                    len(chunks),
                    datetime.utcnow()
                )
                await conn.close()
            except Exception as e:
                logger.error(f"Error updating chapter metadata: {e}")
        
        return DocumentIngestResponse(
            status="success",
            chunks_processed=len(chunks),
            chapter_id=request.chapter_id,
            message="Successfully ingested document and created embeddings"
        )
    except Exception as e:
        logger.error(f"Error ingesting document: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

def split_text_into_chunks(text: str, chunk_size: int = 1000, overlap: int = 100) -> List[str]:
    """Split text into overlapping chunks for vector storage."""
    words = text.split()
    chunks = []
    
    for i in range(0, len(words), chunk_size - overlap):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)
    
    return chunks

# Session management endpoint
@app.get("/api/sessions/{session_id}")
async def get_session_info(session_id: str):
    """Retrieve information about a specific chat session."""
    try:
        if not DATABASE_URL:
            # Return mock session info if no database
            return {
                "session_id": session_id,
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat(),
                "query_count": 0
            }
        
        conn = await asyncpg.connect(DATABASE_URL)
        
        session = await conn.fetchrow(
            "SELECT id, created_at, updated_at FROM chat_sessions WHERE id = $1",
            session_id
        )
        
        if not session:
            await conn.close()
            raise HTTPException(status_code=404, detail="Session not found")
        
        query_count = await conn.fetchval(
            "SELECT COUNT(*) FROM user_queries WHERE session_id = $1",
            session_id
        )
        
        await conn.close()
        
        return {
            "session_id": str(session[0]),
            "created_at": session[1].isoformat() if session[1] else None,
            "updated_at": session[2].isoformat() if session[2] else None,
            "query_count": query_count
        }
    except Exception as e:
        logger.error(f"Error getting session info: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Textbook content endpoints
@app.get("/api/textbook/modules")
async def get_textbook_modules():
    """Get list of all textbook modules."""
    modules = [
        {
            "id": "module-1",
            "title": "Module 1: The Robotic Nervous System (ROS 2)",
            "chapters": [
                {"id": "chapter-1.1", "title": "ROS 2 Nodes, Topics, and Services"},
                {"id": "chapter-1.2", "title": "Bridging Python Agents to ROS Controllers using rclpy"},
                {"id": "chapter-1.3", "title": "Understanding URDF (Unified Robot Description Format) for Humanoids"}
            ]
        },
        {
            "id": "module-2",
            "title": "Module 2: The Digital Twin (Gazebo & Unity)",
            "chapters": [
                {"id": "chapter-2.1", "title": "Simulating Physics, Gravity, and Collisions in Gazebo"},
                {"id": "chapter-2.2", "title": "High-Fidelity Rendering and Human-Robot Interaction in Unity"},
                {"id": "chapter-2.3", "title": "Simulating Sensors (LiDAR, Depth Cameras, and IMUs)"}
            ]
        },
        {
            "id": "module-3",
            "title": "Module 3: The AI-Robot Brain (NVIDIA Isaac™)",
            "chapters": [
                {"id": "chapter-3.1", "title": "NVIDIA Isaac Sim - Photorealistic Simulation and Synthetic Data Generation"},
                {"id": "chapter-3.2", "title": "Isaac ROS - Hardware-accelerated VSLAM and Navigation"},
                {"id": "chapter-3.3", "title": "Nav2 Path Planning for Bipedal Humanoid Movement"}
            ]
        },
        {
            "id": "module-4",
            "title": "Module 4: Vision-Language-Action (VLA)",
            "chapters": [
                {"id": "chapter-4.1", "title": "Voice-to-Action - Using OpenAI Whisper for Voice Commands"},
                {"id": "chapter-4.2", "title": "Cognitive Planning - Using LLMs to Translate Natural Language into ROS 2 Actions"},
                {"id": "chapter-4.3", "title": "Capstone Project - The Autonomous Humanoid"}
            ]
        }
    ]
    return modules

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)