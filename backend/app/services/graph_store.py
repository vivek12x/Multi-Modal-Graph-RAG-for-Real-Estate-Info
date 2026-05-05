from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import networkx as nx
from networkx.readwrite import json_graph

from ..config import Settings
from ..utils.text import extract_entities
from .modality import ProcessedDocument


class GraphStore:
    """
    Service for managing the property knowledge graph using NetworkX.
    The graph organizes property data into nodes (documents, chunks, entities)
    and edges (HAS_CHUNK, MENTIONS, CROSS_MODAL_LINK).
    """
    def __init__(self, settings: Settings) -> None:
        """
        Initializes the graph store and loads the graph from disk if it exists.
        """
        self.settings = settings
        self.path = Path(settings.graph_path)
        self.graph = self._load_graph()

    def _load_graph(self) -> nx.MultiDiGraph:
        """Loads the graph from a JSON file using node-link format."""
        if self.path.exists():
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            return json_graph.node_link_graph(payload, directed=True, multigraph=True)
        return nx.MultiDiGraph()

    def _save(self) -> None:
        """Saves the current graph state to disk in JSON format."""
        payload = json_graph.node_link_data(self.graph)
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def add_document(self, document: ProcessedDocument) -> None:
        """
        Adds a processed document to the property graph.
        Creates a document node, chunk nodes, and entity nodes.
        Establishes relationships between them and cross-modal links 
        where shared entities exist across different document types.
        """
        doc_node = f"doc::{document.document_id}"
        self.graph.add_node(
            doc_node,
            kind="document",
            title=document.title,
            modality=document.modality,
            filename=document.filename,
        )

        is_large_doc = len(document.chunks) > 50
        
        for index, chunk in enumerate(document.chunks):
            chunk_node = f"chunk::{chunk.chunk_id}"
            
            # Optimization: Only extract entities for every 3rd chunk if document is very large
            if is_large_doc and index % 3 != 0:
                chunk_entities = []
            else:
                chunk_entities = extract_entities(chunk.content, limit=4) or document.entities
                
            self.graph.add_node(
                chunk_node,
                kind="chunk",
                modality=chunk.modality,
                title=chunk.title,
                preview=chunk.content[:240],
            )
            self.graph.add_edge(doc_node, chunk_node, relation="HAS_CHUNK")

            for entity in set(chunk_entities):
                entity_node = f"entity::{entity}"
                mention_count = self.graph.nodes[entity_node]["mention_count"] if entity_node in self.graph else 0
                self.graph.add_node(entity_node, kind="entity", value=entity, mention_count=mention_count + 1)
                self.graph.add_edge(chunk_node, entity_node, relation="MENTIONS")
                self.graph.add_edge(doc_node, entity_node, relation="CONTAINS_ENTITY")

                related_docs = [
                    neighbor
                    for neighbor in self.graph.predecessors(entity_node)
                    if neighbor.startswith("doc::") and neighbor != doc_node
                ]
                for related_doc in related_docs:
                    related_modality = self.graph.nodes[related_doc].get("modality")
                    if related_modality != document.modality:
                        self.graph.add_edge(doc_node, related_doc, relation="CROSS_MODAL_LINK", entity=entity)

        self._save()

    def delete_document(self, document_id: str) -> None:
        """
        Removes a document and its associated chunks from the graph.
        Updates mention counts for entities and removes orphan entity nodes.
        """
        doc_node = f"doc::{document_id}"
        if doc_node not in self.graph:
            return

        chunk_nodes = [neighbor for neighbor in self.graph.neighbors(doc_node) if str(neighbor).startswith("chunk::")]
        entity_decrements: Counter[str] = Counter()

        for chunk_node in chunk_nodes:
            if chunk_node not in self.graph:
                continue
            for _, entity_node, edge_data in self.graph.out_edges(chunk_node, data=True):
                if edge_data.get("relation") == "MENTIONS":
                    entity_decrements[entity_node] += 1

        self.graph.remove_node(doc_node)
        for chunk_node in chunk_nodes:
            if chunk_node in self.graph:
                self.graph.remove_node(chunk_node)

        for entity_node, decrement in entity_decrements.items():
            if entity_node not in self.graph:
                continue
            current_count = int(self.graph.nodes[entity_node].get("mention_count", 1))
            new_count = max(0, current_count - decrement)
            if new_count == 0:
                self.graph.remove_node(entity_node)
            else:
                self.graph.nodes[entity_node]["mention_count"] = new_count

        orphan_entities = [
            node
            for node, data in self.graph.nodes(data=True)
            if data.get("kind") == "entity" and self.graph.degree(node) == 0
        ]
        for entity_node in orphan_entities:
            self.graph.remove_node(entity_node)

        self._save()

    def expand_hit(self, document_id: str, chunk_id: str, limit: int) -> list[str]:
        """
        Retrieves relational insights for a specific vector search hit.
        Traverses the graph from the chunk or document node to find neighboring
        entities, related chunks, or cross-modal links.
        """
        doc_node = f"doc::{document_id}"
        chunk_node = f"chunk::{chunk_id}"
        insights: list[str] = []

        for node in (chunk_node, doc_node):
            if node not in self.graph:
                continue
            for neighbor in list(self.graph.neighbors(node))[:limit]:
                edge_data = self.graph.get_edge_data(node, neighbor)
                if not edge_data:
                    continue
                relation = next(iter(edge_data.values())).get("relation", "RELATED")
                neighbor_data = self.graph.nodes[neighbor]
                if neighbor_data.get("kind") == "entity":
                    insights.append(f"{relation}: {neighbor_data.get('value')}")
                elif neighbor_data.get("kind") == "chunk":
                    insights.append(f"{relation}: related chunk from {neighbor_data.get('title')}")
                elif neighbor_data.get("kind") == "document":
                    insights.append(
                        f"{relation}: {neighbor_data.get('title')} ({neighbor_data.get('modality')})"
                    )
        return insights[:limit]

    def summarize(self) -> dict:
        modality_counter = Counter()
        entity_counter = Counter()

        for _, data in self.graph.nodes(data=True):
            if data.get("kind") == "document":
                modality_counter[data.get("modality", "unknown")] += 1
            if data.get("kind") == "entity":
                entity_counter[data.get("value", "")] += int(data.get("mention_count", 1))

        return {
            "total_nodes": self.graph.number_of_nodes(),
            "total_edges": self.graph.number_of_edges(),
            "documents_by_modality": dict(modality_counter),
            "top_entities": [entity for entity, _ in entity_counter.most_common(8) if entity],
        }
