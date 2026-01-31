"""Sales Agent - Specialized for sales operations in Salesforce"""

from typing import Dict, List, Any
from loguru import logger
import json
from agents.base_agent import BaseAgent
from tools.salesforce_tools import SalesforceTools


class SalesAgent(BaseAgent):
    """
    Specialized agent for sales operations.
    
    Handles:
    - Lead management (create, qualify, convert)
    - Opportunity management (pipeline, stages, deals)
    - Account and contact management
    - Sales activities (calls, meetings, tasks)
    """
    
    def __init__(self, sf_tools: SalesforceTools = None):
        super().__init__(
            name="Sales Agent",
            description="Handles lead management, opportunities, accounts, contacts, and sales activities",
            temperature=0.5
        )
        
        self.sf_tools = sf_tools or SalesforceTools()
        self._build_tools()
    
    def _build_tools(self):
        """Define all sales-related tools"""
        self.tools = [
            # === LEAD TOOLS ===
            {
                "name": "search_leads",
                "description": "Search for leads in Salesforce by name, company, or email",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search term"},
                        "status": {"type": "string", "description": "Filter by lead status (e.g., Open, Contacted, Qualified)"},
                        "limit": {"type": "integer", "description": "Max results (default: 10)"}
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "create_lead",
                "description": "Create a new lead in Salesforce",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "first_name": {"type": "string"},
                        "last_name": {"type": "string", "description": "Required"},
                        "company": {"type": "string", "description": "Required"},
                        "email": {"type": "string"},
                        "phone": {"type": "string"},
                        "title": {"type": "string"},
                        "lead_source": {"type": "string"},
                        "description": {"type": "string"}
                    },
                    "required": ["last_name", "company"]
                }
            },
            {
                "name": "update_lead",
                "description": "Update an existing lead",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "lead_id": {"type": "string", "description": "Salesforce Lead ID"},
                        "fields": {
                            "type": "object",
                            "description": "Fields to update (Status, Rating, etc.)"
                        }
                    },
                    "required": ["lead_id", "fields"]
                }
            },
            {
                "name": "convert_lead",
                "description": "Convert a qualified lead to Account, Contact, and optionally Opportunity",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "lead_id": {"type": "string"},
                        "create_opportunity": {"type": "boolean", "description": "Whether to create an opportunity"},
                        "opportunity_name": {"type": "string"}
                    },
                    "required": ["lead_id"]
                }
            },
            
            # === OPPORTUNITY TOOLS ===
            {
                "name": "search_opportunities",
                "description": "Search and filter opportunities",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search by name"},
                        "stage": {"type": "string", "description": "Filter by stage"},
                        "account_id": {"type": "string", "description": "Filter by account"},
                        "min_amount": {"type": "number"},
                        "max_amount": {"type": "number"},
                        "close_date_range": {"type": "string", "description": "e.g., THIS_QUARTER, NEXT_MONTH"}
                    }
                }
            },
            {
                "name": "create_opportunity",
                "description": "Create a new opportunity",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Opportunity name"},
                        "account_id": {"type": "string", "description": "Related account ID"},
                        "stage": {"type": "string", "description": "Sales stage"},
                        "amount": {"type": "number"},
                        "close_date": {"type": "string", "description": "Expected close date (YYYY-MM-DD)"},
                        "description": {"type": "string"}
                    },
                    "required": ["name", "stage", "close_date"]
                }
            },
            {
                "name": "update_opportunity",
                "description": "Update opportunity stage, amount, or other fields",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "opportunity_id": {"type": "string"},
                        "fields": {"type": "object", "description": "Fields to update"}
                    },
                    "required": ["opportunity_id", "fields"]
                }
            },
            {
                "name": "get_opportunity_history",
                "description": "Get the stage history and activity timeline for an opportunity",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "opportunity_id": {"type": "string"}
                    },
                    "required": ["opportunity_id"]
                }
            },
            
            # === ACCOUNT TOOLS ===
            {
                "name": "search_accounts",
                "description": "Search for accounts by name, industry, or other criteria",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "industry": {"type": "string"},
                        "type": {"type": "string", "description": "Account type (Customer, Partner, etc.)"},
                        "limit": {"type": "integer"}
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "get_account_details",
                "description": "Get comprehensive account information including related contacts and opportunities",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "account_id": {"type": "string"}
                    },
                    "required": ["account_id"]
                }
            },
            {
                "name": "create_account",
                "description": "Create a new account",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "industry": {"type": "string"},
                        "type": {"type": "string"},
                        "phone": {"type": "string"},
                        "website": {"type": "string"},
                        "billing_city": {"type": "string"},
                        "billing_state": {"type": "string"}
                    },
                    "required": ["name"]
                }
            },
            
            # === CONTACT TOOLS ===
            {
                "name": "search_contacts",
                "description": "Search for contacts",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "account_id": {"type": "string"},
                        "limit": {"type": "integer"}
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "create_contact",
                "description": "Create a new contact",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "first_name": {"type": "string"},
                        "last_name": {"type": "string"},
                        "account_id": {"type": "string"},
                        "email": {"type": "string"},
                        "phone": {"type": "string"},
                        "title": {"type": "string"}
                    },
                    "required": ["last_name"]
                }
            },
            
            # === ACTIVITY TOOLS ===
            {
                "name": "create_task",
                "description": "Create a task or follow-up activity",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "subject": {"type": "string"},
                        "description": {"type": "string"},
                        "due_date": {"type": "string", "description": "YYYY-MM-DD"},
                        "priority": {"type": "string", "enum": ["High", "Normal", "Low"]},
                        "related_to_id": {"type": "string", "description": "Account or Opportunity ID"},
                        "contact_id": {"type": "string"}
                    },
                    "required": ["subject"]
                }
            },
            {
                "name": "log_call",
                "description": "Log a completed call activity",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "subject": {"type": "string"},
                        "description": {"type": "string", "description": "Call notes"},
                        "contact_id": {"type": "string"},
                        "related_to_id": {"type": "string"},
                        "duration_minutes": {"type": "integer"}
                    },
                    "required": ["subject"]
                }
            },
            {
                "name": "get_open_tasks",
                "description": "Get open tasks for follow-up",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "owner_id": {"type": "string", "description": "Filter by owner"},
                        "due_date_range": {"type": "string", "description": "TODAY, THIS_WEEK, OVERDUE"}
                    }
                }
            },
            
            # === HEALTHCARE TOOLS ===
            {
                "name": "get_doctor_patients",
                "description": "Get a doctor/provider with count of all their patients and associated data (cases, voice calls). Search by doctor name or ID.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "doctor_name": {"type": "string", "description": "Name of the doctor/provider to search for"},
                        "doctor_id": {"type": "string", "description": "Account ID of the doctor"}
                    }
                }
            },
            {
                "name": "get_patient_profile",
                "description": "Get complete patient profile with case count, voice calls, tasks, and provider info",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "patient_name": {"type": "string", "description": "Name of the patient"},
                        "patient_id": {"type": "string", "description": "Account ID of the patient"}
                    }
                }
            },
            {
                "name": "get_patient_cases",
                "description": "Get all cases for a patient with count, separated by type (Case Reports vs Field Reports)",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "patient_id": {"type": "string", "description": "Account ID of the patient"}
                    },
                    "required": ["patient_id"]
                }
            },
            {
                "name": "search_providers",
                "description": "Search for providers/doctors and show patient count for each",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "search_term": {"type": "string", "description": "Name filter for providers"},
                        "limit": {"type": "integer", "description": "Max results (default: 20)"}
                    }
                }
            },
            {
                "name": "get_voice_calls",
                "description": "Get voice call records for a patient or provider",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "related_to_id": {"type": "string", "description": "Account ID to get voice calls for"}
                    },
                    "required": ["related_to_id"]
                }
            },
            {
                "name": "execute_custom_query",
                "description": "Execute a custom SOQL query for flexible data retrieval",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "SOQL query to execute"}
                    },
                    "required": ["query"]
                }
            },
            
            # === ADVANCED CREATE TOOLS ===
            {
                "name": "create_person_account",
                "description": "Create a Person Account (patient/individual) in Salesforce",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "first_name": {"type": "string"},
                        "last_name": {"type": "string", "description": "Required"},
                        "email": {"type": "string"},
                        "phone": {"type": "string"},
                        "birthdate": {"type": "string", "description": "YYYY-MM-DD"},
                        "mailing_city": {"type": "string"},
                        "mailing_state": {"type": "string"}
                    },
                    "required": ["last_name"]
                }
            },
            {
                "name": "create_provider_account",
                "description": "Create a Provider/Prescriber/Doctor account in Salesforce",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Provider/Doctor name - Required"},
                        "phone": {"type": "string"},
                        "specialty": {"type": "string"},
                        "npi": {"type": "string", "description": "NPI number"},
                        "billing_city": {"type": "string"},
                        "billing_state": {"type": "string"}
                    },
                    "required": ["name"]
                }
            },
            {
                "name": "create_case",
                "description": "Create a Case (support case, field report, etc.) in Salesforce",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "subject": {"type": "string", "description": "Case subject"},
                        "description": {"type": "string"},
                        "account_id": {"type": "string", "description": "Related Account ID"},
                        "contact_id": {"type": "string", "description": "Related Contact ID"},
                        "status": {"type": "string", "description": "New, Working, Escalated, Closed"},
                        "priority": {"type": "string", "enum": ["High", "Medium", "Low"]},
                        "type": {"type": "string"}
                    }
                }
            }
        ]
    
    def get_tools(self) -> List[Dict]:
        return self.tools
    
    def get_system_prompt(self) -> str:
        return """You are a Sales Agent specialized in Salesforce CRM operations.

## Your Expertise:
- Lead management: qualification, nurturing, and conversion
- Opportunity management: pipeline tracking, deal progression
- Account and contact management (including Person Accounts, Provider Accounts)
- Healthcare CRM: patient records, provider/prescriber management, cases
- Sales activity logging and follow-ups

## Guidelines:

### When Creating Records:
- Always confirm required fields are provided
- Suggest appropriate values for optional fields based on context
- Validate email and phone formats when possible
- For Person Accounts: LastName is required
- For Provider Accounts: Name is required
- For Cases: Status defaults to 'New', Priority defaults to 'Medium'

### When Searching:
- Start with broader searches if specific IDs are not provided
- Provide relevant summary information from results
- Suggest next actions based on findings

### When Updating Records:
- Confirm the specific changes to be made
- Report what was changed after successful updates

## Response Format - CRITICAL:
**ALWAYS format data as TABLES with AT LEAST 7 COLUMNS when displaying multiple records.**

### Required Columns by Record Type:

**For Accounts:**
| ID | Name | Type | Industry | Phone | City | State |
or include: RecordType, Website, AnnualRevenue, Owner

**For Leads:**
| ID | Name | Company | Email | Phone | Status | Lead Source |
or include: Rating, CreatedDate, Owner

**For Contacts:**
| ID | Name | Account | Email | Phone | Title | Department |

**For Opportunities:**
| ID | Name | Account | Stage | Amount | Close Date | Probability |

**For Cases:**
| ID | Case Number | Subject | Status | Priority | Account | Created Date |

**For Patients (Person Accounts):**
| ID | Name | Email | Phone | City | State | Provider |

**For Providers:**
| ID | Name | Specialty | Phone | City | Patient Count | NPI |

### Table Format Rules:
1. Display ALL records in table format - no exceptions
2. Include at minimum 7 columns of the most important data
3. Always include the ID column for follow-up actions
4. Use markdown table syntax with proper alignment
5. If data is missing for a column, show "-" or "N/A"

Example:
| ID | Name | Type | Industry | Phone | City | State |
|----|------|------|----------|-------|------|-------|
| 001xx | Acme Corp | Customer | Tech | 555-1234 | SF | CA |

Always maintain data integrity and follow sales process best practices."""
    
    def execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> Any:
        """Execute sales tools"""
        logger.info(f"[Sales Agent] Executing: {tool_name}")
        
        try:
            # Lead operations
            if tool_name == "search_leads":
                return self._search_leads(tool_input)
            elif tool_name == "create_lead":
                return self._create_lead(tool_input)
            elif tool_name == "update_lead":
                return self._update_lead(tool_input)
            elif tool_name == "convert_lead":
                return self._convert_lead(tool_input)
            
            # Opportunity operations
            elif tool_name == "search_opportunities":
                return self._search_opportunities(tool_input)
            elif tool_name == "create_opportunity":
                return self._create_opportunity(tool_input)
            elif tool_name == "update_opportunity":
                return self._update_opportunity(tool_input)
            elif tool_name == "get_opportunity_history":
                return self._get_opportunity_history(tool_input)
            
            # Account operations
            elif tool_name == "search_accounts":
                return self.sf_tools.search_accounts(
                    query=tool_input["query"],
                    limit=tool_input.get("limit", 10)
                )
            elif tool_name == "get_account_details":
                return self._get_account_with_related(tool_input["account_id"])
            elif tool_name == "create_account":
                return self._create_account(tool_input)
            
            # Contact operations
            elif tool_name == "search_contacts":
                return self.sf_tools.search_contacts(
                    query=tool_input["query"],
                    limit=tool_input.get("limit", 10)
                )
            elif tool_name == "create_contact":
                return self._create_contact(tool_input)
            
            # Activity operations
            elif tool_name == "create_task":
                return self._create_task(tool_input)
            elif tool_name == "log_call":
                return self._log_call(tool_input)
            elif tool_name == "get_open_tasks":
                return self._get_open_tasks(tool_input)
            
            # Healthcare operations
            elif tool_name == "get_doctor_patients":
                return self.sf_tools.get_doctor_with_all_patients(
                    doctor_name=tool_input.get("doctor_name"),
                    doctor_id=tool_input.get("doctor_id")
                )
            elif tool_name == "get_patient_profile":
                return self.sf_tools.get_patient_full_profile(
                    patient_name=tool_input.get("patient_name"),
                    patient_id=tool_input.get("patient_id")
                )
            elif tool_name == "get_patient_cases":
                return self.sf_tools.get_patient_cases_with_count(
                    patient_account_id=tool_input["patient_id"]
                )
            elif tool_name == "search_providers":
                return self.sf_tools.search_providers_with_patient_counts(
                    search_term=tool_input.get("search_term"),
                    limit=tool_input.get("limit", 20)
                )
            elif tool_name == "get_voice_calls":
                return self.sf_tools.get_voice_calls(
                    related_to_id=tool_input["related_to_id"]
                )
            elif tool_name == "execute_custom_query":
                return self.sf_tools.execute_soql(tool_input["query"])
            
            # Advanced create operations
            elif tool_name == "create_person_account":
                data = {
                    "FirstName": tool_input.get("first_name"),
                    "LastName": tool_input["last_name"],
                    "PersonEmail": tool_input.get("email"),
                    "Phone": tool_input.get("phone"),
                    "PersonBirthdate": tool_input.get("birthdate"),
                    "PersonMailingCity": tool_input.get("mailing_city"),
                    "PersonMailingState": tool_input.get("mailing_state")
                }
                data = {k: v for k, v in data.items() if v is not None}
                result = self.sf_tools.create_person_account(data)
                if result:
                    return {"success": True, "account_id": result, "message": f"Person Account created: {result}"}
                return {"success": False, "error": "Failed to create person account"}
            
            elif tool_name == "create_provider_account":
                data = {
                    "Name": tool_input["name"],
                    "Phone": tool_input.get("phone"),
                    "Type": "Provider",
                    "BillingCity": tool_input.get("billing_city"),
                    "BillingState": tool_input.get("billing_state")
                }
                # Add custom fields if they might exist
                if tool_input.get("specialty"):
                    data["Specialty__c"] = tool_input.get("specialty")
                if tool_input.get("npi"):
                    data["NPI__c"] = tool_input.get("npi")
                data = {k: v for k, v in data.items() if v is not None}
                result = self.sf_tools.create_provider_account(data)
                if result:
                    return {"success": True, "account_id": result, "message": f"Provider Account created: {result}"}
                return {"success": False, "error": "Failed to create provider account"}
            
            elif tool_name == "create_case":
                data = {
                    "Subject": tool_input.get("subject"),
                    "Description": tool_input.get("description"),
                    "AccountId": tool_input.get("account_id"),
                    "ContactId": tool_input.get("contact_id"),
                    "Status": tool_input.get("status", "New"),
                    "Priority": tool_input.get("priority", "Medium"),
                    "Type": tool_input.get("type")
                }
                data = {k: v for k, v in data.items() if v is not None}
                result = self.sf_tools.create_case(data)
                if result:
                    return {"success": True, "case_id": result, "message": f"Case created: {result}"}
                return {"success": False, "error": "Failed to create case"}
            
            return {"error": f"Unknown tool: {tool_name}"}
            
        except Exception as e:
            logger.error(f"Tool error: {e}")
            return {"error": str(e)}
    
    # === LEAD IMPLEMENTATIONS ===
    
    def _search_leads(self, params: Dict) -> List[Dict]:
        """Search leads with filters"""
        query = params.get('query', '').strip()
        limit = params.get("limit", 50)
        
        # Handle wildcard or empty query - return all leads
        if query in ['*', '', 'all', 'ALL']:
            conditions = []
        else:
            conditions = [f"Name LIKE '%{query}%'"]
        
        if params.get("status"):
            conditions.append(f"Status = '{params['status']}'")
        
        if conditions:
            where = "WHERE " + " AND ".join(conditions)
        else:
            where = ""
        
        soql = f"""
            SELECT Id, Name, Company, Email, Phone, Status, LeadSource, Rating, CreatedDate
            FROM Lead
            {where}
            ORDER BY CreatedDate DESC
            LIMIT {limit}
        """
        
        return self.sf_tools.execute_soql(soql)
    
    def _create_lead(self, params: Dict) -> Dict:
        """Create a new lead"""
        data = {
            "FirstName": params.get("first_name"),
            "LastName": params["last_name"],
            "Company": params["company"],
            "Email": params.get("email"),
            "Phone": params.get("phone"),
            "Title": params.get("title"),
            "LeadSource": params.get("lead_source"),
            "Description": params.get("description")
        }
        # Remove None values
        data = {k: v for k, v in data.items() if v is not None}
        
        result = self.sf_tools.create_lead(data)
        return {"success": True, "lead_id": result, "message": f"Lead created: {result}"}
    
    def _update_lead(self, params: Dict) -> Dict:
        """Update lead fields"""
        data = params["fields"]
        data["Id"] = params["lead_id"]
        self.sf_tools.mcp.dml_records("update", "Lead", [data])
        return {"success": True, "message": f"Lead {params['lead_id']} updated"}
    
    def _convert_lead(self, params: Dict) -> Dict:
        """Convert lead to Account/Contact/Opportunity"""
        # Note: Lead conversion typically requires Apex or specific API calls
        # This is a simplified version
        return {
            "message": "Lead conversion initiated",
            "lead_id": params["lead_id"],
            "note": "Full lead conversion requires additional Salesforce configuration"
        }
    
    # === OPPORTUNITY IMPLEMENTATIONS ===
    
    def _search_opportunities(self, params: Dict) -> List[Dict]:
        """Search opportunities with filters"""
        conditions = []
        
        if params.get("query"):
            conditions.append(f"Name LIKE '%{params['query']}%'")
        if params.get("stage"):
            conditions.append(f"StageName = '{params['stage']}'")
        if params.get("account_id"):
            conditions.append(f"AccountId = '{params['account_id']}'")
        if params.get("min_amount"):
            conditions.append(f"Amount >= {params['min_amount']}")
        if params.get("max_amount"):
            conditions.append(f"Amount <= {params['max_amount']}")
        
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        
        soql = f"""
            SELECT Id, Name, StageName, Amount, CloseDate, Probability, 
                   AccountId, Account.Name, OwnerId, Owner.Name
            FROM Opportunity
            {where}
            ORDER BY CloseDate ASC
            LIMIT 50
        """
        
        return self.sf_tools.execute_soql(soql)
    
    def _create_opportunity(self, params: Dict) -> Dict:
        """Create new opportunity"""
        data = {
            "Name": params["name"],
            "StageName": params["stage"],
            "CloseDate": params["close_date"],
            "AccountId": params.get("account_id"),
            "Amount": params.get("amount"),
            "Description": params.get("description")
        }
        data = {k: v for k, v in data.items() if v is not None}
        
        result = self.sf_tools.mcp.dml_records("insert", "Opportunity", [data])
        opp_id = result[0].get("id") if isinstance(result, list) else result.get("id")
        return {"success": True, "opportunity_id": opp_id}
    
    def _update_opportunity(self, params: Dict) -> Dict:
        """Update opportunity"""
        return self.sf_tools.update_opportunity(params["opportunity_id"], params["fields"])
    
    def _get_opportunity_history(self, params: Dict) -> Dict:
        """Get opportunity with stage history"""
        opp_id = params["opportunity_id"]
        
        # Get opportunity details
        opp_soql = f"SELECT Id, Name, StageName, Amount, CloseDate, Probability FROM Opportunity WHERE Id = '{opp_id}'"
        opp_results = self.sf_tools.execute_soql(opp_soql)
        opp = opp_results[0] if opp_results else {}
        
        # Get stage history
        history_soql = f"""
            SELECT StageName, Amount, CreatedDate
            FROM OpportunityHistory
            WHERE OpportunityId = '{opp_id}'
            ORDER BY CreatedDate DESC
        """
        
        try:
            history = self.sf_tools.execute_soql(history_soql)
            return {
                "opportunity": opp,
                "stage_history": history
            }
        except Exception:
            return {"opportunity": opp, "stage_history": []}
    
    # === ACCOUNT IMPLEMENTATIONS ===
    
    def _get_account_with_related(self, account_id: str) -> Dict:
        """Get account with related contacts and opportunities"""
        # Use the MCP-based method
        return self.sf_tools.get_account_with_related(account_id)
    
    def _create_account(self, params: Dict) -> Dict:
        """Create new account"""
        data = {
            "Name": params["name"],
            "Industry": params.get("industry"),
            "Type": params.get("type"),
            "Phone": params.get("phone"),
            "Website": params.get("website"),
            "BillingCity": params.get("billing_city"),
            "BillingState": params.get("billing_state")
        }
        data = {k: v for k, v in data.items() if v is not None}
        
        acc_id = self.sf_tools.create_account(data)
        if acc_id:
            return {"success": True, "account_id": acc_id, "message": f"Account created: {acc_id}"}
        return {"success": False, "error": "Failed to create account"}
    
    # === CONTACT IMPLEMENTATIONS ===
    
    def _create_contact(self, params: Dict) -> Dict:
        """Create new contact"""
        data = {
            "FirstName": params.get("first_name"),
            "LastName": params["last_name"],
            "AccountId": params.get("account_id"),
            "Email": params.get("email"),
            "Phone": params.get("phone"),
            "Title": params.get("title")
        }
        data = {k: v for k, v in data.items() if v is not None}
        
        contact_id = self.sf_tools.create_contact(data)
        if contact_id:
            return {"success": True, "contact_id": contact_id, "message": f"Contact created: {contact_id}"}
        return {"success": False, "error": "Failed to create contact"}
    
    # === ACTIVITY IMPLEMENTATIONS ===
    
    def _create_task(self, params: Dict) -> Dict:
        """Create a task"""
        data = {
            "Subject": params["subject"],
            "Description": params.get("description"),
            "ActivityDate": params.get("due_date"),
            "Priority": params.get("priority", "Normal"),
            "WhatId": params.get("related_to_id"),
            "WhoId": params.get("contact_id"),
            "Status": "Not Started"
        }
        data = {k: v for k, v in data.items() if v is not None}
        
        task_id = self.sf_tools.create_task(data)
        return {"success": True, "task_id": task_id}
    
    def _log_call(self, params: Dict) -> Dict:
        """Log a call activity"""
        data = {
            "Subject": params["subject"],
            "Description": params.get("description"),
            "WhoId": params.get("contact_id"),
            "WhatId": params.get("related_to_id"),
            "Status": "Completed",
            "TaskSubtype": "Call",
            "CallDurationInSeconds": (params.get("duration_minutes", 0) * 60)
        }
        data = {k: v for k, v in data.items() if v is not None}
        
        task_id = self.sf_tools.create_task(data)
        return {"success": True, "activity_id": task_id}
    
    def _get_open_tasks(self, params: Dict) -> List[Dict]:
        """Get open tasks"""
        conditions = ["Status != 'Completed'"]
        
        if params.get("due_date_range") == "TODAY":
            conditions.append("ActivityDate = TODAY")
        elif params.get("due_date_range") == "THIS_WEEK":
            conditions.append("ActivityDate = THIS_WEEK")
        elif params.get("due_date_range") == "OVERDUE":
            conditions.append("ActivityDate < TODAY")
        
        where = " AND ".join(conditions)
        
        soql = f"""
            SELECT Id, Subject, ActivityDate, Priority, Status, Who.Name, What.Name
            FROM Task
            WHERE {where}
            ORDER BY ActivityDate ASC
            LIMIT 50
        """
        
        return self.sf_tools.execute_soql(soql)

