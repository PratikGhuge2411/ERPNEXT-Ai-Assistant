# action_handlers/permission_actions.py
import frappe
import json

def manage_permissions(params, user):
    """
    Main entry point for permission management
    """
    try:
        action = params.get("action")  # add_role, remove_role, set_permission, create_role, delete_role
        role = params.get("role")
        doctype = params.get("doctype")
        permissions = params.get("permissions", {})
        
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required for permission management"}
        
        if action == "create_role":
            return create_role(params, user)
        elif action == "delete_role":
            return delete_role(params, user)
        elif action == "add_user_to_role":
            return add_user_to_role(params, user)
        elif action == "remove_user_from_role":
            return remove_user_from_role(params, user)
        elif action == "set_permission":
            return set_permission(params, user)
        elif action == "list_permissions":
            return list_permissions(params, user)
        elif action == "get_roles":
            return get_roles(params, user)
        else:
            return {
                "status": "clarify",
                "question": "What permission action would you like to perform? (create_role, set_permission, add_user_to_role, list_permissions)",
                "pending_action": "manage_permissions",
                "pending_params": params
            }
            
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Permission Management Error")
        return {"error": f"Permission management failed: {str(e)}"}

def create_role(params, user):
    """Create a new role"""
    try:
        role_name = params.get("role_name")
        
        if not role_name:
            return {"error": "Role name required"}
        
        if frappe.db.exists("Role", role_name):
            return {"error": f"Role '{role_name}' already exists"}
        
        # Create the role
        doc = frappe.get_doc({
            "doctype": "Role",
            "role_name": role_name,
            "desk_access": params.get("desk_access", 1),
            "is_custom": 1
        })
        doc.insert()
        frappe.db.commit()
        
        return {
            "created": True,
            "role": role_name,
            "link": frappe.utils.get_url_to_form("Role", role_name),
            "message": f"Role '{role_name}' created successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Create Role Error")
        return {"error": f"Failed to create role: {str(e)}"}

def delete_role(params, user):
    """Delete a role"""
    try:
        role_name = params.get("role_name")
        
        if not role_name:
            return {"error": "Role name required"}
        
        # Prevent deleting system roles
        system_roles = ["Administrator", "System Manager", "Guest", "All", "Website User"]
        if role_name in system_roles:
            return {"error": f"Cannot delete system role: '{role_name}'"}
        
        if not frappe.db.exists("Role", role_name):
            return {"error": f"Role '{role_name}' not found"}
        
        # Check if role is assigned to any users
        users_with_role = frappe.get_list("User", filters={"role": role_name}, limit=1)
        if users_with_role:
            return {"error": f"Role '{role_name}' is assigned to users. Remove users first."}
        
        frappe.delete_doc("Role", role_name)
        frappe.db.commit()
        
        return {
            "deleted": True,
            "role": role_name,
            "message": f"Role '{role_name}' deleted successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Delete Role Error")
        return {"error": f"Failed to delete role: {str(e)}"}

def add_user_to_role(params, user):
    """Add a user to a role"""
    try:
        user_email = params.get("user")
        role_name = params.get("role")
        
        if not user_email or not role_name:
            return {"error": "User email and role name required"}
        
        if not frappe.db.exists("User", user_email):
            return {"error": f"User '{user_email}' not found"}
        
        if not frappe.db.exists("Role", role_name):
            return {"error": f"Role '{role_name}' not found"}
        
        # Get user document
        user_doc = frappe.get_doc("User", user_email)
        
        # Check if user already has the role
        for role in user_doc.roles:
            if role.role == role_name:
                return {"error": f"User '{user_email}' already has role '{role_name}'"}
        
        # Add the role
        user_doc.append("roles", {"role": role_name})
        user_doc.save()
        frappe.db.commit()
        
        return {
            "added": True,
            "user": user_email,
            "role": role_name,
            "message": f"User '{user_email}' added to role '{role_name}' successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Add User to Role Error")
        return {"error": f"Failed to add user to role: {str(e)}"}

def remove_user_from_role(params, user):
    """Remove a user from a role"""
    try:
        user_email = params.get("user")
        role_name = params.get("role")
        
        if not user_email or not role_name:
            return {"error": "User email and role name required"}
        
        if not frappe.db.exists("User", user_email):
            return {"error": f"User '{user_email}' not found"}
        
        if not frappe.db.exists("Role", role_name):
            return {"error": f"Role '{role_name}' not found"}
        
        # Prevent removing last System Manager
        if role_name == "System Manager":
            system_managers = frappe.get_list("User", filters={"role": "System Manager"})
            if len(system_managers) <= 1:
                return {"error": "Cannot remove the last System Manager"}
        
        # Get user document
        user_doc = frappe.get_doc("User", user_email)
        
        # Remove the role
        role_removed = False
        for i, role in enumerate(user_doc.roles):
            if role.role == role_name:
                user_doc.roles.pop(i)
                role_removed = True
                break
        
        if not role_removed:
            return {"error": f"User '{user_email}' does not have role '{role_name}'"}
        
        user_doc.save()
        frappe.db.commit()
        
        return {
            "removed": True,
            "user": user_email,
            "role": role_name,
            "message": f"User '{user_email}' removed from role '{role_name}' successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Remove User from Role Error")
        return {"error": f"Failed to remove user from role: {str(e)}"}

def set_permission(params, user):
    """Set permissions for a role on a doctype"""
    try:
        role = params.get("role")
        doctype = params.get("doctype")
        
        if not role or not doctype:
            return {"error": "Role and doctype required"}
        
        if not frappe.db.exists("Role", role):
            return {"error": f"Role '{role}' not found"}
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        # Get permission mapping
        perm_map = {
            "read": params.get("read", 0),
            "write": params.get("write", 0),
            "create": params.get("create", 0),
            "delete": params.get("delete", 0),
            "submit": params.get("submit", 0),
            "cancel": params.get("cancel", 0),
            "amend": params.get("amend", 0),
            "report": params.get("report", 0),
            "export": params.get("export", 0),
            "import": params.get("import", 0),
            "print": params.get("print", 0),
            "email": params.get("email", 0),
            "share": params.get("share", 0)
        }
        
        # Get the doctype document
        doc = frappe.get_doc("DocType", doctype)
        
        # Find or create permission for the role
        permission_found = False
        for perm in doc.permissions:
            if perm.role == role:
                # Update existing permission
                for key, value in perm_map.items():
                    if key in perm:
                        setattr(perm, key, value)
                permission_found = True
                break
        
        if not permission_found:
            # Create new permission
            new_perm = {
                "role": role,
                **perm_map
            }
            doc.append("permissions", new_perm)
        
        doc.save()
        frappe.db.commit()
        
        return {
            "updated": True,
            "role": role,
            "doctype": doctype,
            "permissions": perm_map,
            "message": f"Permissions for '{role}' on '{doctype}' updated successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Set Permission Error")
        return {"error": f"Failed to set permissions: {str(e)}"}

def list_permissions(params, user):
    """List permissions for a role or doctype"""
    try:
        role = params.get("role")
        doctype = params.get("doctype")
        
        if not role and not doctype:
            return {
                "status": "clarify",
                "question": "Please specify a role or doctype to list permissions for",
                "pending_action": "manage_permissions",
                "pending_params": params
            }
        
        if role and doctype:
            # Get specific permission
            if not frappe.db.exists("DocType", doctype):
                return {"error": f"DocType '{doctype}' not found"}
            
            doc = frappe.get_doc("DocType", doctype)
            perms = [p for p in doc.permissions if p.role == role]
            
            return {
                "query_result": True,
                "role": role,
                "doctype": doctype,
                "permissions": perms,
                "message": f"Permissions for '{role}' on '{doctype}'"
            }
        
        elif role:
            # List all permissions for a role
            if not frappe.db.exists("Role", role):
                return {"error": f"Role '{role}' not found"}
            
            all_perms = []
            doctypes = frappe.get_list("DocType", filters={"custom": 1})
            
            for dt in doctypes:
                doc = frappe.get_doc("DocType", dt.name)
                perms = [p for p in doc.permissions if p.role == role]
                if perms:
                    all_perms.append({
                        "doctype": dt.name,
                        "permissions": perms
                    })
            
            return {
                "query_result": True,
                "role": role,
                "doctypes_with_permissions": all_perms,
                "count": len(all_perms),
                "message": f"Permissions for '{role}' on {len(all_perms)} doctypes"
            }
        
        elif doctype:
            # List all permissions for a doctype
            if not frappe.db.exists("DocType", doctype):
                return {"error": f"DocType '{doctype}' not found"}
            
            doc = frappe.get_doc("DocType", doctype)
            
            return {
                "query_result": True,
                "doctype": doctype,
                "permissions": doc.permissions,
                "message": f"Permissions for '{doctype}'"
            }
        
    except Exception as e:
        return {"error": f"Failed to list permissions: {str(e)}"}

def get_roles(params, user):
    """Get all roles or roles for a specific user"""
    try:
        user_email = params.get("user")
        
        if user_email:
            # Get roles for a specific user
            if not frappe.db.exists("User", user_email):
                return {"error": f"User '{user_email}' not found"}
            
            user_doc = frappe.get_doc("User", user_email)
            roles = [r.role for r in user_doc.roles]
            
            return {
                "query_result": True,
                "user": user_email,
                "roles": roles,
                "count": len(roles),
                "message": f"User '{user_email}' has {len(roles)} roles"
            }
        else:
            # Get all roles
            roles = frappe.get_list("Role", fields=["name", "desk_access", "is_custom"])
            
            return {
                "query_result": True,
                "roles": roles,
                "count": len(roles),
                "message": f"Found {len(roles)} roles"
            }
        
    except Exception as e:
        return {"error": f"Failed to get roles: {str(e)}"}