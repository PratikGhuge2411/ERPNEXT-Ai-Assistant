# action_handlers/dashboard_actions.py
import frappe
import json
from frappe.desk.doctype.dashboard.dashboard import Dashboard
from frappe.desk.doctype.dashboard_chart.dashboard_chart import DashboardChart

def manage_dashboard(params, user):
    """
    Main entry point for dashboard management
    """
    try:
        action = params.get("action")  # create, modify, delete, list, get, add_chart, remove_chart
        
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required for dashboard management"}
        
        if action == "create":
            return create_dashboard(params, user)
        elif action == "modify":
            return modify_dashboard(params, user)
        elif action == "delete":
            return delete_dashboard(params, user)
        elif action == "list":
            return list_dashboards(params, user)
        elif action == "get":
            return get_dashboard(params, user)
        elif action == "add_chart":
            return add_chart_to_dashboard(params, user)
        elif action == "remove_chart":
            return remove_chart_from_dashboard(params, user)
        elif action == "create_chart":
            return create_chart(params, user)
        elif action == "modify_chart":
            return modify_chart(params, user)
        elif action == "delete_chart":
            return delete_chart(params, user)
        elif action == "list_charts":
            return list_charts(params, user)
        elif action == "get_chart":
            return get_chart(params, user)
        else:
            return {
                "status": "clarify",
                "question": "What dashboard action would you like to perform? (create, modify, delete, list, add_chart, create_chart)",
                "pending_action": "manage_dashboard",
                "pending_params": params
            }
            
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Dashboard Management Error")
        return {"error": f"Dashboard management failed: {str(e)}"}

def create_dashboard(params, user):
    """Create a new dashboard"""
    try:
        name = params.get("name")
        dashboard_name = params.get("dashboard_name") or name
        is_standard = params.get("is_standard", 0)
        charts = params.get("charts", [])
        links = params.get("links", [])
        
        if not name:
            return {
                "status": "clarify",
                "question": "What would you like to name the dashboard?",
                "pending_action": "manage_dashboard",
                "pending_params": params
            }
        
        if frappe.db.exists("Dashboard", name):
            return {"error": f"Dashboard '{name}' already exists"}
        
        # Create dashboard
        dashboard = frappe.get_doc({
            "doctype": "Dashboard",
            "name": name,
            "dashboard_name": dashboard_name,
            "is_standard": is_standard,
            "charts": charts,
            "links": links
        })
        dashboard.insert(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "created": True,
            "dashboard": name,
            "dashboard_name": dashboard_name,
            "link": frappe.utils.get_url_to_form("Dashboard", name),
            "message": f"Dashboard '{dashboard_name}' created successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Create Dashboard Error")
        return {"error": f"Failed to create dashboard: {str(e)}"}

def modify_dashboard(params, user):
    """Modify an existing dashboard"""
    try:
        name = params.get("name")
        dashboard_name = params.get("dashboard_name")
        is_standard = params.get("is_standard")
        
        if not name:
            return {"error": "Dashboard name required"}
        
        if not frappe.db.exists("Dashboard", name):
            return {"error": f"Dashboard '{name}' not found"}
        
        doc = frappe.get_doc("Dashboard", name)
        
        if dashboard_name:
            doc.dashboard_name = dashboard_name
        if is_standard is not None:
            doc.is_standard = is_standard
        
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "updated": True,
            "dashboard": name,
            "link": frappe.utils.get_url_to_form("Dashboard", name),
            "message": f"Dashboard '{name}' updated successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Modify Dashboard Error")
        return {"error": f"Failed to modify dashboard: {str(e)}"}

def delete_dashboard(params, user):
    """Delete a dashboard"""
    try:
        name = params.get("name")
        
        if not name:
            return {"error": "Dashboard name required"}
        
        if not frappe.db.exists("Dashboard", name):
            return {"error": f"Dashboard '{name}' not found"}
        
        frappe.delete_doc("Dashboard", name)
        frappe.db.commit()
        
        return {
            "deleted": True,
            "dashboard": name,
            "message": f"Dashboard '{name}' deleted successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Delete Dashboard Error")
        return {"error": f"Failed to delete dashboard: {str(e)}"}

def list_dashboards(params, user):
    """List all dashboards"""
    try:
        is_standard = params.get("is_standard")
        
        filters = {}
        if is_standard is not None:
            filters["is_standard"] = 1 if is_standard else 0
        
        dashboards = frappe.get_list(
            "Dashboard",
            filters=filters,
            fields=["name", "dashboard_name", "is_standard", "modified", "modified_by"],
            order_by="name"
        )
        
        return {
            "query_result": True,
            "dashboards": dashboards,
            "count": len(dashboards),
            "message": f"Found {len(dashboards)} dashboards"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - List Dashboards Error")
        return {"error": f"Failed to list dashboards: {str(e)}"}

def get_dashboard(params, user):
    """Get details of a specific dashboard"""
    try:
        name = params.get("name")
        
        if not name:
            return {"error": "Dashboard name required"}
        
        if not frappe.db.exists("Dashboard", name):
            return {"error": f"Dashboard '{name}' not found"}
        
        doc = frappe.get_doc("Dashboard", name)
        
        return {
            "query_result": True,
            "dashboard": {
                "name": doc.name,
                "dashboard_name": doc.dashboard_name,
                "is_standard": doc.is_standard,
                "charts": doc.charts,
                "links": doc.links,
                "modified": doc.modified,
                "modified_by": doc.modified_by
            },
            "message": f"Dashboard '{name}' details retrieved"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Get Dashboard Error")
        return {"error": f"Failed to get dashboard: {str(e)}"}

def add_chart_to_dashboard(params, user):
    """Add a chart to a dashboard"""
    try:
        dashboard_name = params.get("dashboard")
        chart_name = params.get("chart")
        width = params.get("width", 4)  # 1-4 columns
        height = params.get("height", 3)
        
        if not dashboard_name or not chart_name:
            return {
                "status": "clarify",
                "question": "Please provide dashboard name and chart name",
                "pending_action": "manage_dashboard",
                "pending_params": params
            }
        
        if not frappe.db.exists("Dashboard", dashboard_name):
            return {"error": f"Dashboard '{dashboard_name}' not found"}
        
        if not frappe.db.exists("Dashboard Chart", chart_name):
            return {"error": f"Chart '{chart_name}' not found"}
        
        doc = frappe.get_doc("Dashboard", dashboard_name)
        
        # Check if chart already exists
        for chart in doc.charts:
            if chart.chart == chart_name:
                return {"error": f"Chart '{chart_name}' already in dashboard"}
        
        # Add chart
        doc.append("charts", {
            "chart": chart_name,
            "width": width,
            "height": height
        })
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "updated": True,
            "dashboard": dashboard_name,
            "chart": chart_name,
            "link": frappe.utils.get_url_to_form("Dashboard", dashboard_name),
            "message": f"Chart '{chart_name}' added to dashboard '{dashboard_name}'"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Add Chart Error")
        return {"error": f"Failed to add chart: {str(e)}"}

def remove_chart_from_dashboard(params, user):
    """Remove a chart from a dashboard"""
    try:
        dashboard_name = params.get("dashboard")
        chart_name = params.get("chart")
        
        if not dashboard_name or not chart_name:
            return {"error": "Dashboard name and chart name required"}
        
        if not frappe.db.exists("Dashboard", dashboard_name):
            return {"error": f"Dashboard '{dashboard_name}' not found"}
        
        doc = frappe.get_doc("Dashboard", dashboard_name)
        
        # Find and remove chart
        chart_removed = False
        for i, chart in enumerate(doc.charts):
            if chart.chart == chart_name:
                doc.charts.pop(i)
                chart_removed = True
                break
        
        if not chart_removed:
            return {"error": f"Chart '{chart_name}' not found in dashboard"}
        
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "updated": True,
            "dashboard": dashboard_name,
            "chart": chart_name,
            "message": f"Chart '{chart_name}' removed from dashboard '{dashboard_name}'"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Remove Chart Error")
        return {"error": f"Failed to remove chart: {str(e)}"}

def create_chart(params, user):
    """Create a new dashboard chart"""
    try:
        name = params.get("name")
        chart_name = params.get("chart_name") or name
        chart_type = params.get("chart_type", "Bar")
        document_type = params.get("document_type")
        based_on = params.get("based_on")
        value_based_on = params.get("value_based_on")
        filters = params.get("filters", {})
        number_of_groups = params.get("number_of_groups", 10)
        
        if not name or not document_type:
            return {
                "status": "clarify",
                "question": "Please provide chart name and document type",
                "pending_action": "manage_dashboard",
                "pending_params": params
            }
        
        if not frappe.db.exists("DocType", document_type):
            return {"error": f"DocType '{document_type}' not found"}
        
        if frappe.db.exists("Dashboard Chart", name):
            return {"error": f"Chart '{name}' already exists"}
        
        # Create chart
        chart = frappe.get_doc({
            "doctype": "Dashboard Chart",
            "name": name,
            "chart_name": chart_name,
            "type": chart_type,
            "document_type": document_type,
            "based_on": based_on,
            "value_based_on": value_based_on,
            "filters_json": json.dumps(filters),
            "number_of_groups": number_of_groups
        })
        chart.insert(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "created": True,
            "chart": name,
            "chart_name": chart_name,
            "chart_type": chart_type,
            "document_type": document_type,
            "link": frappe.utils.get_url_to_form("Dashboard Chart", name),
            "message": f"Chart '{chart_name}' created successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Create Chart Error")
        return {"error": f"Failed to create chart: {str(e)}"}

def modify_chart(params, user):
    """Modify an existing chart"""
    try:
        name = params.get("name")
        
        if not name:
            return {"error": "Chart name required"}
        
        if not frappe.db.exists("Dashboard Chart", name):
            return {"error": f"Chart '{name}' not found"}
        
        doc = frappe.get_doc("Dashboard Chart", name)
        
        # Update fields
        if params.get("chart_name"):
            doc.chart_name = params.get("chart_name")
        if params.get("chart_type"):
            doc.type = params.get("chart_type")
        if params.get("document_type"):
            if not frappe.db.exists("DocType", params.get("document_type")):
                return {"error": f"DocType '{params.get('document_type')}' not found"}
            doc.document_type = params.get("document_type")
        if params.get("based_on"):
            doc.based_on = params.get("based_on")
        if params.get("value_based_on"):
            doc.value_based_on = params.get("value_based_on")
        if params.get("filters"):
            doc.filters_json = json.dumps(params.get("filters"))
        if params.get("number_of_groups"):
            doc.number_of_groups = params.get("number_of_groups")
        
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "updated": True,
            "chart": name,
            "link": frappe.utils.get_url_to_form("Dashboard Chart", name),
            "message": f"Chart '{name}' updated successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Modify Chart Error")
        return {"error": f"Failed to modify chart: {str(e)}"}

def delete_chart(params, user):
    """Delete a chart"""
    try:
        name = params.get("name")
        
        if not name:
            return {"error": "Chart name required"}
        
        if not frappe.db.exists("Dashboard Chart", name):
            return {"error": f"Chart '{name}' not found"}
        
        frappe.delete_doc("Dashboard Chart", name)
        frappe.db.commit()
        
        return {
            "deleted": True,
            "chart": name,
            "message": f"Chart '{name}' deleted successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Delete Chart Error")
        return {"error": f"Failed to delete chart: {str(e)}"}

def list_charts(params, user):
    """List all charts"""
    try:
        document_type = params.get("document_type")
        chart_type = params.get("chart_type")
        
        filters = {}
        if document_type:
            filters["document_type"] = document_type
        if chart_type:
            filters["type"] = chart_type
        
        charts = frappe.get_list(
            "Dashboard Chart",
            filters=filters,
            fields=["name", "chart_name", "type", "document_type", "modified", "modified_by"],
            order_by="name"
        )
        
        return {
            "query_result": True,
            "charts": charts,
            "count": len(charts),
            "message": f"Found {len(charts)} charts"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - List Charts Error")
        return {"error": f"Failed to list charts: {str(e)}"}

def get_chart(params, user):
    """Get details of a specific chart"""
    try:
        name = params.get("name")
        
        if not name:
            return {"error": "Chart name required"}
        
        if not frappe.db.exists("Dashboard Chart", name):
            return {"error": f"Chart '{name}' not found"}
        
        doc = frappe.get_doc("Dashboard Chart", name)
        
        return {
            "query_result": True,
            "chart": {
                "name": doc.name,
                "chart_name": doc.chart_name,
                "type": doc.type,
                "document_type": doc.document_type,
                "based_on": doc.based_on,
                "value_based_on": doc.value_based_on,
                "filters": json.loads(doc.filters_json) if doc.filters_json else {},
                "number_of_groups": doc.number_of_groups,
                "modified": doc.modified,
                "modified_by": doc.modified_by
            },
            "message": f"Chart '{name}' details retrieved"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Get Chart Error")
        return {"error": f"Failed to get chart: {str(e)}"}

# Additional chart types
def create_chart_from_query(params, user):
    """Create a chart from a custom query"""
    try:
        name = params.get("name")
        chart_name = params.get("chart_name") or name
        query = params.get("query")
        chart_type = params.get("chart_type", "Bar")
        
        if not name or not query:
            return {
                "status": "clarify",
                "question": "Please provide chart name and query",
                "pending_action": "manage_dashboard",
                "pending_params": params
            }
        
        if frappe.db.exists("Dashboard Chart", name):
            return {"error": f"Chart '{name}' already exists"}
        
        # Create chart with custom query
        chart = frappe.get_doc({
            "doctype": "Dashboard Chart",
            "name": name,
            "chart_name": chart_name,
            "type": chart_type,
            "custom_query": query,
            "custom_options": params.get("custom_options", "")
        })
        chart.insert(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "created": True,
            "chart": name,
            "chart_name": chart_name,
            "chart_type": chart_type,
            "link": frappe.utils.get_url_to_form("Dashboard Chart", name),
            "message": f"Chart '{chart_name}' created from query successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Create Chart From Query Error")
        return {"error": f"Failed to create chart: {str(e)}"}