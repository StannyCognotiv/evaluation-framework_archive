"""
LLM Evaluator Settings

Configuration for the LLM-as-judge evaluation framework.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Evaluation Configuration
EVALUATION_PATH = "evaluations/mcq_options_analysis"  # Change this to switch evaluations
NUM_INPUTS = None  # None = process all inputs, or specify first N (e.g., 5)

# OpenAI Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY environment variable is required")

# Model Configuration
DEFAULT_MODEL = "gpt-4o"
MAX_TOKENS = 2000
TEMPERATURE = 0.2  # Lower temperature for consistent evaluation

# Retry Configuration
MAX_RETRY_ATTEMPTS = 3

# Parallel Processing Configuration
MAX_CONCURRENT_REQUESTS = 5  # Number of parallel LLM requests

# Derived paths (do not modify)
BASE_DIR = Path(__file__).parent
EVALUATION_DIR = BASE_DIR / EVALUATION_PATH
