"""
Generic Utilities for LLM Evaluator

Reusable helper functions that work across all evaluation types.
"""

import json
import re
from typing import Any
from pydantic import BaseModel


def extract_json(text: str) -> dict:
    """
    Extract JSON from LLM response

    Handles markdown code blocks and extra text around JSON.

    Args:
        text: Raw LLM response

    Returns:
        Parsed JSON dictionary

    Raises:
        ValueError: If no valid JSON found
    """
    text = text.strip()

    # Remove markdown code blocks if present
    if '```' in text:
        match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
        if match:
            text = match.group(1).strip()

    # Try parsing directly
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Find JSON object by tracking brace depth
    brace_count = 0
    start_idx = text.find('{')

    if start_idx == -1:
        raise ValueError("No JSON object found in response")

    for i in range(start_idx, len(text)):
        if text[i] == '{':
            brace_count += 1
        elif text[i] == '}':
            brace_count -= 1
            if brace_count == 0:
                json_str = text[start_idx:i+1]
                try:
                    return json.loads(json_str)
                except json.JSONDecodeError:
                    raise ValueError("Failed to parse extracted JSON")

    raise ValueError("Incomplete JSON object in response")


def parse_and_validate(llm_response: str, output_model: type[BaseModel]) -> BaseModel:
    """
    Generic parser: Extract JSON and validate with Pydantic model

    Args:
        llm_response: Raw LLM response string
        output_model: Pydantic model class for validation

    Returns:
        Validated model instance

    Raises:
        ValueError: If parsing or validation fails
    """
    parsed_json = extract_json(llm_response)
    validated_output = output_model(**parsed_json)
    return validated_output
