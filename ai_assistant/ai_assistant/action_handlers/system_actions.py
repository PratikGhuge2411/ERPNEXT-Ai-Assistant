# action_handlers/system_actions.py
import frappe
import json

def manage_system(params, user):
    """
    Main entry point for system management
    """
    try:
        action = params.get("action")  # clear_cache, rebuild_website, etc.
        
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required for system management"}
        
        if action == "clear_cache":
            return clear_cache(params, user)
        elif action == "rebuild_website":
            return rebuild_website(params, user)
        elif action == "show_system_info":
            return show_system_info(params, user)
        elif action == "show_site_info":
            return show_site_info(params, user)
        elif action == "list_doctypes":
            return list_doctypes(params, user)
        elif action == "list_users":
            return list_users(params, user)
        elif action == "get_settings":
            return get_settings(params, user)
        elif action == "set_setting":
            return set_setting(params, user)
        else:
            return {
                "status": "clarify",
                "question": "What system action would you like to perform? (clear_cache, rebuild_website, list_doctypes, list_users)",
                "pending_action": "manage_system",
                "pending_params": params
            }
            
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - System Management Error")
        return {"error": f"System management failed: {str(e)}"}

def clear_cache(params, user):
    """Clear Frappe cache"""
    try:
        frappe.clear_cache()
        return {
            "action": "clear_cache",
            "message": "Cache cleared successfully"
        }
    except Exception as e:
        return {"error": f"Failed to clear cache: {str(e)}"}

def rebuild_website(params, user):
    """Rebuild website"""
    try:
        from frappe.website.render import clear_cache as clear_website_cache
        clear_website_cache()
        return {
            "action": "rebuild_website",
            "message": "Website rebuilt successfully"
        }
    except Exception as e:
        return {"error": f"Failed to rebuild website: {str(e)}"}

def show_system_info(params, user):
    """Show system information"""
    try:
        import frappe
        import os
        import platform
        import sys
        
        info = {
            "frappe_version": frappe.__version__,
            "python_version": sys.version,
            "platform": platform.platform(),
            "site": frappe.local.site,
            "database": frappe.db.db_type,
            "installed_apps": frappe.get_installed_apps(),
            "server": os.environ.get("SERVER_SOFTWARE", "Unknown")
        }
        
        return {
            "query_result": True,
            "system_info": info,
            "message": "System information retrieved"
        }
        
    except Exception as e:
        return {"error": f"Failed to get system info: {str(e)}"}

def show_site_info(params, user):
    """Show site information"""
    try:
        site_info = {
            "site": frappe.local.site,
            "site_name": frappe.db.get_single_value("System Settings", "site_name"),
            "site_description": frappe.db.get_single_value("System Settings", "site_description"),
            "timezone": frappe.db.get_single_value("System Settings", "time_zone"),
            "date_format": frappe.db.get_single_value("System Settings", "date_format"),
            "time_format": frappe.db.get_single_value("System Settings", "time_format"),
            "currency": frappe.db.get_single_value("System Settings", "currency"),
            "float_precision": frappe.db.get_single_value("System Settings", "float_precision"),
            "company": frappe.db.get_single_value("Global Defaults", "default_company"),
        }
        
        return {
            "query_result": True,
            "site_info": site_info,
            "message": "Site information retrieved"
        }
        
    except Exception as e:
        return {"error": f"Failed to get site info: {str(e)}"}

def list_doctypes(params, user):
    """List all doctypes"""
    try:
        module = params.get("module")
        is_custom = params.get("is_custom")
        
        filters = {}
        if module:
            filters["module"] = module
        if is_custom is not None:
            filters["custom"] = 1 if is_custom else 0
        
        doctypes = frappe.get_list(
            "DocType",
            filters=filters,
            fields=["name", "module", "custom", "istable", "is_child_table", "naming_series"],
            order_by="name",
            limit=100
        )
        
        return {
            "query_result": True,
            "doctypes": doctypes,
            "count": len(doctypes),
            "message": f"Found {len(doctypes)} doctypes"
        }
        
    except Exception as e:
        return {"error": f"Failed to list doctypes: {str(e)}"}

def list_users(params, user):
    """List users"""
    try:
        role = params.get("role")
        enabled = params.get("enabled")
        
        filters = {}
        if role:
            filters["role"] = role
        if enabled is not None:
            filters["enabled"] = 1 if enabled else 0
        
        users = frappe.get_list(
            "User",
            filters=filters,
            fields=["name", "full_name", "enabled", "user_type", "modified"],
            order_by="full_name",
            limit=100
        )
        
        return {
            "query_result": True,
            "users": users,
            "count": len(users),
            "message": f"Found {len(users)} users"
        }
        
    except Exception as e:
        return {"error": f"Failed to list users: {str(e)}"}

def get_settings(params, user):
    """Get system settings"""
    try:
        setting_type = params.get("type", "all")
        
        if setting_type == "all":
            # Get all system settings
            settings = frappe.get_single("System Settings").as_dict()
            global_defaults = frappe.get_single("Global Defaults").as_dict()
            
            return {
                "query_result": True,
                "system_settings": settings,
                "global_defaults": global_defaults,
                "message": "Settings retrieved"
            }
        else:
            # Get specific setting
            value = frappe.db.get_single_value("System Settings", setting_type)
            return {
                "query_result": True,
                "setting": setting_type,
                "value": value,
                "message": f"Setting '{setting_type}' = {value}"
            }
        
    except Exception as e:
        return {"error": f"Failed to get settings: {str(e)}"}

def set_setting(params, user):
    """Set a system setting"""
    try:
        setting = params.get("setting")
        value = params.get("value")
        
        if not setting:
            return {"error": "Setting name required"}
        
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required"}
        
        # Set the value
        frappe.db.set_value("System Settings", "System Settings", setting, value)
        frappe.db.commit()
        
        return {
            "updated": True,
            "setting": setting,
            "value": value,
            "message": f"Setting '{setting}' set to '{value}'"
        }
        
    except Exception as e:
        return {"error": f"Failed to set setting: {str(e)}"}