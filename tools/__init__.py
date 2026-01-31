"""
Salesforce Tools Package

This package provides tools for interacting with Salesforce CRM.
Uses MCP (Model Context Protocol) server for Salesforce connectivity.
"""

from tools.salesforce_tools import SalesforceTools
from tools.mcp_client import MCPClient, get_mcp_client, close_mcp_client

__all__ = [
    'SalesforceTools',
    'MCPClient',
    'get_mcp_client',
    'close_mcp_client'
]
