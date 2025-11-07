import time
import json
import os
from datetime import datetime
from typing import Dict, Any, Optional
 

class CostTracker:
    """Tracks and calculates costs for LLM operations using 1M token pricing"""
    
    # Model pricing data (costs per 1M tokens)
    MODEL_COSTS = {
        "openai": {
            "gpt-4.1": {"input_cost": 2.0, "output_cost": 8.0},
            "gpt-4.1-nano": {"input_cost": 0.10, "output_cost": 0.40},
            "gpt-4o": {"input_cost": 5.0, "output_cost": 15.0},
            "gpt-4o-mini": {"input_cost": 0.15, "output_cost": 0.60},
            "gpt-4-turbo": {"input_cost": 10.0, "output_cost": 30.0},
            "gpt-4": {"input_cost": 30.0, "output_cost": 60.0},
            "gpt-3.5-turbo": {"input_cost": 0.50, "output_cost": 1.50},
            "gpt-4-1106-preview": {"input_cost": 10.0, "output_cost": 30.0},
            "gpt-4o-2024-08-06": {"input_cost": 2.50, "output_cost": 10.0}
        }
    }
    
    def __init__(self, model_name: str, provider: str = "openai"):
        """
        Initialize cost tracker for a specific model
        
        Args:
            model_name: Name of the model (e.g., "gpt-4o-mini")
            provider: Provider name (default: "openai")
        """
        self.model_name = model_name
        self.provider = provider
        
        # Get costs per 1M tokens
        if provider not in self.MODEL_COSTS:
            raise ValueError(f"Provider '{provider}' not supported")
        if model_name not in self.MODEL_COSTS[provider]:
            raise ValueError(f"Model '{model_name}' not found for provider '{provider}'")
        
        model_data = self.MODEL_COSTS[provider][model_name]
        self.input_cost_per_1m = model_data["input_cost"]
        self.output_cost_per_1m = model_data["output_cost"]
    
    def calculate_cost(self, input_tokens: int, output_tokens: int) -> Dict[str, Any]:
        """
        Calculate cost for given token usage
        
        Args:
            input_tokens: Number of input tokens used
            output_tokens: Number of output tokens generated
            
        Returns:
            Dictionary containing cost breakdown and metrics
        """
        # Convert to 1M token units for calculation
        input_cost = (input_tokens / 1_000_000) * self.input_cost_per_1m
        output_cost = (output_tokens / 1_000_000) * self.output_cost_per_1m
        total_cost = input_cost + output_cost
        
        return {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "input_cost_usd": input_cost,
            "output_cost_usd": output_cost,
            "total_cost_usd": total_cost,
            "model": self.model_name,
            "provider": self.provider,
            "cost_per_1m_input_usd": self.input_cost_per_1m,
            "cost_per_1m_output_usd": self.output_cost_per_1m
        }
    
    def get_model_costs(self) -> Dict[str, float]:
        """
        Get the per-1M-token costs for this model
        
        Returns:
            Dictionary with input and output costs per 1M tokens
        """
        return {
            "input_cost_per_1m": self.input_cost_per_1m,
            "output_cost_per_1m": self.output_cost_per_1m
        }
    
    def save_metrics(self, cost_data: Dict[str, Any], output_dir: str, filename: Optional[str] = None) -> str:
        """
        Save cost metrics to a JSON file
        
        Args:
            cost_data: Cost calculation result from calculate_cost()
            output_dir: Directory to save the output file
            filename: Optional custom filename (default: cost_metrics_YYYYMMDD_HHMMSS.json)
            
        Returns:
            Path to the saved file
        """
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate filename if not provided
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"cost_metrics_{timestamp}.json"
        
        # Ensure .json extension
        if not filename.endswith('.json'):
            filename += '.json'
        
        filepath = os.path.join(output_dir, filename)
        
        # Prepare output data with metadata
        output_data = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "tracker_type": "single_operation",
                "model": self.model_name,
                "provider": self.provider
            },
            "cost_breakdown": cost_data,
            "model_pricing": {
                "input_cost_per_1m_usd": self.input_cost_per_1m,
                "output_cost_per_1m_usd": self.output_cost_per_1m
            }
        }
        
        # Save to file
        with open(filepath, 'w') as f:
            json.dump(output_data, f, indent=2)
        
        return filepath


class MetricsAggregator:
    """Helper class to aggregate metrics across batch operations"""
    
    def __init__(self, model_name: str, total_questions: int, **kwargs):
        """
        Initialize metrics aggregator
        
        Args:
            model_name: Name of the model being used
            total_questions: Total number of questions to process
            **kwargs: Additional parameters to include in final metrics
        """
        self.model_name = model_name
        self.total_questions = total_questions
        self.start_time = time.time()
        
        # Core metrics
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_cost = 0.0
        self.errors = 0
        self.total_retries = 0
        self.completed = 0
        
        # Store additional params
        self.additional_params = kwargs
        
        # Initialize cost tracker
        self.cost_tracker = CostTracker(model_name)
    
    def add_result(self, result: Dict[str, Any], metrics: Dict[str, Any]):
        """
        Add a single result and its metrics to the aggregation
        
        Args:
            result: The processing result
            metrics: The metrics from processing this result
        """
        self.total_input_tokens += metrics.get("input_tokens", 0)
        self.total_output_tokens += metrics.get("output_tokens", 0)
        self.total_cost += metrics.get("total_cost_usd", 0.0)
        self.total_retries += metrics.get("retry_attempts", 0)
        self.completed += 1
        
        if "error" in result:
            self.errors += 1
    
    def get_final_metrics(self) -> Dict[str, Any]:
        """
        Get the final aggregated metrics dictionary
        
        Returns:
            Complete metrics dictionary
        """
        processing_time = time.time() - self.start_time
        
        # Get model cost information
        model_costs = self.cost_tracker.get_model_costs()
        
        metrics = {
            "total_questions": self.total_questions,
            "successful_tags": self.total_questions - self.errors,
            "errors": self.errors,
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_tokens": self.total_input_tokens + self.total_output_tokens,
            "total_cost_usd": self.total_cost,
            "average_cost_per_question": self.total_cost / self.total_questions if self.total_questions else 0,
            "total_retry_attempts": self.total_retries,
            "average_retries_per_question": self.total_retries / self.total_questions if self.total_questions else 0,
            "model": self.model_name,
            "processing_time_seconds": processing_time,
            "cost_per_1m_input_usd": model_costs["input_cost_per_1m"],
            "cost_per_1m_output_usd": model_costs["output_cost_per_1m"]
        }
        
        # Add any additional parameters
        metrics.update(self.additional_params)
        
        return metrics
    
    def print_cost_summary(self, operation_type: str = "PROCESSING"):
        """
        Print a formatted cost summary
        
        Args:
            operation_type: Type of operation for the summary title
        """
        metrics = self.get_final_metrics()
        
        print(f"\n=== {operation_type} SUMMARY ===")
        print(f"Model: {metrics['model']}")
        print(f"Total questions: {metrics['total_questions']}")
        print(f"Successful: {metrics['successful_tags']}")
        print(f"Errors: {metrics['errors']}")
        print(f"Total retries: {metrics.get('total_retry_attempts', 0)}")
        print(f"Avg retries per question: {metrics.get('average_retries_per_question', 0):.2f}")
        print(f"Input tokens: {metrics.get('total_input_tokens', 0):,}")
        print(f"Output tokens: {metrics.get('total_output_tokens', 0):,}")
        print(f"Total tokens: {metrics.get('total_tokens', 0):,}")
        print(f"Total cost: ${metrics['total_cost_usd']:.6f}")
        print(f"Average cost per question: ${metrics['average_cost_per_question']:.6f}")
        print(f"Cost per 1M input tokens: ${metrics['cost_per_1m_input_usd']:.2f}")
        print(f"Cost per 1M output tokens: ${metrics['cost_per_1m_output_usd']:.2f}")
        
        # Additional info for concurrent processing
        if 'processing_time_seconds' in metrics:
            print(f"Processing time: {metrics['processing_time_seconds']:.1f}s")
        if 'max_workers' in metrics:
            print(f"Max workers: {metrics['max_workers']}")
        if 'max_retries' in metrics:
            print(f"Max retries per question: {metrics['max_retries']}")
    
    def save_metrics(self, output_dir: str, filename: Optional[str] = None) -> str:
        """
        Save aggregated metrics to a JSON file
        
        Args:
            output_dir: Directory to save the output file
            filename: Optional custom filename (default: batch_metrics_YYYYMMDD_HHMMSS.json)
            
        Returns:
            Path to the saved file
        """
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate filename if not provided
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"batch_metrics_{timestamp}.json"
        
        # Ensure .json extension
        if not filename.endswith('.json'):
            filename += '.json'
        
        filepath = os.path.join(output_dir, filename)
        
        # Get final metrics
        metrics = self.get_final_metrics()
        
        # Prepare output data with metadata
        output_data = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "tracker_type": "batch_aggregation",
                "model": self.model_name,
                "provider": "openai"  # Default for now, could be enhanced later
            },
            "batch_summary": {
                "total_operations": metrics["total_questions"],
                "successful_operations": metrics["successful_tags"],
                "failed_operations": metrics["errors"],
                "processing_time_seconds": metrics.get("processing_time_seconds", 0)
            },
            "cost_summary": {
                "total_cost_usd": metrics["total_cost_usd"],
                "average_cost_per_operation_usd": metrics["average_cost_per_question"],
                "total_input_tokens": metrics["total_input_tokens"],
                "total_output_tokens": metrics["total_output_tokens"],
                "total_tokens": metrics["total_tokens"]
            },
            "performance_metrics": {
                "total_retry_attempts": metrics.get("total_retry_attempts", 0),
                "average_retries_per_operation": metrics.get("average_retries_per_question", 0),
                "max_workers": metrics.get("max_workers"),
                "max_retries": metrics.get("max_retries")
            },
            "model_pricing": {
                "input_cost_per_1m_usd": metrics["cost_per_1m_input_usd"],
                "output_cost_per_1m_usd": metrics["cost_per_1m_output_usd"]
            },
            "full_metrics": metrics
        }
        
        # Save to file
        with open(filepath, 'w') as f:
            json.dump(output_data, f, indent=2)
        
        return filepath


def create_cost_tracker(model_name: str, provider: str = "openai") -> CostTracker:
    """
    Factory function to create a cost tracker
    
    Args:
        model_name: Name of the model
        provider: Provider name (default: "openai")
        
    Returns:
        Configured CostTracker instance
    """
    return CostTracker(model_name, provider)