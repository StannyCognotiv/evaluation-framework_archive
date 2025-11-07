# LLM Evaluator Framework - Input JSON Format

## Core Requirements

The core framework expects each input JSON file to contain these **exact field names**:

```json
{
  "formatted_input": "string",
  "output_json": {}
}
```

## Field Specifications

### 1. `formatted_input` (required)
- **Type:** String
- **Purpose:** The complete input text/prompt that will be passed to the LLM evaluator
- **Used in:** Inserted into the evaluation prompt template

### 2. `output_json` (required)
- **Type:** Object (dictionary)
- **Purpose:** The data/output that needs to be evaluated by the LLM
- **Processing:** Automatically converted to formatted JSON string (with `indent=2`) before being sent to the LLM

## Framework Processing Flow

1. **Load:** Files are loaded from `evaluations/{evaluation_name}/inputs/*.json`
2. **Validate:** Each file is validated against the evaluation-specific Pydantic model
3. **Extract:** The framework extracts `formatted_input` and `output_json`
4. **Transform:** `output_json` is converted to a formatted JSON string
5. **Send:** Both fields are passed to the LLM via the prompt template

## Important Notes

- ✅ Field names must be **exactly** `formatted_input` and `output_json` (hardcoded in orchestrator)
- ✅ Files must be valid JSON with UTF-8 encoding
- ✅ Additional validation rules come from the evaluation-specific `models.py` file
- ❌ The core framework will fail if these field names are missing or misspelled

## Example Input File

```json
{
  "formatted_input": "**GRADE:** 8\n**SUBJECT:** Biology\n**QUESTION:** What is photosynthesis?\n**STUDENT ANSWER:** Plants make food using sunlight.",
  "output_json": {
    "score": 7.5,
    "rationale": {
      "english": "Student demonstrates basic understanding.",
      "vietnamese": "Học sinh thể hiện hiểu biết cơ bản."
    },
    "human_review": {
      "required": false,
      "confidence_level": 0.85,
      "rationale": {
        "english": "Answer is clear and straightforward.",
        "vietnamese": "Câu trả lời rõ ràng và đơn giản."
      }
    }
  }
}
```

## File Location

Place all input JSON files in:
```
evaluations/{evaluation_name}/inputs/
```
