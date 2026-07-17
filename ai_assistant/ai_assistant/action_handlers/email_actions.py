# Add these imports to api.py
from ai_assistant.action_handlers.field_actions import manage_fields
from ai_assistant.action_handlers.email_actions import manage_email
from ai_assistant.action_handlers.data_import_actions import manage_data_import

# Update the execute_action function:
def execute_action(action, params):
    """Execute the appropriate action handler"""
    handlers = {
        # Existing handlers
        "create_doctype": handle_create_doctype,
        "create_document": handle_create_document,
        "query_data": handle_query_data,
        "delete_doctype": handle_delete_doctype,
        "delete_document": handle_delete_document,
        "update_document": handle_update_document,
        "modify_doctype": handle_modify_doctype,
        "run_script": execute_script,
        "run_report_script": run_report_script,
        "generate_report": generate_report,
        "create_print_format": create_print_format,
        "modify_print_format": modify_print_format,
        "delete_print_format": delete_print_format,
        "list_print_formats": list_print_formats,
        "manage_permissions": manage_permissions,
        "manage_notifications": manage_notifications,
        "manage_system": manage_system,
        
        # New handlers
        "manage_fields": manage_fields,
        "manage_email": manage_email,
        "manage_data_import": manage_data_import,
    }
    
    handler = handlers.get(action)
    if handler:
        return handler(params, frappe.session.user)
    else:
        return {"error": f"Action '{action}' is not supported"}