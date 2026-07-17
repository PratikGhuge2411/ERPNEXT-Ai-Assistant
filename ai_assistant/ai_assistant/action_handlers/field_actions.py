# action_handlers/field_actions.py
import frappe
import json

def manage_fields(params, user):
    """
    Main entry point for field management
    """
    try:
        action = params.get("action")  # add, remove, modify, list, get
        doctype = params.get("doctype")
        
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required for field management"}
        
        if action == "add":
            return add_field_to_doctype(params, user)
        elif action == "remove":
            return remove_field_from_doctype(params, user)
        elif action == "modify":
            return modify_field_in_doctype(params, user)
        elif action == "list":
            return list_fields_in_doctype(params, user)
        elif action == "get":
            return get_field_details(params, user)
        elif action == "add_multiple":
            return add_multiple_fields(params, user)
        elif action == "reorder":
            return reorder_fields(params, user)
        else:
            return {
                "status": "clarify",
                "question": "What field action would you like to perform? (add, remove, modify, list, get, add_multiple, reorder)",
                "pending_action": "manage_fields",
                "pending_params": params
            }
            
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Field Management Error")
        return {"error": f"Field management failed: {str(e)}"}

def add_field_to_doctype(params, user):
    """Add a new field to a doctype"""
    try:
        doctype = params.get("doctype")
        fieldname = params.get("fieldname")
        label = params.get("label")
        fieldtype = params.get("fieldtype", "Data")
        options = params.get("options", "")
        reqd = params.get("reqd", 0)
        unique = params.get("unique", 0)
        default = params.get("default", "")
        in_list_view = params.get("in_list_view", 0)
        in_standard_filter = params.get("in_standard_filter", 0)
        hidden = params.get("hidden", 0)
        read_only = params.get("read_only", 0)
        bold = params.get("bold", 0)
        translatable = params.get("translatable", 0)
        
        # Validate required fields
        if not doctype or not fieldname:
            return {
                "status": "clarify",
                "question": "Please provide both doctype name and field name",
                "pending_action": "manage_fields",
                "pending_params": params
            }
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        # Reserved field names
        reserved_fields = ['name', 'creation', 'modified', 'modified_by', 'owner', 'docstatus', 'idx']
        if fieldname in reserved_fields:
            return {"error": f"Fieldname '{fieldname}' is reserved"}
        
        # Get the doctype document
        doc = frappe.get_doc("DocType", doctype)
        
        # Check if field already exists
        for existing_field in doc.fields:
            if existing_field.fieldname == fieldname:
                return {"error": f"Field '{fieldname}' already exists in '{doctype}'"}
        
        # Build the field definition
        field_def = {
            "fieldname": fieldname,
            "label": label or fieldname.title(),
            "fieldtype": fieldtype,
            "reqd": reqd,
            "unique": unique,
            "default": default,
            "in_list_view": in_list_view,
            "in_standard_filter": in_standard_filter,
            "hidden": hidden,
            "read_only": read_only,
            "bold": bold,
            "translatable": translatable,
        }
        
        # Add fieldtype-specific options
        if fieldtype in ["Select", "Link", "Table"]:
            if not options:
                if fieldtype == "Select":
                    options = "Option 1\\nOption 2\\nOption 3"
                elif fieldtype == "Link":
                    options = "DocType"
                elif fieldtype == "Table":
                    options = "Child DocType"
            field_def["options"] = options
        
        # Add field to doctype
        doc.append("fields", field_def)
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "created": True,
            "doctype": doctype,
            "field": fieldname,
            "fieldtype": fieldtype,
            "link": frappe.utils.get_url_to_form("DocType", doctype),
            "message": f"Field '{fieldname}' ({fieldtype}) added to '{doctype}' successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Add Field Error")
        return {"error": f"Failed to add field: {str(e)}"}

def add_multiple_fields(params, user):
    """Add multiple fields to a doctype at once"""
    try:
        doctype = params.get("doctype")
        fields = params.get("fields", [])
        
        if not doctype or not fields:
            return {
                "status": "clarify",
                "question": "Please provide doctype name and fields to add",
                "pending_action": "manage_fields",
                "pending_params": params
            }
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        doc = frappe.get_doc("DocType", doctype)
        added_fields = []
        skipped_fields = []
        
        for field_def in fields:
            fieldname = field_def.get("fieldname")
            fieldtype = field_def.get("fieldtype", "Data")
            
            # Check if field already exists
            exists = False
            for existing_field in doc.fields:
                if existing_field.fieldname == fieldname:
                    exists = True
                    skipped_fields.append(fieldname)
                    break
            
            if not exists:
                # Build field definition
                new_field = {
                    "fieldname": fieldname,
                    "label": field_def.get("label", fieldname.title()),
                    "fieldtype": fieldtype,
                    "reqd": field_def.get("reqd", 0),
                    "unique": field_def.get("unique", 0),
                    "default": field_def.get("default", ""),
                    "in_list_view": field_def.get("in_list_view", 0),
                    "in_standard_filter": field_def.get("in_standard_filter", 0),
                    "hidden": field_def.get("hidden", 0),
                    "read_only": field_def.get("read_only", 0),
                    "bold": field_def.get("bold", 0),
                }
                
                if field_def.get("options"):
                    new_field["options"] = field_def.get("options")
                
                doc.append("fields", new_field)
                added_fields.append(fieldname)
        
        if added_fields:
            doc.save(ignore_permissions=True)
            frappe.db.commit()
        
        return {
            "created": True,
            "doctype": doctype,
            "added_fields": added_fields,
            "skipped_fields": skipped_fields,
            "link": frappe.utils.get_url_to_form("DocType", doctype),
            "message": f"Added {len(added_fields)} fields to '{doctype}'" + (f" (skipped {len(skipped_fields)})" if skipped_fields else "")
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Add Multiple Fields Error")
        return {"error": f"Failed to add fields: {str(e)}"}

def remove_field_from_doctype(params, user):
    """Remove a field from a doctype"""
    try:
        doctype = params.get("doctype")
        fieldname = params.get("fieldname")
        
        if not doctype or not fieldname:
            return {"error": "Doctype and fieldname required"}
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        # Get the doctype document
        doc = frappe.get_doc("DocType", doctype)
        
        # Find and remove the field
        field_removed = False
        for i, field in enumerate(doc.fields):
            if field.fieldname == fieldname:
                doc.fields.pop(i)
                field_removed = True
                break
        
        if not field_removed:
            return {"error": f"Field '{fieldname}' not found in '{doctype}'"}
        
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "deleted": True,
            "doctype": doctype,
            "field": fieldname,
            "message": f"Field '{fieldname}' removed from '{doctype}' successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Remove Field Error")
        return {"error": f"Failed to remove field: {str(e)}"}

def modify_field_in_doctype(params, user):
    """Modify an existing field in a doctype"""
    try:
        doctype = params.get("doctype")
        fieldname = params.get("fieldname")
        
        if not doctype or not fieldname:
            return {"error": "Doctype and fieldname required"}
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        # Get the doctype document
        doc = frappe.get_doc("DocType", doctype)
        
        # Find the field
        target_field = None
        for field in doc.fields:
            if field.fieldname == fieldname:
                target_field = field
                break
        
        if not target_field:
            return {"error": f"Field '{fieldname}' not found in '{doctype}'"}
        
        # Update field properties
        updates = []
        if params.get("label"):
            target_field.label = params.get("label")
            updates.append(f"label='{params.get('label')}'")
        if params.get("fieldtype"):
            target_field.fieldtype = params.get("fieldtype")
            updates.append(f"type='{params.get('fieldtype')}'")
        if params.get("options") is not None:
            target_field.options = params.get("options")
            updates.append(f"options='{params.get('options')}'")
        if params.get("reqd") is not None:
            target_field.reqd = params.get("reqd")
            updates.append(f"reqd={params.get('reqd')}")
        if params.get("unique") is not None:
            target_field.unique = params.get("unique")
            updates.append(f"unique={params.get('unique')}")
        if params.get("default") is not None:
            target_field.default = params.get("default")
            updates.append(f"default='{params.get('default')}'")
        if params.get("in_list_view") is not None:
            target_field.in_list_view = params.get("in_list_view")
            updates.append(f"in_list_view={params.get('in_list_view')}")
        if params.get("hidden") is not None:
            target_field.hidden = params.get("hidden")
            updates.append(f"hidden={params.get('hidden')}")
        if params.get("read_only") is not None:
            target_field.read_only = params.get("read_only")
            updates.append(f"read_only={params.get('read_only')}")
        if params.get("bold") is not None:
            target_field.bold = params.get("bold")
            updates.append(f"bold={params.get('bold')}")
        
        if not updates:
            return {"error": "No field properties to update"}
        
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "updated": True,
            "doctype": doctype,
            "field": fieldname,
            "changes": ", ".join(updates),
            "link": frappe.utils.get_url_to_form("DocType", doctype),
            "message": f"Field '{fieldname}' updated in '{doctype}': {', '.join(updates)}"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Modify Field Error")
        return {"error": f"Failed to modify field: {str(e)}"}

def list_fields_in_doctype(params, user):
    """List all fields in a doctype"""
    try:
        doctype = params.get("doctype")
        
        if not doctype:
            return {
                "status": "clarify",
                "question": "Which doctype would you like to list fields for?",
                "pending_action": "manage_fields",
                "pending_params": params
            }
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        # Get all fields from doctype meta
        meta = frappe.get_meta(doctype)
        fields = []
        
        for field in meta.fields:
            fields.append({
                "fieldname": field.fieldname,
                "label": field.label,
                "fieldtype": field.fieldtype,
                "reqd": field.reqd,
                "unique": field.unique,
                "default": field.default,
                "in_list_view": field.in_list_view,
                "in_standard_filter": field.in_standard_filter,
                "hidden": field.hidden,
                "read_only": field.read_only,
                "options": field.options if field.options else "",
            })
        
        # Count by fieldtype
        fieldtype_count = {}
        for field in fields:
            ft = field["fieldtype"]
            fieldtype_count[ft] = fieldtype_count.get(ft, 0) + 1
        
        return {
            "query_result": True,
            "doctype": doctype,
            "fields": fields,
            "count": len(fields),
            "fieldtype_summary": fieldtype_count,
            "message": f"Found {len(fields)} fields in '{doctype}'"
        }
        
    except Exception as e:
        return {"error": f"Failed to list fields: {str(e)}"}

def get_field_details(params, user):
    """Get details of a specific field"""
    try:
        doctype = params.get("doctype")
        fieldname = params.get("fieldname")
        
        if not doctype or not fieldname:
            return {"error": "Doctype and fieldname required"}
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        meta = frappe.get_meta(doctype)
        
        for field in meta.fields:
            if field.fieldname == fieldname:
                return {
                    "query_result": True,
                    "doctype": doctype,
                    "field": {
                        "fieldname": field.fieldname,
                        "label": field.label,
                        "fieldtype": field.fieldtype,
                        "reqd": field.reqd,
                        "unique": field.unique,
                        "default": field.default,
                        "options": field.options,
                        "in_list_view": field.in_list_view,
                        "in_standard_filter": field.in_standard_filter,
                        "hidden": field.hidden,
                        "read_only": field.read_only,
                        "bold": field.bold,
                        "translatable": field.translatable,
                        "depends_on": field.depends_on,
                    },
                    "message": f"Field '{fieldname}' details from '{doctype}'"
                }
        
        return {"error": f"Field '{fieldname}' not found in '{doctype}'"}
        
    except Exception as e:
        return {"error": f"Failed to get field details: {str(e)}"}

def reorder_fields(params, user):
    """Reorder fields in a doctype"""
    try:
        doctype = params.get("doctype")
        field_order = params.get("field_order", [])  # List of fieldnames in desired order
        
        if not doctype or not field_order:
            return {
                "status": "clarify",
                "question": "Please provide doctype name and field order",
                "pending_action": "manage_fields",
                "pending_params": params
            }
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        doc = frappe.get_doc("DocType", doctype)
        
        # Create a map of fieldname to field object
        field_map = {field.fieldname: field for field in doc.fields}
        
        # Reorder fields
        new_fields = []
        for fieldname in field_order:
            if fieldname in field_map:
                new_fields.append(field_map[fieldname])
                del field_map[fieldname]
        
        # Add remaining fields
        for fieldname, field in field_map.items():
            new_fields.append(field)
        
        # Update fields
        doc.fields = new_fields
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "updated": True,
            "doctype": doctype,
            "field_order": field_order,
            "link": frappe.utils.get_url_to_form("DocType", doctype),
            "message": f"Fields reordered in '{doctype}' successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Reorder Fields Error")
        return {"error": f"Failed to reorder fields: {str(e)}"}