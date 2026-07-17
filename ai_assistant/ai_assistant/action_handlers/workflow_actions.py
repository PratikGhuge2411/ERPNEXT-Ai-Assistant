# action_handlers/workflow_actions.py
import frappe

def create_workflow(name, document_type, states, transitions, user=None):
    """Create a new workflow"""
    
    if "System Manager" not in frappe.get_roles(user):
        return {"error": "System Manager role required"}
    
    if not frappe.db.exists("DocType", document_type):
        return {"error": f"DocType '{document_type}' not found"}
    
    if frappe.db.exists("Workflow", name):
        return {"error": f"Workflow '{name}' already exists"}
    
    try:
        # Create workflow states
        workflow_states = []
        for state in states:
            workflow_states.append({
                "state": state.get("state"),
                "doc_status": state.get("doc_status", 0),
                "update_field": state.get("update_field"),
                "update_value": state.get("update_value"),
                "allow_edit": state.get("allow_edit", ""),
                "message": state.get("message", "")
            })
        
        # Create workflow transitions
        workflow_transitions = []
        for transition in transitions:
            workflow_transitions.append({
                "state": transition.get("from_state"),
                "action": transition.get("action"),
                "next_state": transition.get("to_state"),
                "allow_self_approval": transition.get("allow_self_approval", 1),
                "allowed": transition.get("allowed", "")
            })
        
        doc = frappe.get_doc({
            "doctype": "Workflow",
            "workflow_name": name,
            "document_type": document_type,
            "states": workflow_states,
            "transitions": workflow_transitions,
            "is_active": 1,
            "override_status": 1
        })
        
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "created": True,
            "workflow": name,
            "document_type": document_type,
            "link": frappe.utils.get_url_to_form("Workflow", name),
            "message": f"Workflow '{name}' created for {document_type}"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Workflow Creation Error")
        return {"error": f"Failed to create workflow: {str(e)}"}