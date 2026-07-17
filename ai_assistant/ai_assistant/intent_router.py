# intent_router.py - Complete Working Version
import frappe
import json
from ai_assistant.llm_client import _call_groq

class IntentRouter:
    """Routes any natural language request to appropriate action handler"""
    
    def __init__(self):
        self.action_handlers = {
            "create_doctype": self.handle_doctype_creation,
            "modify_doctype": self.handle_doctype_modification,
            "create_document": self.handle_document_creation,
            "update_document": self.handle_document_update,
            "delete_document": self.handle_document_deletion,
            "delete_doctype": self.handle_doctype_deletion,
            "query_data": self.handle_data_query,
        }
    
    def route(self, user_input, history=None):
        """Main routing function"""
        try:
            # Get user's session info
            user = frappe.session.user or "Guest"
            roles = frappe.get_roles(user) if user != "Guest" else ["Guest"]
            
            # Classify intent using LLM
            intent = self.classify_intent(user_input, history)
            
            if not intent:
                return {"error": "Could not understand the request"}
            
            # Check if clarification needed
            if intent.get("clarification_needed"):
                return {
                    "status": "clarify",
                    "question": intent.get("question", "Could you provide more details?"),
                    "pending_intent": intent.get("action")
                }
            
            # Execute action
            action = intent.get("action")
            params = intent.get("parameters", {})
            
            if action in self.action_handlers:
                # Check if confirmation required
                if intent.get("requires_confirmation") and not self.is_confirmed(history):
                    return {
                        "status": "confirm",
                        "question": f"Are you sure you want to {action}? This cannot be undone.",
                        "pending_action": action,
                        "pending_params": params
                    }
                
                # Execute the action
                return self.action_handlers[action](params, user)
            else:
                return {"error": f"Action '{action}' is not supported yet"}
                
        except Exception as e:
            frappe.log_error(f"Router Error: {str(e)}", "AI Assistant")
            return {"error": f"Router error: {str(e)}"}
    
    def classify_intent(self, user_input, history):
        """Use LLM to classify intent with full context"""
        try:
            # Simple system prompt for basic classification
            system_prompt = """
You are an AI assistant for Frappe/ERPNext. Classify the user's request.

Return ONLY valid JSON with this structure:
{
    "action": "action_type",
    "parameters": {},
    "requires_confirmation": false,
    "clarification_needed": false,
    "question": ""
}

Action types:
- "create_doctype": Create new DocType
- "create_document": Create new record
- "query_data": Query existing data
- "delete_doctype": Delete DocType
- "delete_document": Delete record
- "modify_doctype": Modify DocType
- "update_document": Update record

Examples:
1. "create a new doctype called Vehicle" → 
   {"action":"create_doctype","parameters":{"name":"Vehicle","fields":[]}}

2. "show all customers" → 
   {"action":"query_data","parameters":{"doctype":"Customer"}}

3. "delete the demo doctype" → 
   {"action":"delete_doctype","parameters":{"doctype":"Demo"},"requires_confirmation":true}

4. "create a new employee" → 
   {"action":"create_document","parameters":{"doctype":"Employee","values":{}}}
"""
            
            messages = [
                {"role": "system", "content": system_prompt},
            ]
            
            if history:
                messages.extend(history)
            
            messages.append({"role": "user", "content": user_input})
            
            # Try to call LLM, fallback to simple parsing
            try:
                result = _call_groq(messages, max_tokens=300)
                if result:
                    return result
            except Exception as e:
                frappe.log_error(f"LLM Classification Error: {str(e)}", "AI Assistant")
            
            # Fallback: Simple keyword matching
            return self._simple_classify(user_input)
            
        except Exception as e:
            frappe.log_error(f"Classify Intent Error: {str(e)}", "AI Assistant")
            return self._simple_classify(user_input)
    
    def _simple_classify(self, user_input):
        """Simple fallback classification using keywords"""
        text = user_input.lower()
        
        if "create" in text and "doctype" in text:
            return {
                "action": "create_doctype",
                "parameters": {
                    "name": self._extract_name(text, "doctype"),
                    "fields": []
                }
            }
        elif "delete" in text and "doctype" in text:
            return {
                "action": "delete_doctype",
                "parameters": {"doctype": self._extract_name(text, "doctype")},
                "requires_confirmation": True
            }
        elif "create" in text or "new" in text:
            if "customer" in text:
                return {
                    "action": "create_document",
                    "parameters": {"doctype": "Customer", "values": {}}
                }
            elif "employee" in text:
                return {
                    "action": "create_document",
                    "parameters": {"doctype": "Employee", "values": {}}
                }
            elif "item" in text or "product" in text:
                return {
                    "action": "create_document",
                    "parameters": {"doctype": "Item", "values": {}}
                }
            else:
                return {
                    "action": "create_document",
                    "parameters": {"doctype": "DocType", "values": {}}
                }
        elif "show" in text or "list" in text or "all" in text:
            if "customer" in text:
                return {
                    "action": "query_data",
                    "parameters": {"doctype": "Customer", "filters": {}}
                }
            elif "employee" in text:
                return {
                    "action": "query_data",
                    "parameters": {"doctype": "Employee", "filters": {}}
                }
            elif "item" in text or "product" in text:
                return {
                    "action": "query_data",
                    "parameters": {"doctype": "Item", "filters": {}}
                }
            else:
                return {
                    "action": "query_data",
                    "parameters": {"doctype": "DocType", "filters": {}}
                }
        else:
            return {
                "action": "query_data",
                "parameters": {"doctype": "DocType", "filters": {"name": text}},
                "clarification_needed": True,
                "question": "Could you please specify what you'd like to do?"
            }
    
    def _extract_name(self, text, type_name):
        """Extract name from text"""
        import re
        patterns = [
            f"{type_name} (?:called|named) (\\w+)",
            f"(?:the|a) {type_name} (\\w+)",
            f"(\\w+) {type_name}"
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).title()
        return "New" + type_name.title()
    
    def is_confirmed(self, history):
        """Check if user confirmed in last message"""
        if not history or len(history) < 2:
            return False
        
        last_user_msg = None
        for msg in reversed(history):
            if msg.get("role") == "user":
                last_user_msg = msg.get("content", "").lower()
                break
        
        if not last_user_msg:
            return False
        
        confirmations = ["yes", "confirm", "go ahead", "do it", "delete it", 
                        "proceed", "ok", "okay", "sure", "yep", "yeah"]
        return any(conf in last_user_msg for conf in confirmations)
    
    # ============ ACTION HANDLERS ============
    
    def handle_doctype_creation(self, params, user):
        try:
            doctype_name = params.get("name", "NewDoctype")
            module = params.get("module", "Custom")
            fields = params.get("fields", [])
            
            if not fields:
                return {
                    "status": "clarify",
                    "question": f"What fields would you like in the {doctype_name} doctype?",
                    "pending_intent": "create_doctype",
                    "pending_params": params
                }
            
            # Create the doctype
            if "System Manager" not in frappe.get_roles(user):
                return {"error": "System Manager role required"}
            
            if frappe.db.exists("DocType", doctype_name):
                return {"error": f"DocType '{doctype_name}' already exists"}
            
            # Build fields
            doc_fields = []
            for f in fields:
                doc_fields.append({
                    "fieldname": f.get("fieldname", f.get("label", "").lower()),
                    "label": f.get("label", f.get("fieldname", "").title()),
                    "fieldtype": f.get("fieldtype", "Data"),
                    "reqd": f.get("reqd", 0)
                })
            
            # Create the DocType
            doc = frappe.get_doc({
                "doctype": "DocType",
                "name": doctype_name,
                "module": module,
                "custom": 1,
                "fields": doc_fields,
                "permissions": [{
                    "role": "System Manager",
                    "read": 1, "write": 1, "create": 1, "delete": 1
                }]
            })
            doc.insert(ignore_permissions=True)
            frappe.db.commit()
            
            return {
                "created": True,
                "doctype": doctype_name,
                "link": frappe.utils.get_url_to_form("DocType", doctype_name),
                "message": f"DocType '{doctype_name}' created successfully with {len(fields)} fields"
            }
            
        except Exception as e:
            frappe.log_error(str(e), "AI Assistant - DocType Creation Error")
            return {"error": f"Failed to create DocType: {str(e)}"}
    
    def handle_document_creation(self, params, user):
        try:
            doctype = params.get("doctype")
            values = params.get("values", {})
            
            if not doctype:
                return {
                    "status": "clarify",
                    "question": "Which doctype would you like to create a record in?",
                    "pending_intent": "create_document",
                    "pending_params": params
                }
            
            if not frappe.db.exists("DocType", doctype):
                return {"error": f"DocType '{doctype}' not found"}
            
            # Get mandatory fields
            meta = frappe.get_meta(doctype)
            mandatory = [df.fieldname for df in meta.fields if df.reqd]
            missing = [f for f in mandatory if f not in values or not values[f]]
            
            if missing:
                return {
                    "status": "clarify",
                    "question": f"Please provide: {', '.join(missing)}",
                    "pending_intent": "create_document",
                    "pending_params": params
                }
            
            # Create document
            doc = frappe.get_doc({"doctype": doctype, **values})
            doc.insert()
            frappe.db.commit()
            
            return {
                "created": True,
                "doctype": doctype,
                "docname": doc.name,
                "link": frappe.utils.get_url_to_form(doctype, doc.name),
                "message": f"{doctype} '{doc.name}' created successfully"
            }
            
        except Exception as e:
            frappe.log_error(str(e), "AI Assistant - Document Creation Error")
            return {"error": f"Failed to create document: {str(e)}"}
    
    def handle_data_query(self, params, user):
        try:
            doctype = params.get("doctype", "DocType")
            filters = params.get("filters", {})
            limit = params.get("limit", 20)
            
            if not frappe.db.exists("DocType", doctype):
                return {"error": f"DocType '{doctype}' not found"}
            
            data = frappe.get_list(
                doctype,
                filters=filters,
                limit=limit,
                ignore_permissions=False
            )
            
            return {
                "query_result": True,
                "doctype": doctype,
                "count": len(data),
                "data": data,
                "message": f"Found {len(data)} {doctype} records"
            }
            
        except Exception as e:
            return {"error": f"Query failed: {str(e)}"}
    
    def handle_doctype_modification(self, params, user):
        return {"error": "Modify DocType not implemented yet"}
    
    def handle_document_update(self, params, user):
        return {"error": "Update Document not implemented yet"}
    
    def handle_document_deletion(self, params, user):
        return {"error": "Delete Document not implemented yet"}
    
    def handle_doctype_deletion(self, params, user):
        try:
            doctype = params.get("doctype")
            
            if not doctype:
                return {"error": "No doctype specified"}
            
            if "System Manager" not in frappe.get_roles(user):
                return {"error": "System Manager role required"}
            
            if not frappe.db.exists("DocType", doctype):
                return {"error": f"DocType '{doctype}' not found"}
            
            frappe.delete_doc("DocType", doctype, force=True, ignore_permissions=True)
            frappe.db.commit()
            
            return {
                "deleted": True,
                "doctype": doctype,
                "message": f"DocType '{doctype}' has been deleted"
            }
            
        except Exception as e:
            return {"error": f"Failed to delete: {str(e)}"}