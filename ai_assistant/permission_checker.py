# permission_checker.py
import frappe

def check_permission(user, roles, intent):
    """Check if user has permission to perform the requested action"""
    
    action = intent.get("action")
    
    # System Manager actions (require System Manager role)
    system_manager_actions = [
        "create_doctype", "modify_doctype", "delete_doctype",
        "manage_permissions", "system_setting", "run_script",
        "create_workflow", "import_data"
    ]
    
    if action in system_manager_actions:
        return "System Manager" in roles
    
    # Document actions - check specific permissions
    if action in ["create_document", "update_document", "delete_document"]:
        doctype = intent.get("parameters", {}).get("doctype")
        if doctype:
            # Check if user has permission for this doctype
            permission_map = frappe.get_meta(doctype).get_permissions(user)
            
            if action == "create_document":
                return permission_map.get("create", 0)
            elif action == "update_document":
                return permission_map.get("write", 0)
            elif action == "delete_document":
                return permission_map.get("delete", 0)
    
    # Query actions - usually read permission
    if action in ["query_data", "generate_report", "create_report"]:
        doctype = intent.get("parameters", {}).get("doctype")
        if doctype:
            permission_map = frappe.get_meta(doctype).get_permissions(user)
            return permission_map.get("read", 0)
    
    # Email sending - check if user has email account
    if action == "send_email":
        return frappe.db.exists("Email Account", {"user": user})
    
    return False