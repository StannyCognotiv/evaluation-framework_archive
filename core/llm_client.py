"""
LLM Client - Handles OpenAI API calls with retry logic

Wraps ChatOpenAI client with automatic retry, cost tracking, and prompt management.
"""

from typing import Dict, Any
import time
import random
from pathlib import Path
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate


class LLMClient:
    """
    LLM client wrapper with retry logic and cost tracking.

    Handles prompt loading, API calls with exponential backoff, and token/cost metadata.
    """

    def __init__(self, model: str, max_tokens: int, temperature: float,
                 max_retries: int, api_key: str, cost_tracker):
        """
        Initialize evaluator with LLM configuration

        Args:
            model: OpenAI model name
            max_tokens: Maximum response tokens
            temperature: Model temperature
            max_retries: Maximum retry attempts
            api_key: OpenAI API key
            cost_tracker: CostTracker instance
        """
        self.model = model
        self.max_retries = max_retries
        self.base_delay = 1.0
        self.cost_tracker = cost_tracker

        # Initialize LLM client
        self.client = ChatOpenAI(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            api_key=api_key
        )

        self.prompt_template = None

    def load_prompt(self, prompt_path: Path) -> None:
        """
        Load prompt template from text file

        Args:
            prompt_path: Path to prompt.txt file
        """
        if not prompt_path.exists():
            raise FileNotFoundError(f"Prompt file not found: {prompt_path}")

        prompt_text = prompt_path.read_text(encoding='utf-8')
        self.prompt_template = ChatPromptTemplate.from_template(prompt_text)

    def _generate_with_retry(self, formatted_prompt: str) -> Dict[str, Any]:
        """
        Generate response with automatic retry logic and cost tracking

        Args:
            formatted_prompt: The formatted prompt to send to the LLM

        Returns:
            Dictionary with response content and metadata

        Raises:
            RuntimeError: If all retry attempts fail
        """
        start_time = time.time()
        last_error = None

        for attempt in range(self.max_retries):
            try:
                response = self.client.invoke(formatted_prompt)

                # Extract token usage
                token_usage = getattr(response, 'usage_metadata', None) or {}
                input_tokens = token_usage.get('input_tokens', 0)
                output_tokens = token_usage.get('output_tokens', 0)

                # Calculate cost
                cost_data = self.cost_tracker.calculate_cost(input_tokens, output_tokens)

                return {
                    "content": response.content,
                    "metadata": {
                        "model": self.model,
                        "attempt": attempt + 1,
                        "latency_ms": int((time.time() - start_time) * 1000),
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens,
                        "total_tokens": input_tokens + output_tokens,
                        "cost_usd": cost_data["total_cost_usd"],
                        "cost_breakdown": cost_data
                    }
                }

            except Exception as e:
                last_error = e

                if attempt == self.max_retries - 1:
                    break

                delay = self.base_delay * (2 ** attempt) + random.uniform(0, 1)
                time.sleep(delay)

        raise RuntimeError(f"LLM generation failed after {self.max_retries} attempts. Last error: {str(last_error)}")

    def evaluate(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate a single input using the loaded prompt template

        Args:
            input_data: Dictionary of variables to substitute in prompt

        Returns:
            Dictionary with LLM response and metadata
        """
        if self.prompt_template is None:
            raise ValueError("Prompt template not loaded. Call load_prompt() first.")

        # Format prompt with input data
        formatted_prompt = self.prompt_template.format(**input_data)
        # print(formatted_prompt)

        # Generate response with retry logic
        return self._generate_with_retry(formatted_prompt)
