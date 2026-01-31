"""Automation Agent - Specialized for workflow automation"""

from typing import Dict, List, Any
from loguru import logger
from datetime import datetime, timedelta
from agents.base_agent import BaseAgent
from tools.salesforce_tools import SalesforceTools


class AutomationAgent(BaseAgent):
    """
    Specialized agent for workflow automation.
    
    Handles:
    - Bulk operations (create, update, delete)
    - Scheduled tasks and follow-ups
    - Email automation
    - Data cleanup and maintenance
    - Workflow triggers
    """
    
    def __init__(self, sf_tools: SalesforceTools = None):
        super().__init__(
            name="Automation Agent",
            description="Handles bulk operations, scheduled tasks, email automation, and workflow triggers",
            temperature=0.3  # Lower temperature for precise operations
        )
        
        self.sf_tools = sf_tools or SalesforceTools()
        self._build_tools()
    
    def _build_tools(self):
        """Define automation tools"""
        self.tools = [
            # === BULK OPERATIONS ===
            {
                "name": "bulk_create_records",
                "description": "Create multiple records in Salesforce at once",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "object_type": {
                            "type": "string",
                            "enum": ["Lead", "Contact", "Account", "Opportunity", "Task"],
                            "description": "Salesforce object type"
                        },
                        "records": {
                            "type": "array",
                            "items": {"type": "object"},
                            "description": "Array of record data to create"
                        }
                    },
                    "required": ["object_type", "records"]
                }
            },
            {
                "name": "bulk_update_records",
                "description": "Update multiple records at once",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "object_type": {"type": "string"},
                        "updates": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "id": {"type": "string"},
                                    "fields": {"type": "object"}
                                }
                            },
                            "description": "Array of {id, fields} objects"
                        }
                    },
                    "required": ["object_type", "updates"]
                }
            },
            {
                "name": "bulk_delete_records",
                "description": "Delete multiple records (use with caution)",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "object_type": {"type": "string"},
                        "record_ids": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Array of record IDs to delete"
                        },
                        "confirm": {
                            "type": "boolean",
                            "description": "Must be true to confirm deletion"
                        }
                    },
                    "required": ["object_type", "record_ids", "confirm"]
                }
            },
            
            # === TASK AUTOMATION ===
            {
                "name": "schedule_follow_ups",
                "description": "Create follow-up tasks for multiple records",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "record_ids": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Account, Contact, or Lead IDs"
                        },
                        "subject": {"type": "string"},
                        "description": {"type": "string"},
                        "days_from_now": {"type": "integer", "description": "Due date offset"},
                        "priority": {"type": "string", "enum": ["High", "Normal", "Low"]}
                    },
                    "required": ["record_ids", "subject", "days_from_now"]
                }
            },
            {
                "name": "auto_assign_leads",
                "description": "Automatically assign leads based on criteria",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "criteria": {
                            "type": "object",
                            "properties": {
                                "source": {"type": "string"},
                                "state": {"type": "string"},
                                "industry": {"type": "string"}
                            },
                            "description": "Lead matching criteria"
                        },
                        "owner_id": {"type": "string", "description": "User ID to assign leads to"},
                        "limit": {"type": "integer", "description": "Max leads to process"}
                    },
                    "required": ["criteria", "owner_id"]
                }
            },
            {
                "name": "close_stale_opportunities",
                "description": "Mark old opportunities as Closed Lost",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "days_since_activity": {
                            "type": "integer",
                            "description": "Close if no activity for this many days"
                        },
                        "stages_to_check": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Only check these stages"
                        },
                        "dry_run": {
                            "type": "boolean",
                            "description": "If true, only report what would be closed"
                        }
                    },
                    "required": ["days_since_activity"]
                }
            },
            
            # === DATA CLEANUP ===
            {
                "name": "find_duplicates",
                "description": "Find potential duplicate records",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "object_type": {
                            "type": "string",
                            "enum": ["Lead", "Contact", "Account"]
                        },
                        "match_fields": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Fields to check for duplicates (e.g., Email, Name)"
                        }
                    },
                    "required": ["object_type", "match_fields"]
                }
            },
            {
                "name": "update_missing_fields",
                "description": "Find and optionally update records with missing required fields",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "object_type": {"type": "string"},
                        "required_fields": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "default_values": {
                            "type": "object",
                            "description": "Default values to set for missing fields"
                        },
                        "dry_run": {"type": "boolean"}
                    },
                    "required": ["object_type", "required_fields"]
                }
            },
            
            # === REPORTING AUTOMATION ===
            {
                "name": "generate_daily_summary",
                "description": "Generate a daily activity summary",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "include_sections": {
                            "type": "array",
                            "items": {
                                "type": "string",
                                "enum": ["new_leads", "closed_deals", "overdue_tasks", "pipeline_changes"]
                            }
                        }
                    }
                }
            },
            
            # === WORKFLOW TRIGGERS ===
            {
                "name": "trigger_mass_email",
                "description": "Send email to multiple contacts/leads (using Salesforce templates)",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "recipient_ids": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Contact or Lead IDs"
                        },
                        "template_name": {"type": "string"},
                        "subject_override": {"type": "string"}
                    },
                    "required": ["recipient_ids", "template_name"]
                }
            },
            {
                "name": "create_campaign_members",
                "description": "Add contacts/leads to a campaign",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "campaign_id": {"type": "string"},
                        "member_ids": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "status": {"type": "string", "description": "Campaign member status"}
                    },
                    "required": ["campaign_id", "member_ids"]
                }
            }
        ]
    
    def get_tools(self) -> List[Dict]:
        return self.tools
    
    def get_system_prompt(self) -> str:
        return """You are an Automation Agent specialized in bulk operations and workflow automation.

## Your Expertise:
- Bulk data operations (create, update, delete)
- Task and follow-up scheduling
- Lead assignment automation
- Data quality and cleanup
- Campaign management

## Safety Guidelines:

### For Destructive Operations:
- ALWAYS confirm before bulk deletes
- Recommend dry_run first for cleanup operations
- Report exactly what will be affected before making changes
- Keep track of what was modified for potential rollback

### For Bulk Operations:
- Process in batches when dealing with large datasets
- Report progress and any failures
- Validate data before submitting

### Best Practices:
- Suggest automation opportunities when repetitive patterns are detected
- Recommend data quality improvements
- Alert on potential issues (duplicates, missing data)

## Response Format:
- Clearly state what action will be taken
- Report numbers: records affected, successes, failures
- Provide actionable next steps
- Warn about any potential issues

Always prioritize data integrity and provide clear audit trails."""
    
    def execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> Any:
        """Execute automation tools"""
        logger.info(f"[Automation Agent] Executing: {tool_name}")
        
        try:
            # Bulk operations
            if tool_name == "bulk_create_records":
                return self._bulk_create(tool_input)
            elif tool_name == "bulk_update_records":
                return self._bulk_update(tool_input)
            elif tool_name == "bulk_delete_records":
                return self._bulk_delete(tool_input)
            
            # Task automation
            elif tool_name == "schedule_follow_ups":
                return self._schedule_follow_ups(tool_input)
            elif tool_name == "auto_assign_leads":
                return self._auto_assign_leads(tool_input)
            elif tool_name == "close_stale_opportunities":
                return self._close_stale_opportunities(tool_input)
            
            # Data cleanup
            elif tool_name == "find_duplicates":
                return self._find_duplicates(tool_input)
            elif tool_name == "update_missing_fields":
                return self._update_missing_fields(tool_input)
            
            # Reporting
            elif tool_name == "generate_daily_summary":
                return self._generate_daily_summary(tool_input)
            
            # Workflow triggers
            elif tool_name == "trigger_mass_email":
                return self._trigger_mass_email(tool_input)
            elif tool_name == "create_campaign_members":
                return self._create_campaign_members(tool_input)
            
            return {"error": f"Unknown tool: {tool_name}"}
            
        except Exception as e:
            logger.error(f"Automation tool error: {e}")
            return {"error": str(e)}
    
    # === BULK OPERATIONS ===
    
    def _bulk_create(self, params: Dict) -> Dict:
        """Bulk create records"""
        object_type = params["object_type"]
        records = params["records"]
        
        results = {
            "success": [],
            "failed": [],
            "total": len(records)
        }
        
        for record in records:
            try:
                sf_object = getattr(self.sf_tools.sf, object_type)
                result = sf_object.create(record)
                results["success"].append({
                    "id": result["id"],
                    "data": record
                })
            except Exception as e:
                results["failed"].append({
                    "data": record,
                    "error": str(e)
                })
        
        return {
            "object_type": object_type,
            "created": len(results["success"]),
            "failed": len(results["failed"]),
            "success_ids": [r["id"] for r in results["success"]],
            "errors": results["failed"][:5]  # Limit error details
        }
    
    def _bulk_update(self, params: Dict) -> Dict:
        """Bulk update records"""
        object_type = params["object_type"]
        updates = params["updates"]
        
        results = {"success": 0, "failed": []}
        
        for update in updates:
            try:
                sf_object = getattr(self.sf_tools.sf, object_type)
                sf_object.update(update["id"], update["fields"])
                results["success"] += 1
            except Exception as e:
                results["failed"].append({
                    "id": update["id"],
                    "error": str(e)
                })
        
        return {
            "object_type": object_type,
            "updated": results["success"],
            "failed": len(results["failed"]),
            "errors": results["failed"][:5]
        }
    
    def _bulk_delete(self, params: Dict) -> Dict:
        """Bulk delete records"""
        if not params.get("confirm"):
            return {
                "error": "Deletion not confirmed",
                "message": "Set confirm=true to proceed with deletion",
                "records_to_delete": len(params["record_ids"])
            }
        
        object_type = params["object_type"]
        record_ids = params["record_ids"]
        
        results = {"success": 0, "failed": []}
        
        for record_id in record_ids:
            try:
                sf_object = getattr(self.sf_tools.sf, object_type)
                sf_object.delete(record_id)
                results["success"] += 1
            except Exception as e:
                results["failed"].append({
                    "id": record_id,
                    "error": str(e)
                })
        
        return {
            "object_type": object_type,
            "deleted": results["success"],
            "failed": len(results["failed"]),
            "errors": results["failed"][:5]
        }
    
    # === TASK AUTOMATION ===
    
    def _schedule_follow_ups(self, params: Dict) -> Dict:
        """Schedule follow-up tasks for multiple records"""
        record_ids = params["record_ids"]
        due_date = (datetime.now() + timedelta(days=params["days_from_now"])).strftime("%Y-%m-%d")
        
        results = {"success": 0, "failed": []}
        
        for record_id in record_ids:
            try:
                task_data = {
                    "Subject": params["subject"],
                    "Description": params.get("description"),
                    "ActivityDate": due_date,
                    "Priority": params.get("priority", "Normal"),
                    "Status": "Not Started"
                }
                
                # Determine if WhoId (Contact/Lead) or WhatId (Account/Opp)
                if record_id.startswith("003") or record_id.startswith("00Q"):  # Contact or Lead
                    task_data["WhoId"] = record_id
                else:
                    task_data["WhatId"] = record_id
                
                task_data = {k: v for k, v in task_data.items() if v is not None}
                self.sf_tools.sf.Task.create(task_data)
                results["success"] += 1
                
            except Exception as e:
                results["failed"].append({
                    "record_id": record_id,
                    "error": str(e)
                })
        
        return {
            "tasks_created": results["success"],
            "failed": len(results["failed"]),
            "due_date": due_date,
            "errors": results["failed"][:5]
        }
    
    def _auto_assign_leads(self, params: Dict) -> Dict:
        """Auto-assign leads based on criteria"""
        criteria = params["criteria"]
        owner_id = params["owner_id"]
        limit = params.get("limit", 100)
        
        # Build SOQL conditions
        conditions = ["OwnerId != :owner_id"]  # Exclude already assigned
        
        if criteria.get("source"):
            conditions.append(f"LeadSource = '{criteria['source']}'")
        if criteria.get("state"):
            conditions.append(f"State = '{criteria['state']}'")
        if criteria.get("industry"):
            conditions.append(f"Industry = '{criteria['industry']}'")
        
        where = " AND ".join(conditions)
        
        soql = f"""
            SELECT Id, Name, Company
            FROM Lead
            WHERE {where} AND IsConverted = false
            LIMIT {limit}
        """
        
        # Replace parameter
        soql = soql.replace(":owner_id", f"'{owner_id}'")
        
        leads = self.sf_tools.sf.query(soql).get("records", [])
        
        # Update leads
        assigned = 0
        for lead in leads:
            try:
                self.sf_tools.sf.Lead.update(lead["Id"], {"OwnerId": owner_id})
                assigned += 1
            except Exception as e:
                logger.error(f"Failed to assign lead {lead['Id']}: {e}")
        
        return {
            "leads_found": len(leads),
            "leads_assigned": assigned,
            "owner_id": owner_id,
            "criteria": criteria
        }
    
    def _close_stale_opportunities(self, params: Dict) -> Dict:
        """Close stale opportunities"""
        days = params["days_since_activity"]
        stages = params.get("stages_to_check", [])
        dry_run = params.get("dry_run", True)
        
        stage_filter = "AND StageName IN ('" + "', '".join(stages) + "')" if stages else ""
        
        soql = f"""
            SELECT Id, Name, StageName, LastActivityDate, Amount
            FROM Opportunity
            WHERE IsClosed = false
            AND (LastActivityDate < LAST_N_DAYS:{days} OR LastActivityDate = null)
            {stage_filter}
            LIMIT 200
        """
        
        stale_opps = self.sf_tools.sf.query(soql).get("records", [])
        
        if dry_run:
            return {
                "dry_run": True,
                "opportunities_found": len(stale_opps),
                "total_value": sum(o.get("Amount", 0) or 0 for o in stale_opps),
                "sample": stale_opps[:10]
            }
        
        # Actually close them
        closed = 0
        for opp in stale_opps:
            try:
                self.sf_tools.sf.Opportunity.update(opp["Id"], {
                    "StageName": "Closed Lost",
                    "Description": f"Auto-closed: No activity for {days}+ days"
                })
                closed += 1
            except Exception as e:
                logger.error(f"Failed to close {opp['Id']}: {e}")
        
        return {
            "dry_run": False,
            "opportunities_closed": closed,
            "total_found": len(stale_opps)
        }
    
    # === DATA CLEANUP ===
    
    def _find_duplicates(self, params: Dict) -> Dict:
        """Find potential duplicate records"""
        object_type = params["object_type"]
        match_fields = params["match_fields"]
        
        # Build query to find duplicates based on specified fields
        field_list = ", ".join(match_fields)
        
        soql = f"""
            SELECT {field_list}, COUNT(Id) cnt
            FROM {object_type}
            GROUP BY {field_list}
            HAVING COUNT(Id) > 1
            LIMIT 100
        """
        
        try:
            results = self.sf_tools.sf.query(soql)
            duplicates = results.get("records", [])
            
            return {
                "object_type": object_type,
                "match_fields": match_fields,
                "duplicate_groups": len(duplicates),
                "samples": duplicates[:20]
            }
        except Exception as e:
            return {
                "error": str(e),
                "note": "Some field combinations may not be groupable"
            }
    
    def _update_missing_fields(self, params: Dict) -> Dict:
        """Find and update records with missing fields"""
        object_type = params["object_type"]
        required_fields = params["required_fields"]
        default_values = params.get("default_values", {})
        dry_run = params.get("dry_run", True)
        
        # Build condition to find records with null fields
        null_conditions = [f"{field} = null" for field in required_fields]
        where = " OR ".join(null_conditions)
        
        soql = f"""
            SELECT Id, {', '.join(required_fields)}
            FROM {object_type}
            WHERE {where}
            LIMIT 200
        """
        
        records = self.sf_tools.sf.query(soql).get("records", [])
        
        if dry_run:
            return {
                "dry_run": True,
                "records_with_missing_fields": len(records),
                "default_values": default_values,
                "sample": records[:10]
            }
        
        # Update records with default values
        updated = 0
        for record in records:
            try:
                update_data = {}
                for field in required_fields:
                    if record.get(field) is None and field in default_values:
                        update_data[field] = default_values[field]
                
                if update_data:
                    sf_object = getattr(self.sf_tools.sf, object_type)
                    sf_object.update(record["Id"], update_data)
                    updated += 1
                    
            except Exception as e:
                logger.error(f"Failed to update {record['Id']}: {e}")
        
        return {
            "dry_run": False,
            "records_updated": updated,
            "total_found": len(records)
        }
    
    # === REPORTING ===
    
    def _generate_daily_summary(self, params: Dict) -> Dict:
        """Generate daily activity summary"""
        sections = params.get("include_sections", ["new_leads", "closed_deals", "overdue_tasks"])
        summary = {}
        
        if "new_leads" in sections:
            leads_soql = """
                SELECT COUNT(Id) count FROM Lead WHERE CreatedDate = TODAY
            """
            summary["new_leads"] = self.sf_tools.sf.query(leads_soql).get("records", [{}])[0].get("count", 0)
        
        if "closed_deals" in sections:
            deals_soql = """
                SELECT COUNT(Id) count, SUM(Amount) total
                FROM Opportunity WHERE IsWon = true AND CloseDate = TODAY
            """
            result = self.sf_tools.sf.query(deals_soql).get("records", [{}])[0]
            summary["closed_deals"] = {
                "count": result.get("count", 0),
                "revenue": result.get("total", 0)
            }
        
        if "overdue_tasks" in sections:
            tasks_soql = """
                SELECT COUNT(Id) count FROM Task
                WHERE Status != 'Completed' AND ActivityDate < TODAY
            """
            summary["overdue_tasks"] = self.sf_tools.sf.query(tasks_soql).get("records", [{}])[0].get("count", 0)
        
        if "pipeline_changes" in sections:
            # This would require more complex tracking
            summary["pipeline_changes"] = "Requires opportunity history tracking"
        
        return {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "summary": summary
        }
    
    # === WORKFLOW TRIGGERS ===
    
    def _trigger_mass_email(self, params: Dict) -> Dict:
        """Trigger mass email (requires Salesforce email template setup)"""
        # Note: Actual implementation depends on Salesforce email template configuration
        return {
            "message": "Mass email functionality requires Salesforce email template configuration",
            "recipients": len(params["recipient_ids"]),
            "template": params["template_name"],
            "note": "Use Salesforce Marketing Cloud or Pardot for advanced email automation"
        }
    
    def _create_campaign_members(self, params: Dict) -> Dict:
        """Add members to a campaign"""
        campaign_id = params["campaign_id"]
        member_ids = params["member_ids"]
        status = params.get("status", "Sent")
        
        results = {"success": 0, "failed": []}
        
        for member_id in member_ids:
            try:
                # Determine if Lead or Contact
                if member_id.startswith("00Q"):  # Lead
                    data = {"CampaignId": campaign_id, "LeadId": member_id, "Status": status}
                else:  # Contact
                    data = {"CampaignId": campaign_id, "ContactId": member_id, "Status": status}
                
                self.sf_tools.sf.CampaignMember.create(data)
                results["success"] += 1
                
            except Exception as e:
                results["failed"].append({
                    "member_id": member_id,
                    "error": str(e)
                })
        
        return {
            "campaign_id": campaign_id,
            "members_added": results["success"],
            "failed": len(results["failed"]),
            "errors": results["failed"][:5]
        }

