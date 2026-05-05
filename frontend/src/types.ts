/**
 * Summarized view of an indexed property document for inventory listings.
 */
export type DocumentSummary = {
  document_id: string;
  filename: string;
  title: string;
  modality: string;
  chunk_count: number;
  entity_count: number;
  created_at: string;
  metadata: Record<string, string | number | boolean | null>;
};

/**
 * Statistical summary of the property knowledge graph.
 */
export type GraphSummary = {
  total_nodes: number;
  total_edges: number;
  documents_by_modality: Record<string, number>;
  top_entities: string[];
};

/**
 * A single retrieved hit from the vector store, 
 * augmented with context from the property graph.
 */
export type RetrievalResult = {
  chunk_id: string;
  document_id: string;
  title: string;
  modality: string;
  score: number;
  content: string;
  graph_context: string[]; // Neighboring entities or linked documents
  metadata: Record<string, string | number | boolean | null>;
};

/**
 * Encapsulates the logic of how a query is being executed.
 */
export type QueryPlan = {
  rewritten_query: string;
  modality_filter: string[];
  keywords: string[];
  top_k: number;
};

/**
 * Standard response from the RAG pipeline.
 */
export type QueryResponse = {
  answer: string;
  query_plan: QueryPlan;
  retrieved_context: RetrievalResult[];
  graph_insights: string[];
  citations: string[];
};
