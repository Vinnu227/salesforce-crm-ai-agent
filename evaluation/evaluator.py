"""
Agent Evaluator - Run and score test cases against agents

Provides:
- Test execution
- Automated scoring
- Report generation
"""

import yaml
from typing import Dict, List, Any, Optional
from datetime import datetime
from loguru import logger
import json
import os


class AgentEvaluator:
    """
    Evaluates AI agents against predefined test cases.
    
    Features:
    - Load test cases from YAML
    - Run tests against agents
    - Score results
    - Generate reports
    """
    
    def __init__(self, test_cases_path: str = None):
        self.test_cases_path = test_cases_path or os.path.join(
            os.path.dirname(__file__), "test_cases.yaml"
        )
        self.test_suites = {}
        self.results = []
        
        self._load_test_cases()
    
    def _load_test_cases(self):
        """Load test cases from YAML file"""
        try:
            with open(self.test_cases_path, 'r') as f:
                data = yaml.safe_load(f)
                self.test_suites = data.get("test_suites", {})
                self.metrics_config = data.get("metrics", {})
            logger.info(f"Loaded {len(self.test_suites)} test suites")
        except Exception as e:
            logger.error(f"Failed to load test cases: {e}")
            self.test_suites = {}
    
    def run_test_suite(
        self,
        suite_name: str,
        agent,
        verbose: bool = True
    ) -> Dict[str, Any]:
        """
        Run all tests in a suite against an agent
        
        Args:
            suite_name: Name of the test suite (e.g., "sales_agent")
            agent: The agent instance to test
            verbose: Print progress
            
        Returns:
            Test results summary
        """
        if suite_name not in self.test_suites:
            return {"error": f"Test suite '{suite_name}' not found"}
        
        suite = self.test_suites[suite_name]
        test_cases = suite.get("test_cases", [])
        
        results = {
            "suite_name": suite_name,
            "suite_description": suite.get("description"),
            "timestamp": datetime.now().isoformat(),
            "total_tests": len(test_cases),
            "passed": 0,
            "failed": 0,
            "test_results": []
        }
        
        for test_case in test_cases:
            if verbose:
                logger.info(f"Running test: {test_case['id']} - {test_case['name']}")
            
            test_result = self._run_single_test(test_case, agent)
            results["test_results"].append(test_result)
            
            if test_result["passed"]:
                results["passed"] += 1
            else:
                results["failed"] += 1
        
        results["pass_rate"] = results["passed"] / results["total_tests"] if results["total_tests"] > 0 else 0
        
        self.results.append(results)
        return results
    
    def _run_single_test(self, test_case: Dict, agent) -> Dict[str, Any]:
        """Run a single test case"""
        result = {
            "test_id": test_case["id"],
            "test_name": test_case["name"],
            "input": test_case["input"],
            "expected_tools": test_case.get("expected_tools", []),
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            # Run the agent
            start_time = datetime.now()
            response = agent.run(test_case["input"])
            end_time = datetime.now()
            
            result["execution_time_ms"] = (end_time - start_time).total_seconds() * 1000
            result["response"] = response.get("response", "")
            result["iterations"] = response.get("iterations", 0)
            result["trace"] = response.get("trace", [])
            
            # Extract tools used from trace
            tools_used = self._extract_tools_from_trace(response.get("trace", []))
            result["tools_used"] = tools_used
            
            # Score the result
            scores = self._score_result(test_case, result)
            result["scores"] = scores
            result["passed"] = scores.get("overall_pass", False)
            
        except Exception as e:
            result["error"] = str(e)
            result["passed"] = False
            result["scores"] = {"error": str(e)}
        
        return result
    
    def _extract_tools_from_trace(self, trace: List[Dict]) -> List[str]:
        """Extract tool names used from execution trace"""
        tools = []
        for entry in trace:
            if entry.get("event_type") == "tool_call":
                tool_name = entry.get("data", {}).get("tool")
                if tool_name:
                    tools.append(tool_name)
        return tools
    
    def _score_result(self, test_case: Dict, result: Dict) -> Dict[str, Any]:
        """Score a test result against expected outcomes"""
        scores = {}
        
        # Tool selection accuracy
        expected_tools = set(test_case.get("expected_tools", []))
        actual_tools = set(result.get("tools_used", []))
        
        if expected_tools:
            tool_match = len(expected_tools & actual_tools) / len(expected_tools)
            scores["tool_selection"] = tool_match
        else:
            scores["tool_selection"] = 1.0  # No specific tools expected
        
        # Efficiency (iterations)
        iterations = result.get("iterations", 0)
        if iterations <= 1:
            scores["efficiency"] = 1.0
        elif iterations <= 3:
            scores["efficiency"] = 0.7
        else:
            scores["efficiency"] = 0.3
        
        # Response quality (basic check - has content)
        response = result.get("response", "")
        if response and len(response) > 20:
            scores["response_quality"] = 1.0
        elif response:
            scores["response_quality"] = 0.5
        else:
            scores["response_quality"] = 0.0
        
        # Error check
        if "error" in result:
            scores["error_free"] = 0.0
        else:
            scores["error_free"] = 1.0
        
        # Overall pass (all scores above threshold)
        threshold = 0.6
        scores["overall_pass"] = all(
            score >= threshold for score in scores.values()
            if isinstance(score, (int, float))
        )
        
        return scores
    
    def run_all_suites(self, agents: Dict[str, Any], verbose: bool = True) -> Dict:
        """
        Run all test suites against corresponding agents
        
        Args:
            agents: Dict mapping suite names to agent instances
                    e.g., {"sales_agent": sales_agent, "analytics_agent": analytics_agent}
        """
        all_results = {
            "timestamp": datetime.now().isoformat(),
            "suites": {}
        }
        
        for suite_name, agent in agents.items():
            if suite_name in self.test_suites:
                if verbose:
                    logger.info(f"\n{'='*50}")
                    logger.info(f"Running suite: {suite_name}")
                    logger.info(f"{'='*50}")
                
                results = self.run_test_suite(suite_name, agent, verbose)
                all_results["suites"][suite_name] = results
        
        # Calculate overall stats
        total_tests = sum(s["total_tests"] for s in all_results["suites"].values())
        total_passed = sum(s["passed"] for s in all_results["suites"].values())
        
        all_results["summary"] = {
            "total_tests": total_tests,
            "total_passed": total_passed,
            "total_failed": total_tests - total_passed,
            "overall_pass_rate": total_passed / total_tests if total_tests > 0 else 0
        }
        
        return all_results
    
    def generate_report(self, results: Dict = None, output_path: str = None) -> str:
        """Generate a markdown report from test results"""
        results = results or (self.results[-1] if self.results else {})
        
        report = ["# Agent Evaluation Report\n"]
        report.append(f"**Generated:** {datetime.now().isoformat()}\n")
        
        if "summary" in results:
            summary = results["summary"]
            report.append("## Summary\n")
            report.append(f"- **Total Tests:** {summary['total_tests']}")
            report.append(f"- **Passed:** {summary['total_passed']}")
            report.append(f"- **Failed:** {summary['total_failed']}")
            report.append(f"- **Pass Rate:** {summary['overall_pass_rate']:.1%}\n")
        
        if "suites" in results:
            for suite_name, suite_results in results["suites"].items():
                report.append(f"## {suite_results.get('suite_description', suite_name)}\n")
                report.append(f"**Pass Rate:** {suite_results['pass_rate']:.1%}\n")
                
                report.append("| Test | Result | Tools Used | Time (ms) |")
                report.append("|------|--------|------------|-----------|")
                
                for test in suite_results.get("test_results", []):
                    status = "✅ Pass" if test["passed"] else "❌ Fail"
                    tools = ", ".join(test.get("tools_used", []))[:30]
                    time_ms = test.get("execution_time_ms", 0)
                    report.append(f"| {test['test_name']} | {status} | {tools} | {time_ms:.0f} |")
                
                report.append("")
        
        report_text = "\n".join(report)
        
        if output_path:
            with open(output_path, 'w') as f:
                f.write(report_text)
            logger.info(f"Report saved to: {output_path}")
        
        return report_text
    
    def get_test_case(self, test_id: str) -> Optional[Dict]:
        """Get a specific test case by ID"""
        for suite in self.test_suites.values():
            for test in suite.get("test_cases", []):
                if test["id"] == test_id:
                    return test
        return None
    
    def list_test_cases(self) -> List[Dict]:
        """List all available test cases"""
        all_tests = []
        for suite_name, suite in self.test_suites.items():
            for test in suite.get("test_cases", []):
                all_tests.append({
                    "suite": suite_name,
                    "id": test["id"],
                    "name": test["name"],
                    "input": test["input"][:50] + "..."
                })
        return all_tests

