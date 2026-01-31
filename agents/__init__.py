"""
Salesforce AI Agent System - Agent Module

This module contains all specialized AI agents for the Salesforce CRM system.

Agent Architecture:
- BaseAgent: Abstract base class with core agentic loop
- OrchestratorAgent: Routes requests to specialized agents
- SalesAgent: Handles sales operations (leads, opportunities, accounts)
- AnalyticsAgent: Provides insights, forecasting, and KPIs
- AutomationAgent: Handles bulk operations and workflow automation
"""

from agents.base_agent import BaseAgent
from agents.orchestrator_agent import OrchestratorAgent
from agents.sales_agent import SalesAgent
from agents.analytics_agent import AnalyticsAgent
from agents.automation_agent import AutomationAgent

__all__ = [
    "BaseAgent",
    "OrchestratorAgent",
    "SalesAgent",
    "AnalyticsAgent",
    "AutomationAgent"
]

