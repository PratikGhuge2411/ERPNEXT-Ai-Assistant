# action_handlers/doctype_actions.py
import frappe
import json

def create_doctype(name, module, fields, autoname=None, is_child_table=False, user=None):
    """Create a new DocType with complete customization"""
    
    if "System Manager" not in frappe.get_roles(user):
        return {"error": "System Manager role required"}
    
    if frappe.db.exists("DocType", name):
        return {"error": f"DocType '{name}' already exists"}
    
    # Process fields with validation
    doc_fields = []
    for f in fields:
        fieldtype = f.get("fieldtype", "Data")
        
        # Validate fieldtype
        valid_fieldtypes = ["Data", "Int", "Float", "Currency", "Date", "Datetime",
                           "Select", "Text", "Small Text", "Check", "Link", "Attach",
                           "Table", "Table MultiSelect", "Table Multiselect"]
        
        if fieldtype not in valid_fieldtypes:
            return {"error": f"Invalid fieldtype '{fieldtype}'"}
        
        # Build field definition
        field_def = {
            "fieldname": f.get("fieldname"),
            "label": f.get("label", f.get("fieldname").title()),
            "fieldtype": fieldtype,
            "reqd": f.get("reqd", 0),
            "unique": f.get("unique", 0),
            "options": f.get("options", ""),
            "default": f.get("default", ""),
            "bold": f.get("bold", 0),
            "hidden": f.get("hidden", 0),
            "read_only": f.get("read_only", 0),
            "in_list_view": f.get("in_list_view", 0),
            "in_standard_filter": f.get("in_standard_filter", 0),
            "in_global_search": f.get("in_global_search", 0),
            "depends_on": f.get("depends_on", ""),
            "mandatory_depends_on": f.get("mandatory_depends_on", ""),
            "read_only_depends_on": f.get("read_only_depends_on", ""),
            "allow_on_submit": f.get("allow_on_submit", 0),
            "translatable": f.get("translatable", 0),
        }
        doc_fields.append(field_def)
    
    # Build the DocType
    try:
        doc = frappe.get_doc({
            "doctype": "DocType",
            "name": name,
            "module": module,
            "custom": 1,
            "autoname": autoname or "field:" + (fields[0]["fieldname"] if fields else "title"),
            "fields": doc_fields,
            "is_child_table": is_child_table,
            "permissions": [
                {
                    "role": "System Manager",
                    "read": 1, "write": 1, "create": 1, "delete": 1,
                    "share": 1, "export": 1, "import": 1,
                    "email": 1, "print": 1, "report": 1, "select": 1
                }
            ],
            "naming_series": f"{name}-.#####" if not autoname else None,
            "title_field": fields[0]["fieldname"] if fields else None,
            "search_fields": ", ".join([f["fieldname"] for f in fields[:3]]),
        })
        
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "created": True,
            "doctype": name,
            "link": frappe.utils.get_url_to_form("DocType", name),
            "message": f"DocType '{name}' created successfully with {len(fields)} fields"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - DocType Creation Error")
        return {"error": f"Failed to create DocType: {str(e)}"}

def modify_doctype(doctype, add_fields=None, remove_fields=None, modify_fields=None, user=None):
    """Add, remove, or modify fields in an existing DocType"""
    
    if "System Manager" not in frappe.get_roles(user):
        return {"error": "System Manager role required"}
    
    if not frappe.db.exists("DocType", doctype):
        return {"error": f"DocType '{doctype}' not found"}
    
    doc = frappe.get_doc("DocType", doctype)
    
    # Add new fields
    if add_fields:
        for field_def in add_fields:
            field = {
                "fieldname": field_def.get("fieldname"),
                "label": field_def.get("label", field_def["fieldname"].title()),
                "fieldtype": field_def.get("fieldtype", "Data"),
                "reqd": field_def.get("reqd", 0),
                "options": field_def.get("options", "")
            }
            doc.append("fields", field)
    
    # Remove fields
    if remove_fields:
        for fieldname in remove_fields:
            for i, field in enumerate(doc.fields):
                if field.fieldname == fieldname:
                    doc.fields.pop(i)
                    break
    
    # Modify existing fields
    if modify_fields:
        for modify_def in modify_fields:
            fieldname = modify_def.get("fieldname")
            for field in doc.fields:
                if field.fieldname == fieldname:
                    # Update field properties
                    for key, value in modify_def.items():
                        if key != "fieldname":
                            setattr(field, key, value)
                    break
    
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    
    return {
        "modified": True,
        "doctype": doctype,
        "message": f"DocType '{doctype}' modified successfully",
        "link": frappe.utils.get_url_to_form("DocType", doctype)
    }