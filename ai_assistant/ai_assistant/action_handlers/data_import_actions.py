# action_handlers/data_import_actions.py
import frappe
import json
import csv
import io
import os
import zipfile
from frappe.utils import get_url, now_datetime, get_site_path
from frappe.core.doctype.data_import.data_import import import_file, export_csv

def manage_data_import(params, user):
    """
    Main entry point for data import/export
    """
    try:
        action = params.get("action")  # import, export, list, get_template, import_from_file, export_zip
        
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required for data import/export"}
        
        if action == "import":
            return import_data(params, user)
        elif action == "import_from_file":
            return import_from_file(params, user)
        elif action == "export":
            return export_data(params, user)
        elif action == "export_zip":
            return export_zip(params, user)
        elif action == "list":
            return list_imports(params, user)
        elif action == "get_template":
            return get_import_template(params, user)
        elif action == "get_mapping":
            return get_mapping_template(params, user)
        elif action == "validate":
            return validate_data(params, user)
        elif action == "delete_import":
            return delete_import(params, user)
        else:
            return {
                "status": "clarify",
                "question": "What data action would you like to perform? (import, export, list, get_template, validate, import_from_file)",
                "pending_action": "manage_data_import",
                "pending_params": params
            }
            
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Data Import Error")
        return {"error": f"Data import failed: {str(e)}"}

def import_data(params, user):
    """Import data from JSON or CSV data string"""
    try:
        doctype = params.get("doctype")
        data = params.get("data")
        file_url = params.get("file_url")
        mapping = params.get("mapping", {})
        update_existing = params.get("update_existing", False)
        create_new = params.get("create_new", True)
        
        if not doctype:
            return {
                "status": "clarify",
                "question": "Which doctype would you like to import data into?",
                "pending_action": "manage_data_import",
                "pending_params": params
            }
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        # If file_url is provided, fetch the data
        if file_url:
            import requests
            try:
                response = requests.get(file_url, timeout=30)
                if response.status_code == 200:
                    content = response.text
                    # Determine file type from URL or content
                    if file_url.endswith('.csv') or file_url.endswith('.txt'):
                        data = csv_to_json(content)
                    elif file_url.endswith('.json'):
                        data = json.loads(content)
                    else:
                        # Try to detect format
                        try:
                            data = json.loads(content)
                        except:
                            data = csv_to_json(content)
                else:
                    return {"error": f"Failed to fetch file: {response.status_code}"}
            except Exception as e:
                return {"error": f"Failed to fetch file: {str(e)}"}
        
        # If data is string, try to parse it
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except:
                data = csv_to_json(data)
        
        if not data:
            return {"error": "No data to import"}
        
        if not isinstance(data, list):
            return {"error": "Invalid data format. Expected array of objects."}
        
        # Validate data
        validation_result = validate_import_data(doctype, data)
        if validation_result.get("errors"):
            return {
                "status": "validation_failed",
                "errors": validation_result.get("errors"),
                "warnings": validation_result.get("warnings"),
                "total_rows": len(data),
                "message": f"Validation failed: {len(validation_result.get('errors'))} errors found"
            }
        
        # Import the data
        imported = []
        updated = []
        failed = []
        
        for index, row in enumerate(data):
            try:
                # Apply mapping
                if mapping:
                    mapped_row = {}
                    for source_field, target_field in mapping.items():
                        if source_field in row:
                            mapped_row[target_field] = row[source_field]
                    row = mapped_row
                
                # Check if record exists
                doc_exists = False
                existing_doc = None
                
                # Try to find by name if provided
                if "name" in row and row["name"]:
                    if frappe.db.exists(doctype, row["name"]):
                        doc_exists = True
                        existing_doc = frappe.get_doc(doctype, row["name"])
                
                # Try to find by other unique fields
                if not doc_exists and update_existing:
                    meta = frappe.get_meta(doctype)
                    for field in meta.fields:
                        if field.unique and field.fieldname in row and row[field.fieldname]:
                            try:
                                existing_doc = frappe.get_list(doctype, 
                                    filters={field.fieldname: row[field.fieldname]}, 
                                    limit=1)
                                if existing_doc:
                                    doc_exists = True
                                    existing_doc = frappe.get_doc(doctype, existing_doc[0].name)
                                    break
                            except:
                                pass
                
                if doc_exists and existing_doc and update_existing:
                    # Update existing document
                    for key, value in row.items():
                        if hasattr(existing_doc, key) and key not in ["name", "doctype"]:
                            setattr(existing_doc, key, value)
                    existing_doc.save()
                    updated.append(existing_doc.name)
                    
                elif create_new:
                    # Create new document
                    doc = frappe.get_doc({"doctype": doctype, **row})
                    doc.insert()
                    imported.append(doc.name)
                else:
                    failed.append({
                        "row": index + 1, 
                        "data": row, 
                        "error": "Record exists and update_existing is False"
                    })
                
            except Exception as e:
                failed.append({
                    "row": index + 1, 
                    "data": row, 
                    "error": str(e)
                })
        
        frappe.db.commit()
        
        # Create import log
        import_log = frappe.get_doc({
            "doctype": "Data Import",
            "import_type": doctype,
            "status": "Completed" if not failed else "Partial Success",
            "total_rows": len(data),
            "successful_rows": len(imported) + len(updated),
            "failed_rows": len(failed),
            "import_log": json.dumps({
                "imported": imported,
                "updated": updated,
                "failed": failed[:20]  # Store first 20 failures
            }),
            "data_file": file_url or "Direct Input"
        })
        import_log.insert(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "imported": True,
            "doctype": doctype,
            "total": len(data),
            "created": len(imported),
            "updated": len(updated),
            "failed": len(failed),
            "imported_names": imported[:20] if imported else [],
            "updated_names": updated[:20] if updated else [],
            "failed_details": failed[:10] if failed else [],
            "import_log": import_log.name,
            "message": f"Imported {len(imported)} new and updated {len(updated)} records in {doctype}" + (f" ({len(failed)} failed)" if failed else "")
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Import Data Error")
        return {"error": f"Import failed: {str(e)}"}

def import_from_file(params, user):
    """Import data from an uploaded file using Frappe's Data Import tool"""
    try:
        doctype = params.get("doctype")
        file_id = params.get("file_id")
        mapping = params.get("mapping", {})
        
        if not doctype or not file_id:
            return {
                "status": "clarify",
                "question": "Please provide doctype and file ID",
                "pending_action": "manage_data_import",
                "pending_params": params
            }
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        # Get the file
        file_doc = frappe.get_doc("File", file_id)
        if not file_doc:
            return {"error": "File not found"}
        
        # Create data import record
        data_import = frappe.get_doc({
            "doctype": "Data Import",
            "import_type": doctype,
            "import_file": file_id,
            "status": "Pending",
            "update_existing": params.get("update_existing", False),
            "create_new": params.get("create_new", True)
        })
        data_import.insert(ignore_permissions=True)
        frappe.db.commit()
        
        # Start import in background
        frappe.enqueue(
            import_file,
            queue="long",
            timeout=300,
            data_import=data_import.name,
            import_type=doctype,
            file_path=file_doc.get_full_path(),
            console=False
        )
        
        return {
            "import_started": True,
            "data_import": data_import.name,
            "doctype": doctype,
            "file": file_doc.name,
            "status": "Processing",
            "message": f"Import of {doctype} from {file_doc.file_name} started"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Import From File Error")
        return {"error": f"Import from file failed: {str(e)}"}

def validate_import_data(doctype, data):
    """Validate data before import"""
    errors = []
    warnings = []
    
    try:
        meta = frappe.get_meta(doctype)
        mandatory_fields = [df.fieldname for df in meta.fields if df.reqd]
        unique_fields = [df.fieldname for df in meta.fields if df.unique]
        
        for index, row in enumerate(data):
            row_errors = []
            row_warnings = []
            
            # Check mandatory fields
            for field in mandatory_fields:
                if field not in row or not row[field]:
                    row_errors.append(f"Missing mandatory field: {field}")
            
            # Check unique fields
            for field in unique_fields:
                if field in row and row[field]:
                    # Check if value already exists
                    if frappe.db.exists(doctype, {field: row[field]}):
                        row_warnings.append(f"Duplicate value for unique field: {field}={row[field]}")
            
            # Validate field types
            for fieldname, value in row.items():
                df = meta.get_field(fieldname)
                if df and value:
                    if df.fieldtype == "Date" and value:
                        try:
                            frappe.utils.getdate(value)
                        except:
                            row_errors.append(f"Invalid date format for {fieldname}: {value}")
                    
                    elif df.fieldtype == "Int" and value:
                        try:
                            int(value)
                        except:
                            row_errors.append(f"Invalid integer for {fieldname}: {value}")
                    
                    elif df.fieldtype == "Float" and value:
                        try:
                            float(value)
                        except:
                            row_errors.append(f"Invalid number for {fieldname}: {value}")
                    
                    elif df.fieldtype == "Currency" and value:
                        try:
                            float(value)
                        except:
                            row_errors.append(f"Invalid currency for {fieldname}: {value}")
                    
                    elif df.fieldtype == "Link" and value:
                        if df.options and not frappe.db.exists(df.options, value):
                            row_warnings.append(f"Linked record not found: {value} in {df.options}")
            
            if row_errors:
                errors.append({"row": index + 1, "errors": row_errors})
            if row_warnings:
                warnings.append({"row": index + 1, "warnings": row_warnings})
        
        return {"errors": errors, "warnings": warnings}
        
    except Exception as e:
        return {"errors": [{"row": 0, "errors": [str(e)]}]}

def export_data(params, user):
    """Export data from a doctype"""
    try:
        doctype = params.get("doctype")
        filters = params.get("filters", {})
        fields = params.get("fields", [])
        limit = params.get("limit", 1000)
        format = params.get("format", "json")  # json, csv, excel
        include_meta = params.get("include_meta", True)
        filename = params.get("filename")
        
        if not doctype:
            return {
                "status": "clarify",
                "question": "Which doctype would you like to export?",
                "pending_action": "manage_data_import",
                "pending_params": params
            }
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        # Query data
        if not fields:
            meta = frappe.get_meta(doctype)
            fields = [df.fieldname for df in meta.fields if df.in_list_view]
            if not fields:
                fields = ["name", "creation", "modified_by"]
        
        # Add any custom fields
        if include_meta:
            fields = ["name"] + fields
        
        data = frappe.get_list(
            doctype,
            fields=fields,
            filters=filters,
            limit=limit,
            ignore_permissions=False
        )
        
        # Create export log
        export_log = frappe.get_doc({
            "doctype": "Data Import",
            "import_type": doctype,
            "status": "Exported",
            "total_rows": len(data),
            "export_log": json.dumps({
                "fields": fields,
                "filters": filters,
                "limit": limit,
                "format": format
            })
        })
        export_log.insert(ignore_permissions=True)
        frappe.db.commit()
        
        if format == "csv":
            # Convert to CSV
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=fields)
            writer.writeheader()
            # Clean data for CSV
            csv_data = []
            for row in data:
                clean_row = {}
                for field in fields:
                    value = row.get(field, "")
                    if isinstance(value, (list, dict)):
                        value = json.dumps(value)
                    clean_row[field] = value
                csv_data.append(clean_row)
            writer.writerows(csv_data)
            csv_content = output.getvalue()
            output.close()
            
            return {
                "exported": True,
                "doctype": doctype,
                "format": "csv",
                "count": len(data),
                "data": csv_content,
                "filename": filename or f"{doctype}_export_{now_datetime().strftime('%Y%m%d_%H%M%S')}.csv",
                "export_log": export_log.name,
                "message": f"Exported {len(data)} records from {doctype} as CSV"
            }
        else:
            # Return as JSON
            return {
                "exported": True,
                "doctype": doctype,
                "format": "json",
                "count": len(data),
                "data": data,
                "filename": filename or f"{doctype}_export_{now_datetime().strftime('%Y%m%d_%H%M%S')}.json",
                "export_log": export_log.name,
                "message": f"Exported {len(data)} records from {doctype} as JSON"
            }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Export Data Error")
        return {"error": f"Export failed: {str(e)}"}

def export_zip(params, user):
    """Export multiple doctypes as a zip file"""
    try:
        doctypes = params.get("doctypes", [])
        filters = params.get("filters", {})
        format = params.get("format", "csv")
        
        if not doctypes:
            return {
                "status": "clarify",
                "question": "Which doctypes would you like to export?",
                "pending_action": "manage_data_import",
                "pending_params": params
            }
        
        # Create temp directory
        import tempfile
        temp_dir = tempfile.mkdtemp()
        zip_path = os.path.join(temp_dir, f"export_{now_datetime().strftime('%Y%m%d_%H%M%S')}.zip")
        
        # Export each doctype
        exported_files = []
        for doctype in doctypes:
            if frappe.db.exists("DocType", doctype):
                # Export data
                export_result = export_data({
                    "doctype": doctype,
                    "filters": filters.get(doctype, {}),
                    "format": format,
                    "limit": 1000
                }, user)
                
                if export_result.get("exported"):
                    # Save to file
                    filename = f"{doctype}.{format}"
                    file_path = os.path.join(temp_dir, filename)
                    with open(file_path, 'w') as f:
                        f.write(export_result.get("data", ""))
                    exported_files.append(filename)
        
        if not exported_files:
            return {"error": "No data exported"}
        
        # Create zip file
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for file in exported_files:
                zipf.write(os.path.join(temp_dir, file), file)
        
        # Read zip file
        with open(zip_path, 'rb') as f:
            zip_data = f.read()
        
        # Clean up
        import shutil
        shutil.rmtree(temp_dir)
        
        return {
            "exported": True,
            "exported_doctypes": exported_files,
            "count": len(exported_files),
            "zip_data": zip_data,
            "zip_filename": f"export_{now_datetime().strftime('%Y%m%d_%H%M%S')}.zip",
            "message": f"Exported {len(exported_files)} doctypes as zip"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Export ZIP Error")
        return {"error": f"Export ZIP failed: {str(e)}"}

def list_imports(params, user):
    """List data import logs"""
    try:
        doctype = params.get("doctype")
        status = params.get("status")
        
        filters = {}
        if doctype:
            filters["import_type"] = doctype
        if status:
            filters["status"] = status
        
        imports = frappe.get_list(
            "Data Import",
            filters=filters,
            fields=["name", "import_type", "status", "total_rows", 
                   "successful_rows", "failed_rows", "modified", "modified_by"],
            order_by="creation desc",
            limit=50
        )
        
        # Add summary
        summary = {
            "total": len(imports),
            "completed": len([i for i in imports if i.status == "Completed"]),
            "pending": len([i for i in imports if i.status == "Pending"]),
            "failed": len([i for i in imports if i.status == "Failed"])
        }
        
        return {
            "query_result": True,
            "imports": imports,
            "summary": summary,
            "count": len(imports),
            "message": f"Found {len(imports)} data imports"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - List Imports Error")
        return {"error": f"Failed to list imports: {str(e)}"}

def get_import_template(params, user):
    """Get a template for importing data"""
    try:
        doctype = params.get("doctype")
        
        if not doctype:
            return {"error": "Doctype required"}
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        # Get field definitions
        meta = frappe.get_meta(doctype)
        template_fields = []
        sample_row = {}
        
        for field in meta.fields:
            if field.fieldtype not in ["Section Break", "Column Break", "Tab Break", "Table"]:
                field_info = {
                    "fieldname": field.fieldname,
                    "label": field.label,
                    "fieldtype": field.fieldtype,
                    "reqd": field.reqd,
                    "unique": field.unique,
                    "description": f"{field.fieldtype} field" + (f" (Required)" if field.reqd else "")
                }
                if field.options:
                    field_info["options"] = field.options
                template_fields.append(field_info)
                
                # Add sample value
                if field.fieldtype == "Data":
                    sample_row[field.fieldname] = f"Sample {field.label}"
                elif field.fieldtype == "Int":
                    sample_row[field.fieldname] = 123
                elif field.fieldtype == "Float":
                    sample_row[field.fieldname] = 123.45
                elif field.fieldtype == "Date":
                    sample_row[field.fieldname] = "2024-01-01"
                elif field.fieldtype == "Select":
                    sample_row[field.fieldname] = field.options.split('\n')[0] if field.options else "Option 1"
                else:
                    sample_row[field.fieldname] = ""
        
        # Create CSV template
        csv_template = create_csv_template(meta)
        
        return {
            "query_result": True,
            "doctype": doctype,
            "template_fields": template_fields,
            "sample_row": sample_row,
            "csv_template": csv_template,
            "message": f"Import template for {doctype}"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Get Template Error")
        return {"error": f"Failed to get template: {str(e)}"}

def create_csv_template(meta):
    """Create a CSV template string"""
    try:
        fields = []
        headers = []
        
        for field in meta.fields:
            if field.fieldtype not in ["Section Break", "Column Break", "Tab Break", "Table"]:
                fields.append(field.fieldname)
                headers.append(field.label or field.fieldname)
        
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(headers)
        writer.writerow(fields)
        template = output.getvalue()
        output.close()
        
        return template
        
    except Exception as e:
        return str(e)

def get_mapping_template(params, user):
    """Get a mapping template for data import"""
    try:
        doctype = params.get("doctype")
        source_fields = params.get("source_fields", [])
        
        if not doctype:
            return {"error": "Doctype required"}
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        # Get target fields
        meta = frappe.get_meta(doctype)
        target_fields = []
        
        for field in meta.fields:
            if field.fieldtype not in ["Section Break", "Column Break", "Tab Break", "Table"]:
                target_fields.append({
                    "fieldname": field.fieldname,
                    "label": field.label,
                    "fieldtype": field.fieldtype,
                    "reqd": field.reqd
                })
        
        # Generate mapping suggestions
        suggestions = {}
        for target in target_fields:
            target_name = target["fieldname"]
            # Find matching source field
            for source in source_fields:
                if source.lower() in target_name.lower() or target_name.lower() in source.lower():
                    suggestions[source] = target_name
                    break
        
        return {
            "query_result": True,
            "doctype": doctype,
            "target_fields": target_fields,
            "suggestions": suggestions,
            "source_fields": source_fields,
            "message": f"Mapping template for {doctype}"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Get Mapping Error")
        return {"error": f"Failed to get mapping: {str(e)}"}

def validate_data(params, user):
    """Validate data before import without importing"""
    try:
        doctype = params.get("doctype")
        data = params.get("data")
        
        if not doctype or not data:
            return {
                "status": "clarify",
                "question": "Please provide doctype and data to validate",
                "pending_action": "manage_data_import",
                "pending_params": params
            }
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        # Parse data
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except:
                data = csv_to_json(data)
        
        if not isinstance(data, list):
            return {"error": "Invalid data format. Expected array of objects."}
        
        # Validate
        validation_result = validate_import_data(doctype, data)
        
        return {
            "validated": True,
            "doctype": doctype,
            "total_rows": len(data),
            "valid_rows": len(data) - len(validation_result.get("errors", [])),
            "errors": validation_result.get("errors", []),
            "warnings": validation_result.get("warnings", []),
            "message": f"Validation complete: {len(validation_result.get('errors', []))} errors, {len(validation_result.get('warnings', []))} warnings"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Validate Data Error")
        return {"error": f"Validation failed: {str(e)}"}

def delete_import(params, user):
    """Delete a data import log"""
    try:
        import_name = params.get("import_name")
        
        if not import_name:
            return {"error": "Import name required"}
        
        if not frappe.db.exists("Data Import", import_name):
            return {"error": f"Data Import '{import_name}' not found"}
        
        frappe.delete_doc("Data Import", import_name)
        frappe.db.commit()
        
        return {
            "deleted": True,
            "import_name": import_name,
            "message": f"Data Import '{import_name}' deleted successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Delete Import Error")
        return {"error": f"Failed to delete import: {str(e)}"}

# Helper functions
def csv_to_json(csv_string):
    """Convert CSV string to JSON array"""
    try:
        csv_reader = csv.DictReader(io.StringIO(csv_string))
        data = []
        for row in csv_reader:
            clean_row = {}
            for key, value in row.items():
                if value:
                    # Try to parse numbers
                    try:
                        if value.isdigit():
                            clean_row[key] = int(value)
                        elif value.replace('.', '').isdigit():
                            clean_row[key] = float(value)
                        else:
                            clean_row[key] = value
                    except:
                        clean_row[key] = value
            data.append(clean_row)
        return data
    except Exception as e:
        frappe.log_error(f"CSV to JSON conversion error: {str(e)}", "AI Assistant")
        return []