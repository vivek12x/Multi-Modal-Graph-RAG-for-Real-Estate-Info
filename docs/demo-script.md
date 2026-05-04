# Demo Script — RealEstateIQ Property Intelligence Platform

## Duration
10 minutes

## Suggested Flow

1. **Show the Architecture Diagram** (1 min)
   - Walk through the Mermaid diagram in `docs/architecture.mmd`.
   - Explain the dual-memory design: Pinecone (vector) + NetworkX (property graph).

2. **Explain Multi-Modal Design** (1 min)
   - Text listings → parsed and chunked directly.
   - PDF brochures → extracted with PyPDF2.
   - Property photos → described by Ollama moondream vision model, then embedded with CLIP.
   - Audio walkthroughs → transcribed (optional).

3. **Upload One File Per Modality** (2 min)
   - Upload a `.txt` property description.
   - Upload a `.pdf` brochure.
   - Upload a `.jpg` or `.png` property photo.
   - Show inventory cards appear and graph node/edge counts increase.

4. **Highlight Graph Metrics** (1 min)
   - Show modality distribution bars in the Property Knowledge Graph panel.
   - Note the entity chips (locations, agents, neighborhoods).

5. **Run a Cross-Modal Query** (2 min)
   - Example: "Show me properties with a garden and an open kitchen from the uploaded listings."
   - Show the answer, citations, graph insights, and evidence cards.

6. **Demonstrate Retrieval Evidence** (1 min)
   - Point out the score percentages in the evidence cards.
   - Show graph context pills (cross-modal links).

7. **Delete a Listing** (1 min)
   - Click "Remove Listing" on one card.
   - Confirm it disappears and graph counts update.
   - Run the query again to show it no longer cites the removed listing.

8. **Wrap Up** (1 min)
   - Summarize the vector + graph dual-memory architecture.
   - Point to Docker Compose single-command deployment.
