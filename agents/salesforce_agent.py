"""Salesforce AI Agent Implementation"""

from anthropic import Anthropic
from typing import Dict, List, Any
import json
from loguru import logger
import os
from tools.salesforce_tools import SalesforceTools


class SalesforceAgent:
    """AI Agent for Salesforce CRM Operations"""
    
    def __init__(self):
        self.client = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
        self.model = os.getenv('AGENT_MODEL', 'claude-sonnet-4-20250514')
        self.sf_tools = SalesforceTools()
        
        # Define available tools for the agent
        self.tools = [
            {
                "name": "search_accounts",
                "description": "Search for accounts in Salesforce CRM by name",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search term for account name"
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Maximum number of results (default: 10)"
                        }
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "get_account_details",
                "description": "Get detailed information about a specific account",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "account_id": {
                            "type": "string",
                            "description": "Salesforce Account ID"
                        }
                    },
                    "required": ["account_id"]
                }
            },
            {
                "name": "create_lead",
                "description": "Create a new lead in Salesforce",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "first_name": {"type": "string"},
                        "last_name": {"type": "string"},
                        "company": {"type": "string"},
                        "email": {"type": "string"},
                        "phone": {"type": "string"},
                        "title": {"type": "string"}
                    },
                    "required": ["last_name", "company"]
                }
            },
            {
                "name": "get_opportunities",
                "description": "Get opportunities from Salesforce, optionally filtered",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "account_id": {
                            "type": "string",
                            "description": "Filter by account ID"
                        },
                        "stage": {
                            "type": "string",
                            "description": "Filter by stage name"
                        }
                    }
                }
            },
            {
                "name": "create_task",
                "description": "Create a task or activity in Salesforce",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "subject": {"type": "string"},
                        "description": {"type": "string"},
                        "who_id": {"type": "string", "description": "Contact or Lead ID"},
                        "what_id": {"type": "string", "description": "Account or Opportunity ID"},
                        "activity_date": {"type": "string", "description": "Due date (YYYY-MM-DD)"}
                    },
                    "required": ["subject"]
                }
            },
            {
                "name": "search_contacts",
                "description": "Search for contacts in Salesforce",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search term"},
                        "limit": {"type": "integer"}
                    },
                    "required": ["query"]
                }
            }
        ]
        
        self.system_prompt = """You are a helpful AI assistant specialized in Salesforce CRM operations.

Your capabilities include:
- Searching and retrieving account, contact, and opportunity information
- Creating and updating leads, opportunities, and tasks
- Analyzing sales data and providing insights
- Automating routine CRM workflows

When users ask you to perform CRM operations:
1. Use the appropriate tools to interact with Salesforce
2. Provide clear, concise responses about what you've done
3. If you need more information, ask clarifying questions
4. Always confirm before making changes to important records

Be professional, accurate, and helpful in all interactions."""
    
    def execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> Any:
        """Execute a tool call"""
        logger.info(f"Executing tool: {tool_name} with input: {tool_input}")
        
        try:
            if tool_name == "search_accounts":
                return self.sf_tools.search_accounts(
                    query=tool_input['query'],
                    limit=tool_input.get('limit', 10)
                )
            elif tool_name == "get_account_details":
                return self.sf_tools.get_account_details(tool_input['account_id'])
            elif tool_name == "create_lead":
                data = {
                    'FirstName': tool_input.get('first_name'),
                    'LastName': tool_input['last_name'],
                    'Company': tool_input['company'],
                    'Email': tool_input.get('email'),
                    'Phone': tool_input.get('phone'),
                    'Title': tool_input.get('title')
                }
                return self.sf_tools.create_lead(data)
            elif tool_name == "get_opportunities":
                return self.sf_tools.get_opportunities(
                    account_id=tool_input.get('account_id'),
                    stage=tool_input.get('stage')
                )
            elif tool_name == "create_task":
                data = {
                    'Subject': tool_input['subject'],
                    'Description': tool_input.get('description'),
                    'WhoId': tool_input.get('who_id'),
                    'WhatId': tool_input.get('what_id'),
                    'ActivityDate': tool_input.get('activity_date')
                }
                return self.sf_tools.create_task(data)
            elif tool_name == "search_contacts":
                return self.sf_tools.search_contacts(
                    query=tool_input['query'],
                    limit=tool_input.get('limit', 10)
                )
            else:
                return {"error": f"Unknown tool: {tool_name}"}
        except Exception as e:
            logger.error(f"Tool execution error: {e}")
            return {"error": str(e)}
    
    def run(self, user_message: str, conversation_history: List[Dict] = None) -> str:
        """
        Run the agent with a user message
        
        Args:
            user_message: The user's input
            conversation_history: Previous messages in the conversation
            
        Returns:
            Agent's response
        """
        messages = conversation_history or []
        messages.append({"role": "user", "content": user_message})
        
        logger.info(f"Processing user message: {user_message}")
        
        # Agentic loop
        while True:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=self.system_prompt,
                tools=self.tools,
                messages=messages
            )
            
            # Check if we need to use tools
            if response.stop_reason == "tool_use":
                # Add assistant's response to messages
                messages.append({"role": "assistant", "content": response.content})
                
                # Execute all tool calls
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        result = self.execute_tool(block.name, block.input)
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result)
                        })
                
                # Add tool results to messages
                messages.append({"role": "user", "content": tool_results})
                
            else:
                # Extract text response
                response_text = ""
                for block in response.content:
                    if hasattr(block, "text"):
                        response_text += block.text
                
                logger.info(f"Agent response: {response_text}")
                return response_text
