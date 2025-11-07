"""
Pydantic Models for MCQ Option Analysis Evaluation

Input and output models for evaluating AI-generated option analyses.
"""

from typing import Dict, Literal
from pydantic import BaseModel, Field, field_validator


# Input Models
class EvaluationInput(BaseModel):
    """Input for evaluating an MCQ option analysis"""
    formatted_input: str = Field(..., min_length=1)
    output_json: Dict[str, Dict[str, str]]

    @field_validator('output_json')
    @classmethod
    def validate_analysis_structure(cls, v):
        """Validate that output_json has the expected structure for MCQ options"""
        if not v:
            raise ValueError("output_json cannot be empty")
        
        # Check that each option has category and explanation
        for option_key, option_data in v.items():
            if not isinstance(option_data, dict):
                raise ValueError(f"Option {option_key} must be a dictionary")
            if 'category' not in option_data:
                raise ValueError(f"Option {option_key} must contain 'category' key")
            if 'explanation' not in option_data:
                raise ValueError(f"Option {option_key} must contain 'explanation' key")
        
        return v


# Output Models
class CriterionScore(BaseModel):
    """Evaluation score and justification for a single criterion"""
    score: int = Field(..., ge=1, le=5, description="Score from 1-5")
    justification: str = Field(..., min_length=1, description="2-3 sentence explanation")


class EvaluationOutput(BaseModel):
    """Complete evaluation output with all required criteria"""
    diagnostic_depth: CriterionScore
    explanation_quality: CriterionScore
    category_accuracy: CriterionScore