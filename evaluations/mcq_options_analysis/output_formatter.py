"""
Output Formatter for MCQ Option Analysis Evaluation

Evaluation-specific logic for flattening results to CSV format and generating summary statistics.
"""

from typing import Dict, Any, List


def flatten_result(result: Dict[str, Any]) -> Dict[str, str]:
    """
    Flatten MCQ option analysis evaluation result for CSV output

    Specific to option_analysis output structure with criteria:
    diagnostic_depth, explanation_quality, category_accuracy

    Args:
        result: Nested result dictionary with evaluation data

    Returns:
        Flattened dictionary suitable for CSV row
    """
    flattened = {}

    # Add basic metadata
    flattened['input_file'] = result.get('input_file', '')
    flattened['timestamp'] = result.get('timestamp', '')

    # Flatten criteria output - SPECIFIC TO OPTION_ANALYSIS
    # Each criterion has: score, justification
    if 'criteria' in result:
        for criterion_name, criterion_data in result['criteria'].items():
            flattened[f'{criterion_name}_score'] = criterion_data.get('score', '')
            flattened[f'{criterion_name}_justification'] = criterion_data.get('justification', '')

    # Add cost metadata
    if 'metadata' in result:
        metadata = result['metadata']
        flattened['cost_usd'] = metadata.get('cost_usd', '')
        flattened['total_tokens'] = metadata.get('total_tokens', '')

    return flattened


def generate_summary(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Generate summary statistics for MCQ option analysis evaluation results

    Calculates average scores and failure counts (score ≤3) for each category.
    Provides a bird's eye view of evaluation performance.

    Args:
        results: List of evaluation results with criteria scores

    Returns:
        Dictionary with summary statistics per category:
        {
            "category_name": {
                "average": float,
                "failures": int
            }
        }
    """
    # Initialize accumulators for each criterion
    categories = ['diagnostic_depth', 'explanation_quality', 'category_accuracy']
    score_sums = {cat: 0.0 for cat in categories}
    score_counts = {cat: 0 for cat in categories}
    failure_counts = {cat: 0 for cat in categories}

    # Process each result
    for result in results:
        # Skip failed evaluations (those with 'error' key and no criteria)
        if 'error' in result or 'criteria' not in result:
            continue

        criteria = result['criteria']

        # Process each category
        for category in categories:
            if category in criteria:
                criterion_data = criteria[category]
                score = criterion_data.get('score')

                if score is not None:
                    score_sums[category] += score
                    score_counts[category] += 1

                    # Count as failure if score ≤3
                    if score <= 3:
                        failure_counts[category] += 1

    # Calculate averages and build summary
    summary = {}
    for category in categories:
        if score_counts[category] > 0:
            average = score_sums[category] / score_counts[category]
            summary[category] = {
                "average": round(average, 2),
                "failures": failure_counts[category]
            }
        else:
            # No valid scores for this category
            summary[category] = {
                "average": None,
                "failures": 0
            }

    return summary