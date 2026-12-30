from src.youtube_loader import fetch_transcript
from src.text_processor import create_chunks
from src.embeddings import get_embeddings
from src.vector_store import create_vector_store
from src.retriever import create_retriever
from src.prompt import get_rag_prompt
from src.llm import get_llm
from src.reranker import Reranker


class YouTubeRAG:

    def __init__(self):
        self.embeddings = get_embeddings()
        self.llm = get_llm()
        self.reranker = Reranker()

        self.vector_store = None
        self.retriever = None

    def load_video(self, youtube_url: str):

        transcript = fetch_transcript(youtube_url)

        chunks = create_chunks(transcript)

        self.vector_store = create_vector_store( chunks, self.embeddings )

        self.retriever = create_retriever( self.vector_store, k=20)

        return { 
                "transcript": transcript,
                "chunks": chunks,
        }

    def ask(self, question: str):

        if self.retriever is None:
            raise ValueError(
            "Please load a YouTube video first."
        )

        # Retrieve relevant documents
        retrieved_docs = self.retriever.invoke(question)

        # Rerank documents
        reranked_docs = self.reranker.rerank(
            query=question,
            documents=retrieved_docs,
            top_k=4
        )

        # Prepare context
        context = "\n\n".join(
            doc.page_content for doc in reranked_docs
        )

        # Format RAG prompt
        prompt = get_rag_prompt()

        formatted_prompt = prompt.format(
            context=context,
            question=question
        )

        # Generate answer using Gemini
        response = self.llm.invoke(formatted_prompt)

        # Extract only readable text from Gemini response
        content = response.content

        if isinstance(content, str):
            answer = content.strip()

        elif isinstance(content, list):
            answer = "\n".join(
                item["text"]
                for item in content
                if isinstance(item, dict)
                and item.get("type") == "text"
                and isinstance(item.get("text"), str)
            ).strip()

        else:
            answer = str(content)

        return {
            "answer": answer,
            "sources": reranked_docs,
        }