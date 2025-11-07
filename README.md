# LLM Evaluator Framework

A production-ready LLM-as-judge evaluation framework for systematically evaluating LLM outputs.

## Quick Start

1. **Install dependencies:**
   ```bash
   cd llm_evaluator
   pip install -r requirements.txt
   ```

2. **Set API key:**
   ```bash
   export OPENAI_API_KEY=your-api-key-here
   ```
   Or create a `.env` file:
   ```
   OPENAI_API_KEY=your-api-key-here
   ```

3. **Run evaluation:**
   ```bash
   python main.py
   ```

4. **View results:**
   - CSV: `evaluations/answer_quality/outputs/{timestamp}/results.csv`
   - Raw responses: `evaluations/answer_quality/outputs/{timestamp}/raw_responses.json`
   - Metadata: `evaluations/answer_quality/outputs/{timestamp}/metadata.json`

## Configuration

Edit `settings.py` to customize:

```python
# Switch evaluation type
EVALUATION_PATH = "evaluations/answer_quality"

# Control number of inputs (None = all)
NUM_INPUTS = None  # or NUM_INPUTS = 5 for first 5

# Model settings
DEFAULT_MODEL = "gpt-4o-mini"
MAX_TOKENS = 2000
TEMPERATURE = 0.3
MAX_RETRY_ATTEMPTS = 3
```

## Framework Structure

```
llm_evaluator/
├── core/                           # Reusable framework
│   ├── evaluator.py               # LLM caller with retry logic
│   ├── io_handler.py              # Input/output processing
│   └── cost_tracker.py            # Cost tracking
├── evaluations/                    # Evaluation-specific components
│   └── answer_quality/
│       ├── inputs/                # JSON input files
│       ├── outputs/               # Timestamped results
│       ├── models.py              # Pydantic input/output models
│       ├── prompt.txt             # Evaluation prompt template
│       └── parser.py              # Custom output parser
├── settings.py                     # Configuration
├── main.py                        # Entry point
└── requirements.txt
```

## Creating a New Evaluation

1. **Copy the template:**
   ```bash
   cp -r evaluations/answer_quality evaluations/my_evaluation
   ```

2. **Customize components:**
   - `models.py`: Define your input/output Pydantic models
   - `prompt.txt`: Write your evaluation prompt (use `{variable}` for substitution)
   - `parser.py`: Implement custom parsing logic if needed
   - `inputs/`: Add your JSON input files

3. **Update settings:**
   ```python
   EVALUATION_PATH = "evaluations/my_evaluation"
   ```

4. **Run:**
   ```bash
   python main.py
   ```

## Input Format

JSON files in `evaluations/{type}/inputs/`:

```json
{
  "field1": "value1",
  "field2": {"nested": "data"}
}
```

The input model validates the structure.

## Output Format

### CSV (results.csv)
Flattened evaluation results for easy analysis:
```csv
input_file,accuracy_score,accuracy_justification,accuracy_issues,...
sample_001.json,4,"Good rating overall...",None,...
```

### JSON (raw_responses.json)
Complete LLM responses with metadata

### JSON (metadata.json)
Cost tracking and evaluation settings

## Design Principles

- **Simple & Production-Ready**: Minimal complexity, maximum reliability
- **Reusable Core**: Same framework for different evaluation types
- **Flexible Components**: Easy to customize without touching core logic
- **Cost Tracking**: Built-in token usage and cost monitoring
- **Error Handling**: Automatic retries with exponential backoff

## Example Use Case: Answer Quality

Evaluates AI-generated complexity analyses using 4 criteria:
- **Accuracy**: Does the rating match actual difficulty?
- **Reasoning Quality**: Are justifications specific and evidence-based?
- **Consistency**: Do components align logically?
- **Completeness**: Are all relevant factors addressed?

Each criterion scored 1-5 with justification and specific issues (if score < 4).
