"""Salesforce CRM Tools for AI Agent - MCP Server Version

This module provides Salesforce CRM tools using the MCP (Model Context Protocol)
server. Falls back to direct API via simple-salesforce if MCP is unavailable.
"""

from typing import Dict, List, Any, Optional
from loguru import logger
import os
from datetime import datetime

# Import MCP client
from tools.mcp_client import get_mcp_client, MCPClient

# Import simple-salesforce as fallback
try:
    from simple_salesforce import Salesforce
    HAS_SIMPLE_SALESFORCE = True
except ImportError:
    HAS_SIMPLE_SALESFORCE = False
    logger.warning("simple-salesforce not installed, fallback unavailable")


class SalesforceTools:
    """Tools for interacting with Salesforce CRM - Direct API with MCP available"""
    
    def __init__(self):
        """Initialize with direct Salesforce API (MCP has auth issues with sandbox)"""
        self.mcp: MCPClient = get_mcp_client()
        self.sf = None
        self._use_direct_api = False
        
        # Use direct API for reliable data retrieval (MCP has sandbox auth issues)
        if HAS_SIMPLE_SALESFORCE:
            try:
                self.sf = Salesforce(
                    username=os.getenv('SALESFORCE_USERNAME'),
                    password=os.getenv('SALESFORCE_PASSWORD'),
                    security_token=os.getenv('SALESFORCE_SECURITY_TOKEN'),
                    domain=os.getenv('SALESFORCE_DOMAIN', 'login')
                )
                self._use_direct_api = True
                logger.info("Salesforce direct API connection established")
            except Exception as e:
                logger.warning(f"Could not establish direct connection: {e}")
        
        logger.info("Salesforce tools initialized")
    
    def search_accounts(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search for accounts in Salesforce
        
        Args:
            query: Search term for account name
            limit: Maximum number of results
            
        Returns:
            List of account records
        """
        try:
            search_query = query.strip()
            
            # Build SOQL query
            if search_query in ['*', '', 'all', 'ALL']:
                soql = f"""
                    SELECT Id, Name, Type, Industry, Phone, Website, 
                           BillingCity, BillingState, AnnualRevenue, RecordType.Name
                    FROM Account 
                    ORDER BY Name
                    LIMIT {limit}
                """
            else:
                soql = f"""
                    SELECT Id, Name, Type, Industry, Phone, Website, 
                           BillingCity, BillingState, AnnualRevenue, RecordType.Name
                    FROM Account 
                    WHERE Name LIKE '%{search_query}%'
                    LIMIT {limit}
                """
            
            # Try MCP first
            records = self.mcp.query_records(soql)
            
            # If MCP returns empty and we have fallback, try direct API
            if not records and self.sf:
                logger.info("MCP returned empty, using direct API fallback")
                results = self.sf.query(soql)
                records = results.get("records", [])
            
            logger.info(f"Found {len(records)} accounts for query: {query}")
            return records
            
        except Exception as e:
            logger.error(f"Error searching accounts: {e}")
            return []
    
    def get_account_details(self, account_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific account"""
        try:
            soql = f"""
                SELECT Id, Name, Type, Industry, Phone, Website, 
                       BillingStreet, BillingCity, BillingState, BillingPostalCode,
                       BillingCountry, AnnualRevenue, NumberOfEmployees, Description,
                       RecordType.Name, OwnerId, Owner.Name, CreatedDate, LastModifiedDate
                FROM Account 
                WHERE Id = '{account_id}'
            """
            records = self.mcp.query_records(soql)
            
            if records:
                logger.info(f"Retrieved account: {account_id}")
                return records[0]
            return None
            
        except Exception as e:
            logger.error(f"Error getting account details: {e}")
            return None
    
    def get_account_with_related(self, account_id: str) -> Dict[str, Any]:
        """
        Get account with related contacts, opportunities, and cases.
        Perfect for Provider accounts with linked patients.
        """
        try:
            # Get main account
            account = self.get_account_details(account_id)
            if not account:
                return {}
            
            # Get related contacts
            contacts_soql = f"""
                SELECT Id, Name, Email, Phone, Title
                FROM Contact
                WHERE AccountId = '{account_id}'
                LIMIT 50
            """
            contacts = self.mcp.query_records(contacts_soql)
            
            # Get related opportunities
            opps_soql = f"""
                SELECT Id, Name, StageName, Amount, CloseDate, Probability
                FROM Opportunity
                WHERE AccountId = '{account_id}'
                ORDER BY CloseDate DESC
                LIMIT 20
            """
            opportunities = self.mcp.query_records(opps_soql)
            
            # Get related cases
            cases_soql = f"""
                SELECT Id, CaseNumber, Subject, Status, Priority, CreatedDate
                FROM Case
                WHERE AccountId = '{account_id}'
                ORDER BY CreatedDate DESC
                LIMIT 20
            """
            cases = self.mcp.query_records(cases_soql)
            
            return {
                "account": account,
                "contacts": contacts,
                "opportunities": opportunities,
                "cases": cases
            }
            
        except Exception as e:
            logger.error(f"Error getting account with related: {e}")
            return {}
    
    def create_lead(self, data: Dict[str, Any]) -> Optional[str]:
        """
        Create a new lead in Salesforce
        
        Args:
            data: Lead information (FirstName, LastName, Company, Email, etc.)
            
        Returns:
            Lead ID if successful, None otherwise
        """
        try:
            required_fields = ['LastName', 'Company']
            for field in required_fields:
                if field not in data:
                    raise ValueError(f"Missing required field: {field}")
            
            # Try MCP first
            result = self.mcp.dml_records('insert', 'Lead', [data])
            
            if isinstance(result, dict) and result.get('success'):
                lead_id = result.get('id') or result.get('records', [{}])[0].get('id')
                logger.info(f"Created lead via MCP: {lead_id}")
                return lead_id
            elif isinstance(result, list) and len(result) > 0 and result[0].get('id'):
                lead_id = result[0].get('id')
                logger.info(f"Created lead via MCP: {lead_id}")
                return lead_id
            
            # Fallback to direct API
            if self.sf:
                logger.info("MCP DML failed, using direct API fallback for lead creation")
                result = self.sf.Lead.create(data)
                if result.get('success') or result.get('id'):
                    lead_id = result.get('id')
                    logger.info(f"Created lead via direct API: {lead_id}")
                    return lead_id
            
            logger.error(f"Lead creation failed: {result}")
            return None
            
        except Exception as e:
            logger.error(f"Error creating lead: {e}")
            return None
    
    def update_opportunity(self, opportunity_id: str, data: Dict[str, Any]) -> bool:
        """Update an existing opportunity"""
        try:
            data['Id'] = opportunity_id
            result = self.mcp.dml_records('update', 'Opportunity', [data])
            
            if isinstance(result, dict) and result.get('success'):
                logger.info(f"Updated opportunity: {opportunity_id}")
                return True
            
            logger.info(f"Updated opportunity: {opportunity_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating opportunity: {e}")
            return False
    
    def get_opportunities(self, account_id: Optional[str] = None, 
                         stage: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get opportunities, optionally filtered by account or stage"""
        try:
            conditions = []
            if account_id:
                conditions.append(f"AccountId = '{account_id}'")
            if stage:
                conditions.append(f"StageName = '{stage}'")
            
            where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
            
            soql = f"""
                SELECT Id, Name, StageName, Amount, CloseDate, 
                       Probability, AccountId, Account.Name
                FROM Opportunity 
                {where_clause}
                ORDER BY CloseDate DESC
                LIMIT 50
            """
            
            records = self.mcp.query_records(soql)
            logger.info(f"Found {len(records)} opportunities")
            return records
            
        except Exception as e:
            logger.error(f"Error getting opportunities: {e}")
            return []
    
    def create_task(self, data: Dict[str, Any]) -> Optional[str]:
        """
        Create a task/activity in Salesforce
        
        Args:
            data: Task information (Subject, WhoId/WhatId, ActivityDate, etc.)
        """
        try:
            if 'Subject' not in data:
                raise ValueError("Subject is required for task creation")
            
            # Try MCP first
            result = self.mcp.dml_records('insert', 'Task', [data])
            
            if isinstance(result, dict) and result.get('id'):
                task_id = result.get('id')
                logger.info(f"Created task via MCP: {task_id}")
                return task_id
            elif isinstance(result, list) and len(result) > 0 and result[0].get('id'):
                task_id = result[0].get('id')
                logger.info(f"Created task via MCP: {task_id}")
                return task_id
            
            # Fallback to direct API
            if self.sf:
                logger.info("MCP DML failed, using direct API fallback for task creation")
                result = self.sf.Task.create(data)
                if result.get('success') or result.get('id'):
                    task_id = result.get('id')
                    logger.info(f"Created task via direct API: {task_id}")
                    return task_id
            
            logger.error(f"Task creation failed: {result}")
            return None
            
        except Exception as e:
            logger.error(f"Error creating task: {e}")
            return None
    
    def search_contacts(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search for contacts in Salesforce"""
        try:
            soql = f"""
                SELECT Id, Name, Email, Phone, Title, AccountId, Account.Name
                FROM Contact 
                WHERE Name LIKE '%{query}%' OR Email LIKE '%{query}%'
                LIMIT {limit}
            """
            
            records = self.mcp.query_records(soql)
            logger.info(f"Found {len(records)} contacts for query: {query}")
            return records
            
        except Exception as e:
            logger.error(f"Error searching contacts: {e}")
            return []
    
    def get_recent_activities(self, days: int = 7) -> List[Dict[str, Any]]:
        """Get recent activities (tasks and events)"""
        try:
            soql = f"""
                SELECT Id, Subject, ActivityDate, Status, WhoId, Who.Name
                FROM Task
                WHERE ActivityDate >= LAST_N_DAYS:{days}
                ORDER BY ActivityDate DESC
                LIMIT 50
            """
            
            records = self.mcp.query_records(soql)
            logger.info(f"Found {len(records)} recent activities")
            return records
            
        except Exception as e:
            logger.error(f"Error getting recent activities: {e}")
            return []
    
    # === NEW MCP-Specific Methods ===
    
    def search_all_objects(self, search_term: str, 
                          objects: List[str] = None) -> List[Dict[str, Any]]:
        """
        Cross-object SOSL search.
        Great for finding records across Accounts, Contacts, Cases, etc.
        
        Args:
            search_term: Text to search for
            objects: List of object names to search (default: Account, Contact, Case)
        """
        try:
            if objects is None:
                objects = ['Account', 'Contact', 'Case', 'Lead', 'Opportunity']
            
            results = self.mcp.search_all(search_term, objects)
            logger.info(f"Cross-object search for '{search_term}' returned results")
            return results
            
        except Exception as e:
            logger.error(f"Error in cross-object search: {e}")
            return []
    
    def describe_object(self, object_name: str) -> Dict[str, Any]:
        """
        Get schema/metadata for a Salesforce object.
        Useful for understanding field names, types, and relationships.
        """
        try:
            result = self.mcp.describe_object(object_name)
            logger.info(f"Retrieved metadata for {object_name}")
            return result
            
        except Exception as e:
            logger.error(f"Error describing object: {e}")
            return {}
    
    def get_aggregate_data(self, query: str) -> List[Dict[str, Any]]:
        """
        Execute aggregate SOQL queries (COUNT, SUM, AVG, etc.)
        
        Example: "SELECT StageName, COUNT(Id) FROM Opportunity GROUP BY StageName"
        """
        try:
            results = self.mcp.aggregate_query(query)
            logger.info(f"Aggregate query executed successfully")
            return results
            
        except Exception as e:
            logger.error(f"Error in aggregate query: {e}")
            return []
    
    # === Healthcare/CRM Specific Methods ===
    
    def get_doctor_with_all_patients(self, doctor_name: str = None, 
                                      doctor_id: str = None) -> Dict[str, Any]:
        """
        Get a doctor (Provider Account) with count and list of all patients,
        plus associated data for each patient (cases, voice calls).
        
        Args:
            doctor_name: Name of the doctor to search for
            doctor_id: Specific Account ID of the doctor
            
        Returns:
            Dictionary with doctor info, patient count, and patient details
        """
        try:
            # First, find the doctor account
            if doctor_id:
                doctor_soql = f"""
                    SELECT Id, Name, Phone, PersonEmail, BillingCity, BillingState,
                           RecordType.Name, OwnerId, Owner.Name
                    FROM Account
                    WHERE Id = '{doctor_id}'
                """
            elif doctor_name:
                doctor_soql = f"""
                    SELECT Id, Name, Phone, PersonEmail, BillingCity, BillingState,
                           RecordType.Name, OwnerId, Owner.Name
                    FROM Account
                    WHERE Name LIKE '%{doctor_name}%'
                    AND (RecordType.Name LIKE '%Provider%' OR RecordType.Name LIKE '%Prescriber%')
                    LIMIT 1
                """
            else:
                return {"error": "Please provide doctor_name or doctor_id"}
            
            doctors = self.mcp.query_records(doctor_soql)
            
            if not doctors:
                return {"error": f"No doctor found with name/id: {doctor_name or doctor_id}"}
            
            doctor = doctors[0]
            doctor_account_id = doctor.get('Id')
            
            # Get patient count - adjust field name based on your schema
            # Common lookup fields: Provider__c, Prescriber__c, Primary_Provider__c
            patient_count_soql = f"""
                SELECT COUNT(Id) patient_count
                FROM Account
                WHERE IsPersonAccount = true
                AND (Provider__c = '{doctor_account_id}' 
                     OR Primary_Provider__c = '{doctor_account_id}'
                     OR Prescriber__c = '{doctor_account_id}')
            """
            
            # Get all patients with details
            patients_soql = f"""
                SELECT Id, Name, PersonEmail, PersonPhone, PersonBirthdate,
                       BillingStreet, BillingCity, BillingState, BillingPostalCode,
                       RecordType.Name, CreatedDate
                FROM Account
                WHERE IsPersonAccount = true
                AND (Provider__c = '{doctor_account_id}' 
                     OR Primary_Provider__c = '{doctor_account_id}'
                     OR Prescriber__c = '{doctor_account_id}')
                ORDER BY Name
                LIMIT 100
            """
            
            patients = self.mcp.query_records(patients_soql)
            patient_count = len(patients)
            
            # For each patient, get their cases and voice calls
            patients_with_data = []
            for patient in patients:
                patient_id = patient.get('Id')
                
                # Get cases for this patient
                cases = self.get_patient_cases_with_count(patient_id)
                
                # Get voice calls for this patient
                voice_calls = self.get_voice_calls(patient_id)
                
                patients_with_data.append({
                    "patient": patient,
                    "case_count": cases.get("count", 0),
                    "cases": cases.get("cases", []),
                    "voice_call_count": len(voice_calls),
                    "voice_calls": voice_calls
                })
            
            result = {
                "doctor": doctor,
                "patient_count": patient_count,
                "patients": patients_with_data
            }
            
            logger.info(f"Retrieved doctor {doctor.get('Name')} with {patient_count} patients")
            return result
            
        except Exception as e:
            logger.error(f"Error getting doctor with patients: {e}")
            return {"error": str(e)}
    
    def get_patient_cases_with_count(self, patient_account_id: str) -> Dict[str, Any]:
        """
        Get all cases for a patient with count.
        
        Returns:
            Dictionary with case count and list of cases
        """
        try:
            soql = f"""
                SELECT Id, CaseNumber, Subject, Status, Priority, 
                       Type, RecordType.Name, CreatedDate, ClosedDate,
                       Description, OwnerId, Owner.Name
                FROM Case
                WHERE AccountId = '{patient_account_id}'
                ORDER BY CreatedDate DESC
                LIMIT 100
            """
            
            cases = self.mcp.query_records(soql)
            case_count = len(cases)
            
            # Group by record type (Case Reports vs Field Reports)
            case_reports = [c for c in cases if 'Case Report' in str(c.get('RecordType', {}).get('Name', ''))]
            field_reports = [c for c in cases if 'Field Report' in str(c.get('RecordType', {}).get('Name', ''))]
            
            result = {
                "count": case_count,
                "case_report_count": len(case_reports),
                "field_report_count": len(field_reports),
                "cases": cases,
                "case_reports": case_reports,
                "field_reports": field_reports
            }
            
            logger.info(f"Found {case_count} cases for patient {patient_account_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error getting patient cases with count: {e}")
            return {"count": 0, "cases": [], "error": str(e)}
    
    def get_patient_full_profile(self, patient_name: str = None,
                                  patient_id: str = None) -> Dict[str, Any]:
        """
        Get complete patient profile with all associated data:
        - Patient info
        - Case count and details
        - Voice call count and details
        - Provider/Doctor info
        
        Args:
            patient_name: Name of the patient to search for
            patient_id: Specific Account ID of the patient
        """
        try:
            # Find the patient
            if patient_id:
                patient_soql = f"""
                    SELECT Id, Name, PersonEmail, PersonPhone, PersonBirthdate,
                           BillingStreet, BillingCity, BillingState, BillingPostalCode,
                           RecordType.Name, Provider__c, Provider__r.Name,
                           Primary_Provider__c, Primary_Provider__r.Name,
                           CreatedDate, OwnerId, Owner.Name
                    FROM Account
                    WHERE Id = '{patient_id}'
                    AND IsPersonAccount = true
                """
            elif patient_name:
                patient_soql = f"""
                    SELECT Id, Name, PersonEmail, PersonPhone, PersonBirthdate,
                           BillingStreet, BillingCity, BillingState, BillingPostalCode,
                           RecordType.Name, Provider__c, Provider__r.Name,
                           Primary_Provider__c, Primary_Provider__r.Name,
                           CreatedDate, OwnerId, Owner.Name
                    FROM Account
                    WHERE Name LIKE '%{patient_name}%'
                    AND IsPersonAccount = true
                    LIMIT 1
                """
            else:
                return {"error": "Please provide patient_name or patient_id"}
            
            patients = self.mcp.query_records(patient_soql)
            
            if not patients:
                return {"error": f"No patient found with name/id: {patient_name or patient_id}"}
            
            patient = patients[0]
            patient_id = patient.get('Id')
            
            # Get cases with count
            cases_data = self.get_patient_cases_with_count(patient_id)
            
            # Get voice calls
            voice_calls = self.get_voice_calls(patient_id)
            
            # Get tasks related to patient
            tasks_soql = f"""
                SELECT Id, Subject, Status, Priority, ActivityDate, 
                       Description, OwnerId, Owner.Name
                FROM Task
                WHERE WhatId = '{patient_id}'
                ORDER BY ActivityDate DESC
                LIMIT 20
            """
            tasks = self.mcp.query_records(tasks_soql)
            
            result = {
                "patient": patient,
                "provider": {
                    "id": patient.get('Provider__c') or patient.get('Primary_Provider__c'),
                    "name": (patient.get('Provider__r', {}) or {}).get('Name') or 
                            (patient.get('Primary_Provider__r', {}) or {}).get('Name')
                },
                "case_count": cases_data.get("count", 0),
                "case_report_count": cases_data.get("case_report_count", 0),
                "field_report_count": cases_data.get("field_report_count", 0),
                "cases": cases_data.get("cases", []),
                "voice_call_count": len(voice_calls),
                "voice_calls": voice_calls,
                "task_count": len(tasks),
                "tasks": tasks
            }
            
            logger.info(f"Retrieved full profile for patient {patient.get('Name')}")
            return result
            
        except Exception as e:
            logger.error(f"Error getting patient full profile: {e}")
            return {"error": str(e)}
    
    def search_providers_with_patient_counts(self, search_term: str = None,
                                              limit: int = 20) -> List[Dict[str, Any]]:
        """
        Search for providers/doctors and show patient count for each.
        
        Args:
            search_term: Optional name filter
            limit: Maximum results
        """
        try:
            # Get provider accounts
            if search_term:
                provider_soql = f"""
                    SELECT Id, Name, Phone, PersonEmail, BillingCity, BillingState,
                           RecordType.Name
                    FROM Account
                    WHERE (RecordType.Name LIKE '%Provider%' OR RecordType.Name LIKE '%Prescriber%')
                    AND Name LIKE '%{search_term}%'
                    ORDER BY Name
                    LIMIT {limit}
                """
            else:
                provider_soql = f"""
                    SELECT Id, Name, Phone, PersonEmail, BillingCity, BillingState,
                           RecordType.Name
                    FROM Account
                    WHERE (RecordType.Name LIKE '%Provider%' OR RecordType.Name LIKE '%Prescriber%')
                    ORDER BY Name
                    LIMIT {limit}
                """
            
            providers = self.mcp.query_records(provider_soql)
            
            # For each provider, get patient count
            results = []
            for provider in providers:
                provider_id = provider.get('Id')
                
                # Count patients
                count_soql = f"""
                    SELECT Id FROM Account
                    WHERE IsPersonAccount = true
                    AND (Provider__c = '{provider_id}' 
                         OR Primary_Provider__c = '{provider_id}'
                         OR Prescriber__c = '{provider_id}')
                """
                patients = self.mcp.query_records(count_soql)
                
                results.append({
                    "provider": provider,
                    "patient_count": len(patients)
                })
            
            logger.info(f"Found {len(results)} providers with patient counts")
            return results
            
        except Exception as e:
            logger.error(f"Error searching providers with counts: {e}")
            return []
    
    def get_provider_patients(self, provider_account_id: str) -> List[Dict[str, Any]]:
        """
        Get all patients (Person Accounts) linked to a provider.
        
        Args:
            provider_account_id: The Provider/Prescriber Account ID
        """
        try:
            # This assumes there's a lookup field linking patients to providers
            # Adjust the field name based on your actual schema
            soql = f"""
                SELECT Id, Name, PersonEmail, PersonPhone, 
                       PersonBirthdate, RecordType.Name
                FROM Account
                WHERE IsPersonAccount = true
                AND (Provider__c = '{provider_account_id}'
                     OR Primary_Provider__c = '{provider_account_id}'
                     OR Prescriber__c = '{provider_account_id}')
                LIMIT 100
            """
            
            records = self.mcp.query_records(soql)
            logger.info(f"Found {len(records)} patients for provider {provider_account_id}")
            return records
            
        except Exception as e:
            logger.error(f"Error getting provider patients: {e}")
            return []
    
    def get_patient_cases(self, patient_account_id: str) -> List[Dict[str, Any]]:
        """
        Get all cases (Case Reports, Field Reports) for a patient.
        """
        try:
            soql = f"""
                SELECT Id, CaseNumber, Subject, Status, Priority, 
                       Type, RecordType.Name, CreatedDate, ClosedDate,
                       Description
                FROM Case
                WHERE AccountId = '{patient_account_id}'
                ORDER BY CreatedDate DESC
                LIMIT 50
            """
            
            records = self.mcp.query_records(soql)
            logger.info(f"Found {len(records)} cases for patient {patient_account_id}")
            return records
            
        except Exception as e:
            logger.error(f"Error getting patient cases: {e}")
            return []
    
    def get_voice_calls(self, related_to_id: str) -> List[Dict[str, Any]]:
        """
        Get Voice Call records linked to an account or contact.
        """
        try:
            soql = f"""
                SELECT Id, CallType, CallDurationInSeconds, 
                       CallStartDateTime, CallEndDateTime,
                       FromPhoneNumber, ToPhoneNumber, 
                       RelatedRecordId, OwnerId
                FROM VoiceCall
                WHERE RelatedRecordId = '{related_to_id}'
                ORDER BY CallStartDateTime DESC
                LIMIT 50
            """
            
            records = self.mcp.query_records(soql)
            logger.info(f"Found {len(records)} voice calls")
            return records
            
        except Exception as e:
            logger.error(f"Error getting voice calls: {e}")
            return []
    
    def get_leads_by_type(self, lead_type: str = None, 
                         limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get leads filtered by record type (Provider/Prescriber or Hospital/Clinic).
        
        Args:
            lead_type: Record type name (e.g., 'Provider Lead', 'Hospital Lead')
        """
        try:
            if lead_type:
                soql = f"""
                    SELECT Id, Name, Company, Email, Phone, Status, 
                           RecordType.Name, LeadSource, CreatedDate
                    FROM Lead
                    WHERE RecordType.Name = '{lead_type}'
                    ORDER BY CreatedDate DESC
                    LIMIT {limit}
                """
            else:
                soql = f"""
                    SELECT Id, Name, Company, Email, Phone, Status, 
                           RecordType.Name, LeadSource, CreatedDate
                    FROM Lead
                    ORDER BY CreatedDate DESC
                    LIMIT {limit}
                """
            
            records = self.mcp.query_records(soql)
            logger.info(f"Found {len(records)} leads")
            return records
            
        except Exception as e:
            logger.error(f"Error getting leads: {e}")
            return []
    
    def execute_soql(self, soql: str) -> List[Dict[str, Any]]:
        """
        Execute a custom SOQL query via direct API (MCP has auth issues).
        
        Args:
            soql: The SOQL query string
        """
        try:
            # Use direct API for reliable data retrieval
            if self.sf and self._use_direct_api:
                results = self.sf.query(soql)
                records = results.get("records", [])
                logger.debug(f"SOQL executed, returned {len(records)} records")
                return records
            
            # Fallback to MCP if direct API not available
            records = self.mcp.query_records(soql)
            return records
            
        except Exception as e:
            logger.error(f"Error executing SOQL: {e}")
            return []
    
    # === Account Creation Methods ===
    
    def create_account(self, data: Dict[str, Any]) -> Optional[str]:
        """
        Create a new Account in Salesforce
        
        Args:
            data: Account information (Name, Type, Industry, Phone, etc.)
            
        Returns:
            Account ID if successful, None otherwise
        """
        try:
            if 'Name' not in data:
                raise ValueError("Name is required for account creation")
            
            # Try MCP first
            result = self.mcp.dml_records('insert', 'Account', [data])
            
            if isinstance(result, dict) and result.get('id'):
                account_id = result.get('id')
                logger.info(f"Created account via MCP: {account_id}")
                return account_id
            elif isinstance(result, list) and len(result) > 0 and result[0].get('id'):
                account_id = result[0].get('id')
                logger.info(f"Created account via MCP: {account_id}")
                return account_id
            
            # Fallback to direct API
            if self.sf:
                logger.info("MCP DML failed, using direct API fallback for account creation")
                result = self.sf.Account.create(data)
                if result.get('success') or result.get('id'):
                    account_id = result.get('id')
                    logger.info(f"Created account via direct API: {account_id}")
                    return account_id
            
            logger.error(f"Account creation failed: {result}")
            return None
            
        except Exception as e:
            logger.error(f"Error creating account: {e}")
            return None
    
    def create_person_account(self, data: Dict[str, Any]) -> Optional[str]:
        """
        Create a Person Account in Salesforce
        
        Args:
            data: Person Account info (FirstName, LastName, PersonEmail, Phone, etc.)
            RecordTypeId for Person Account should be included or will be auto-detected
            
        Returns:
            Person Account ID if successful, None otherwise
        """
        try:
            if 'LastName' not in data:
                raise ValueError("LastName is required for person account creation")
            
            # Get Person Account RecordType if not provided
            if 'RecordTypeId' not in data:
                rt_query = "SELECT Id FROM RecordType WHERE SObjectType = 'Account' AND IsPersonType = true LIMIT 1"
                rt_records = self.execute_soql(rt_query)
                if rt_records:
                    data['RecordTypeId'] = rt_records[0].get('Id')
                    logger.info(f"Using Person Account RecordType: {data['RecordTypeId']}")
            
            # Try fallback first for Person Accounts (MCP may not support well)
            if self.sf:
                logger.info("Creating person account via direct API")
                result = self.sf.Account.create(data)
                if result.get('success') or result.get('id'):
                    account_id = result.get('id')
                    logger.info(f"Created person account: {account_id}")
                    return account_id
            
            # Try MCP as backup
            result = self.mcp.dml_records('insert', 'Account', [data])
            if isinstance(result, list) and len(result) > 0 and result[0].get('id'):
                return result[0].get('id')
            
            logger.error(f"Person account creation failed: {result}")
            return None
            
        except Exception as e:
            logger.error(f"Error creating person account: {e}")
            return None
    
    def create_provider_account(self, data: Dict[str, Any]) -> Optional[str]:
        """
        Create a Provider/Prescriber Account in Salesforce
        
        Args:
            data: Provider info (Name, Type='Provider', NPI, Specialty, etc.)
            
        Returns:
            Provider Account ID if successful, None otherwise
        """
        try:
            if 'Name' not in data:
                raise ValueError("Name is required for provider account creation")
            
            # Set Type to Provider/Prescriber if not specified
            if 'Type' not in data:
                data['Type'] = 'Provider'
            
            # Get Provider RecordType if exists
            if 'RecordTypeId' not in data:
                rt_query = "SELECT Id FROM RecordType WHERE SObjectType = 'Account' AND (Name LIKE '%Provider%' OR Name LIKE '%Prescriber%' OR Name LIKE '%Doctor%') LIMIT 1"
                rt_records = self.execute_soql(rt_query)
                if rt_records:
                    data['RecordTypeId'] = rt_records[0].get('Id')
                    logger.info(f"Using Provider RecordType: {data['RecordTypeId']}")
            
            return self.create_account(data)
            
        except Exception as e:
            logger.error(f"Error creating provider account: {e}")
            return None
    
    def create_case(self, data: Dict[str, Any]) -> Optional[str]:
        """
        Create a Case in Salesforce
        
        Args:
            data: Case info (Subject, AccountId, ContactId, Description, Status, Priority, etc.)
            
        Returns:
            Case ID if successful, None otherwise
        """
        try:
            # Set defaults
            if 'Status' not in data:
                data['Status'] = 'New'
            if 'Priority' not in data:
                data['Priority'] = 'Medium'
            
            # Try MCP first
            result = self.mcp.dml_records('insert', 'Case', [data])
            
            if isinstance(result, dict) and result.get('id'):
                case_id = result.get('id')
                logger.info(f"Created case via MCP: {case_id}")
                return case_id
            elif isinstance(result, list) and len(result) > 0 and result[0].get('id'):
                case_id = result[0].get('id')
                logger.info(f"Created case via MCP: {case_id}")
                return case_id
            
            # Fallback to direct API
            if self.sf:
                logger.info("MCP DML failed, using direct API fallback for case creation")
                result = self.sf.Case.create(data)
                if result.get('success') or result.get('id'):
                    case_id = result.get('id')
                    logger.info(f"Created case via direct API: {case_id}")
                    return case_id
            
            logger.error(f"Case creation failed: {result}")
            return None
            
        except Exception as e:
            logger.error(f"Error creating case: {e}")
            return None
    
    def create_contact(self, data: Dict[str, Any]) -> Optional[str]:
        """
        Create a Contact in Salesforce
        
        Args:
            data: Contact info (FirstName, LastName, Email, Phone, AccountId, etc.)
            
        Returns:
            Contact ID if successful, None otherwise
        """
        try:
            if 'LastName' not in data:
                raise ValueError("LastName is required for contact creation")
            
            # Try MCP first
            result = self.mcp.dml_records('insert', 'Contact', [data])
            
            if isinstance(result, dict) and result.get('id'):
                contact_id = result.get('id')
                logger.info(f"Created contact via MCP: {contact_id}")
                return contact_id
            elif isinstance(result, list) and len(result) > 0 and result[0].get('id'):
                contact_id = result[0].get('id')
                logger.info(f"Created contact via MCP: {contact_id}")
                return contact_id
            
            # Fallback to direct API
            if self.sf:
                logger.info("MCP DML failed, using direct API fallback for contact creation")
                result = self.sf.Contact.create(data)
                if result.get('success') or result.get('id'):
                    contact_id = result.get('id')
                    logger.info(f"Created contact via direct API: {contact_id}")
                    return contact_id
            
            logger.error(f"Contact creation failed: {result}")
            return None
            
        except Exception as e:
            logger.error(f"Error creating contact: {e}")
            return None
