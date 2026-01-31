"""
Evaluation Metrics - Calculate and track agent performance metrics

Provides standardized metrics for agent evaluation:
- Accuracy metrics
- Efficiency metrics  
- Quality metrics
"""

from typing import Dict, List, Any
from datetime import datetime
from statistics import mean, stdev
from loguru import logger


class EvaluationMetrics:
    """
    Calculate and aggregate evaluation metrics for AI agents.
    
    Tracks:
    - Success rates
    - Response times
    - Tool usage patterns
    - Error rates
    """
    
    def __init__(self):
        self.metrics_history: List[Dict] = []
    
    def calculate_suite_metrics(self, test_results: Dict) -> Dict[str, Any]:
        """
        Calculate comprehensive metrics for a test suite run
        
        Args:
            test_results: Results from AgentEvaluator.run_test_suite()
        """
        tests = test_results.get("test_results", [])
        
        if not tests:
            return {"error": "No test results to analyze"}
        
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "suite_name": test_results.get("suite_name"),
            "total_tests": len(tests),
        }
        
        # Success metrics
        passed = [t for t in tests if t.get("passed")]
        failed = [t for t in tests if not t.get("passed")]
        
        metrics["success"] = {
            "pass_count": len(passed),
            "fail_count": len(failed),
            "pass_rate": len(passed) / len(tests) if tests else 0
        }
        
        # Timing metrics
        times = [t.get("execution_time_ms", 0) for t in tests if t.get("execution_time_ms")]
        if times:
            metrics["timing"] = {
                "avg_time_ms": mean(times),
                "min_time_ms": min(times),
                "max_time_ms": max(times),
                "std_dev_ms": stdev(times) if len(times) > 1 else 0
            }
        
        # Iteration metrics (efficiency)
        iterations = [t.get("iterations", 0) for t in tests]
        if iterations:
            metrics["efficiency"] = {
                "avg_iterations": mean(iterations),
                "max_iterations": max(iterations),
                "single_iteration_rate": len([i for i in iterations if i <= 1]) / len(iterations)
            }
        
        # Tool usage metrics
        all_tools = []
        for test in tests:
            all_tools.extend(test.get("tools_used", []))
        
        tool_counts = {}
        for tool in all_tools:
            tool_counts[tool] = tool_counts.get(tool, 0) + 1
        
        metrics["tool_usage"] = {
            "total_tool_calls": len(all_tools),
            "unique_tools": len(set(all_tools)),
            "tool_frequency": tool_counts
        }
        
        # Score aggregation
        all_scores = []
        for test in tests:
            scores = test.get("scores", {})
            for key, value in scores.items():
                if isinstance(value, (int, float)) and key != "overall_pass":
                    all_scores.append({"metric": key, "value": value})
        
        score_by_metric = {}
        for score in all_scores:
            metric = score["metric"]
            if metric not in score_by_metric:
                score_by_metric[metric] = []
            score_by_metric[metric].append(score["value"])
        
        metrics["scores"] = {
            metric: {
                "avg": mean(values),
                "min": min(values),
                "max": max(values)
            }
            for metric, values in score_by_metric.items()
        }
        
        # Error analysis
        errors = [t for t in tests if t.get("error")]
        metrics["errors"] = {
            "error_count": len(errors),
            "error_rate": len(errors) / len(tests) if tests else 0,
            "error_types": [e.get("error", "unknown")[:100] for e in errors]
        }
        
        self.metrics_history.append(metrics)
        return metrics
    
    def compare_runs(self, metrics1: Dict, metrics2: Dict) -> Dict[str, Any]:
        """
        Compare two evaluation runs
        
        Returns comparison with deltas and percentage changes
        """
        comparison = {
            "run1_timestamp": metrics1.get("timestamp"),
            "run2_timestamp": metrics2.get("timestamp"),
            "comparisons": {}
        }
        
        # Compare success rates
        rate1 = metrics1.get("success", {}).get("pass_rate", 0)
        rate2 = metrics2.get("success", {}).get("pass_rate", 0)
        comparison["comparisons"]["pass_rate"] = {
            "run1": rate1,
            "run2": rate2,
            "delta": rate2 - rate1,
            "change_pct": ((rate2 - rate1) / rate1 * 100) if rate1 > 0 else 0
        }
        
        # Compare timing
        time1 = metrics1.get("timing", {}).get("avg_time_ms", 0)
        time2 = metrics2.get("timing", {}).get("avg_time_ms", 0)
        comparison["comparisons"]["avg_time"] = {
            "run1": time1,
            "run2": time2,
            "delta": time2 - time1,
            "improved": time2 < time1
        }
        
        # Compare efficiency
        iter1 = metrics1.get("efficiency", {}).get("avg_iterations", 0)
        iter2 = metrics2.get("efficiency", {}).get("avg_iterations", 0)
        comparison["comparisons"]["avg_iterations"] = {
            "run1": iter1,
            "run2": iter2,
            "delta": iter2 - iter1,
            "improved": iter2 < iter1
        }
        
        return comparison
    
    def get_trend(self, metric_name: str, window: int = 10) -> Dict[str, Any]:
        """
        Get trend for a specific metric over recent runs
        
        Args:
            metric_name: Name of metric to track (e.g., "success.pass_rate")
            window: Number of recent runs to consider
        """
        recent = self.metrics_history[-window:]
        
        values = []
        for run in recent:
            # Navigate nested metric path
            value = run
            for key in metric_name.split("."):
                value = value.get(key, {}) if isinstance(value, dict) else None
                if value is None:
                    break
            if isinstance(value, (int, float)):
                values.append(value)
        
        if not values:
            return {"error": f"No data for metric: {metric_name}"}
        
        trend = {
            "metric": metric_name,
            "data_points": len(values),
            "current": values[-1] if values else None,
            "avg": mean(values),
            "min": min(values),
            "max": max(values),
        }
        
        # Calculate trend direction
        if len(values) >= 2:
            first_half = mean(values[:len(values)//2])
            second_half = mean(values[len(values)//2:])
            
            if second_half > first_half * 1.05:
                trend["direction"] = "improving"
            elif second_half < first_half * 0.95:
                trend["direction"] = "declining"
            else:
                trend["direction"] = "stable"
        
        return trend
    
    def generate_summary(self) -> Dict[str, Any]:
        """Generate overall summary of all recorded metrics"""
        if not self.metrics_history:
            return {"error": "No metrics recorded"}
        
        latest = self.metrics_history[-1]
        
        summary = {
            "total_runs": len(self.metrics_history),
            "latest_run": latest.get("timestamp"),
            "latest_metrics": {
                "pass_rate": latest.get("success", {}).get("pass_rate"),
                "avg_time_ms": latest.get("timing", {}).get("avg_time_ms"),
                "avg_iterations": latest.get("efficiency", {}).get("avg_iterations"),
                "error_rate": latest.get("errors", {}).get("error_rate")
            }
        }
        
        # Trends
        if len(self.metrics_history) >= 3:
            summary["trends"] = {
                "pass_rate": self.get_trend("success.pass_rate"),
                "timing": self.get_trend("timing.avg_time_ms"),
                "efficiency": self.get_trend("efficiency.avg_iterations")
            }
        
        return summary
    
    def to_json(self, path: str = None) -> str:
        """Export metrics history to JSON"""
        import json
        
        data = {
            "exported_at": datetime.now().isoformat(),
            "total_runs": len(self.metrics_history),
            "history": self.metrics_history
        }
        
        json_str = json.dumps(data, indent=2, default=str)
        
        if path:
            with open(path, 'w') as f:
                f.write(json_str)
            logger.info(f"Metrics exported to: {path}")
        
        return json_str

