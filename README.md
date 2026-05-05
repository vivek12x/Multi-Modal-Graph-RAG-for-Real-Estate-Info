# RealEstateIQ — Property Intelligence Platform

*Contributed by automated assistant for documentation improvements.*

A production-oriented academic assignment that implements an end-to-end **Multi-Modal Retrieval Augmented Generation system with knowledge graph capabilities** tailored for Real Estate. The platform ingests `text` property listings, `pdf` brochures and inspection reports, and `image` property photos, stores chunk embeddings in `Pinecone`, models relationships in `NetworkX`, and answers user questions through grounded retrieval plus local Ollama-backed generation.

## What This Project Does

This system lets a real estate user:

- upload property documents across multiple modalities
- convert each modality into retrieval-ready text
- store semantic chunks in a vector database
- connect related chunks and entities through a property knowledge graph
- ask grounded questions over the uploaded property knowledge base
- inspect retrieved evidence, graph insights, and generated answers in a polished frontend

The current implementation uses:

- `qwen2:0.5b` on local Ollama for final answer generation
- `sentence-transformers/clip-ViT-B-32` for unified cross-modal text and image embeddings
- `Pinecone` serverless vector database

## Key Features

- Multi-modal ingestion pipeline for property listing text, PDF brochures/inspection reports, property photos, and optional audio walkthroughs.
- Vector retrieval using `Pinecone` for serverless cloud storage.
- Knowledge graph construction using `NetworkX` for property, chunk, entity, and cross-modal relationships.
- FastAPI backend exposing ingestion, querying, graph summary, inventory listing, and file deletion APIs.
- React + Vite frontend with a presentation-ready dark-themed dashboard, upload workspace, query console, and evidence panels.
- File inventory management with per-listing removal from the UI.
- Dockerized deployment with a single `docker-compose.yml`.
- Local Ollama integration using your host Ollama server.
- Graceful fallback behavior if cloud APIs are unavailable or disabled.

## Evaluation Mapping

This implementation is intentionally aligned with the assignment rubric:

- `System Design & Architecture`
  - clear backend/frontend separation
  - explicit ingestion, retrieval, graph, and generation stages
- `Multi-Modal Implementation`
  - working ingestion for text, PDF, and image modalities
  - image understanding handled through a local vision model
- `Functionality & Demo`
  - interactive upload, query, retrieval, graph insights, and listing removal flow
- `Dockerization & Deployment`
  - single `docker-compose.yml` entry point
- `Code Quality & GitHub Usage`
  - modular backend services and documented branching strategy
- `Literature Survey`
  - included in this README and tied back to design choices
- `Presentation Quality`
  - architecture diagram, demo script, and polished dark-themed UI included

## Architecture Diagram

```mermaid
flowchart LR
    A[User Uploads Property Docs] --> B[FastAPI Ingestion API]
    B --> C{Modality Router}
    C -->|Text Listing| D[Text Extractor]
    C -->|PDF Brochure| E[PDF Parser]
    C -->|Property Photo| F[Ollama Vision Descriptor]
    C -->|Audio Walkthrough| G[Audio Transcriber]
    D --> H[Chunking + Metadata]
    E --> H
    F --> H
    G --> H
    H --> I[CLIP Embedding Service]
    I --> J[Pinecone Vector Store]
    H --> K[Entity Extraction]
    K --> L[NetworkX Property Graph]

    M[User Property Query] --> N[Query Planner]
    N --> O[CLIP Query Embedding]
    O --> J
    J --> P[Top-K Retrieved Chunks]
    P --> Q[Graph Expansion]
    L --> Q
    Q --> R[Ollama qwen2:0.5b Answer Generator]
    R --> S[Grounded Answer + Citations + Graph Insights]
```

The editable Mermaid source is available in [docs/architecture.mmd](docs/architecture.mmd).

## Tech Stack

- Frontend: React, Vite, TypeScript, custom CSS (dark teal theme)
- Backend: FastAPI, Python 3.11
- Embeddings: `sentence-transformers/clip-ViT-B-32`
- Vector Database: Pinecone
- Knowledge Graph: NetworkX
- Answer Model: Ollama `qwen2:0.5b`
- Vision Model: Ollama `moondream`
- Parsing: `PyPDF2`, `Pillow`
- Deployment: Docker, Docker Compose, Nginx

## Project Structure

```text
.
- backend
  - app
    - api
    - services
    - utils
    - main.py
  - data
  - Dockerfile
  - requirements.txt
- frontend
  - src
  - Dockerfile
  - nginx.conf
  - package.json
- docs
  - architecture.mmd
  - demo-script.md
- docker-compose.yml
- .env.example
- README.md
```

## Supported Modalities

### 1. Text

- Extensions: `.txt`, `.md`, `.csv`, `.json`, `.html`
- Use case: property descriptions, neighborhood summaries, agent notes
- Flow: read → normalize → chunk → embed → index

### 2. PDF

- Extension: `.pdf`
- Use case: property brochures, inspection reports, legal documents
- Flow: extract page text with `PyPDF2` → chunk → embed → index

### 3. Image

- Extensions: `.png`, `.jpg`, `.jpeg`, `.bmp`, `.gif`, `.webp`
- Use case: exterior/interior property photos, floor plans
- Flow:
  - Ollama `moondream` describes room features, architectural style, and visible amenities
  - CLIP embedding allows semantic matching between text queries and property photos (e.g., "open plan kitchen" returns photos of open kitchens)

### Optional 4. Audio

- Extensions: `.mp3`, `.wav`, `.m4a`, `.ogg`, `.flac`
- Use case: agent audio walkthroughs or recorded property tours
- Flow:
  - with `LLM_PROVIDER=openai` and valid API access: Whisper transcription
  - otherwise: filename-level placeholder metadata

## Query Pipeline

1. Query processing rewrites the question, extracts keywords, and infers modality filters.
2. Query embeddings are generated locally using the CLIP model.
3. Pinecone returns top-k relevant chunks (both text and images).
4. NetworkX expands each hit with graph-neighbor insights such as related entities and cross-modal links.
5. Ollama `qwen2:0.5b` generates the final answer from grounded retrieved context.
6. If an external model path fails, the backend falls back to a deterministic extractive answer mode instead of crashing.

## Knowledge Graph Design

The graph contains:

- `document` nodes for uploaded property assets
- `chunk` nodes for retrieval units
- `entity` nodes extracted from content (locations, agents, neighborhoods, property types)

Relationships include:

- `HAS_CHUNK`
- `MENTIONS`
- `CONTAINS_ENTITY`
- `CROSS_MODAL_LINK`

This gives the project genuine graph-RAG behavior: e.g., a text listing and a photo of the same property become linked through shared entities.

## API Endpoints

- `GET /api/health` - service health
- `GET /api/documents` - list indexed property documents
- `DELETE /api/documents/{document_id}` - remove one indexed document from inventory, vectors, graph, and uploads
- `GET /api/graph` - graph summary for the frontend
- `POST /api/ingest` - upload and index one or more files
- `POST /api/query` - run a grounded multi-modal RAG query

## Frontend Experience

The frontend uses a **dark teal / midnight slate** theme (distinct from the original warm parchment design):

- branded dashboard header with glowing status indicator
- upload panel with selected-file previews
- inventory cards with delete actions — now labelled as "Property Inventory"
- property knowledge graph analytics section with modality distribution bars
- guided query workspace with real estate quick-prompt suggestions
- structured answer panel with citations, graph insights, and retrieved evidence

### Layout Differences from Original

The workspace layout is swapped compared to the base project:

- **Query Console and Results** occupy the **left column**
- **Upload, Inventory, and Graph** occupy the **right column**
- In the topbar, the **status pill is on the left** and the **brand block is on the right**

## Expected Outputs

When the system is working correctly, the evaluator should observe:

- after file upload:
  - inventory cards appear immediately
  - modality labels are correct
  - graph node and edge counts increase
- after a query:
  - an answer is generated in the response panel
  - citations appear for retrieved property sources
  - graph insights appear when relationships exist
  - evidence cards show top retrieved chunks
- after deleting a listing:
  - the inventory card disappears
  - graph counts update
  - subsequent answers no longer use the removed listing

## How To Run

### Option 1: Docker Compose

1. Copy `.env.example` to `.env`.
2. Start Ollama on your machine.
3. Make sure these models exist locally:

```powershell
ollama list
```

You should see:

- `qwen2:0.5b`
- `moondream`

If `moondream` is missing:

```powershell
ollama pull moondream
```

4. Ensure `.env` contains:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=qwen2:0.5b
OLLAMA_VISION_MODEL=moondream
OLLAMA_TIMEOUT_SECONDS=120
PINECONE_API_KEY=your_pinecone_api_key_here
PINECONE_INDEX_NAME=realestate-iq
```

5. Run:

```bash
docker compose up --build
```

6. Open:

- Frontend: `http://localhost:3000`
- Backend docs: `http://localhost:8000/docs`
- Host Ollama API: `http://localhost:11434`

### Option 2: Run Locally Without Docker

Backend:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Recommended Test Flow

1. Upload one `.txt` property listing.
2. Upload one `.pdf` brochure or inspection report.
3. Upload one `.jpg` or `.png` property photo.
4. Confirm:
   - inventory cards appear
   - graph metrics update
   - modality rows appear in the graph section
5. Ask:

```text
Show me 3BHK properties with an open kitchen and parking from the uploaded listings.
```

6. Verify:

   - answer is generated
   - citations appear
   - graph insights appear
   - evidence cards appear
7. Remove one listing from inventory and confirm:

   - it disappears from the UI
   - graph counts update
   - it no longer contributes to future answers

## Suggested Sample Questions

Use questions like these during testing or presentation:

- `Show me properties near good schools from the uploaded listings.`
- `What are the key features and price range of the 2BHK apartments?`
- `Find properties with a garden based on the uploaded photos and descriptions.`
- `Compare the floor plans of the uploaded properties.`

## Demo Flow For Presentation

A ready demo outline is available in [docs/demo-script.md](docs/demo-script.md). Suggested flow:

1. Show the architecture diagram.
2. Explain the dual memory design: vector store + property graph.
3. Upload one file from each supported modality.
4. Highlight graph counts, modality breakdown, and inventory cards.
5. Run a cross-modal property query.
6. Show retrieved evidence, graph insights, and grounded answer.
7. Demonstrate listing deletion to show inventory management.

## Challenges Faced And Solutions

### Challenge 1: Different modalities do not naturally become searchable in the same way

Text listings and PDFs already contain text, but property photos do not. The solution was to normalize every modality into a text-centric intermediate representation before chunking and retrieval.

### Challenge 2: Graph-RAG can become too operationally heavy for a coursework demo

Neo4j would increase setup complexity. `NetworkX` was selected as a lightweight graph layer that still satisfies graph reasoning and explainability requirements while being easy to run locally.

### Challenge 3: API quota and internet dependence can break live demos

The project was shifted to local Ollama-based generation and local CLIP embeddings by default, so the demo remains stable even without cloud model access.

### Challenge 4: Demo usability matters, not just backend correctness

The frontend was designed with a dark teal theme and swapped workspace layout to improve visual hierarchy and make the property intelligence use case immediately clear to an evaluator.

## Known Limitations

- Image understanding quality depends on the capability of the local vision model (`moondream`) and may be weaker than larger cloud multimodal models.
- Audio support remains optional and is stronger with a cloud transcription provider.
- Local deterministic embeddings are stable and demo-friendly, but they are less semantically rich than strong cloud embedding models.
- This project prioritizes reliability and academic presentation value over enterprise-scale optimization.

## Literature Survey

This project references the paper **"A Survey on Large Language Model based Autonomous Agents"** by Lei Wang, Chen Ma, Xueyang Feng, Zeyu Zhang, Hao Yang, Jingsen Zhang, Zhiyuan Chen, Jiakai Tang, Xu Chen, Yankai Lin, Wayne Xin Zhao, Zhewei Wei, and Ji-Rong Wen, published in *Frontiers of Computer Science* in 2024.

Source:

- Springer article: https://link.springer.com/article/10.1007/s11704-024-40231-1

Summary:

- The paper organizes LLM-based autonomous agents into modules such as profiling, memory, planning, and action.
- It argues that strong agent behavior comes from orchestration around the model, not only the model itself.
- That directly influenced this project: Pinecone acts as retrieval memory, the NetworkX property graph adds structured relational memory, and the query planner orchestrates retrieval before answer generation.
- The survey also highlights robustness, grounding, and evaluation as central concerns, which is why this project surfaces citations, graph insights, and evidence-backed responses.

## GitHub And Branching Strategy

Recommended branching model:

- `main` for stable demo-ready code
- `dev` for integration
- `feature/ingestion-pipeline`
- `feature/ollama-integration`
- `feature/frontend-polish`
- `feature/inventory-management`

Suggested workflow:

1. Create feature branches from `dev`.
2. Make focused commits with descriptive messages.
3. Open Pull Requests into `dev`.
4. Merge `dev` into `main` once the demo build is stable.

Example commit messages:

- `feat(backend): add multimodal ingestion pipeline for real estate docs`
- `feat(llm): integrate local ollama for property query answering`
- `feat(frontend): implement dark teal theme and swapped workspace layout`
- `feat(inventory): add property listing deletion from ui and backend`
- `docs(readme): align setup and demo steps with real estate domain`

## Submission Checklist

- [X] Full-stack app with React frontend and FastAPI backend
- [X] Multi-modal ingestion for at least three modalities
- [X] Vector database retrieval (Pinecone)
- [X] Knowledge graph construction (NetworkX)
- [X] Local LLM-based answer generation (Ollama)
- [X] Dockerfiles and `docker-compose.yml`
- [X] `.env.example`
- [X] README with architecture, setup, challenges, and literature survey

## Notes

- The backend runtime targets Python 3.11, which matches the Dockerfile.
- Local Ollama must be running on the host machine for the Dockerized backend to reach `host.docker.internal:11434`.
- The Pinecone index name is `realestate-iq` — make sure your `.env` matches.
- If a real OpenAI key was used during testing, rotate it before publishing the repository.
