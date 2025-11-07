"""
LLM Evaluator - Main Entry Point

Thin entry point that initializes and runs the evaluation orchestrator.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

import settings
from core.orchestrator import EvaluationOrchestrator


def main():
    """Main entry point for LLM evaluator"""
    orchestrator = EvaluationOrchestrator(
        evaluation_path=settings.EVALUATION_DIR,
        model=settings.DEFAULT_MODEL,
        max_tokens=settings.MAX_TOKENS,
        temperature=settings.TEMPERATURE,
        max_retries=settings.MAX_RETRY_ATTEMPTS,
        api_key=settings.OPENAI_API_KEY,
        num_inputs=settings.NUM_INPUTS,
        max_workers=settings.MAX_CONCURRENT_REQUESTS
    )

    orchestrator.run()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n✗ Evaluation failed: {str(e)}\n")
        sys.exit(1)
