import { useEffect, useState, type FormEvent } from "react";

import { DocumentList } from "./components/DocumentList";
import { GraphPanel } from "./components/GraphPanel";
import { QueryWorkspace } from "./components/QueryWorkspace";
import { ResultPanel } from "./components/ResultPanel";
import { StatCard } from "./components/StatCard";
import { deleteDocument, fetchDocuments, fetchGraphSummary, uploadFiles } from "./lib";
import type { DocumentSummary, GraphSummary, QueryResponse } from "./types";

const pipelineSteps = [
  "1. Multi-modal ingestion for property listings (text), brochures (PDF), property photos (image), and walkthrough audio",
  "2. Chunking and CLIP embedding generation stored in Pinecone serverless vector database",
  "3. Entity extraction and relationship construction in a NetworkX property knowledge graph",
  "4. Query planning, top-k retrieval, graph expansion, and Ollama-grounded answer generation",
];

export default function App() {
  // --- State Hooks ---
  const [documents, setDocuments] = useState<DocumentSummary[]>([]); // Full inventory of indexed property assets
  const [graph, setGraph] = useState<GraphSummary | null>(null);    // Knowledge graph statistics and modality breakdown
  const [result, setResult] = useState<QueryResponse | null>(null); // Last execution result from the RAG pipeline
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);   // Files staged for ingestion
  const [uploading, setUploading] = useState(false);               // UI state for ingestion progress
  const [deletingId, setDeletingId] = useState<string | null>(null); // Tracks specifically which item is being removed
  const [error, setError] = useState("");                          // Global error reporting

  /**
   * Refreshes the local dashboard data by fetching current documents 
   * and graph statistics from the FastAPI backend.
   */
  async function refreshData() {
    try {
      const [documentResponse, graphResponse] = await Promise.all([fetchDocuments(), fetchGraphSummary()]);
      setDocuments(documentResponse);
      setGraph(graphResponse);
    } catch (refreshError) {
      setError(refreshError instanceof Error ? refreshError.message : "Failed to load backend data.");
    }
  }

  useEffect(() => {
    void refreshData();
  }, []);

  /**
   * Orchestrates the ingestion of selected property documents.
   * Sends files to the backend for chunking, embedding, and graph entry.
   */
  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedFiles.length) {
      return;
    }

    setUploading(true);
    setError("");
    try {
      await uploadFiles(selectedFiles);
      setSelectedFiles([]);
      await refreshData();
    } catch (uploadError) {
      let message = uploadError instanceof Error ? uploadError.message : "Upload failed.";
      
      // Handle Nginx 504 Gateway Timeout HTML page - common in academic/demo setups
      if (message.includes("<html") || message.includes("504 Gateway Time-out")) {
        message = "The property document is being processed in the background. Please wait a moment and refresh the dashboard.";
      }
      
      setError(message);
    } finally {
      setUploading(false);
    }
  }

  /**
   * Removes a property document from the unified inventory, 
   * including the vector store and the NetworkX graph.
   */
  async function handleDelete(documentId: string) {
    setDeletingId(documentId);
    setError("");
    try {
      await deleteDocument(documentId);
      // If the current query results point to the deleted document, clear them for consistency.
      setResult((current) =>
        current && current.retrieved_context.some((item) => item.document_id === documentId) ? null : current,
      );
      await refreshData();
    } catch (deleteError) {
      setError(deleteError instanceof Error ? deleteError.message : "Delete failed.");
    } finally {
      setDeletingId(null);
    }
  }

  const indexedCount = documents.length;
  const modalityCount = Object.keys(graph?.documents_by_modality ?? {}).length;
  const nodeCount = graph?.total_nodes ?? 0;

  return (
    <main className="app-shell">
      {/* Topbar — status pill LEFT, brand RIGHT (layout tweak vs original) */}
      <section className="topbar">
        <div className="topbar-status">
          <div className="status-pill">
            <span className="status-dot" />
            System Ready
          </div>
          <p className="muted">Dockerized full-stack app with local Ollama and property graph-backed retrieval.</p>
        </div>
        <div className="brand-block">
          <div className="brand-row">
            <div className="brand-mark">RE</div>
            <div>
              <h1 className="brand-title">RealEstateIQ</h1>
              <p className="brand-subtitle">AI-powered property search across listings, floor plans, and inspection reports</p>
            </div>
          </div>
        </div>
      </section>

      <section className="hero">
        <div className="hero-copy">
          <p className="eyebrow">Property Intelligence Platform</p>
          <h2 className="hero-title">Search properties through text, plans, and visual evidence.</h2>
          <p className="hero-text">
            A full-stack Retrieval Augmented Generation platform with vector search, graph-based context expansion,
            and cross-modal ingestion across property listings, PDFs, photos, and optional audio walkthroughs.
          </p>
          <div className="hero-highlights">
            <span className="feature-chip">Pinecone retrieval</span>
            <span className="feature-chip">NetworkX graph</span>
            <span className="feature-chip">Ollama generation</span>
            <span className="feature-chip">Docker-ready demo</span>
          </div>
        </div>
        <div className="hero-stats">
          <StatCard label="Indexed Properties" value={indexedCount} helper="Current knowledge base assets" />
          <StatCard label="Modalities" value={modalityCount} helper="Represented across the graph" />
          <StatCard label="Graph Nodes" value={nodeCount} helper="Properties, chunks, and entities tracked" />
        </div>
      </section>

      <section className="glass-card panel atmospheric-panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Pipeline</p>
            <h2>Architecture at a glance</h2>
          </div>
          <span className="pill accent-pill">Production-style flow</span>
        </div>
        <div className="pipeline-grid">
          {pipelineSteps.map((step) => (
            <article key={step} className="pipeline-card">
              <p>{step}</p>
            </article>
          ))}
        </div>
      </section>

      {/* Workspace — query/results on LEFT, upload/docs/graph on RIGHT (swapped vs original) */}
      <section className="workspace-grid">
        <div className="workspace-column">
          <QueryWorkspace onResult={setResult} />
          <ResultPanel result={result} />
        </div>

        <div className="workspace-column">
          <section className="glass-card panel upload-panel">
            <div className="panel-header">
              <div>
                <p className="eyebrow">Document Ingestion</p>
                <h2>Upload property documents</h2>
              </div>
              <span className="pill">{selectedFiles.length} selected</span>
            </div>
            <form className="upload-form" onSubmit={handleUpload}>
              <label className="upload-zone">
                <input
                  type="file"
                  multiple
                  accept=".txt,.md,.csv,.json,.pdf,.png,.jpg,.jpeg,.webp,.bmp,.gif,.mp3,.wav,.m4a,.ogg,.flac"
                  onChange={(event) => setSelectedFiles(Array.from(event.target.files || []))}
                />
                <span>{selectedFiles.length ? `${selectedFiles.length} file(s) selected` : "Choose listing text, brochure PDF, property photo, or audio walkthrough"}</span>
                <small>Text and PDF are parsed directly. Property photos use Ollama vision when available and then become semantically searchable.</small>
              </label>
              {selectedFiles.length ? (
                <div className="selected-file-grid">
                  {selectedFiles.map((file) => (
                    <div key={`${file.name}-${file.size}`} className="selected-file-pill">
                      <strong>{file.name}</strong>
                      <span>{Math.max(1, Math.round(file.size / 1024))} KB</span>
                    </div>
                  ))}
                </div>
              ) : null}
              <button type="submit" className="primary-button" disabled={uploading || !selectedFiles.length}>
                {uploading ? "Indexing property documents..." : "Ingest Into Property Graph RAG"}
              </button>
            </form>
            {error ? <p className="error-text">{error}</p> : null}
          </section>

          <DocumentList documents={documents} onDelete={handleDelete} deletingId={deletingId} />
          <GraphPanel graph={graph} />
        </div>
      </section>
    </main>
  );
}
