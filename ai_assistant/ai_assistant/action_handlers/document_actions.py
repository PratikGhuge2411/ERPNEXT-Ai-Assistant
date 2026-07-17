# action_handlers/document_actions.py
import frappe

def create_document(doctype, values, user=None):
    """Create a new document with validation"""
    
    if not frappe.db.exists("DocType", doctype):
        return {"error": f"DocType '{doctype}' not found"}
    
    # Check mandatory fields
    meta = frappe.get_meta(doctype)
    mandatory_fields = [df.fieldname for df in meta.fields if df.reqd]
    missing = [f for f in mandatory_fields if f not in values or not values[f]]
    
    if missing:
        return {
            "error": f"Missing required fields: {', '.join(missing)}",
            "missing_fields": missing,
            "status": "clarify"
        }
    
    # Type validation
    for fieldname, value in values.items():
        df = meta.get_field(fieldname)
        if df:
            # Validate based on fieldtype
            if df.fieldtype == "Date" and value:
                try:
                    frappe.utils.getdate(value)
                except:
                    return {"error": f"Invalid date format for '{fieldname}'"}
            
            if df.fieldtype == "Int" and value:
                try:
                    int(value)
                except:
                    return {"error": f"'{fieldname}' must be an integer"}
            
            if df.fieldtype == "Float" and value:
                try:
                    float(value)
                except:
                    return {"error": f"'{fieldname}' must be a number"}
    
    # Create document
    try:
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

def update_document(doctype, docname, values, user=None):
    """Update an existing document"""
    
    if not frappe.db.exists(doctype, docname):
        return {"error": f"Document '{docname}' not found in {doctype}"}
    
    try:
        doc = frappe.get_doc(doctype, docname)
        
        # Check permissions
        if not doc.has_permission("write"):
            return {"error": "You don't have permission to edit this document"}
        
        # Update values
        for fieldname, value in values.items():
            if hasattr(doc, fieldname):
                setattr(doc, fieldname, value)
        
        doc.save()
        frappe.db.commit()
        
        return {
            "updated": True,
            "doctype": doctype,
            "docname": docname,
            "link": frappe.utils.get_url_to_form(doctype, docname),
            "message": f"{doctype} '{docname}' updated successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Document Update Error")
        return {"error": f"Failed to update document: {str(e)}"}

def delete_document(doctype, docname, user=None):
    """Delete a document with link checking"""
    
    if not frappe.db.exists(doctype, docname):
        return {"error": f"Document '{docname}' not found"}
    
    try:
        # Check if document is linked elsewhere
        links = frappe.get_linked_doctypes(doctype, docname)
        if links:
            return {
                "error": f"Cannot delete - document is linked to other records",
                "linked_to": links[:5]  # Show first 5 links
            }
        
        # Check permissions
        doc = frappe.get_doc(doctype, docname)
        if not doc.has_permission("delete"):
            return {"error": "You don't have permission to delete this document"}
        
        frappe.delete_doc(doctype, docname)
        frappe.db.commit()
        
        return {
            "deleted": True,
            "doctype": doctype,
            "docname": docname,
            "message": f"{doctype} '{docname}' has been deleted"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Document Deletion Error")
        return {"error": f"Failed to delete document: {str(e)}"}