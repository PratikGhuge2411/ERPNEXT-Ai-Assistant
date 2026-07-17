# action_handlers/notification_actions.py
import frappe
import json

def manage_notifications(params, user):
    """
    Main entry point for notification management
    """
    try:
        action = params.get("action")  # create, modify, delete, list, test
        notification = params.get("notification")
        
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required for notification management"}
        
        if action == "create":
            return create_notification(params, user)
        elif action == "modify":
            return modify_notification(params, user)
        elif action == "delete":
            return delete_notification(params, user)
        elif action == "list":
            return list_notifications(params, user)
        elif action == "test":
            return test_notification(params, user)
        elif action == "enable":
            return enable_notification(params, user)
        elif action == "disable":
            return disable_notification(params, user)
        else:
            return {
                "status": "clarify",
                "question": "What notification action would you like to perform? (create, modify, delete, list, test, enable, disable)",
                "pending_action": "manage_notifications",
                "pending_params": params
            }
            
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Notification Management Error")
        return {"error": f"Notification management failed: {str(e)}"}

def create_notification(params, user):
    """Create a new notification"""
    try:
        name = params.get("name")
        document_type = params.get("document_type")
        subject = params.get("subject")
        message = params.get("message")
        condition = params.get("condition")
        
        if not name or not document_type:
            return {
                "status": "clarify",
                "question": "Please provide notification name and document type",
                "pending_action": "manage_notifications",
                "pending_params": params
            }
        
        if not frappe.db.exists("DocType", document_type):
            return {"error": f"DocType '{document_type}' not found"}
        
        if frappe.db.exists("Notification", name):
            return {"error": f"Notification '{name}' already exists"}
        
        # Build notification
        notification = {
            "doctype": "Notification",
            "name": name,
            "enabled": params.get("enabled", 1),
            "document_type": document_type,
            "subject": subject or f"Notification for {document_type}",
            "message": message or f"{{{{ doc.doctype }}}} - {{{{ doc.name }}}}",
            "condition": condition,
            "send_system_notification": params.get("send_system_notification", 1),
            "send_email": params.get("send_email", 0),
            "is_standard": 0,
        }
        
        # Add recipients
        recipients = params.get("recipients", [])
        if recipients:
            notification["recipients"] = [
                {"receiver_by_document_field": r if isinstance(r, str) else r.get("field")}
                for r in recipients
            ]
        
        # Add channels
        channels = params.get("channels", ["System Notification"])
        if isinstance(channels, list):
            notification["channels"] = channels
        else:
            notification["channels"] = ["System Notification"]
        
        # Event types
        event = params.get("event", "New")
        if event in ["New", "Value Change", "Custom"]:
            notification["event"] = event
        
        if event == "Value Change":
            notification["value_changed"] = params.get("value_changed")
        
        # Create the notification
        doc = frappe.get_doc(notification)
        doc.insert()
        frappe.db.commit()
        
        return {
            "created": True,
            "notification": name,
            "document_type": document_type,
            "link": frappe.utils.get_url_to_form("Notification", name),
            "message": f"Notification '{name}' created for {document_type}"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Create Notification Error")
        return {"error": f"Failed to create notification: {str(e)}"}

def modify_notification(params, user):
    """Modify an existing notification"""
    try:
        name = params.get("name")
        
        if not name:
            return {"error": "Notification name required"}
        
        if not frappe.db.exists("Notification", name):
            return {"error": f"Notification '{name}' not found"}
        
        doc = frappe.get_doc("Notification", name)
        
        # Update fields
        if params.get("subject"):
            doc.subject = params.get("subject")
        if params.get("message"):
            doc.message = params.get("message")
        if params.get("condition"):
            doc.condition = params.get("condition")
        if params.get("document_type"):
            if not frappe.db.exists("DocType", params.get("document_type")):
                return {"error": f"DocType '{params.get('document_type')}' not found"}
            doc.document_type = params.get("document_type")
        if params.get("enabled") is not None:
            doc.enabled = params.get("enabled")
        if params.get("event"):
            doc.event = params.get("event")
        if params.get("value_changed"):
            doc.value_changed = params.get("value_changed")
        
        doc.save()
        frappe.db.commit()
        
        return {
            "updated": True,
            "notification": name,
            "link": frappe.utils.get_url_to_form("Notification", name),
            "message": f"Notification '{name}' updated successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Modify Notification Error")
        return {"error": f"Failed to modify notification: {str(e)}"}

def delete_notification(params, user):
    """Delete a notification"""
    try:
        name = params.get("name")
        
        if not name:
            return {"error": "Notification name required"}
        
        if not frappe.db.exists("Notification", name):
            return {"error": f"Notification '{name}' not found"}
        
        frappe.delete_doc("Notification", name)
        frappe.db.commit()
        
        return {
            "deleted": True,
            "notification": name,
            "message": f"Notification '{name}' deleted successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Delete Notification Error")
        return {"error": f"Failed to delete notification: {str(e)}"}

def list_notifications(params, user):
    """List notifications"""
    try:
        document_type = params.get("document_type")
        enabled = params.get("enabled")
        
        filters = {}
        if document_type:
            if not frappe.db.exists("DocType", document_type):
                return {"error": f"DocType '{document_type}' not found"}
            filters["document_type"] = document_type
        
        if enabled is not None:
            filters["enabled"] = 1 if enabled else 0
        
        notifications = frappe.get_list(
            "Notification",
            filters=filters,
            fields=["name", "document_type", "enabled", "event", "subject", "modified"],
            order_by="name"
        )
        
        return {
            "query_result": True,
            "notifications": notifications,
            "count": len(notifications),
            "message": f"Found {len(notifications)} notifications"
        }
        
    except Exception as e:
        return {"error": f"Failed to list notifications: {str(e)}"}

def test_notification(params, user):
    """Test a notification"""
    try:
        name = params.get("name")
        docname = params.get("docname")
        
        if not name:
            return {"error": "Notification name required"}
        
        if not frappe.db.exists("Notification", name):
            return {"error": f"Notification '{name}' not found"}
        
        notification = frappe.get_doc("Notification", name)
        document_type = notification.document_type
        
        # Get a document to test with
        if docname and frappe.db.exists(document_type, docname):
            doc = frappe.get_doc(document_type, docname)
        else:
            # Get the latest document
            docs = frappe.get_list(document_type, limit=1)
            if docs:
                doc = frappe.get_doc(document_type, docs[0].name)
            else:
                return {"error": f"No documents found in '{document_type}' for testing"}
        
        # Send the notification
        try:
            notification.send(doc)
            return {
                "tested": True,
                "notification": name,
                "document": doc.name,
                "message": f"Notification '{name}' sent successfully for {document_type} '{doc.name}'"
            }
        except Exception as e:
            return {
                "tested": False,
                "notification": name,
                "error": str(e),
                "message": f"Notification test failed: {str(e)}"
            }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Test Notification Error")
        return {"error": f"Failed to test notification: {str(e)}"}

def enable_notification(params, user):
    """Enable a notification"""
    try:
        name = params.get("name")
        
        if not name:
            return {"error": "Notification name required"}
        
        if not frappe.db.exists("Notification", name):
            return {"error": f"Notification '{name}' not found"}
        
        doc = frappe.get_doc("Notification", name)
        doc.enabled = 1
        doc.save()
        frappe.db.commit()
        
        return {
            "updated": True,
            "notification": name,
            "status": "enabled",
            "message": f"Notification '{name}' enabled successfully"
        }
        
    except Exception as e:
        return {"error": f"Failed to enable notification: {str(e)}"}

def disable_notification(params, user):
    """Disable a notification"""
    try:
        name = params.get("name")
        
        if not name:
            return {"error": "Notification name required"}
        
        if not frappe.db.exists("Notification", name):
            return {"error": f"Notification '{name}' not found"}
        
        doc = frappe.get_doc("Notification", name)
        doc.enabled = 0
        doc.save()
        frappe.db.commit()
        
        return {
            "updated": True,
            "notification": name,
            "status": "disabled",
            "message": f"Notification '{name}' disabled successfully"
        }
        
    except Exception as e:
        return {"error": f"Failed to disable notification: {str(e)}"}