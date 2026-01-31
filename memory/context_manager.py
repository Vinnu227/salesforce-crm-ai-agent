"""
Context Manager - Cross-agent context sharing and entity tracking

Provides:
- Entity extraction and tracking (accounts, contacts, opportunities)
- Cross-agent context sharing
- Working memory for current session
"""

from typing import Dict, List, Any, Optional
from datetime import datetime
from loguru import logger
import re


class ContextManager:
    """
    Manages context across multiple agents in a conversation.
    
    Features:
    - Entity tracking (Salesforce record references)
    - Working memory (current focus, recent actions)
    - Context summarization for agent prompts
    """
    
    def __init__(self):
        # Current session context
        self.entities: Dict[str, Dict] = {}  # id -> entity info
        self.recent_actions: List[Dict] = []
        self.current_focus: Optional[Dict] = None
        self.user_preferences: Dict = {}
        
        # Salesforce ID patterns
        self.sf_id_patterns = {
            "Account": r"\b001[a-zA-Z0-9]{12,15}\b",
            "Contact": r"\b003[a-zA-Z0-9]{12,15}\b",
            "Lead": r"\b00Q[a-zA-Z0-9]{12,15}\b",
            "Opportunity": r"\b006[a-zA-Z0-9]{12,15}\b",
            "Task": r"\b00T[a-zA-Z0-9]{12,15}\b",
            "Case": r"\b500[a-zA-Z0-9]{12,15}\b"
        }
        
        logger.debug("ContextManager initialized")
    
    def extract_entities(self, text: str) -> List[Dict]:
        """
        Extract Salesforce entity references from text
        
        Returns list of {type, id} dicts for found entities
        """
        entities = []
        
        for entity_type, pattern in self.sf_id_patterns.items():
            matches = re.findall(pattern, text)
            for match in matches:
                entities.append({
                    "type": entity_type,
                    "id": match
                })
        
        return entities
    
    def track_entity(
        self,
        entity_id: str,
        entity_type: str,
        name: str = None,
        data: Dict = None
    ):
        """Track an entity in the current context"""
        self.entities[entity_id] = {
            "id": entity_id,
            "type": entity_type,
            "name": name,
            "data": data or {},
            "first_seen": datetime.now().isoformat(),
            "last_referenced": datetime.now().isoformat()
        }
        
        logger.debug(f"Tracking entity: {entity_type} {entity_id}")
    
    def update_entity(self, entity_id: str, data: Dict):
        """Update tracked entity data"""
        if entity_id in self.entities:
            self.entities[entity_id]["data"].update(data)
            self.entities[entity_id]["last_referenced"] = datetime.now().isoformat()
    
    def get_entity(self, entity_id: str) -> Optional[Dict]:
        """Get tracked entity by ID"""
        entity = self.entities.get(entity_id)
        if entity:
            entity["last_referenced"] = datetime.now().isoformat()
        return entity
    
    def get_entities_by_type(self, entity_type: str) -> List[Dict]:
        """Get all tracked entities of a specific type"""
        return [
            e for e in self.entities.values()
            if e["type"] == entity_type
        ]
    
    def set_focus(self, entity_id: str = None, topic: str = None):
        """Set the current conversation focus"""
        self.current_focus = {
            "entity_id": entity_id,
            "topic": topic,
            "set_at": datetime.now().isoformat()
        }
        
        if entity_id:
            self.update_entity(entity_id, {})  # Touch last_referenced
    
    def record_action(
        self,
        action: str,
        agent: str,
        entity_ids: List[str] = None,
        result: Any = None
    ):
        """Record an action taken by an agent"""
        self.recent_actions.append({
            "action": action,
            "agent": agent,
            "entity_ids": entity_ids or [],
            "result_summary": str(result)[:200] if result else None,
            "timestamp": datetime.now().isoformat()
        })
        
        # Keep only last 20 actions
        if len(self.recent_actions) > 20:
            self.recent_actions = self.recent_actions[-20:]
    
    def get_context_summary(self) -> str:
        """
        Generate a context summary for agent prompts
        
        Returns a formatted string describing the current context
        """
        summary_parts = []
        
        # Current focus
        if self.current_focus:
            if self.current_focus.get("entity_id"):
                entity = self.entities.get(self.current_focus["entity_id"])
                if entity:
                    summary_parts.append(
                        f"Currently focused on: {entity['type']} "
                        f"'{entity.get('name', entity['id'])}'"
                    )
            if self.current_focus.get("topic"):
                summary_parts.append(f"Topic: {self.current_focus['topic']}")
        
        # Recently mentioned entities
        if self.entities:
            entity_summary = []
            for entity in sorted(
                self.entities.values(),
                key=lambda e: e["last_referenced"],
                reverse=True
            )[:5]:
                name = entity.get("name") or entity["id"]
                entity_summary.append(f"- {entity['type']}: {name}")
            
            if entity_summary:
                summary_parts.append("Recently referenced:\n" + "\n".join(entity_summary))
        
        # Recent actions
        if self.recent_actions:
            recent = self.recent_actions[-3:]
            action_summary = [
                f"- {a['agent']}: {a['action']}"
                for a in recent
            ]
            summary_parts.append("Recent actions:\n" + "\n".join(action_summary))
        
        return "\n\n".join(summary_parts) if summary_parts else "No prior context."
    
    def clear(self):
        """Clear all context"""
        self.entities.clear()
        self.recent_actions.clear()
        self.current_focus = None
        logger.debug("Context cleared")
    
    def to_dict(self) -> Dict:
        """Serialize context to dictionary"""
        return {
            "entities": self.entities,
            "recent_actions": self.recent_actions,
            "current_focus": self.current_focus,
            "user_preferences": self.user_preferences
        }
    
    def from_dict(self, data: Dict):
        """Restore context from dictionary"""
        self.entities = data.get("entities", {})
        self.recent_actions = data.get("recent_actions", [])
        self.current_focus = data.get("current_focus")
        self.user_preferences = data.get("user_preferences", {})


class SessionContext:
    """
    Session-specific context wrapper that combines
    ConversationStore and ContextManager
    """
    
    def __init__(self, session_id: str, conversation_store=None):
        self.session_id = session_id
        self.conversation_store = conversation_store
        self.context_manager = ContextManager()
    
    def add_user_message(self, message: str):
        """Process and store user message"""
        # Extract entities
        entities = self.context_manager.extract_entities(message)
        for entity in entities:
            self.context_manager.track_entity(
                entity_id=entity["id"],
                entity_type=entity["type"]
            )
        
        # Store message
        if self.conversation_store:
            self.conversation_store.add_message(
                session_id=self.session_id,
                role="user",
                content=message,
                metadata={"entities": entities}
            )
    
    def add_agent_response(self, response: str, agent: str, action: str = None):
        """Process and store agent response"""
        # Extract entities from response
        entities = self.context_manager.extract_entities(response)
        for entity in entities:
            self.context_manager.track_entity(
                entity_id=entity["id"],
                entity_type=entity["type"]
            )
        
        # Record action
        if action:
            self.context_manager.record_action(
                action=action,
                agent=agent,
                entity_ids=[e["id"] for e in entities]
            )
        
        # Store message
        if self.conversation_store:
            self.conversation_store.add_message(
                session_id=self.session_id,
                role="assistant",
                content=response,
                agent=agent,
                metadata={"entities": entities}
            )
    
    def get_conversation_history(self, limit: int = 10) -> List[Dict]:
        """Get formatted conversation history"""
        if self.conversation_store:
            return self.conversation_store.get_conversation(
                session_id=self.session_id,
                limit=limit,
                as_messages=True
            )
        return []
    
    def get_full_context(self) -> Dict:
        """Get complete session context"""
        return {
            "session_id": self.session_id,
            "conversation_history": self.get_conversation_history(),
            "context": self.context_manager.to_dict(),
            "context_summary": self.context_manager.get_context_summary()
        }

