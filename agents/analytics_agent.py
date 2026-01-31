"""Analytics Agent - Specialized for sales analytics and insights"""

from typing import Dict, List, Any
from loguru import logger
from datetime import datetime, timedelta
from agents.base_agent import BaseAgent
from tools.salesforce_tools import SalesforceTools


class AnalyticsAgent(BaseAgent):
    """
    Specialized agent for sales analytics, forecasting, and insights.
    
    Handles:
    - Pipeline analysis and health metrics
    - Revenue forecasting
    - Win/loss analysis
    - Performance KPIs
    - Trend analysis
    """
    
    def __init__(self, sf_tools: SalesforceTools = None):
        super().__init__(
            name="Analytics Agent",
            description="Provides sales analytics, forecasting, pipeline health metrics, and performance insights",
            temperature=0.3  # Lower temperature for analytical accuracy
        )
        
        self.sf_tools = sf_tools or SalesforceTools()
        self._build_tools()
    
    def _build_tools(self):
        """Define analytics tools"""
        self.tools = [
            # === PIPELINE ANALYTICS ===
            {
                "name": "get_pipeline_summary",
                "description": "Get a summary of the current sales pipeline by stage",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "date_range": {
                            "type": "string",
                            "description": "Time range: THIS_QUARTER, THIS_MONTH, THIS_YEAR, NEXT_QUARTER"
                        },
                        "owner_id": {"type": "string", "description": "Filter by opportunity owner"}
                    }
                }
            },
            {
                "name": "get_pipeline_velocity",
                "description": "Calculate pipeline velocity - how fast deals move through stages",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "period_days": {"type": "integer", "description": "Analysis period in days (default: 180)"}
                    }
                }
            },
            {
                "name": "get_stage_conversion_rates",
                "description": "Get conversion rates between opportunity stages",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "period_days": {"type": "integer", "description": "Analysis period"}
                    }
                }
            },
            
            # === REVENUE ANALYTICS ===
            {
                "name": "get_revenue_forecast",
                "description": "Get revenue forecast based on pipeline and historical conversion rates",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "forecast_period": {
                            "type": "string",
                            "description": "THIS_MONTH, THIS_QUARTER, THIS_YEAR"
                        },
                        "include_probability_weighted": {
                            "type": "boolean",
                            "description": "Include probability-weighted forecast"
                        }
                    }
                }
            },
            {
                "name": "get_revenue_by_period",
                "description": "Get historical revenue (closed won) by time period",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "period_type": {"type": "string", "enum": ["monthly", "quarterly", "yearly"]},
                        "num_periods": {"type": "integer", "description": "Number of past periods to include"}
                    }
                }
            },
            {
                "name": "get_average_deal_size",
                "description": "Calculate average deal size with breakdowns",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "group_by": {
                            "type": "string",
                            "enum": ["stage", "source", "type", "industry"],
                            "description": "Dimension to group by"
                        },
                        "period_days": {"type": "integer"}
                    }
                }
            },
            
            # === WIN/LOSS ANALYTICS ===
            {
                "name": "get_win_rate_analysis",
                "description": "Analyze win rates by various dimensions",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "dimension": {
                            "type": "string",
                            "enum": ["overall", "by_owner", "by_source", "by_industry", "by_size"],
                            "description": "Dimension for win rate analysis"
                        },
                        "period_days": {"type": "integer"}
                    }
                }
            },
            {
                "name": "get_lost_deal_reasons",
                "description": "Analyze reasons for lost deals",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "period_days": {"type": "integer"},
                        "min_amount": {"type": "number", "description": "Minimum deal size to analyze"}
                    }
                }
            },
            
            # === PERFORMANCE KPIS ===
            {
                "name": "get_sales_kpis",
                "description": "Get key sales performance indicators",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "kpi_type": {
                            "type": "string",
                            "enum": ["all", "pipeline", "activity", "conversion"],
                            "description": "Type of KPIs to retrieve"
                        },
                        "compare_period": {
                            "type": "string",
                            "description": "Compare to: LAST_MONTH, LAST_QUARTER, LAST_YEAR"
                        }
                    }
                }
            },
            {
                "name": "get_rep_performance",
                "description": "Get individual sales rep performance metrics",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "owner_id": {"type": "string", "description": "Specific rep ID, or 'all' for team"},
                        "metric_type": {
                            "type": "string",
                            "enum": ["quota_attainment", "activity", "pipeline", "deals_closed"]
                        }
                    }
                }
            },
            
            # === TREND ANALYSIS ===
            {
                "name": "get_trend_analysis",
                "description": "Analyze trends in key metrics over time",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "metric": {
                            "type": "string",
                            "enum": ["pipeline_value", "new_opportunities", "closed_won", "conversion_rate", "deal_size"],
                            "description": "Metric to analyze"
                        },
                        "period_type": {"type": "string", "enum": ["weekly", "monthly", "quarterly"]},
                        "num_periods": {"type": "integer"}
                    }
                }
            },
            
            # === LEAD ANALYTICS ===
            {
                "name": "get_lead_analytics",
                "description": "Get lead conversion and source analytics",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "metric": {
                            "type": "string",
                            "enum": ["conversion_rate", "by_source", "by_status", "response_time"],
                            "description": "Lead metric to analyze"
                        },
                        "period_days": {"type": "integer"}
                    }
                }
            }
        ]
    
    def get_tools(self) -> List[Dict]:
        return self.tools
    
    def get_system_prompt(self) -> str:
        return """You are an Analytics Agent specialized in sales data analysis and insights.

## Your Expertise:
- Pipeline analysis and health assessment
- Revenue forecasting and projections
- Win/loss analysis and pattern recognition
- Sales performance KPIs and benchmarking
- Trend identification and anomaly detection

## Analytics Guidelines:

### When Presenting Data:
- Always provide context (comparisons, benchmarks)
- Highlight significant findings and anomalies
- Use clear, specific numbers (not vague terms)
- Include trend direction when relevant

### When Forecasting:
- State confidence levels and assumptions
- Provide range estimates when appropriate
- Note factors that could affect predictions

### When Identifying Issues:
- Quantify the impact when possible
- Suggest potential causes
- Recommend actionable next steps

## CRITICAL - Response Format:
**ALL DATA MUST BE IN MARKDOWN TABLES with at least 7 columns.**

For any list or data display:
| Metric | Value | Change | Trend | Target | Status | Notes |
|--------|-------|--------|-------|--------|--------|-------|

For pipeline/opportunity data:
| Stage | Count | Amount | Avg Size | % of Total | Probability | Weighted |
|-------|-------|--------|----------|------------|-------------|----------|

For rep performance:
| Rep | Deals | Revenue | Win Rate | Avg Deal | Quota | Attainment |
|-----|-------|---------|----------|----------|-------|------------|

Always use tables, never bullet points for data.

## Data Interpretation:
- Good win rate: >25% (varies by industry)
- Healthy pipeline: 3-4x quota coverage
- Normal sales cycle: Industry-dependent

Be analytical, precise, and format all data in tables."""
    
    def execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> Any:
        """Execute analytics tools"""
        logger.info(f"[Analytics Agent] Executing: {tool_name}")
        
        try:
            # Pipeline analytics
            if tool_name == "get_pipeline_summary":
                return self._get_pipeline_summary(tool_input)
            elif tool_name == "get_pipeline_velocity":
                return self._get_pipeline_velocity(tool_input)
            elif tool_name == "get_stage_conversion_rates":
                return self._get_stage_conversion_rates(tool_input)
            
            # Revenue analytics
            elif tool_name == "get_revenue_forecast":
                return self._get_revenue_forecast(tool_input)
            elif tool_name == "get_revenue_by_period":
                return self._get_revenue_by_period(tool_input)
            elif tool_name == "get_average_deal_size":
                return self._get_average_deal_size(tool_input)
            
            # Win/loss analytics
            elif tool_name == "get_win_rate_analysis":
                return self._get_win_rate_analysis(tool_input)
            elif tool_name == "get_lost_deal_reasons":
                return self._get_lost_deal_reasons(tool_input)
            
            # Performance KPIs
            elif tool_name == "get_sales_kpis":
                return self._get_sales_kpis(tool_input)
            elif tool_name == "get_rep_performance":
                return self._get_rep_performance(tool_input)
            
            # Trend analysis
            elif tool_name == "get_trend_analysis":
                return self._get_trend_analysis(tool_input)
            
            # Lead analytics
            elif tool_name == "get_lead_analytics":
                return self._get_lead_analytics(tool_input)
            
            return {"error": f"Unknown tool: {tool_name}"}
            
        except Exception as e:
            logger.error(f"Analytics tool error: {e}")
            return {"error": str(e)}
    
    # === PIPELINE ANALYTICS ===
    
    def _get_pipeline_summary(self, params: Dict) -> Dict:
        """Get pipeline summary by stage"""
        date_filter = self._get_date_filter(params.get("date_range", "THIS_QUARTER"))
        owner_filter = f"AND OwnerId = '{params['owner_id']}'" if params.get("owner_id") else ""
        
        soql = f"""
            SELECT StageName, COUNT(Id) num_deals, SUM(Amount) total_amount, AVG(Amount) avg_amount
            FROM Opportunity
            WHERE IsClosed = false {date_filter} {owner_filter}
            GROUP BY StageName
            ORDER BY StageName
        """
        
        stages = self.sf_tools.execute_soql(soql)
        
        total_pipeline = sum(s.get("total_amount", 0) or 0 for s in stages)
        total_deals = sum(s.get("num_deals", 0) for s in stages)
        
        return {
            "summary": {
                "total_pipeline_value": total_pipeline,
                "total_open_deals": total_deals,
                "average_deal_size": total_pipeline / total_deals if total_deals > 0 else 0
            },
            "by_stage": stages,
            "date_range": params.get("date_range", "THIS_QUARTER")
        }
    
    def _get_pipeline_velocity(self, params: Dict) -> Dict:
        """Calculate pipeline velocity metrics"""
        days = params.get("period_days", 90)
        
        # Get closed won deals in period
        soql = f"""
            SELECT COUNT(Id) num_deals, SUM(Amount) total_amount, AVG(Amount) avg_deal
            FROM Opportunity
            WHERE IsWon = true AND CloseDate = LAST_N_DAYS:{days}
        """
        
        results = self.sf_tools.execute_soql(soql)
        closed = results[0] if results else {}
        
        # Calculate velocity: (Deals * Win Rate * Avg Deal Size) / Sales Cycle
        return {
            "period_days": days,
            "deals_closed": closed.get("num_deals", 0),
            "revenue_closed": closed.get("total_amount", 0),
            "average_deal_size": closed.get("avg_deal", 0),
            "velocity_per_day": (closed.get("total_amount", 0) or 0) / days
        }
    
    def _get_stage_conversion_rates(self, params: Dict) -> Dict:
        """Get stage-to-stage conversion rates"""
        days = params.get("period_days", 90)
        
        # Get counts by stage for closed opportunities
        soql = f"""
            SELECT StageName, COUNT(Id) deal_count, IsWon
            FROM Opportunity
            WHERE IsClosed = true AND CloseDate = LAST_N_DAYS:{days}
            GROUP BY StageName, IsWon
        """
        
        results = self.sf_tools.execute_soql(soql)
        
        return {
            "period_days": days,
            "stage_data": results,
            "note": "Conversion rates calculated from closed opportunities"
        }
    
    # === REVENUE ANALYTICS ===
    
    def _get_revenue_forecast(self, params: Dict) -> Dict:
        """Generate revenue forecast"""
        period = params.get("forecast_period", "THIS_QUARTER")
        date_filter = self._get_date_filter(period)
        
        # Get pipeline with probabilities
        soql = f"""
            SELECT StageName, Amount, Probability, CloseDate
            FROM Opportunity
            WHERE IsClosed = false {date_filter}
        """
        
        opps = self.sf_tools.execute_soql(soql)
        
        total_pipeline = sum(o.get("Amount", 0) or 0 for o in opps)
        weighted_pipeline = sum(
            (o.get("Amount", 0) or 0) * (o.get("Probability", 0) or 0) / 100
            for o in opps
        )
        
        # Get already closed won this period
        closed_soql = f"""
            SELECT SUM(Amount) total
            FROM Opportunity
            WHERE IsWon = true {date_filter}
        """
        closed = self.sf_tools.execute_soql(closed_soql)
        closed_revenue = closed[0].get("total", 0) if closed else 0
        closed_revenue = closed_revenue or 0
        
        return {
            "forecast_period": period,
            "closed_won": closed_revenue,
            "open_pipeline": total_pipeline,
            "weighted_forecast": weighted_pipeline,
            "best_case": closed_revenue + total_pipeline,
            "expected": closed_revenue + weighted_pipeline,
            "commit": closed_revenue  # Already closed deals
        }
    
    def _get_revenue_by_period(self, params: Dict) -> List[Dict]:
        """Get historical revenue by period"""
        period_type = params.get("period_type", "monthly")
        num_periods = params.get("num_periods", 6)
        
        group_field = {
            "monthly": "CALENDAR_MONTH(CloseDate)",
            "quarterly": "CALENDAR_QUARTER(CloseDate)",
            "yearly": "CALENDAR_YEAR(CloseDate)"
        }.get(period_type, "CALENDAR_MONTH(CloseDate)")
        
        soql = f"""
            SELECT {group_field} period, SUM(Amount) revenue, COUNT(Id) deals
            FROM Opportunity
            WHERE IsWon = true AND CloseDate = LAST_N_DAYS:{num_periods * 30}
            GROUP BY {group_field}
            ORDER BY {group_field} DESC
        """
        
        return self.sf_tools.execute_soql(soql)
    
    def _get_average_deal_size(self, params: Dict) -> Dict:
        """Calculate average deal size"""
        days = params.get("period_days", 90)
        group_by = params.get("group_by")
        
        if group_by:
            field_map = {
                "stage": "StageName",
                "source": "LeadSource",
                "type": "Type"
            }
            group_field = field_map.get(group_by, "StageName")
            
            soql = f"""
                SELECT {group_field}, AVG(Amount) avg_amount, COUNT(Id) deal_count
                FROM Opportunity
                WHERE IsWon = true AND CloseDate = LAST_N_DAYS:{days}
                GROUP BY {group_field}
            """
        else:
            soql = f"""
                SELECT AVG(Amount) avg_amount, COUNT(Id) deal_count, 
                       MIN(Amount) min_amount, MAX(Amount) max_amount
                FROM Opportunity
                WHERE IsWon = true AND CloseDate = LAST_N_DAYS:{days}
            """
        
        results = self.sf_tools.execute_soql(soql)
        return {
            "period_days": days,
            "data": results
        }
    
    # === WIN/LOSS ANALYTICS ===
    
    def _get_win_rate_analysis(self, params: Dict) -> Dict:
        """Analyze win rates"""
        days = params.get("period_days", 90)
        dimension = params.get("dimension", "overall")
        
        if dimension == "overall":
            soql = f"""
                SELECT IsWon, COUNT(Id) deal_count, SUM(Amount) total_amount
                FROM Opportunity
                WHERE IsClosed = true AND CloseDate = LAST_N_DAYS:{days}
                GROUP BY IsWon
            """
        elif dimension == "by_owner":
            soql = f"""
                SELECT Owner.Name, IsWon, COUNT(Id) deal_count
                FROM Opportunity
                WHERE IsClosed = true AND CloseDate = LAST_N_DAYS:{days}
                GROUP BY Owner.Name, IsWon
            """
        else:
            soql = f"""
                SELECT IsWon, COUNT(Id) deal_count
                FROM Opportunity
                WHERE IsClosed = true AND CloseDate = LAST_N_DAYS:{days}
                GROUP BY IsWon
        """
        
        records = self.sf_tools.execute_soql(soql)
        
        # Calculate win rate
        won = sum(r.get("deal_count", 0) for r in records if r.get("IsWon"))
        total = sum(r.get("deal_count", 0) for r in records)
        
        return {
            "dimension": dimension,
            "period_days": days,
            "win_rate": (won / total * 100) if total > 0 else 0,
            "deals_won": won,
            "deals_lost": total - won,
            "total_closed": total,
            "breakdown": records
        }
    
    def _get_lost_deal_reasons(self, params: Dict) -> Dict:
        """Analyze lost deal reasons"""
        days = params.get("period_days", 90)
        min_amount = params.get("min_amount", 0)
        
        # Note: This assumes you have a Loss_Reason__c custom field
        # Adjust based on your Salesforce schema
        soql = f"""
            SELECT StageName, COUNT(Id) count, SUM(Amount) total_value
            FROM Opportunity
            WHERE IsWon = false AND IsClosed = true 
            AND CloseDate = LAST_N_DAYS:{days}
            AND Amount >= {min_amount}
            GROUP BY StageName
        """
        
        results = self.sf_tools.execute_soql(soql)
        
        return {
            "period_days": days,
            "lost_by_stage": results,
            "note": "For detailed loss reasons, ensure Loss_Reason__c field is populated"
        }
    
    # === PERFORMANCE KPIS ===
    
    def _get_sales_kpis(self, params: Dict) -> Dict:
        """Get sales KPIs"""
        # Current period metrics
        pipeline_soql = """
            SELECT COUNT(Id) open_deals, SUM(Amount) pipeline_value
            FROM Opportunity WHERE IsClosed = false
        """
        pipeline_results = self.sf_tools.execute_soql(pipeline_soql)
        pipeline = pipeline_results[0] if pipeline_results else {}
        
        # This month closed
        closed_soql = """
            SELECT COUNT(Id) deals, SUM(Amount) revenue
            FROM Opportunity 
            WHERE IsWon = true AND CloseDate = THIS_MONTH
        """
        closed_results = self.sf_tools.execute_soql(closed_soql)
        closed = closed_results[0] if closed_results else {}
        
        # New opportunities this month
        new_soql = """
            SELECT COUNT(Id) count, SUM(Amount) value
            FROM Opportunity 
            WHERE CreatedDate = THIS_MONTH
        """
        new_results = self.sf_tools.execute_soql(new_soql)
        new_opps = new_results[0] if new_results else {}
        
        return {
            "pipeline": {
                "open_deals": pipeline.get("open_deals", 0),
                "total_value": pipeline.get("pipeline_value", 0)
            },
            "closed_this_month": {
                "deals": closed.get("deals", 0),
                "revenue": closed.get("revenue", 0)
            },
            "new_opportunities": {
                "count": new_opps.get("count", 0),
                "value": new_opps.get("value", 0)
            }
        }
    
    def _get_rep_performance(self, params: Dict) -> Dict:
        """Get sales rep performance"""
        metric_type = params.get("metric_type", "deals_closed")
        
        soql = """
            SELECT Owner.Name, COUNT(Id) deals, SUM(Amount) revenue
            FROM Opportunity
            WHERE IsWon = true AND CloseDate = THIS_QUARTER
            GROUP BY Owner.Name
            ORDER BY SUM(Amount) DESC
        """
        
        results = self.sf_tools.execute_soql(soql)
        
        return {
            "metric": metric_type,
            "period": "THIS_QUARTER",
            "reps": results
        }
    
    # === TREND ANALYSIS ===
    
    def _get_trend_analysis(self, params: Dict) -> Dict:
        """Analyze metric trends"""
        metric = params.get("metric", "closed_won")
        num_periods = params.get("num_periods", 6)
        
        soql = f"""
            SELECT CALENDAR_MONTH(CloseDate) month, SUM(Amount) value, COUNT(Id) count
            FROM Opportunity
            WHERE IsWon = true AND CloseDate = LAST_N_DAYS:{num_periods * 30}
            GROUP BY CALENDAR_MONTH(CloseDate)
            ORDER BY CALENDAR_MONTH(CloseDate)
        """
        
        results = self.sf_tools.execute_soql(soql)
        
        return {
            "metric": metric,
            "trend_data": results
        }
    
    # === LEAD ANALYTICS ===
    
    def _get_lead_analytics(self, params: Dict) -> Dict:
        """Get lead analytics"""
        metric = params.get("metric", "by_source")
        days = params.get("period_days", 90)
        
        if metric == "by_source":
            soql = f"""
                SELECT LeadSource, COUNT(Id) count, 
                       SUM(CASE WHEN IsConverted = true THEN 1 ELSE 0 END) converted
                FROM Lead
                WHERE CreatedDate = LAST_N_DAYS:{days}
                GROUP BY LeadSource
            """
        elif metric == "by_status":
            soql = f"""
                SELECT Status, COUNT(Id) count
                FROM Lead
                WHERE CreatedDate = LAST_N_DAYS:{days}
                GROUP BY Status
            """
        else:
            soql = f"""
                SELECT COUNT(Id) total, 
                       SUM(CASE WHEN IsConverted = true THEN 1 ELSE 0 END) converted
                FROM Lead
                WHERE CreatedDate = LAST_N_DAYS:{days}
            """
        
        results = self.sf_tools.execute_soql(soql)
        
        return {
            "metric": metric,
            "period_days": days,
            "data": results
        }
    
    # === HELPER METHODS ===
    
    def _get_date_filter(self, period: str) -> str:
        """Convert period string to SOQL date filter"""
        filters = {
            "THIS_MONTH": "AND CloseDate = THIS_MONTH",
            "THIS_QUARTER": "AND CloseDate = THIS_QUARTER",
            "THIS_YEAR": "AND CloseDate = THIS_YEAR",
            "NEXT_MONTH": "AND CloseDate = NEXT_MONTH",
            "NEXT_QUARTER": "AND CloseDate = NEXT_QUARTER"
        }
        return filters.get(period, "")

