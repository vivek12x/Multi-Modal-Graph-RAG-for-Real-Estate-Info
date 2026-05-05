from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from uuid import uuid4

from fastapi import HTTPException
from fastapi import UploadFile

from ..config import Settings
from ..schemas import QueryPlan, QueryRequest, QueryResponse, RetrievalResult
from ..utils.text import extract_keywords
from .embedding import EmbeddingService
from .graph_store import GraphStore
from .llm import LLMService
from .modality import ModalityProcessor, ProcessedDocument
from .storage import DocumentRegistry
from .vector_store import VectorStore


class RAGOrchestrator:
    """
    Main orchestration service for the Real Estate IQ platform.
    Coordinates between document ingestion, vector storage, 
    knowledge graph management, and multi-modal query execution.
    """
    def __init__(self, settings: Settings) -> None:
        """
        Initializes the orchestrator with all necessary sub-services.
        """
        self.settings = settings
        self.registry = DocumentRegistry(settings.registry_path)
        self.embedding_service = EmbeddingService(settings)
        self.llm_service = LLMService(settings)
        self.modality_processor = ModalityProcessor(settings, self.llm_service)
        self.vector_store = VectorStore(settings)
        self.graph_store = GraphStore(settings)

    async def ingest_files(self, files: Iterable[UploadFile]) -> list[dict]:
        """
        Handles multi-modal file ingestion. 
        Processes each file into chunks, generates embeddings, 
        updates the vector store and property graph, and registers the document.
        """
        ingested_records: list[dict] = []

        for upload in files:
            saved_path = await self._save_upload(upload)
            document = self.modality_processor.process(saved_path, original_filename=upload.filename)
            document.metadata["created_at"] = datetime.now(timezone.utc).isoformat()
            for chunk in document.chunks:
                chunk.metadata["created_at"] = document.metadata["created_at"]

            embeddings = []
            if document.modality == "image" and "source_path" in document.metadata:
                img_emb = self.embedding_service.embed_image(document.metadata["source_path"])
                embeddings = [img_emb for _ in document.chunks]
            else:
                embeddings = self.embedding_service.embed_texts(chunk.content for chunk in document.chunks)
            
            self.vector_store.upsert_chunks(document.chunks, embeddings)
            self.graph_store.add_document(document)

            record = document.to_registry_record()
            self.registry.upsert_document(record)
            ingested_records.append(record)

        return ingested_records

    def query(self, request: QueryRequest) -> QueryResponse:
        """
        Executes a multi-modal RAG query.
        1. Builds a query plan.
        2. Retrieves relevant chunks via vector search.
        3. Expands context using knowledge graph insights.
        4. Generates a grounded answer using the LLM.
        """
        plan = self._build_query_plan(request)
        query_embedding = self.embedding_service.embed_query(plan.rewritten_query)
        hits = self.vector_store.query(query_embedding, plan.top_k, plan.modality_filter)

        retrieved_context: list[RetrievalResult] = []
        citations: list[str] = []
        graph_insights: list[str] = []

        for hit in hits:
            metadata = hit["metadata"]
            graph_context = self.graph_store.expand_hit(
                document_id=metadata["document_id"],
                chunk_id=hit["chunk_id"],
                limit=self.settings.graph_neighbor_limit,
            )
            result = RetrievalResult(
                chunk_id=hit["chunk_id"],
                document_id=metadata["document_id"],
                title=metadata["title"],
                modality=metadata["modality"],
                score=hit["score"],
                content=hit["content"],
                graph_context=graph_context,
                metadata=metadata,
            )
            retrieved_context.append(result)
            citations.append(f"{result.title} [{result.modality}]")
            graph_insights.extend(graph_context)

        unique_insights = list(dict.fromkeys(graph_insights))
        answer = self.llm_service.generate_answer(request.question, plan, retrieved_context, unique_insights)

        return QueryResponse(
            answer=answer,
            query_plan=plan,
            retrieved_context=retrieved_context,
            graph_insights=unique_insights,
            citations=list(dict.fromkeys(citations)),
        )

    def list_documents(self) -> list[dict]:
        """Returns a list of all indexed property documents."""
        return self.registry.list_documents()

    def graph_summary(self) -> dict:
        """Returns statistical summary of the knowledge graph."""
        return self.graph_store.summarize()

    def delete_document(self, document_id: str) -> dict:
        """
        Deletes a document from the registry, filesystem, 
        vector database, and property graph.
        """
        deleted = self.registry.delete_document(document_id)
        if deleted is None:
            raise HTTPException(status_code=404, detail="Property document not found.")

        source_path = deleted.get("metadata", {}).get("source_path")
        if source_path:
            path = Path(source_path)
            if path.exists():
                path.unlink(missing_ok=True)

        self.vector_store.delete_document(document_id)
        self.graph_store.delete_document(document_id)
        return deleted

    async def _save_upload(self, upload: UploadFile) -> Path:
        """Saves an uploaded file to the local uploads directory."""
        destination = self.settings.uploads_dir / f"{uuid4()}-{upload.filename}"
        content = await upload.read()
        destination.write_bytes(content)
        return destination

    def _build_query_plan(self, request: QueryRequest) -> QueryPlan:
        """
        Processes a raw query request into a structured query plan.
        Handles normalization and keyword extraction.
        """
                question = request.question.strip()
        """Build a QueryPlan from the raw request.
        If the client does not specify any modalities we fall back to searching all supported types
        (text, image, pdf). This prevents unintentionally empty filters which would otherwise
        return no results.
        """
        if request.selected_modalities:
            modality_filter = [modality.lower() for modality in request.selected_modalities]
        else:
            modality_filter = ["text", "image", "pdf"]

        return QueryPlan(
            rewritten_query=question,
            modality_filter=modality_filter,
            keywords=extract_keywords(question),
            top_k=max(1, min(request.top_k or self.settings.query_top_k, 10)),
        )
