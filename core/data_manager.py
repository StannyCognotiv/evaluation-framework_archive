"""
Data Manager - Handles all file I/O operations

Loads input files, saves results to CSV/JSON, and manages output folders.
"""

import json
import csv
from typing import Dict, Any, List, Optional, Callable
from pathlib import Path
from datetime import datetime
from pydantic import BaseModel


class DataManager:
    """
    Manages data loading and saving for evaluations.

    Handles input validation, CSV/JSON output, and timestamped result folders.
    """

    def __init__(self, evaluation_path: Path, input_model: type[BaseModel],
                 output_model: type[BaseModel], flatten_func: Callable):
        """
        Initialize IO handler

        Args:
            evaluation_path: Path to evaluation folder (e.g., evaluations/answer_quality)
            input_model: Pydantic model for input validation
            output_model: Pydantic model for output validation
            flatten_func: Evaluation-specific function to flatten results for CSV
        """
        self.evaluation_path = evaluation_path
        self.inputs_path = evaluation_path / "inputs"
        self.outputs_path = evaluation_path / "outputs"
        self.input_model = input_model
        self.output_model = output_model
        self.flatten_func = flatten_func

        # Validate paths
        if not self.inputs_path.exists():
            raise FileNotFoundError(f"Inputs folder not found: {self.inputs_path}")

    def load_inputs(self, num_inputs: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Load and validate input JSON files

        Args:
            num_inputs: Number of inputs to load (None = all)

        Returns:
            List of validated input dictionaries with metadata
        """
        input_files = sorted(self.inputs_path.glob("*.json"))

        if not input_files:
            raise ValueError(f"No JSON input files found in {self.inputs_path}")

        if num_inputs is not None:
            input_files = input_files[:num_inputs]

        loaded_inputs = []
        for input_file in input_files:
            with open(input_file, 'r', encoding='utf-8') as f:
                raw_data = json.load(f)

            # Validate with Pydantic
            validated = self.input_model(**raw_data)

            loaded_inputs.append({
                "filename": input_file.name,
                "data": validated.model_dump()
            })

        return loaded_inputs

    def create_output_folder(self) -> Path:
        """
        Create timestamped output folder

        Returns:
            Path to created output folder
        """
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        output_folder = self.outputs_path / timestamp
        output_folder.mkdir(parents=True, exist_ok=True)
        return output_folder
 
    def save_results_to_csv(self, results: List[Dict[str, Any]], output_folder: Path) -> Path:
        """
        Save evaluation results to CSV with flattened structure

        Uses evaluation-specific flatten_func to convert nested results to flat CSV rows.

        Args:
            results: List of evaluation results
            output_folder: Path to output folder

        Returns:
            Path to saved CSV file
        """
        csv_path = output_folder / "results.csv"

        if not results:
            raise ValueError("No results to save")

        # Flatten results using evaluation-specific function
        flattened_rows = []
        for result in results:
            flattened_row = self.flatten_func(result)
            flattened_rows.append(flattened_row)

        # Write to CSV
        fieldnames = list(flattened_rows[0].keys())
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(flattened_rows)

        return csv_path

    def save_raw_responses(self, responses: List[Dict[str, Any]], output_folder: Path) -> Path:
        """
        Save raw LLM responses to JSON

        Args:
            responses: List of raw LLM responses
            output_folder: Path to output folder

        Returns:
            Path to saved JSON file
        """
        json_path = output_folder / "raw_responses.json"

        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(responses, f, indent=2, ensure_ascii=False)

        return json_path

    def save_metadata(self, metadata: Dict[str, Any], output_folder: Path) -> Path:
        """
        Save evaluation metadata (cost tracking, settings)

        Args:
            metadata: Metadata dictionary
            output_folder: Path to output folder

        Returns:
            Path to saved JSON file
        """
        json_path = output_folder / "metadata.json"

        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

        return json_path

    def save_summary(self, summary_data: Dict[str, Any], output_folder: Path) -> Path:
        """
        Save evaluation summary statistics

        Args:
            summary_data: Summary statistics dictionary
            output_folder: Path to output folder

        Returns:
            Path to saved JSON file
        """
        json_path = output_folder / "summary.json"

        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(summary_data, f, indent=2, ensure_ascii=False)

        return json_path
