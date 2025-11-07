"""
Evaluation Orchestrator

Orchestrates the entire evaluation workflow: loading components, processing inputs,
calling LLM, validating outputs, and saving results.
"""

import json
import importlib.util
from pathlib import Path
from datetime import datetime
from typing import Tuple, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

from core.llm_client import LLMClient
from core.data_manager import DataManager
from core.cost_tracker import CostTracker
from core.utils import parse_and_validate


class EvaluationOrchestrator:
    """
    Main orchestrator for LLM-as-judge evaluations

    Coordinates all components to run evaluation workflow end-to-end.
    """

    def __init__(self, evaluation_path: Path, model: str, max_tokens: int,
                 temperature: float, max_retries: int, api_key: str,
                 num_inputs: int = None, max_workers: int = 5):
        """
        Initialize orchestrator with configuration

        Args:
            evaluation_path: Path to evaluation folder
            model: OpenAI model name
            max_tokens: Maximum response tokens
            temperature: Model temperature
            max_retries: Maximum retry attempts
            api_key: OpenAI API key
            num_inputs: Number of inputs to process (None = all)
            max_workers: Maximum concurrent LLM requests
        """
        self.evaluation_path = evaluation_path
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.max_retries = max_retries
        self.api_key = api_key
        self.num_inputs = num_inputs
        self.max_workers = max_workers

        # Components (initialized in run)
        self.input_model = None
        self.output_model = None
        self.flatten_func = None
        self.summary_func = None
        self.cost_tracker = None
        self.llm_client = None
        self.data_manager = None

    def _load_module_from_path(self, module_name: str, file_path: Path):
        """
        Load a Python module from a specific file path

        Args:
            module_name: Name to give the module
            file_path: Path to the .py file

        Returns:
            Loaded module
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Required file not found: {file_path}")

        spec = importlib.util.spec_from_file_location(module_name, file_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
 
    def _load_evaluation_components(self) -> Tuple[Any, Any, Any, Any]:
        """
        Dynamically load evaluation-specific components from exact folder path

        Loads ONLY from the evaluation folder, preventing accidental imports
        from other locations.

        Returns:
            Tuple of (input_model, output_model, flatten_func, summary_func)
            summary_func is None if not available (backwards compatibility)
        """
        # Load models.py from evaluation folder ONLY
        models_path = self.evaluation_path / "models.py"
        models_module = self._load_module_from_path("eval_models", models_path)

        # Load output_formatter.py from evaluation folder ONLY
        formatter_path = self.evaluation_path / "output_formatter.py"
        formatter_module = self._load_module_from_path("eval_formatter", formatter_path)

        # Try to load summary function (optional for backwards compatibility)
        summary_func = None
        try:
            summary_func = formatter_module.generate_summary
        except AttributeError:
            pass  # Summary function not available in this evaluation

        return models_module.EvaluationInput, models_module.EvaluationOutput, formatter_module.flatten_result, summary_func

    def _initialize_components(self) -> None:
        """Initialize all core components"""
        print("Loading evaluation components...")
        self.input_model, self.output_model, self.flatten_func, self.summary_func = self._load_evaluation_components()

        # Initialize cost tracker
        self.cost_tracker = CostTracker(self.model)

        # Initialize LLM client
        self.llm_client = LLMClient(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            max_retries=self.max_retries,
            api_key=self.api_key,
            cost_tracker=self.cost_tracker
        )

        # Initialize data manager
        self.data_manager = DataManager(
            evaluation_path=self.evaluation_path,
            input_model=self.input_model,
            output_model=self.output_model,
            flatten_func=self.flatten_func
        )

        # Load prompt
        prompt_path = self.evaluation_path / "prompt.txt"
        print(f"Loading prompt from: {prompt_path}")
        self.llm_client.load_prompt(prompt_path)

    def _process_single_input(self, input_item, idx, total):
        """
        Process a single input through the evaluation pipeline

        Args:
            input_item: Input item to process
            idx: Current index (for logging)
            total: Total number of inputs (for logging)

        Returns:
            Tuple of (result, raw_response, cost, tokens)
        """
        print(f"Processing {idx}/{total}: {input_item['filename']}")

        try:
            # Prepare input data for prompt
            input_data = {
                'formatted_input': input_item['data']['formatted_input'],
                'output_json': json.dumps(input_item['data']['output_json'], indent=2)
            }

            # Call LLM
            llm_response = self.llm_client.evaluate(input_data)

            # Parse and validate output
            validated_output = parse_and_validate(llm_response['content'], self.output_model)

            # Extract parsed JSON from raw response
            from core.utils import extract_json
            parsed_json = extract_json(llm_response['content'])

            # Store results
            result = {
                'input_file': input_item['filename'],
                'timestamp': datetime.now().isoformat(),
                'criteria': validated_output.model_dump(),
                'metadata': llm_response['metadata']
            }

            # Store raw response with parsed JSON
            raw_response = {
                'input_file': input_item['filename'],
                'raw_response': parsed_json,  # Store as parsed JSON object instead of string
                'metadata': llm_response['metadata']
            }

            cost = llm_response['metadata']['cost_usd']
            tokens = llm_response['metadata']['total_tokens']

            print(f"  ✓ Success - Cost: ${cost:.6f}, Tokens: {tokens}\n")

            return result, raw_response, cost, tokens

        except Exception as e:
            print(f"  ✗ Error: {str(e)}\n")
            result = {
                'input_file': input_item['filename'],
                'timestamp': datetime.now().isoformat(),
                'error': str(e)
            }
            return result, None, 0.0, 0

    def _process_inputs(self, inputs):
        """
        Process all inputs through the evaluation pipeline in parallel

        Args:
            inputs: List of input items to process

        Returns:
            Tuple of (results, raw_responses, total_cost, total_tokens)
        """
        results = []
        raw_responses = []
        total_cost = 0.0
        total_tokens = 0

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_input = {
                executor.submit(self._process_single_input, input_item, idx, len(inputs)): input_item
                for idx, input_item in enumerate(inputs, 1)
            }

            # Collect results as they complete
            for future in as_completed(future_to_input):
                result, raw_response, cost, tokens = future.result()
                results.append(result)
                if raw_response:
                    raw_responses.append(raw_response)
                total_cost += cost
                total_tokens += tokens

        return results, raw_responses, total_cost, total_tokens

    def _save_results(self, results, raw_responses, total_cost, total_tokens, num_inputs):
        """
        Save all results to output folder

        Args:
            results: Evaluation results
            raw_responses: Raw LLM responses
            total_cost: Total cost in USD
            total_tokens: Total tokens used
            num_inputs: Number of inputs processed

        Returns:
            Path to output folder
        """
        print("Saving results...")
        output_folder = self.data_manager.create_output_folder()

        # Save results to CSV
        if results:
            csv_path = self.data_manager.save_results_to_csv(results, output_folder)
            print(f"  ✓ Results CSV: {csv_path}")

        # Save raw responses
        json_path = self.data_manager.save_raw_responses(raw_responses, output_folder)
        print(f"  ✓ Raw responses: {json_path}")

        # Save summary statistics if summary function is available
        if self.summary_func is not None:
            summary_data = self.summary_func(results)
            summary_path = self.data_manager.save_summary(summary_data, output_folder)
            print(f"  ✓ Summary: {summary_path}")

        # Save metadata
        metadata = {
            'evaluation_type': str(self.evaluation_path),
            'model': self.model,
            'temperature': self.temperature,
            'max_tokens': self.max_tokens,
            'total_inputs': num_inputs,
            'successful_evaluations': len([r for r in results if 'error' not in r]),
            'failed_evaluations': len([r for r in results if 'error' in r]),
            'total_cost_usd': total_cost,
            'total_tokens': total_tokens,
            'average_cost_per_input': total_cost / num_inputs if num_inputs else 0,
            'timestamp': datetime.now().isoformat()
        }
        metadata_path = self.data_manager.save_metadata(metadata, output_folder)
        print(f"  ✓ Metadata: {metadata_path}")

        return output_folder, metadata

    def _print_summary(self, metadata, total_cost, total_tokens, output_folder):
        """Print evaluation summary"""
        print(f"\n{'='*60}")
        print("EVALUATION SUMMARY")
        print(f"{'='*60}")
        print(f"Total inputs:         {metadata['total_inputs']}")
        print(f"Successful:           {metadata['successful_evaluations']}")
        print(f"Failed:               {metadata['failed_evaluations']}")
        print(f"Total cost:           ${total_cost:.6f}")
        print(f"Total tokens:         {total_tokens:,}")
        print(f"Avg cost per input:   ${metadata['average_cost_per_input']:.6f}")
        print(f"\nResults saved to: {output_folder}")
        print(f"{'='*60}\n")

    def run(self) -> None:
        """
        Run the complete evaluation workflow

        1. Initialize components
        2. Load inputs
        3. Process each input
        4. Save results
        5. Print summary
        """
        print(f"\n{'='*60}")
        print(f"LLM EVALUATOR - {self.evaluation_path.name}")
        print(f"{'='*60}\n")

        # Initialize components
        self._initialize_components()

        # Load inputs
        print(f"Loading inputs from: {self.evaluation_path / 'inputs'}")
        inputs = self.data_manager.load_inputs(num_inputs=self.num_inputs)
        print(f"Loaded {len(inputs)} input(s)\n")

        # Process inputs
        results, raw_responses, total_cost, total_tokens = self._process_inputs(inputs)

        # Save results
        output_folder, metadata = self._save_results(
            results, raw_responses, total_cost, total_tokens, len(inputs)
        )

        # Print summary
        self._print_summary(metadata, total_cost, total_tokens, output_folder)
