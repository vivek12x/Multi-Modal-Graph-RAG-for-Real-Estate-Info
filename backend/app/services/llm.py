from __future__ import annotations

import base64
from pathlib import Path

import httpx

from ..config import Settings
from ..schemas import QueryPlan, RetrievalResult

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - optional dependency path
    OpenAI = None


class LLMService:
    """
    Service for interacting with Large Language Models and Vision models.
    Supports local Ollama servers and cloud-based OpenAI/Gemini providers.
    """
    def __init__(self, settings: Settings) -> None:
        """
        Initializes the LLM service with the provided settings.
        Sets up API clients for local and cloud providers based on configuration.
        """
        self.settings = settings
        if settings.use_gemini and OpenAI:
            self.client = OpenAI(
                api_key=settings.gemini_api_key,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
            )
            self.chat_model = settings.gemini_model
        elif settings.use_openai and OpenAI:
            self.client = OpenAI(api_key=settings.openai_api_key)
            self.chat_model = settings.openai_chat_model
        else:
            self.client = None
            self.chat_model = None

        self.ollama_client = (
            httpx.Client(base_url=settings.ollama_base_url, timeout=settings.ollama_timeout_seconds)
            if settings.use_ollama
            else None
        )

    def generate_answer(
        self,
        question: str,
        query_plan: QueryPlan,
        retrieved_context: list[RetrievalResult],
        graph_insights: list[str],
    ) -> str:
        """
        Generates a grounded answer to a user question using retrieved context and graph insights.
        Attempts to use Ollama first, then falls back to OpenAI if configured, 
        and finally to a deterministic extractive summary if all else fails.
        """
        if not retrieved_context:
            return "No relevant property documents were found in the knowledge base. Please upload property listings, floor plans, or inspection reports and try again."

        if self.ollama_client:
            try:
                prompt = self._build_answer_prompt(question, query_plan, retrieved_context, graph_insights)
                response = self.ollama_client.post(
                    "/api/generate",
                    json={
                        "model": self.settings.ollama_model,
                        "prompt": prompt,
                        "stream": False,
                    },
                )
                response.raise_for_status()
                payload = response.json()
                answer = payload.get("response", "").strip()
                if answer:
                    return answer
            except Exception:
                self.ollama_client = None

        if self.client:
            try:
                prompt = self._build_answer_prompt(question, query_plan, retrieved_context, graph_insights)
                response = self.client.chat.completions.create(
                    model=self.chat_model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are a precise real estate RAG assistant. "
                                "Answer only from the supplied property context, cite evidence naturally, "
                                "and mention uncertainty when context is incomplete."
                            ),
                        },
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.2,
                )
                return response.choices[0].message.content or ""
            except Exception:
                self.client = None

        summary_lines = [
            f"Question: {question}",
            "",
            "Answer synthesized from retrieved property context:",
        ]
        for item in retrieved_context[:3]:
            summary_lines.append(f"- {item.title} ({item.modality}): {item.content[:260].strip()}")
        if graph_insights:
            summary_lines.append("")
            summary_lines.append("Graph insights:")
            for insight in graph_insights[:3]:
                summary_lines.append(f"- {insight}")
        return "\n".join(summary_lines)

    def describe_image(self, image_path: Path, filename: str) -> str:
        """
        Generates a detailed text description of a property image using vision models.
        Utilizes local Ollama (moondream) or cloud-based vision models.
        The description is then used for semantic search within the RAG pipeline.
        """
        import io
        from PIL import Image
        
        try:
            with Image.open(image_path) as img:
                if img.mode != "RGB":
                    img = img.convert("RGB")
                buffer = io.BytesIO()
                img.save(buffer, format="JPEG")
                encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
        except Exception as e:
            print(f"Error converting image format: {e}")
            encoded = base64.b64encode(image_path.read_bytes()).decode("utf-8")

        if self.ollama_client:
            try:
                response = self.ollama_client.post(
                    "/api/generate",
                    json={
                        "model": self.settings.ollama_vision_model,
                        "prompt": (
                            f"Act as an expert real estate inspector. Analyze this image ({filename}) with extreme detail for a property RAG system. "
                            "Extract and list: 1. Room type and purpose. 2. Materials (marble, wood, etc.). 3. Color palette. "
                            "4. Specific features (AC, pool, appliances). 5. Condition (mint, worn, luxury). "
                            "6. Any text or logos visible. Provide a comprehensive 8-10 sentence report."
                        ),
                        "images": [encoded],
                        "stream": False,
                    },
                )
                response.raise_for_status()
                payload = response.json()
                answer = payload.get("response", "").strip()
                if answer:
                    return answer
            except Exception as e:
                print(f"Ollama vision exception: {e}")
                pass

        if not self.client:
            return ""

        data_url = f"data:image/jpeg;base64,{encoded}"
        try:
            response = self.client.chat.completions.create(
                model=self.chat_model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": f"Describe the key semantic content of this property image named {filename} for retrieval in a real estate RAG system. Focus on rooms, architectural style, condition, and notable features. Keep it to 5-7 sentences."},
                            {"type": "image_url", "image_url": {"url": data_url}},
                        ],
                    }
                ],
                temperature=0.2,
            )
            return response.choices[0].message.content or ""
        except Exception:
            self.client = None
            return ""

    def transcribe_audio(self, audio_path: Path) -> str:
        """
        Transcribes property walkthrough audio files using OpenAI Whisper.
        Returns an empty string if OpenAI is not configured or fails.
        """
        if not self.client:
            return ""

        try:
            with audio_path.open("rb") as audio_file:
                transcript = self.client.audio.transcriptions.create(model="whisper-1", file=audio_file)
            return getattr(transcript, "text", "") or ""
        except Exception:
            self.client = None
            return ""

    def _build_answer_prompt(
        self,
        question: str,
        query_plan: QueryPlan,
        retrieved_context: list[RetrievalResult],
        graph_insights: list[str],
    ) -> str:
        """
        Constructs the final prompt for the LLM, incorporating the user question, 
        the rewritten query, keywords, retrieved property context (chunks), 
        and graph-level insights.
        """
        context_blocks: list[str] = []
        for item in retrieved_context:
            graph_text = " | ".join(item.graph_context) if item.graph_context else "No graph neighbors"
            context_blocks.append(
                f"[{item.title} | {item.modality} | score={item.score:.3f}]\n"
                f"Content: {item.content}\n"
                f"Graph: {graph_text}"
            )
        joined_context = "\n\n".join(context_blocks)
        graph_block = "\n".join(f"- {insight}" for insight in graph_insights) or "- No additional graph insights"
        return (
            f"User question: {question}\n"
            f"Rewritten query: {query_plan.rewritten_query}\n"
            f"Keywords: {', '.join(query_plan.keywords)}\n\n"
            f"Retrieved property context:\n\n{joined_context}\n\n"
            f"Graph-level insights:\n{graph_block}\n\n"
            "Produce a concise answer with evidence-backed reasoning. Mention which modalities contributed (e.g., listing PDF, property photo, inspection report)."
        )
