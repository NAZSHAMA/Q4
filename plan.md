# Implementation Plan: Physical AI & Humanoid Robotics Course Textbook

**Branch**: `1-physical-ai-humanoid-robotics-course` | **Date**: 2025-12-16 | **Spec**: [link to spec]
**Input**: Feature specification from `/specs/physical-ai-humanoid-robotics-course/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Develop a comprehensive textbook on Physical AI & Humanoid Robotics using Docusaurus for the frontend and an integrated RAG chatbot powered by OpenAI Agents/ChatKit SDKs, Neon Postgres, and Qdrant. The system will allow users to select text portions and ask questions constrained to those selections.

## Technical Context

**Language/Version**: Python 3.11, JavaScript/TypeScript, Node.js 18+
**Primary Dependencies**: Docusaurus, FastAPI, OpenAI SDK, Neon Postgres client, Qdrant client
**Storage**: Neon Serverless Postgres for metadata, Qdrant Cloud Free Tier for embeddings
**Testing**: pytest, Jest
**Target Platform**: Web application deployable to GitHub Pages
**Project Type**: Docusaurus static site with embedded React components for chatbot
**Performance Goals**: 95th percentile response time < 3 seconds for chat queries
**Constraints**: < 200ms p95 for static page loads, free tier resources for Neon and Qdrant
**Scale/Scope**: Single textbook site, multiple chapters, concurrent users supported

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

All requirements align with the project constitution focusing on SDD, tool-first approach, test-first development, and observability.

## Project Structure

### Documentation (this feature)

```text
specs/physical-ai-humanoid-robotics-course/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/           # Phase 1 output (/sp.plan command)
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
docusaurus-book/
├── blog/
├── docs/
│   ├── intro.md
│   ├── chapter-1/
│   ├── chapter-2/
│   └── ...
├── src/
│   ├── components/
│   │   ├── ChatBot/
│   │   └── TextSelector/
│   ├── pages/
│   ├── css/
│   └── utils/
├── static/
├── package.json
├── sidebars.js
└── docusaurus.config.js
├── backend/
│   ├── main.py
│   ├── models/
│   ├── routes/
│   ├── database/
│   ├── rag/
│   └── tests/
├── requirements.txt
└── Dockerfile
```

**Structure Decision**: Monorepo with Docusaurus frontend and FastAPI backend in separate directories. The chatbot component will communicate with the backend API to process user queries and text selections.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Two-part architecture (frontend/backend) | Required for RAG functionality which needs server-side processing | Client-side only solutions insufficient for vector database operations |