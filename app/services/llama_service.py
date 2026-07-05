"""
Llama3 AI service for generating summaries
"""
import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

# Try to import llama-cpp-python, fallback to mock if not available
try:
    from llama_cpp import Llama  # type: ignore
    LLAMA_AVAILABLE = True
except ImportError:
    LLAMA_AVAILABLE = False
    Llama = None  # type: ignore
    print("Warning: llama-cpp-python not available. Using mock implementation.")


class LlamaService:
    """Service for interacting with Llama3 model"""
    
    def __init__(self):
        """Initialize Llama3 model"""
        self.model_path = os.getenv("LLAMA_MODEL_PATH", "./ml_models/llama3-model.gguf")
        self.n_ctx = int(os.getenv("LLAMA_N_CTX", "2048"))
        self.n_threads = int(os.getenv("LLAMA_N_THREADS", "4"))
        self.temperature = float(os.getenv("LLAMA_TEMPERATURE", "0.7"))
        self.max_tokens = int(os.getenv("LLAMA_MAX_TOKENS", "500"))
        
        self.llm = None  # type: ignore
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize the Llama model"""
        if not LLAMA_AVAILABLE:
            print("Llama model not available. Using mock responses.")
            return
        
        if not os.path.exists(self.model_path):
            print(f"Warning: Model file not found at {self.model_path}")
            print("Please download a Llama3 GGUF model and place it at the specified path.")
            print("Using mock responses for now.")
            return
        
        try:
            if LLAMA_AVAILABLE and Llama is not None:
                if LLAMA_AVAILABLE and Llama is not None:
                    self.llm = Llama(
                        model_path=self.model_path,
                        n_ctx=self.n_ctx,
                        n_threads=self.n_threads,
                        verbose=False
                    )
                    print("Llama3 model loaded successfully")
        except Exception as e:
            print(f"Error loading Llama model: {e}")
            print("Using mock responses.")
    
    async def generate_summary(self, content: str, max_tokens: Optional[int] = None) -> str:
        """
        Generate a summary for the given content
        
        Args:
            content: Text content to summarize
            max_tokens: Maximum tokens for the summary
            
        Returns:
            str: Generated summary
        """
        if max_tokens is None:
            max_tokens = self.max_tokens
        
        # If model is not available, return mock summary
        if self.llm is None:
            return self._generate_mock_summary(content)
        
        try:
            prompt = f"""Summarize the following book content in a concise and informative way:

Content: {content[:2000]}

Summary:"""
            
            response = self.llm(  # type: ignore
                prompt,
                max_tokens=max_tokens,
                temperature=self.temperature,
                stop=["Content:", "\n\n\n"],
                echo=False
            )
            
            summary = response['choices'][0]['text'].strip()
            return summary
        
        except Exception as e:
            print(f"Error generating summary: {e}")
            return self._generate_mock_summary(content)
    
    async def generate_review_summary(self, reviews: list) -> str:
        """
        Generate a summary of multiple reviews
        
        Args:
            reviews: List of review texts
            
        Returns:
            str: Generated review summary
        """
        if not reviews:
            return "No reviews available."
        
        # If model is not available, return mock summary
        if self.llm is None:
            return self._generate_mock_review_summary(reviews)
        
        try:
            reviews_text = "\n".join([f"- {review}" for review in reviews[:10]])
            
            prompt = f"""Analyze and summarize the following book reviews, highlighting common themes and overall sentiment:

Reviews:
{reviews_text}

Summary:"""
            
            response = self.llm(  # type: ignore
                prompt,
                max_tokens=300,
                temperature=self.temperature,
                stop=["Reviews:", "\n\n\n"],
                echo=False
            )
            
            summary = response['choices'][0]['text'].strip()
            return summary
        
        except Exception as e:
            print(f"Error generating review summary: {e}")
            return self._generate_mock_review_summary(reviews)
    
    def _generate_mock_summary(self, content: str) -> str:
        """Generate a mock summary when model is not available"""
        words = content.split()[:50]
        return " ".join(words) + "... [This is a mock summary. Please configure Llama3 model for actual AI-generated summaries.]"
    
    def _generate_mock_review_summary(self, reviews: list) -> str:
        """Generate a mock review summary when model is not available"""
        if not reviews:
            return "No reviews available."
        
        avg_length = sum(len(r.split()) for r in reviews) / len(reviews)
        return f"Based on {len(reviews)} reviews with an average length of {int(avg_length)} words. [This is a mock summary. Please configure Llama3 model for actual AI-generated summaries.]"


# Singleton instance
llama_service = LlamaService()

