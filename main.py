"""
Salesforce CRM AI Agent System
Multi-Agent Architecture with Orchestrator Pattern

This system provides:
- Sales Agent: Lead, opportunity, account, and contact management
- Analytics Agent: Pipeline analysis, forecasting, and KPIs
- Automation Agent: Bulk operations, workflows, and scheduled tasks
- Orchestrator: Intelligent routing to specialized agents
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pathlib import Path
from typing import List, Dict, Optional, Any
from loguru import logger
import os
import json
from dotenv import load_dotenv
from contextlib import asynccontextmanager

# Import agents
from tools.salesforce_tools import SalesforceTools
from tools.mcp_client import close_mcp_client
from agents.orchestrator_agent import OrchestratorAgent
from agents.sales_agent import SalesAgent
from agents.analytics_agent import AnalyticsAgent
from agents.automation_agent import AutomationAgent

load_dotenv()

# Configure logging
os.makedirs("logs", exist_ok=True)
logger.add("logs/agent.log", rotation="500 MB", retention="7 days")

# Global agent instances
sf_tools: SalesforceTools = None
orchestrator: OrchestratorAgent = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize agents on startup"""
    global sf_tools, orchestrator
    
    logger.info("🚀 Initializing Salesforce AI Agent System...")
    logger.info("📡 Using MCP Server for Salesforce connectivity")
    
    # Initialize Salesforce connection (now via MCP)
    sf_tools = SalesforceTools()
    logger.info("✅ Salesforce MCP connection established")
    
    # Initialize specialized agents
    sales_agent = SalesAgent(sf_tools)
    analytics_agent = AnalyticsAgent(sf_tools)
    automation_agent = AutomationAgent(sf_tools)
    
    # Initialize orchestrator with specialized agents
    orchestrator = OrchestratorAgent()
    orchestrator.register_agent("sales", sales_agent)
    orchestrator.register_agent("analytics", analytics_agent)
    orchestrator.register_agent("automation", automation_agent)
    
    logger.info("✅ All agents initialized")
    logger.info(f"📊 Registered agents: {list(orchestrator.specialized_agents.keys())}")
    
    yield
    
    # Cleanup on shutdown
    logger.info("🛑 Shutting down Salesforce AI Agent System")
    close_mcp_client()
    logger.info("✅ MCP connection closed")


app = FastAPI(
    title="Salesforce CRM AI Agent",
    description="""
    Multi-agent AI system for Salesforce CRM automation.
    
    ## Agents
    
    - **Sales Agent**: Lead/opportunity/account management
    - **Analytics Agent**: Pipeline analysis and forecasting
    - **Automation Agent**: Bulk operations and workflows
    - **Orchestrator**: Intelligent request routing
    
    ## Features
    
    - Natural language interaction with Salesforce
    - Multi-step task automation
    - Real-time analytics and insights
    - Execution tracing for debugging
    """,
    version="2.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files - create directory if not exists
STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# === REQUEST/RESPONSE MODELS ===

class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[Dict]] = None
    include_trace: Optional[bool] = False


class ChatResponse(BaseModel):
    response: str
    agent: str
    iterations: int
    trace: Optional[List[Dict]] = None
    status: str = "success"


class DirectAgentRequest(BaseModel):
    message: str
    agent_id: str  # sales, analytics, automation
    conversation_history: Optional[List[Dict]] = None


class AgentInfo(BaseModel):
    name: str
    description: str
    tools: List[str]


# === API ENDPOINTS ===

@app.get("/")
async def root():
    """Serve the main UI"""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/status")
async def api_status():
    """API status - system info"""
    return {
        "name": "Salesforce CRM AI Agent",
        "version": "2.0.0",
        "status": "running",
        "agents": list(orchestrator.specialized_agents.keys()) if orchestrator else []
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "salesforce_connected": sf_tools is not None,
        "agents_initialized": orchestrator is not None
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat with the AI Agent System
    
    The orchestrator will automatically route your request to the appropriate
    specialized agent based on the content of your message.
    
    Examples:
    - "Search for accounts named Acme" → Sales Agent
    - "What's our pipeline forecast?" → Analytics Agent
    - "Create follow-up tasks for all new leads" → Automation Agent
    """
    try:
        logger.info(f"📨 Chat request: {request.message[:100]}...")
        
        result = orchestrator.run(
            user_message=request.message,
            conversation_history=request.conversation_history
        )
        
        return ChatResponse(
            response=result["response"],
            agent=result["agent"],
            iterations=result["iterations"],
            trace=result["trace"] if request.include_trace else None
        )
        
    except Exception as e:
        logger.error(f"❌ Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/agent/{agent_id}")
async def direct_agent_call(agent_id: str, request: DirectAgentRequest):
    """
    Call a specific agent directly
    
    Use this endpoint when you know exactly which agent should handle your request.
    
    Agent IDs:
    - `sales`: Lead, opportunity, account, contact operations
    - `analytics`: Pipeline analysis, forecasting, KPIs
    - `automation`: Bulk operations, workflows, scheduled tasks
    """
    if agent_id not in orchestrator.specialized_agents:
        raise HTTPException(
            status_code=404,
            detail=f"Agent '{agent_id}' not found. Available: {list(orchestrator.specialized_agents.keys())}"
        )
    
    try:
        agent = orchestrator.specialized_agents[agent_id]
        result = agent.run(
            user_message=request.message,
            conversation_history=request.conversation_history
        )
        
        return ChatResponse(
            response=result["response"],
            agent=result["agent"],
            iterations=result["iterations"]
        )
        
    except Exception as e:
        logger.error(f"❌ Agent {agent_id} error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/agents")
async def list_agents():
    """List all available agents and their capabilities"""
    agents = {}
    for agent_id, agent in orchestrator.specialized_agents.items():
        agents[agent_id] = {
            "name": agent.name,
            "description": agent.description,
            "tools": [t["name"] for t in agent.get_tools()]
        }
    return {"agents": agents}


@app.get("/agents/{agent_id}")
async def get_agent_info(agent_id: str):
    """Get detailed information about a specific agent"""
    if agent_id not in orchestrator.specialized_agents:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    
    agent = orchestrator.specialized_agents[agent_id]
    return {
        "id": agent_id,
        "name": agent.name,
        "description": agent.description,
        "model": agent.model,
        "tools": agent.get_tools()
    }


# === WEBSOCKET FOR STREAMING ===

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    """
    WebSocket endpoint for real-time chat
    
    Allows streaming responses and real-time updates
    """
    await websocket.accept()
    logger.info("🔌 WebSocket connection established")
    
    try:
        while True:
            # Receive message
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Process with orchestrator
            result = orchestrator.run(
                user_message=message_data.get("message", ""),
                conversation_history=message_data.get("history", [])
            )
            
            # Send response
            await websocket.send_json({
                "type": "response",
                "content": result["response"],
                "agent": result["agent"],
                "iterations": result["iterations"]
            })
            
    except WebSocketDisconnect:
        logger.info("🔌 WebSocket disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close()


# === QUICK ACTION ENDPOINTS ===

@app.get("/quick/pipeline")
async def quick_pipeline_summary():
    """Quick endpoint: Get current pipeline summary"""
    agent = orchestrator.specialized_agents["analytics"]
    result = agent.run("Give me a summary of our current sales pipeline")
    return {"summary": result["response"]}


@app.get("/quick/leads")
async def quick_recent_leads():
    """Quick endpoint: Get recent leads"""
    agent = orchestrator.specialized_agents["sales"]
    result = agent.run("Show me the most recent leads created this week")
    return {"leads": result["response"]}


@app.get("/quick/tasks")
async def quick_open_tasks():
    """Quick endpoint: Get overdue and upcoming tasks"""
    agent = orchestrator.specialized_agents["sales"]
    result = agent.run("What are my overdue tasks and tasks due this week?")
    return {"tasks": result["response"]}


# === MAIN ENTRY POINT ===

if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", 8000))
    
    print(f"""
    ╔══════════════════════════════════════════════════════════════╗
    ║         🤖 Salesforce CRM AI Agent System v2.0               ║
    ╠══════════════════════════════════════════════════════════════╣
    ║  Agents:                                                     ║
    ║    • Sales Agent      - Lead & opportunity management        ║
    ║    • Analytics Agent  - Pipeline analysis & forecasting      ║
    ║    • Automation Agent - Bulk ops & workflow automation       ║
    ╠══════════════════════════════════════════════════════════════╣
    ║  🌐 Chat UI:       http://{host}:{port}                           ║
    ║  📚 API Docs:      http://{host}:{port}/docs                      ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    uvicorn.run(app, host=host, port=port)
