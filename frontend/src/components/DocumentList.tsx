import type { DocumentSummary } from "../types";

type DocumentListProps = {
  documents: DocumentSummary[];
  onDelete: (documentId: string) => void;
  deletingId: string | null;
};

export function DocumentList({ documents, onDelete, deletingId }: DocumentListProps) {
  return (
    <section className="glass-card panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Property Inventory</p>
          <h2>Indexed listings & documents</h2>
        </div>
        <span className="pill">{documents.length} assets</span>
      </div>
      <div className="document-list">
        {documents.length === 0 ? (
          <p className="empty-state">Upload property listings, floor plans, or inspection reports to build your graph-backed knowledge base.</p>
        ) : (
          documents.map((document) => (
            <article key={document.document_id} className="document-card">
              <div className="document-top">
                <span className={`modality-tag modality-${document.modality}`}>{document.modality}</span>
                <span className="tiny">{new Date(document.created_at).toLocaleString()}</span>
              </div>
              <div className="document-body">
                <h3>{document.title}</h3>
                <p className="muted document-filename">{document.filename}</p>
              </div>
              <div className="document-metrics">
                <span>{document.chunk_count} chunks</span>
                <span>{document.entity_count} entities</span>
              </div>
              <button
                type="button"
                className="danger-button"
                onClick={() => onDelete(document.document_id)}
                disabled={deletingId === document.document_id}
              >
                {deletingId === document.document_id ? "Removing..." : "Remove Listing"}
              </button>
            </article>
          ))
        )}
      </div>
    </section>
  );
}
