# Salesforce CRM AI Agent System

A production-ready, multi-agent AI system for Salesforce CRM automation built with Claude AI and the Agent Development Kit (ADK) principles.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    ORCHESTRATOR AGENT                           │
│            (Routes requests to specialized agents)              │
└─────────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐   ┌─────────────────┐   ┌─────────────────┐
│  SALES AGENT  │   │ ANALYTICS AGENT │   │ AUTOMATION AGENT│
│               │   │                 │   │                 │
│ • Leads       │   │ • Pipeline      │   │ • Bulk ops      │
│ • Opps        │   │ • Forecasting   │   │ • Workflows     │
│ • Accounts    │   │ • KPIs          │   │ • Scheduling    │
│ • Contacts    │   │ • Trends        │   │ • Data cleanup  │
└───────────────┘   └─────────────────┘   └─────────────────┘
```

## 🚀 Features

### Multi-Agent System
- **Orchestrator Agent**: Intelligently routes requests to specialized agents
- **Sales Agent**: Lead, opportunity, account, and contact management
- **Analytics Agent**: Pipeline analysis, forecasting, and KPIs
- **Automation Agent**: Bulk operations, workflows, and data maintenance

### ADK Capabilities
- ✅ Complex multi-step workflow automation
- ✅ Tool integration with Salesforce CRM
- ✅ Built-in observability (execution traces)
- ✅ Evaluation framework for testing
- ✅ FastAPI-based deployment

## 📦 Installation

```bash
# Clone the repository
cd salesforce-ai-agent

# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\Activate.ps1

# Activate (Linux/Mac)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## ⚙️ Configuration

Create a `.env` file with your credentials:

```env
# Anthropic API
ANTHROPIC_API_KEY=your_api_key_here

# Salesforce Credentials
SALESFORCE_USERNAME=your_username
SALESFORCE_PASSWORD=your_password
SALESFORCE_SECURITY_TOKEN=your_token
SALESFORCE_DOMAIN=test  # 'test' for sandbox, 'login' for production

# Agent Configuration
AGENT_MODEL=claude-sonnet-4-20250514
API_PORT=8000
```

## 🏃 Running

```bash
python main.py
```

The API will be available at `http://localhost:8000`

## 📡 API Endpoints

### Chat (Orchestrator)
```bash
POST /chat
{
  "message": "Find all accounts with revenue over $1M",
  "include_trace": true
}
```

### Direct Agent Call
```bash
POST /agent/sales
{
  "message": "Create a new lead: John Doe from TechCorp"
}
```

### Available Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/chat` | POST | Chat with orchestrator |
| `/agent/{id}` | POST | Direct agent call |
| `/agents` | GET | List available agents |
| `/agents/{id}` | GET | Get agent details |
| `/ws/chat` | WS | WebSocket streaming |
| `/quick/pipeline` | GET | Quick pipeline summary |
| `/quick/leads` | GET | Recent leads |
| `/quick/tasks` | GET | Open tasks |
| `/docs` | GET | API documentation |

## 🔧 Agent Capabilities

### Sales Agent
- Search and manage accounts, contacts, leads
- Create and update opportunities
- Log calls and activities
- Create follow-up tasks

### Analytics Agent
- Pipeline summary by stage
- Revenue forecasting
- Win rate analysis
- Sales rep performance
- Lead source analytics
- Trend analysis

### Automation Agent
- Bulk create/update/delete records
- Schedule follow-up tasks
- Auto-assign leads
- Close stale opportunities
- Find duplicate records
- Generate daily summaries

## 📊 Evaluation

Run the evaluation framework:

```python
from evaluation import AgentEvaluator
from agents import SalesAgent

evaluator = AgentEvaluator()
agent = SalesAgent()

results = evaluator.run_test_suite("sales_agent", agent)
report = evaluator.generate_report(results)
print(report)
```

## 🧪 Example Usage

### Natural Language Queries

```
"Find all accounts in the healthcare industry"
"What's our pipeline forecast for this quarter?"
"Create follow-up tasks for all new leads from last week"
"Show me our win rate by lead source"
"Find duplicate contacts by email"
```

### Python SDK

```python
from agents import OrchestratorAgent, SalesAgent, AnalyticsAgent
from tools import SalesforceTools

# Initialize
sf_tools = SalesforceTools()
orchestrator = OrchestratorAgent()
orchestrator.register_agent("sales", SalesAgent(sf_tools))
orchestrator.register_agent("analytics", AnalyticsAgent(sf_tools))

# Run
result = orchestrator.run("What's our pipeline looking like?")
print(result["response"])
```

## 📁 Project Structure

```
salesforce-ai-agent/
├── agents/
│   ├── base_agent.py          # Abstract base class
│   ├── orchestrator_agent.py  # Request routing
│   ├── sales_agent.py         # Sales operations
│   ├── analytics_agent.py     # Analytics & insights
│   └── automation_agent.py    # Workflow automation
├── tools/
│   └── salesforce_tools.py    # Salesforce API wrapper
├── memory/
│   ├── conversation_store.py  # Chat history
│   └── context_manager.py     # Cross-agent context
├── evaluation/
│   ├── evaluator.py           # Test runner
│   ├── metrics.py             # Performance metrics
│   └── test_cases.yaml        # Test definitions
├── main.py                    # FastAPI server
├── requirements.txt
└── .env
```

## 🔒 Security Notes

- Never commit `.env` file to version control
- Use environment variables in production
- Salesforce security tokens reset on password change
- Consider IP restrictions in Salesforce

## 📈 Monitoring

The system includes built-in observability:

```python
result = agent.run("Your query")

# Access execution trace
for event in result["trace"]:
    print(f"{event['event_type']}: {event['data']}")
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## 📄 License

MIT License

---

Built with ❤️ using Claude AI and the Agent Development Kit principles.
