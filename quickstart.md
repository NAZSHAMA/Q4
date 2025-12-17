# Quickstart Guide: Physical AI & Humanoid Robotics Course Textbook

**Date**: 2025-12-16
**Project**: Physical AI & Humanoid Robotics Textbook with RAG Chatbot

## Prerequisites

- Node.js 18+ and npm/yarn
- Python 3.11+
- Git
- Access to OpenAI API key
- Qdrant Cloud account (free tier)
- Neon Serverless Postgres account (free tier)

## Local Development Setup

### 1. Clone and Initialize Project

```bash
# Create project directory
mkdir physical-ai-textbook
cd physical-ai-textbook

# Initialize git repository
git init

# Create project structure
mkdir -p docusaurus-book/src/components/{ChatBot,TextSelector}
mkdir -p docusaurus-book/src/pages
mkdir -p docusaurus-book/src/utils
mkdir -p docusaurus-book/docs/{intro,chapters}
mkdir -p backend/{models,routes,database,rag,tests}

# Initialize Docusaurus project
cd docusaurus-book
npx create-docusaurus@latest . classic
cd ..
```

### 2. Backend Setup

```bash
# Install backend dependencies
cd backend
pip install fastapi uvicorn python-dotenv openai psycopg3 qdrant-client python-multipart

# Create requirements.txt
pip freeze > requirements.txt

# Create .env file with your API keys
cat > .env << EOF
OPENAI_API_KEY=your_openai_api_key_here
QDRANT_URL=your_qdrant_cluster_url
QDRANT_API_KEY=your_qdrant_api_key
DATABASE_URL=your_neon_postgres_connection_string
EOF
```

### 3. Environment Variables

Create a `.env` file in the backend directory with:

```env
OPENAI_API_KEY=<your-openai-api-key>
QDRANT_URL=<your-qdrant-cluster-url>
QDRANT_API_KEY=<your-qdrant-api-key>
DATABASE_URL=<your-neon-postgres-connection-string>
ENVIRONMENT=development
DEBUG=true
```

### 4. Run Backend

```bash
cd backend
uvicorn main:app --reload --port=8000
```

### 5. Run Frontend

```bash
cd docusaurus-book
npm start
```

## Development Workflow

### 1. Adding New Textbook Content

1. Create a new Markdown file in `docusaurus-book/docs/chapters/`
2. Add the chapter to `docusaurus-book/sidebars.js`
3. Run the content ingestion script to update vector database:

```bash
cd backend
python -m scripts.ingest_documents
```

### 2. Testing the Chatbot Feature

1. Ensure backend is running on port 8000
2. Visit the textbook site at http://localhost:3000
3. Select text in any chapter
4. Use the chatbot interface to ask questions about the selected text

### 3. Running Tests

Backend tests:
```bash
cd backend
python -m pytest tests/ -v
```

Frontend tests would be set up later depending on the specific testing framework chosen.

## Deployment

### 1. Prepare for Production

1. Update environment variables in `.env.production`
2. Build Docusaurus site:
```bash
cd docusaurus-book
npm run build
```

### 2. Deploy Frontend to GitHub Pages

Configure `docusaurus.config.js` with your GitHub repository information and run:

```bash
npm run deploy
```

### 3. Deploy Backend

Optionally deploy the backend API to a service like Railway, Heroku, or AWS (instructions will vary by platform).

## Useful Commands

- `npm start` - Start Docusaurus development server
- `npm run build` - Build static files for production
- `npm run serve` - Serve the built static files locally
- `cd backend && uvicorn main:app --reload` - Start backend development server
- `cd backend && python -m scripts.ingest_documents` - Ingest document content to vector DB
- `cd backend && python -m pytest` - Run backend tests

## Troubleshooting

**Issue**: Chatbot responses are slow or timing out
**Solution**: Check that:
1. All environment variables are correctly set
2. Both OpenAI and Qdrant services are accessible
3. Network connectivity is stable

**Issue**: Text selection feature not working
**Solution**: 
1. Verify the TextSelector component is properly integrated
2. Check browser console for JavaScript errors
3. Ensure the chatbot API endpoint is correctly configured