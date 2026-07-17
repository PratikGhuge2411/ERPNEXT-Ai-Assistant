# action_handlers/print_actions.py
import frappe
import json

def create_print_format(params, user):
    """
    Create a new print format
    """
    try:
        name = params.get("name")
        ref_doctype = params.get("ref_doctype")
        format_type = params.get("format_type", "Jinja")
        template = params.get("template")
        
        if not name or not ref_doctype:
            return {
                "status": "clarify",
                "question": "Please specify the print format name and the doctype it's for",
                "pending_action": "create_print_format",
                "pending_params": params
            }
        
        # Check permissions
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required"}
        
        if not frappe.db.exists("DocType", ref_doctype):
            return {"error": f"Doctype '{ref_doctype}' not found"}
        
        if frappe.db.exists("Print Format", name):
            return {"error": f"Print Format '{name}' already exists"}
        
        # Generate default template if not provided
        if not template:
            template = generate_default_template(ref_doctype)
        
        # Create print format
        doc = frappe.get_doc({
            "doctype": "Print Format",
            "name": name,
            "doc_type": ref_doctype,
            "print_format_type": format_type,
            "standard": 0,
            "html": template,
            "style": "",
            "font_size": "14px",
            "align_labels_right": 0,
            "show_section_headings": 1,
            "line_breaks": 1,
            "absolute_value": 0,
            "margin_top": 15,
            "margin_bottom": 15,
            "margin_left": 15,
            "margin_right": 15,
        })
        doc.insert()
        frappe.db.commit()
        
        return {
            "created": True,
            "print_format": name,
            "doctype": ref_doctype,
            "link": frappe.utils.get_url_to_form("Print Format", name),
            "message": f"Print Format '{name}' created for {ref_doctype}"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Print Format Creation Error")
        return {"error": f"Failed to create print format: {str(e)}"}

def generate_default_template(doctype):
    """Generate a default print format template"""
    try:
        meta = frappe.get_meta(doctype)
        
        # Get fields to display
        display_fields = [df for df in meta.fields if df.in_list_view and df.fieldtype not in ["Table", "Section Break", "Column Break"]]
        
        # Build HTML template
        template = """
        <style>
            .print-format {
                font-family: Arial, sans-serif;
                padding: 20px;
            }
            .print-format .header {
                text-align: center;
                border-bottom: 2px solid #000;
                padding-bottom: 10px;
                margin-bottom: 20px;
            }
            .print-format .header h1 {
                margin: 0;
                font-size: 24px;
            }
            .print-format .header .subtitle {
                color: #666;
                font-size: 12px;
            }
            .print-format .details {
                width: 100%;
                margin: 15px 0;
            }
            .print-format .details td {
                padding: 5px 10px;
                border-bottom: 1px solid #eee;
            }
            .print-format .details .label {
                font-weight: bold;
                width: 30%;
            }
            .print-format .footer {
                margin-top: 30px;
                text-align: center;
                font-size: 11px;
                color: #888;
                border-top: 1px solid #ddd;
                padding-top: 10px;
            }
        </style>
        <div class="print-format">
            <div class="header">
                <h1>{{ doc.doctype }}</h1>
                <div class="subtitle">Generated on {{ frappe.utils.now() }}</div>
            </div>
            <table class="details">
        """
        
        # Add fields
        for field in display_fields[:15]:  # Limit to 15 fields
            fieldname = field.fieldname
            label = field.label
            if fieldname not in ["modified", "created_by", "idx", "owner"]:
                template += f"""
                <tr>
                    <td class="label">{label}:</td>
                    <td>{{{{ doc.{fieldname} or "" }}}}</td>
                </tr>
                """
        
        template += """
            </table>
            <div class="footer">
                Printed from ERPNext
            </div>
        </div>
        """
        
        return template
        
    except Exception as e:
        # Return a simple template
        return """
        <div class="print-format">
            <h1>{{ doc.doctype }}</h1>
            <p><strong>Name:</strong> {{ doc.name }}</p>
            <p><strong>Created:</strong> {{ doc.creation }}</p>
            <hr>
            <p>Generated on {{ frappe.utils.now() }}</p>
        </div>
        """

def modify_print_format(params, user):
    """
    Modify an existing print format
    """
    try:
        print_format = params.get("print_format")
        template = params.get("template")
        style = params.get("style")
        font_size = params.get("font_size")
        
        if not print_format:
            return {"error": "Print format name required"}
        
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required"}
        
        if not frappe.db.exists("Print Format", print_format):
            return {"error": f"Print Format '{print_format}' not found"}
        
        doc = frappe.get_doc("Print Format", print_format)
        
        if template:
            doc.html = template
        if style:
            doc.style = style
        if font_size:
            doc.font_size = font_size
        
        doc.save()
        frappe.db.commit()
        
        return {
            "updated": True,
            "print_format": print_format,
            "message": f"Print Format '{print_format}' updated successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Print Format Modification Error")
        return {"error": f"Failed to modify print format: {str(e)}"}

def delete_print_format(params, user):
    """
    Delete a print format
    """
    try:
        print_format = params.get("print_format")
        
        if not print_format:
            return {"error": "Print format name required"}
        
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required"}
        
        if not frappe.db.exists("Print Format", print_format):
            return {"error": f"Print Format '{print_format}' not found"}
        
        frappe.delete_doc("Print Format", print_format)
        frappe.db.commit()
        
        return {
            "deleted": True,
            "print_format": print_format,
            "message": f"Print Format '{print_format}' deleted successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Print Format Deletion Error")
        return {"error": f"Failed to delete print format: {str(e)}"}

def list_print_formats(params, user):
    """
    List all print formats for a doctype
    """
    try:
        doctype = params.get("doctype")
        
        if not doctype:
            return {
                "status": "clarify",
                "question": "Which doctype would you like to list print formats for?",
                "pending_action": "list_print_formats",
                "pending_params": params
            }
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"Doctype '{doctype}' not found"}
        
        formats = frappe.get_list(
            "Print Format",
            filters={"doc_type": doctype},
            fields=["name", "print_format_type", "standard", "modified"],
            order_by="name"
        )
        
        return {
            "query_result": True,
            "doctype": doctype,
            "print_formats": formats,
            "count": len(formats),
            "message": f"Found {len(formats)} print formats for {doctype}"
        }
        
    except Exception as e:
        return {"error": f"Failed to list print formats: {str(e)}"}