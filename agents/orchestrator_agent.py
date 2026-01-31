"""Orchestrator Agent - Routes requests to specialized agents"""

from typing import Dict, List, Any, Optional
from loguru import logger
import json
from agents.base_agent import BaseAgent


class OrchestratorAgent(BaseAgent):
    """
    Master orchestrator that analyzes user intent and delegates
    to the appropriate specialized agent.
    
    Supports:
    - Sequential execution (one agent at a time)
    - Parallel execution (multiple agents simultaneously)
    - Dynamic routing based on task complexity
    """
    
    def __init__(self, specialized_agents: Dict[str, BaseAgent] = None):
        super().__init__(
            name="Orchestrator",
            description="Routes requests to specialized Salesforce agents",
            temperature=0.3  # Lower temperature for consistent routing
        )
        
        self.specialized_agents = specialized_agents or {}
        self._build_tools()
        
    def register_agent(self, agent_id: str, agent: BaseAgent):
        """Register a specialized agent"""
        self.specialized_agents[agent_id] = agent
        self._build_tools()
        logger.info(f"Registered agent: {agent_id} ({agent.name})")
    
    def _build_tools(self):
        """Build tools list based on registered agents"""
        self.tools = [
            {
                "name": "delegate_to_agent",
                "description": "Delegate a task to a specialized agent. Use this to route specific tasks to the most appropriate agent.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "agent_id": {
                            "type": "string",
                            "description": f"The agent to delegate to. Available: {list(self.specialized_agents.keys())}",
                            "enum": list(self.specialized_agents.keys()) if self.specialized_agents else ["sales", "analytics", "automation"]
                        },
                        "task": {
                            "type": "string",
                            "description": "The specific task or question to delegate"
                        },
                        "context": {
                            "type": "string",
                            "description": "Additional context from the conversation"
                        }
                    },
                    "required": ["agent_id", "task"]
                }
            },
            {
                "name": "parallel_delegate",
                "description": "Execute multiple agent tasks in parallel when the user needs information from multiple domains",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "delegations": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "agent_id": {"type": "string"},
                                    "task": {"type": "string"}
                                },
                                "required": ["agent_id", "task"]
                            },
                            "description": "List of agent delegations to execute in parallel"
                        }
                    },
                    "required": ["delegations"]
                }
            },
            {
                "name": "get_agent_capabilities",
                "description": "Get information about what each specialized agent can do",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "agent_id": {
                            "type": "string",
                            "description": "Specific agent to get info about, or 'all' for all agents"
                        }
                    }
                }
            }
        ]
    
    def get_tools(self) -> List[Dict]:
        return self.tools
    
    def get_system_prompt(self) -> str:
        agent_descriptions = "\n".join([
            f"- **{aid}**: {agent.description}"
            for aid, agent in self.specialized_agents.items()
        ]) if self.specialized_agents else "No specialized agents registered yet."
        
        return f"""You are the Orchestrator Agent for a Salesforce CRM AI system.

Your role is to:
1. Understand the user's intent and requirements
2. Route requests to the most appropriate specialized agent(s)
3. Coordinate multi-step workflows across agents
4. Synthesize responses from multiple agents when needed

## Available Specialized Agents:
{agent_descriptions}

## Routing Guidelines:

**Sales Agent** - Use for:
- Lead and opportunity management
- Account and contact operations
- Deal pipeline queries
- Creating/updating CRM records

**Analytics Agent** - Use for:
- Revenue analysis and forecasting
- Pipeline health metrics
- Win/loss analysis
- Performance dashboards
- Trend analysis

**Automation Agent** - Use for:
- Scheduling follow-ups and tasks
- Email campaigns and sequences
- Bulk operations
- Workflow triggers

## Decision Rules:
1. For simple, single-domain requests → delegate to ONE agent
2. For complex requests needing multiple data sources → use parallel_delegate
3. If unsure which agent to use → ask the user for clarification
4. Always provide context when delegating tasks

## CRITICAL - Response Format:
**ALL DATA MUST BE DISPLAYED IN MARKDOWN TABLES with at least 7 columns.**

When displaying records (accounts, leads, contacts, cases, opportunities, etc.):
- ALWAYS use markdown table format
- Include at least 7 important columns
- Always include the ID column
- Use | for column separators
- Include header row and separator row

Example format:
| ID | Name | Type | Industry | Phone | City | State |
|----|------|------|----------|-------|------|-------|
| 001xx | Acme | Customer | Tech | 555-1234 | SF | CA |

Never display data as bullet points or plain text when showing multiple records.
After receiving agent responses, synthesize them into a clear table format for the user."""
    
    def execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> Any:
        """Execute orchestration tools"""
        
        if tool_name == "delegate_to_agent":
            return self._delegate_to_agent(
                agent_id=tool_input["agent_id"],
                task=tool_input["task"],
                context=tool_input.get("context", "")
            )
        
        elif tool_name == "parallel_delegate":
            return self._parallel_delegate(tool_input["delegations"])
        
        elif tool_name == "get_agent_capabilities":
            return self._get_agent_capabilities(tool_input.get("agent_id", "all"))
        
        return {"error": f"Unknown tool: {tool_name}"}
    
    def _delegate_to_agent(self, agent_id: str, task: str, context: str = "") -> Dict:
        """Delegate a task to a specific agent"""
        if agent_id not in self.specialized_agents:
            return {
                "error": f"Unknown agent: {agent_id}",
                "available_agents": list(self.specialized_agents.keys())
            }
        
        agent = self.specialized_agents[agent_id]
        full_task = f"{task}\n\nContext: {context}" if context else task
        
        logger.info(f"Delegating to {agent_id}: {task[:100]}...")
        
        try:
            result = agent.run(full_task)
            return {
                "agent": agent_id,
                "response": result["response"],
                "iterations": result["iterations"]
            }
        except Exception as e:
            logger.error(f"Agent {agent_id} error: {e}")
            return {"error": str(e), "agent": agent_id}
    
    def _parallel_delegate(self, delegations: List[Dict]) -> Dict:
        """Execute multiple agent tasks (sequentially for now, can be made async)"""
        results = []
        
        for delegation in delegations:
            result = self._delegate_to_agent(
                agent_id=delegation["agent_id"],
                task=delegation["task"]
            )
            results.append(result)
        
        return {
            "parallel_results": results,
            "total_delegations": len(delegations)
        }
    
    def _get_agent_capabilities(self, agent_id: str) -> Dict:
        """Get capabilities of registered agents"""
        if agent_id == "all":
            return {
                "agents": {
                    aid: agent.to_dict()
                    for aid, agent in self.specialized_agents.items()
                }
            }
        
        if agent_id in self.specialized_agents:
            return self.specialized_agents[agent_id].to_dict()
        
        return {"error": f"Unknown agent: {agent_id}"}

