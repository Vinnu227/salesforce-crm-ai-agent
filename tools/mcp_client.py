"""
MCP Client for Salesforce MCP Server

This module provides a Python client to communicate with the 
@tsmztech/mcp-server-salesforce MCP server via subprocess and JSON-RPC.
"""

import subprocess
import json
import os
import sys
from typing import Dict, List, Any, Optional
from loguru import logger
import threading
import queue


class MCPClient:
    """
    Python client for communicating with Salesforce MCP Server.
    
    Uses subprocess to run the MCP server and communicates via stdin/stdout
    using the MCP JSON-RPC protocol.
    """
    
    def __init__(self):
        self.process: Optional[subprocess.Popen] = None
        self.request_id = 0
        self._response_queue = queue.Queue()
        self._reader_thread: Optional[threading.Thread] = None
        self._running = False
        
        # Get configuration from environment
        self.connection_type = os.getenv('SALESFORCE_CONNECTION_TYPE', 'User_Password')
        self.username = os.getenv('SALESFORCE_USERNAME')
        self.password = os.getenv('SALESFORCE_PASSWORD')
        # MCP server expects SALESFORCE_TOKEN (not SECURITY_TOKEN)
        self.security_token = os.getenv('SALESFORCE_SECURITY_TOKEN') or os.getenv('SALESFORCE_TOKEN', '')
        self.domain = os.getenv('SALESFORCE_DOMAIN', 'login')
        
        # Build correct instance URL based on domain - MCP server needs proper sandbox URL
        if self.domain == 'test':
            # For sandbox, we need to pass the actual sandbox URL if available
            self.instance_url = os.getenv('SALESFORCE_INSTANCE_URL', 'https://test.salesforce.com')
        else:
            self.instance_url = os.getenv('SALESFORCE_INSTANCE_URL', 'https://login.salesforce.com')
    
    def start(self) -> bool:
        """Start the MCP server subprocess"""
        try:
            # Build environment for the MCP server
            env = os.environ.copy()
            env['SALESFORCE_CONNECTION_TYPE'] = self.connection_type
            env['SALESFORCE_USERNAME'] = self.username or ''
            env['SALESFORCE_PASSWORD'] = self.password or ''
            env['SALESFORCE_TOKEN'] = self.security_token or ''
            env['SALESFORCE_INSTANCE_URL'] = self.instance_url
            
            # Start the MCP server process
            self.process = subprocess.Popen(
                ['npx', '-y', '@tsmztech/mcp-server-salesforce'],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                text=True,
                bufsize=1,
                shell=True  # Required for Windows
            )
            
            self._running = True
            
            # Start reader thread
            self._reader_thread = threading.Thread(target=self._read_responses, daemon=True)
            self._reader_thread.start()
            
            # Initialize the MCP connection
            self._initialize()
            
            logger.info("MCP Server started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start MCP server: {e}")
            return False
    
    def stop(self):
        """Stop the MCP server subprocess"""
        self._running = False
        if self.process:
            self.process.terminate()
            self.process.wait()
            self.process = None
            logger.info("MCP Server stopped")
    
    def _read_responses(self):
        """Background thread to read responses from MCP server"""
        while self._running and self.process:
            try:
                line = self.process.stdout.readline()
                if line:
                    try:
                        response = json.loads(line.strip())
                        self._response_queue.put(response)
                    except json.JSONDecodeError:
                        # Log non-JSON output (debug info, etc.)
                        logger.debug(f"MCP output: {line.strip()}")
            except Exception as e:
                if self._running:
                    logger.error(f"Error reading from MCP server: {e}")
                break
    
    def _send_request(self, method: str, params: Dict = None) -> Dict:
        """Send a JSON-RPC request to the MCP server"""
        self.request_id += 1
        request = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": method,
            "params": params or {}
        }
        
        request_str = json.dumps(request) + "\n"
        
        try:
            self.process.stdin.write(request_str)
            self.process.stdin.flush()
            
            # Wait for response with timeout
            response = self._response_queue.get(timeout=30)
            return response
            
        except queue.Empty:
            logger.error(f"Timeout waiting for MCP response to {method}")
            return {"error": {"message": "Request timeout"}}
        except Exception as e:
            logger.error(f"Error sending MCP request: {e}")
            return {"error": {"message": str(e)}}
    
    def _initialize(self):
        """Initialize the MCP connection"""
        response = self._send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "salesforce-ai-agent",
                "version": "2.0.0"
            }
        })
        
        if "error" in response:
            logger.error(f"MCP initialization failed: {response['error']}")
        else:
            logger.info("MCP connection initialized")
            # Send initialized notification
            self._send_request("notifications/initialized", {})
    
    def call_tool(self, tool_name: str, arguments: Dict) -> Any:
        """
        Call an MCP tool and return the result.
        
        Args:
            tool_name: Name of the MCP tool (e.g., 'salesforce_query_records')
            arguments: Tool arguments as a dictionary
            
        Returns:
            Tool result or error
        """
        response = self._send_request("tools/call", {
            "name": tool_name,
            "arguments": arguments
        })
        
        if "error" in response:
            logger.error(f"MCP tool error: {response['error']}")
            return {"error": response["error"].get("message", "Unknown error")}
        
        return response.get("result", {})
    
    # === Convenience Methods for Salesforce Operations ===
    
    def query_records(self, query: str) -> List[Dict[str, Any]]:
        """
        Execute a SOQL query.
        
        Args:
            query: SOQL query string
            
        Returns:
            List of records
        """
        result = self.call_tool("salesforce_query_records", {"query": query})
        
        if isinstance(result, dict) and "error" in result:
            logger.error(f"Query failed: {result['error']}")
            return []
        
        # Parse the result - MCP returns content as a list
        if isinstance(result, dict) and "content" in result:
            for content in result["content"]:
                if content.get("type") == "text":
                    try:
                        data = json.loads(content["text"])
                        return data.get("records", [])
                    except json.JSONDecodeError:
                        pass
        
        return []
    
    def search_objects(self, search_term: str) -> List[Dict[str, Any]]:
        """
        Search for Salesforce objects by name.
        
        Args:
            search_term: Partial name to search for
            
        Returns:
            List of matching objects
        """
        result = self.call_tool("salesforce_search_objects", {"searchTerm": search_term})
        return self._parse_result(result)
    
    def describe_object(self, object_name: str) -> Dict[str, Any]:
        """
        Get schema information for an object.
        
        Args:
            object_name: API name of the object (e.g., 'Account', 'Case')
            
        Returns:
            Object metadata including fields
        """
        result = self.call_tool("salesforce_describe_object", {"objectName": object_name})
        return self._parse_result(result)
    
    def dml_records(self, operation: str, object_name: str, 
                    records: List[Dict]) -> Dict[str, Any]:
        """
        Perform DML operations (insert, update, delete, upsert).
        
        Args:
            operation: 'insert', 'update', 'delete', or 'upsert'
            object_name: API name of the object
            records: List of record data
            
        Returns:
            Operation result
        """
        result = self.call_tool("salesforce_dml_records", {
            "operation": operation,
            "objectName": object_name,
            "records": records
        })
        return self._parse_result(result)
    
    def search_all(self, search_term: str, objects: List[str] = None) -> List[Dict[str, Any]]:
        """
        SOSL search across multiple objects.
        
        Args:
            search_term: Text to search for
            objects: List of objects to search (optional)
            
        Returns:
            Search results
        """
        params = {"searchTerm": search_term}
        if objects:
            params["objects"] = objects
        
        result = self.call_tool("salesforce_search_all", params)
        return self._parse_result(result)
    
    def aggregate_query(self, query: str) -> List[Dict[str, Any]]:
        """
        Execute an aggregate SOQL query (COUNT, SUM, etc.).
        
        Args:
            query: SOQL query with aggregate functions
            
        Returns:
            Aggregated results
        """
        result = self.call_tool("salesforce_aggregate_query", {"query": query})
        return self._parse_result(result)
    
    def _parse_result(self, result: Any) -> Any:
        """Parse MCP result content"""
        if isinstance(result, dict):
            if "error" in result:
                return result
            if "content" in result:
                for content in result["content"]:
                    if content.get("type") == "text":
                        try:
                            return json.loads(content["text"])
                        except json.JSONDecodeError:
                            return content["text"]
        return result


# Singleton instance
_mcp_client: Optional[MCPClient] = None


def get_mcp_client() -> MCPClient:
    """Get or create the MCP client singleton"""
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = MCPClient()
        _mcp_client.start()
    return _mcp_client


def close_mcp_client():
    """Close the MCP client"""
    global _mcp_client
    if _mcp_client:
        _mcp_client.stop()
        _mcp_client = None
