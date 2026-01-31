"""Base Agent Class - Foundation for all specialized agents"""

from abc import ABC, abstractmethod
from anthropic import Anthropic
from typing import Dict, List, Any, Optional
from loguru import logger
import json
import os


class BaseAgent(ABC):
    """
    Abstract base class for all AI agents in the system.
    
    Implements the core agentic loop pattern with tool calling,
    conversation management, and execution tracing for debugging.
    """
    
    def __init__(
        self,
        name: str,
        description: str,
        model: str = None,
        max_tokens: int = 4096,
        temperature: float = 0.7
    ):
        self.name = name
        self.description = description
        self.client = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
        self.model = model or os.getenv('AGENT_MODEL', 'claude-sonnet-4-20250514')
        self.max_tokens = max_tokens
        self.temperature = temperature
        
        # Execution trace for debugging and observability
        self.execution_trace: List[Dict] = []
        
        # Tools and system prompt to be defined by subclasses
        self.tools: List[Dict] = []
        self.system_prompt: str = ""
        
        logger.info(f"Initialized agent: {self.name}")
    
    @abstractmethod
    def get_tools(self) -> List[Dict]:
        """Return the tools available to this agent"""
        pass
    
    @abstractmethod
    def get_system_prompt(self) -> str:
        """Return the system prompt for this agent"""
        pass
    
    @abstractmethod
    def execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> Any:
        """Execute a specific tool - to be implemented by subclasses"""
        pass
    
    def _trace(self, event_type: str, data: Dict[str, Any]):
        """Add an event to the execution trace for debugging"""
        trace_entry = {
            "agent": self.name,
            "event_type": event_type,
            "data": data,
            "timestamp": __import__('datetime').datetime.now().isoformat()
        }
        self.execution_trace.append(trace_entry)
        logger.debug(f"[{self.name}] {event_type}: {json.dumps(data, default=str)[:200]}")
    
    def run(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict]] = None,
        max_iterations: int = 10
    ) -> Dict[str, Any]:
        """
        Execute the agentic loop for a user message.
        
        Args:
            user_message: The user's input
            conversation_history: Previous messages in the conversation
            max_iterations: Safety limit for tool call loops
            
        Returns:
            Dict containing response, execution trace, and metadata
        """
        # Reset trace for this run
        self.execution_trace = []
        
        messages = conversation_history.copy() if conversation_history else []
        messages.append({"role": "user", "content": user_message})
        
        self._trace("user_input", {"message": user_message})
        
        iteration = 0
        
        # Agentic loop
        while iteration < max_iterations:
            iteration += 1
            
            self._trace("llm_call", {"iteration": iteration, "model": self.model})
            
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=self.get_system_prompt(),
                tools=self.get_tools(),
                messages=messages
            )
            
            self._trace("llm_response", {
                "stop_reason": response.stop_reason,
                "usage": {
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens
                }
            })
            
            # Handle tool use
            if response.stop_reason == "tool_use":
                messages.append({"role": "assistant", "content": response.content})
                
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        self._trace("tool_call", {
                            "tool": block.name,
                            "input": block.input
                        })
                        
                        result = self.execute_tool(block.name, block.input)
                        
                        self._trace("tool_result", {
                            "tool": block.name,
                            "result": result
                        })
                        
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result, default=str)
                        })
                
                messages.append({"role": "user", "content": tool_results})
                
            else:
                # Extract final text response
                response_text = ""
                for block in response.content:
                    if hasattr(block, "text"):
                        response_text += block.text
                
                self._trace("final_response", {"response": response_text[:500]})
                
                return {
                    "response": response_text,
                    "agent": self.name,
                    "iterations": iteration,
                    "trace": self.execution_trace,
                    "conversation_history": messages
                }
        
        # Safety: max iterations reached
        logger.warning(f"[{self.name}] Max iterations ({max_iterations}) reached")
        return {
            "response": "I apologize, but I wasn't able to complete this task within the expected number of steps. Please try rephrasing your request.",
            "agent": self.name,
            "iterations": iteration,
            "trace": self.execution_trace,
            "error": "max_iterations_reached"
        }
    
    def get_trace(self) -> List[Dict]:
        """Return the execution trace for debugging"""
        return self.execution_trace
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize agent metadata"""
        return {
            "name": self.name,
            "description": self.description,
            "model": self.model,
            "tools": [t["name"] for t in self.get_tools()]
        }

