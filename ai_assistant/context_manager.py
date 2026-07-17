# context_manager.py
class ContextManager:
    """Manages conversation context and extracts information"""
    
    def __init__(self):
        self.context = {
            "current_doctype": None,
            "pending_fields": [],
            "collected_values": {},
            "last_action": None,
            "mentioned_entities": [],
            "previous_queries": []
        }
    
    def update(self, user_input, ai_response, action_result=None):
        """Update context based on conversation"""
        
        # Extract mentioned doctypes
        doctypes = self._extract_doctypes(user_input)
        if doctypes:
            self.context["current_doctype"] = doctypes[0]
        
        # Track mentioned entities (names, IDs, etc.)
        entities = self._extract_entities(user_input)
        if entities:
            self.context["mentioned_entities"].extend(entities)
        
        # Update pending fields if we're in creation flow
        if ai_response and "question" in ai_response:
            self.context["pending_fields"] = self._extract_fields(ai_response["question"])
        
        # Store action result
        if action_result:
            self.context["last_action"] = action_result
        
        # Track query history (for context)
        if "query_data" in user_input:
            self.context["previous_queries"].append(user_input)
    
    def get_current_doctype(self):
        return self.context.get("current_doctype")
    
    def get_collected_values(self):
        return self.context.get("collected_values", {})
    
    def _extract_doctypes(self, text):
        """Extract doctype names from text"""
        # List of common doctypes
        doctypes = ["Customer", "Supplier", "Item", "Sales Order", "Purchase Order",
                   "Employee", "Task", "Project", "Lead", "Opportunity", "Quotation",
                   "Invoice", "Payment", "Delivery Note", "Purchase Receipt"]
        
        found = []
        for doctype in doctypes:
            if doctype.lower() in text.lower():
                found.append(doctype)
        return found
    
    def _extract_entities(self, text):
        """Extract named entities from text"""
        import re
        # Look for names (capitalized words, numbers, etc.)
        entities = re.findall(r'\b[A-Z][a-z]+ [A-Z][a-z]+\b', text)  # Person names
        entities.extend(re.findall(r'\b[A-Z]{2,}\d+\b', text))  # IDs
        entities.extend(re.findall(r'\b\d{4,}\b', text))  # Numbers
        return entities
    
    def _extract_fields(self, question):
        """Extract field names from question"""
        # Simple extraction - looks for field names in questions
        fields = []
        if "name" in question.lower():
            fields.append("name")
        if "date" in question.lower():
            fields.append("date")
        if "amount" in question.lower():
            fields.append("amount")
        if "status" in question.lower():
            fields.append("status")
        return fields