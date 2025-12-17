# Data Model: Physical AI & Humanoid Robotics Course Textbook

**Date**: 2025-12-16
**Created**: Qwen Code
**Input**: Feature specification and research findings

## Overview

Data model for the Physical AI & Humanoid Robotics textbook with RAG chatbot functionality. This document outlines the data structures for both the vector database (Qdrant) and relational database (Neon Postgres).

## Qdrant Vector Database Schema

For storing textbook content chunks with embeddings:

### Textbook Content Collection
- **Collection Name**: `textbook_chunks`
- **Fields**:
  - `id` (string): Unique identifier for the chunk
  - `chapter_id` (string): Identifier for the textbook chapter
  - `chapter_title` (string): Title of the chapter containing this chunk
  - `section_title` (string): Title of the section within the chapter
  - `content` (string): The actual text content of the chunk
  - `page_reference` (string): Page number or location reference
  - `embedding` (list[float]): Vector embedding of the content
  - `metadata` (object): Additional metadata including:
    - `word_count`: Number of words in the chunk
    - `created_at`: Timestamp of when chunk was created
    - `updated_at`: Timestamp of last update

## Neon Postgres Database Schema

For managing chat sessions, user interactions, and metadata:

### Chat Sessions Table
**Table Name**: `chat_sessions`
- `id` (UUID): Primary key, unique session identifier
- `user_id` (UUID, optional): Reference to user (nullable for anonymous sessions)
- `created_at` (timestamp): When the session started
- `updated_at` (timestamp): Last interaction timestamp
- `session_metadata` (JSONB): Additional session data

### User Queries Table
**Table Name**: `user_queries`
- `id` (UUID): Primary key
- `session_id` (UUID): Foreign key referencing chat_sessions.id
- `query_text` (text): The user's question
- `selected_context` (text): The text selected by user (if any)
- `query_result` (text): Response from the chatbot
- `created_at` (timestamp): When the query was made
- `response_time_ms` (integer): Time taken to generate response
- `source_chunks` (JSONB): IDs of textbook chunks used to generate response

### Textbook Metadata Table
**Table Name**: `textbook_metadata`
- `id` (UUID): Primary key
- `chapter_id` (string): Unique identifier for the chapter
- `chapter_title` (string): Title of the chapter
- `chapter_slug` (string): URL-friendly slug for the chapter
- `word_count` (integer): Total word count in chapter
- `section_count` (integer): Number of sections in the chapter
- `last_indexed_at` (timestamp): When chapter content was last indexed
- `version` (string): Version identifier for the chapter content

### Users Table (Optional - for future enhancement)
**Table Name**: `users`
- `id` (UUID): Primary key
- `email` (string): User's email address
- `display_name` (string): User's display name
- `created_at` (timestamp): Account creation date
- `last_login_at` (timestamp): Last login timestamp

## Relationships

```
chat_sessions (1) ←→ (N) user_queries
textbook_metadata (1) ←→ (N) textbook_chunks (via chapter_id)
user_queries (N) → (N) textbook_chunks (many-to-many via source_chunks field)
```

## Indexing Strategy

### Qdrant Collection
- Create vector index on `embedding` field for cosine similarity search
- Create scalar indexes on `chapter_id` and `section_title` for filtering

### Postgres Tables
- Primary key indexes on all id fields
- Foreign key constraint from user_queries.session_id to chat_sessions.id
- Index on chat_sessions.created_at for session management
- Index on user_queries.created_at for query analytics

## API Payload Structures

### Request to RAG endpoint
```json
{
  "query": "What is inverse kinematics?",
  "selected_context": "Inverse kinematics is the mathematical process of determining the joint parameters that achieve a desired position for the end-effector of a robotic arm...",
  "session_id": "uuid-string"
}
```

### Response from RAG endpoint
```json
{
  "response": "Inverse kinematics is the mathematical process of determining the joint parameters...",
  "sources": [
    {
      "chunk_id": "chunk-uuid",
      "chapter_title": "Motion Control and Locomotion",
      "section_title": "Kinematic Control",
      "relevance_score": 0.87
    }
  ],
  "session_id": "uuid-string"
}
```