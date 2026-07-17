# api.py - Complete Working Version with All Actions
import json
import frappe
import requests
import re

# ============================================
# GROQ API CLIENT (Built-in)
# ============================================

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.3-70b-versatile"

def _call_groq(messages, max_tokens=500):
    """
    Call Groq API with error handling
    """
    try:
        api_key = frappe.conf.get("groq_api_key")
        
        if not api_key:
            frappe.log_error("Groq API key not configured", "AI Assistant")
            return None
        
        response = requests.post(
            GROQ_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": MODEL,
                "messages": messages,
                "temperature": 0.1,
                "max_tokens": max_tokens
            },
            timeout=30
        )
        
        if response.status_code != 200:
            frappe.log_error(f"Groq API error: {response.status_code} - {response.text}", "AI Assistant")
            return None
        
        result = response.json()
        
        if "choices" not in result or not result["choices"]:
            frappe.log_error("No choices in Groq response", "AI Assistant")
            return None
        
        text_output = result["choices"][0]["message"]["content"]
        text_output = text_output.strip().strip("`").replace("json\n", "").strip()
        
        try:
            return json.loads(text_output)
        except json.JSONDecodeError:
            json_match = re.search(r'\{.*\}', text_output, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return None
            
    except requests.exceptions.Timeout:
        frappe.log_error("Groq API timed out", "AI Assistant")
        return None
    except requests.exceptions.ConnectionError:
        frappe.log_error("Groq API connection error", "AI Assistant")
        return None
    except Exception as e:
        frappe.log_error(f"Groq API error: {str(e)}", "AI Assistant")
        return None

# ============================================
# SYSTEM PROMPT
# ============================================

SYSTEM_PROMPT = """
You are an AI assistant for Frappe/ERPNext. Classify the user's request and return structured JSON.

Return ONLY valid JSON with this structure:
{
    "action": "action_type",
    "parameters": {},
    "requires_confirmation": false,
    "clarification_needed": false,
    "question": ""
}

ACTION TYPES:
1. "create_doctype" - Create a new DocType
   Parameters: {"name": "DocTypeName", "fields": [{"fieldname": "field1", "label": "Field 1", "fieldtype": "Data"}]}

2. "create_document" - Create a new record
   Parameters: {"doctype": "Customer", "values": {"customer_name": "ABC Corp"}}

3. "query_data" - Query existing records
   Parameters: {"doctype": "Customer", "filters": {}, "limit": 20}

4. "delete_doctype" - Delete a DocType (requires confirmation)
   Parameters: {"doctype": "Demo"}

5. "delete_document" - Delete a record (requires confirmation)
   Parameters: {"doctype": "Customer", "docname": "CUST-001"}

6. "update_document" - Update a record
   Parameters: {"doctype": "Customer", "docname": "CUST-001", "values": {"customer_name": "New Name"}}

7. "modify_doctype" - Add/remove fields from DocType
   Parameters: {"doctype": "Customer", "add_fields": [], "remove_fields": []}

8. "manage_fields" - Field management
   Parameters: {"action": "add/remove/modify/list", "doctype": "Customer", "fieldname": "priority"}

9. "manage_email" - Email management
   Parameters: {"action": "send/create_template/list_templates", "to": "user@example.com", "subject": "Hello"}

10. "manage_permissions" - Permission management
    Parameters: {"action": "create_role/set_permission/add_user_to_role", "role": "HR Manager", "doctype": "Employee"}

11. "manage_notifications" - Notification management
    Parameters: {"action": "create/modify/delete/list", "name": "New Employee Alert", "document_type": "Employee"}

12. "manage_system" - System management
    Parameters: {"action": "clear_cache/rebuild_website/list_doctypes/list_users"}

13. "manage_data_import" - Data import/export
    Parameters: {"action": "import/export/list/get_template", "doctype": "Customer", "data": [...]}

14. "manage_dashboard" - Dashboard management
    Parameters: {"action": "create/modify/delete/list/add_chart", "name": "Sales Dashboard"}

15. "generate_report" - Generate reports
    Parameters: {"type": "sales/inventory/financial", "doctype": "Sales Order"}

16. "run_script" - Execute Python script
    Parameters: {"script": "print('Hello')"}

17. "create_print_format" - Create print format
    Parameters: {"name": "Invoice", "ref_doctype": "Sales Invoice"}

EXAMPLES:
- "create a new doctype called Vehicle" → {"action":"create_doctype","parameters":{"name":"Vehicle","fields":[]}}
- "show all customers" → {"action":"query_data","parameters":{"doctype":"Customer"}}
- "delete the demo doctype" → {"action":"delete_doctype","parameters":{"doctype":"Demo"},"requires_confirmation":true}
- "add field priority to Task" → {"action":"manage_fields","parameters":{"action":"add","doctype":"Task","fieldname":"priority","fieldtype":"Select"}}
- "send email to john@example.com with subject Hello" → {"action":"manage_email","parameters":{"action":"send","to":"john@example.com","subject":"Hello"}}
- "create role HR Manager" → {"action":"manage_permissions","parameters":{"action":"create_role","role_name":"HR Manager"}}
- "create notification New Employee Alert for Employee" → {"action":"manage_notifications","parameters":{"action":"create","name":"New Employee Alert","document_type":"Employee"}}
- "clear cache" → {"action":"manage_system","parameters":{"action":"clear_cache"}}
"""

# ============================================
# INTENT CLASSIFIER
# ============================================

def classify_intent(user_input, history=None):
    """Classify user intent using LLM or fallback"""
    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
        ]
        
        if history:
            messages.extend(history)
        
        messages.append({"role": "user", "content": user_input})
        
        result = _call_groq(messages, max_tokens=500)
        
        if result:
            return result
            
    except Exception as e:
        frappe.log_error(f"Classification error: {str(e)}", "AI Assistant")
    
    # Fallback: Simple keyword matching
    return simple_classify(user_input)

def simple_classify(user_input):
    """Simple fallback classification using keywords"""
    text = user_input.lower()
    
    # Extract potential doctype name
    doctype_match = re.search(r'(?:doctype|custom)\s+(?:called|named)?\s*["\']?(\w+)["\']?', text)
    docname_match = re.search(r'(?:record|document)\s+["\']?([\w-]+)["\']?', text)
    
    # Field management
    if "add field" in text or "remove field" in text or "modify field" in text:
        field_match = re.search(r'(?:field)\s+["\']?(\w+)["\']?', text)
        doctype_match = re.search(r'(?:to|from|in)\s+["\']?(\w+)["\']?', text)
        
        if "add field" in text:
            return {
                "action": "manage_fields",
                "parameters": {
                    "action": "add",
                    "doctype": doctype_match.group(1) if doctype_match else "DocType",
                    "fieldname": field_match.group(1) if field_match else "new_field",
                    "fieldtype": "Data"
                }
            }
        elif "remove field" in text:
            return {
                "action": "manage_fields",
                "parameters": {
                    "action": "remove",
                    "doctype": doctype_match.group(1) if doctype_match else "DocType",
                    "fieldname": field_match.group(1) if field_match else "field"
                }
            }
    
    # Email management
    if "send email" in text or "email" in text:
        email_match = re.search(r'[\w\.-]+@[\w\.-]+', text)
        return {
            "action": "manage_email",
            "parameters": {
                "action": "send",
                "to": email_match.group(0) if email_match else "user@example.com",
                "subject": "Email from AI Assistant",
                "message": "This is a test email."
            }
        }
    
    # Permission management
    if "role" in text or "permission" in text:
        role_match = re.search(r'(?:role)\s+["\']?([\w\s]+)["\']?', text)
        
        if "create role" in text:
            return {
                "action": "manage_permissions",
                "parameters": {
                    "action": "create_role",
                    "role_name": role_match.group(1).strip() if role_match else "New Role"
                }
            }
        elif "add user" in text and "to role" in text:
            user_match = re.search(r'[\w\.-]+@[\w\.-]+', text)
            return {
                "action": "manage_permissions",
                "parameters": {
                    "action": "add_user_to_role",
                    "user": user_match.group(0) if user_match else "user@example.com",
                    "role": role_match.group(1).strip() if role_match else "Role"
                }
            }
    
    # Notification management
    if "notification" in text:
        name_match = re.search(r'(?:notification)\s+["\']?([\w\s]+)["\']?', text)
        
        if "create" in text:
            doctype_match = re.search(r'(?:for|on)\s+["\']?(\w+)["\']?', text)
            return {
                "action": "manage_notifications",
                "parameters": {
                    "action": "create",
                    "name": name_match.group(1).strip() if name_match else "New Notification",
                    "document_type": doctype_match.group(1) if doctype_match else "DocType"
                }
            }
    
    # Dashboard management
    if "dashboard" in text or "chart" in text:
        name_match = re.search(r'(?:dashboard|chart)\s+["\']?([\w\s]+)["\']?', text)
        
        if "create dashboard" in text:
            return {
                "action": "manage_dashboard",
                "parameters": {
                    "action": "create",
                    "name": name_match.group(1).strip() if name_match else "New Dashboard"
                }
            }
        elif "create chart" in text:
            doctype_match = re.search(r'(?:for|on)\s+["\']?(\w+)["\']?', text)
            return {
                "action": "manage_dashboard",
                "parameters": {
                    "action": "create_chart",
                    "name": name_match.group(1).strip() if name_match else "New Chart",
                    "document_type": doctype_match.group(1) if doctype_match else "DocType"
                }
            }
    
    # Data import/export
    if "import" in text or "export" in text:
        doctype_match = re.search(r'(?:into|from|of)\s+["\']?(\w+)["\']?', text)
        
        if "import" in text:
            return {
                "action": "manage_data_import",
                "parameters": {
                    "action": "import",
                    "doctype": doctype_match.group(1) if doctype_match else "DocType",
                    "data": []
                }
            }
        elif "export" in text:
            return {
                "action": "manage_data_import",
                "parameters": {
                    "action": "export",
                    "doctype": doctype_match.group(1) if doctype_match else "DocType",
                    "format": "json"
                }
            }
    
    # Print format
    if "print format" in text:
        name_match = re.search(r'(?:format)\s+["\']?([\w\s]+)["\']?', text)
        doctype_match = re.search(r'(?:for|of)\s+["\']?(\w+)["\']?', text)
        
        if "create" in text:
            return {
                "action": "create_print_format",
                "parameters": {
                    "name": name_match.group(1).strip() if name_match else "New Format",
                    "ref_doctype": doctype_match.group(1) if doctype_match else "DocType"
                }
            }
    
    # Report
    if "report" in text:
        doctype_match = re.search(r'(?:for|of)\s+["\']?(\w+)["\']?', text)
        return {
            "action": "generate_report",
            "parameters": {
                "doctype": doctype_match.group(1) if doctype_match else "DocType",
                "filters": {}
            }
        }
    
    # System management
    if "clear cache" in text:
        return {
            "action": "manage_system",
            "parameters": {"action": "clear_cache"}
        }
    
    if "rebuild" in text and "website" in text:
        return {
            "action": "manage_system",
            "parameters": {"action": "rebuild_website"}
        }
    
    # Create/Delete DocType
    if "create" in text and "doctype" in text:
        name = doctype_match.group(1) if doctype_match else "NewDoctype"
        return {
            "action": "create_doctype",
            "parameters": {"name": name.title(), "fields": []}
        }
    
    if "delete" in text and "doctype" in text:
        name = doctype_match.group(1) if doctype_match else "Demo"
        return {
            "action": "delete_doctype",
            "parameters": {"doctype": name.title()},
            "requires_confirmation": True
        }
    
    # Create Document
    if "create" in text or "new" in text:
        if "customer" in text:
            return {
                "action": "create_document",
                "parameters": {"doctype": "Customer", "values": {}}
            }
        elif "employee" in text:
            return {
                "action": "create_document",
                "parameters": {"doctype": "Employee", "values": {}}
            }
        elif "item" in text or "product" in text:
            return {
                "action": "create_document",
                "parameters": {"doctype": "Item", "values": {}}
            }
        elif "project" in text:
            return {
                "action": "create_document",
                "parameters": {"doctype": "Project", "values": {}}
            }
        else:
            return {
                "action": "create_document",
                "parameters": {"doctype": "DocType", "values": {}},
                "clarification_needed": True,
                "question": "What type of record would you like to create? (Customer, Employee, Item, etc.)"
            }
    
    # Query/Show/List
    if any(word in text for word in ["show", "list", "all", "get", "find", "search"]):
        if "customer" in text:
            return {
                "action": "query_data",
                "parameters": {"doctype": "Customer", "filters": {}}
            }
        elif "employee" in text:
            return {
                "action": "query_data",
                "parameters": {"doctype": "Employee", "filters": {}}
            }
        elif "item" in text or "product" in text:
            return {
                "action": "query_data",
                "parameters": {"doctype": "Item", "filters": {}}
            }
        elif "project" in text:
            return {
                "action": "query_data",
                "parameters": {"doctype": "Project", "filters": {}}
            }
        else:
            return {
                "action": "query_data",
                "parameters": {"doctype": "DocType", "filters": {}},
                "clarification_needed": True,
                "question": "What would you like to see? (Customers, Employees, Items, etc.)"
            }
    
    # Default
    return {
        "action": "query_data",
        "parameters": {"doctype": "DocType", "filters": {}},
        "clarification_needed": True,
        "question": "I'm not sure what you want to do. Please be more specific."
    }

def is_confirmed(history):
    """Check if user confirmed in last message"""
    if not history or len(history) < 2:
        return False
    
    last_user_msg = None
    for msg in reversed(history):
        if msg.get("role") == "user":
            last_user_msg = msg.get("content", "").lower()
            break
    
    if not last_user_msg:
        return False
    
    confirmations = ["yes", "confirm", "go ahead", "do it", "delete", "proceed", "ok", "okay", "sure", "yep", "yeah"]
    return any(conf in last_user_msg for conf in confirmations)

# ============================================
# FIELD EXTRACTION FUNCTIONS
# ============================================

def extract_fields_from_text(text):
    """Extract field definitions from natural language"""
    fields = []
    
    text = text.lower()
    
    # Reserved field names in Frappe
    reserved_fields = ['name', 'creation', 'modified', 'modified_by', 'owner', 'docstatus', 'idx']
    
    # Common field type mappings
    field_type_map = {
        'age': {'type': 'Int', 'restricted': False},
        'date': {'type': 'Date', 'restricted': False},
        'datetime': {'type': 'Datetime', 'restricted': False},
        'amount': {'type': 'Currency', 'restricted': False},
        'price': {'type': 'Currency', 'restricted': False},
        'cost': {'type': 'Currency', 'restricted': False},
        'number': {'type': 'Int', 'restricted': False},
        'count': {'type': 'Int', 'restricted': False},
        'qty': {'type': 'Int', 'restricted': False},
        'quantity': {'type': 'Int', 'restricted': False},
        'description': {'type': 'Text', 'restricted': False},
        'note': {'type': 'Text', 'restricted': False},
        'notes': {'type': 'Text', 'restricted': False},
        'status': {'type': 'Select', 'restricted': False},
        'type': {'type': 'Select', 'restricted': False},
        'customer': {'type': 'Link', 'options': 'Customer', 'restricted': False},
        'supplier': {'type': 'Link', 'options': 'Supplier', 'restricted': False},
        'item': {'type': 'Link', 'options': 'Item', 'restricted': False},
        'product': {'type': 'Link', 'options': 'Item', 'restricted': False},
        'employee': {'type': 'Link', 'options': 'Employee', 'restricted': False},
        'project': {'type': 'Link', 'options': 'Project', 'restricted': False},
        'user': {'type': 'Link', 'options': 'User', 'restricted': False},
        'address': {'type': 'Small Text', 'restricted': False},
        'email': {'type': 'Data', 'restricted': False},
        'phone': {'type': 'Data', 'restricted': False},
        'active': {'type': 'Check', 'restricted': False},
        'enabled': {'type': 'Check', 'restricted': False},
        'is_active': {'type': 'Check', 'restricted': False},
        'approved': {'type': 'Check', 'restricted': False},
    }
    
    # Check for "link to X" patterns
    link_match = re.search(r'link\s+to\s+(\w+)', text, re.IGNORECASE)
    if link_match:
        doctype = link_match.group(1).strip()
        fieldname = f"{doctype.lower()}_id"
        if not any(f.get('fieldname') == fieldname for f in fields):
            fields.append({
                'fieldname': fieldname,
                'label': f"{doctype.title()} ID",
                'fieldtype': 'Link',
                'options': doctype.title()
            })
    
    # Split text into words and process each
    for separator in [',', '.', ';', ' and ', ' or ']:
        text = text.replace(separator, ' ')
    
    words = text.split()
    
    i = 0
    while i < len(words):
        word = words[i].strip()
        
        if len(word) < 2 or word in ['the', 'a', 'an', 'to', 'for', 'of', 'with', 'and', 'or', 'in', 'on', 'at']:
            i += 1
            continue
        
        if word in field_type_map:
            field_info = field_type_map[word]
            
            if field_info.get('restricted', False):
                if word == 'name':
                    if i + 1 < len(words):
                        next_word = words[i + 1]
                        if len(next_word) > 2 and next_word not in ['is', 'for', 'to', 'of', 'the']:
                            fieldname = f"{next_word}_name"
                            fields.append({
                                'fieldname': fieldname,
                                'label': f"{next_word.title()} Name",
                                'fieldtype': 'Data'
                            })
                            i += 2
                            continue
                    fields.append({
                        'fieldname': 'title',
                        'label': 'Title',
                        'fieldtype': 'Data'
                    })
                i += 1
                continue
            
            field_def = {
                'fieldname': word,
                'label': word.title(),
                'fieldtype': field_info['type']
            }
            
            if field_info['type'] == 'Select':
                field_def['options'] = field_info.get('options', 'Option 1\\nOption 2\\nOption 3')
            elif field_info['type'] == 'Link':
                field_def['options'] = field_info.get('options', word.title())
            
            if not any(f.get('fieldname') == field_def['fieldname'] for f in fields):
                fields.append(field_def)
            i += 1
        else:
            if len(word) > 2 and word not in ['add', 'create', 'new', 'with', 'has', 'field']:
                if not any(f.get('fieldname') == word for f in fields):
                    fields.append({
                        'fieldname': word,
                        'label': word.title(),
                        'fieldtype': 'Data'
                    })
            i += 1
    
    # Remove duplicates
    seen = set()
    unique_fields = []
    for field in fields:
        fieldname = field.get('fieldname')
        if fieldname not in seen:
            seen.add(fieldname)
            unique_fields.append(field)
    
    return unique_fields

def extract_values_from_text(text):
    """Extract key-value pairs from natural language"""
    values = {}
    
    patterns = [
        r'(\w+)\s+(?:is|:=|=|for)\s+["\']?([^"\',.]+)["\']?',
        r'(\w+)\s*:\s*["\']?([^"\',.]+)["\']?',
        r'(?:with|has)\s+(\w+)\s+["\']?([^"\',.]+)["\']?',
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            key = match[0].strip().lower()
            value = match[1].strip()
            if key and value:
                if key not in ['the', 'a', 'an', 'to', 'for', 'of']:
                    values[key] = value
    
    return values

# ============================================
# ACTION HANDLERS
# ============================================

def handle_create_doctype(params, user):
    """Create a new DocType"""
    try:
        doctype_name = params.get("name", "NewDoctype")
        module = params.get("module", "Custom")
        fields = params.get("fields", [])
        
        if not fields:
            return {
                "status": "clarify",
                "question": f"What fields would you like in the '{doctype_name}' doctype? (e.g., name, age, date, customer link to Customer)",
                "pending_action": "create_doctype",
                "pending_params": params
            }
        
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required to create DocTypes"}
        
        if frappe.db.exists("DocType", doctype_name):
            return {"error": f"DocType '{doctype_name}' already exists"}
        
        doc_fields = []
        for f in fields:
            field_def = {
                "fieldname": f.get("fieldname", f.get("label", "").lower().replace(" ", "_")),
                "label": f.get("label", f.get("fieldname", "").title()),
                "fieldtype": f.get("fieldtype", "Data"),
                "reqd": f.get("reqd", 0)
            }
            if f.get("options"):
                field_def["options"] = f.get("options")
            doc_fields.append(field_def)
        
        doc = frappe.get_doc({
            "doctype": "DocType",
            "name": doctype_name,
            "module": module,
            "custom": 1,
            "autoname": "field:" + doc_fields[0]["fieldname"] if doc_fields else "hash",
            "fields": doc_fields,
            "permissions": [{
                "role": "System Manager",
                "read": 1, "write": 1, "create": 1, "delete": 1
            }]
        })
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "created": True,
            "doctype": doctype_name,
            "link": frappe.utils.get_url_to_form("DocType", doctype_name),
            "message": f"DocType '{doctype_name}' created successfully with {len(fields)} fields"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - DocType Creation Error")
        return {"error": f"Failed to create DocType: {str(e)}"}

def handle_create_document(params, user):
    """Create a new document/record"""
    try:
        doctype = params.get("doctype")
        values = params.get("values", {})
        
        if not doctype:
            return {
                "status": "clarify",
                "question": "Which doctype would you like to create a record in?",
                "pending_action": "create_document",
                "pending_params": params
            }
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        meta = frappe.get_meta(doctype)
        mandatory = [df.fieldname for df in meta.fields if df.reqd]
        missing = [f for f in mandatory if f not in values or not values[f]]
        
        if missing:
            return {
                "status": "clarify",
                "question": f"Please provide these required fields: {', '.join(missing)}",
                "pending_action": "create_document",
                "pending_params": params
            }
        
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
        
    except frappe.exceptions.MandatoryError as e:
        return {"error": f"Missing required fields: {str(e)}"}
    except frappe.exceptions.PermissionError:
        return {"error": "You don't have permission to create this record"}
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Document Creation Error")
        return {"error": f"Failed to create document: {str(e)}"}

def handle_query_data(params, user):
    """Query existing data"""
    try:
        doctype = params.get("doctype", "DocType")
        filters = params.get("filters", {})
        limit = params.get("limit", 20)
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        data = frappe.get_list(
            doctype,
            filters=filters,
            limit=limit,
            ignore_permissions=False
        )
        
        return {
            "query_result": True,
            "doctype": doctype,
            "count": len(data),
            "data": data,
            "message": f"Found {len(data)} {doctype} records"
        }
        
    except Exception as e:
        return {"error": f"Query failed: {str(e)}"}

def handle_delete_doctype(params, user):
    """Delete a DocType"""
    try:
        doctype = params.get("doctype")
        
        if not doctype:
            return {"error": "No doctype specified"}
        
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required"}
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        frappe.delete_doc("DocType", doctype, force=True, ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "deleted": True,
            "doctype": doctype,
            "message": f"DocType '{doctype}' has been deleted"
        }
        
    except Exception as e:
        return {"error": f"Failed to delete: {str(e)}"}

def handle_delete_document(params, user):
    """Delete a document/record"""
    try:
        doctype = params.get("doctype")
        docname = params.get("docname")
        
        if not doctype or not docname:
            return {"error": "Missing doctype or document name"}
        
        if not frappe.db.exists(doctype, docname):
            return {"error": f"Document '{docname}' not found in {doctype}"}
        
        doc = frappe.get_doc(doctype, docname)
        if not doc.has_permission("delete"):
            return {"error": "You don't have permission to delete this record"}
        
        frappe.delete_doc(doctype, docname)
        frappe.db.commit()
        
        return {
            "deleted": True,
            "doctype": doctype,
            "docname": docname,
            "message": f"{doctype} '{docname}' has been deleted"
        }
        
    except Exception as e:
        return {"error": f"Failed to delete: {str(e)}"}

def handle_update_document(params, user):
    """Update a document/record"""
    try:
        doctype = params.get("doctype")
        docname = params.get("docname")
        values = params.get("values", {})
        
        if not doctype or not docname:
            return {"error": "Missing doctype or document name"}
        
        if not frappe.db.exists(doctype, docname):
            return {"error": f"Document '{docname}' not found in {doctype}"}
        
        doc = frappe.get_doc(doctype, docname)
        
        if not doc.has_permission("write"):
            return {"error": "You don't have permission to edit this record"}
        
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
        return {"error": f"Failed to update: {str(e)}"}

def handle_modify_doctype(params, user):
    """Modify a DocType (add/remove fields)"""
    try:
        doctype = params.get("doctype")
        add_fields = params.get("add_fields", [])
        remove_fields = params.get("remove_fields", [])
        
        if not doctype:
            return {"error": "No doctype specified"}
        
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required"}
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        doc = frappe.get_doc("DocType", doctype)
        
        for field_def in add_fields:
            field = {
                "fieldname": field_def.get("fieldname"),
                "label": field_def.get("label", field_def["fieldname"].title()),
                "fieldtype": field_def.get("fieldtype", "Data"),
                "reqd": field_def.get("reqd", 0),
                "options": field_def.get("options", "")
            }
            doc.append("fields", field)
        
        for fieldname in remove_fields:
            for i, field in enumerate(doc.fields):
                if field.fieldname == fieldname:
                    doc.fields.pop(i)
                    break
        
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "updated": True,
            "doctype": doctype,
            "message": f"DocType '{doctype}' modified successfully",
            "link": frappe.utils.get_url_to_form("DocType", doctype)
        }
        
    except Exception as e:
        return {"error": f"Failed to modify: {str(e)}"}

# ============================================
# ADVANCED ACTION HANDLERS (Import from modules)
# ============================================

def execute_action(action, params):
    """Execute the appropriate action handler"""
    
    # ============================================
    # SCRIPT ACTIONS
    # ============================================
    if action == "run_script":
        from ai_assistant.action_handlers.script_actions import execute_script
        return execute_script(params, frappe.session.user)
    
    if action == "run_report_script":
        from ai_assistant.action_handlers.script_actions import run_report_script
        return run_report_script(params, frappe.session.user)
    
    # ============================================
    # REPORT ACTIONS
    # ============================================
    if action == "generate_report":
        from ai_assistant.action_handlers.report_actions import generate_report
        return generate_report(params, frappe.session.user)
    
    # ============================================
    # PRINT FORMAT ACTIONS
    # ============================================
    if action == "create_print_format":
        from ai_assistant.action_handlers.print_actions import create_print_format
        return create_print_format(params, frappe.session.user)
    
    if action == "modify_print_format":
        from ai_assistant.action_handlers.print_actions import modify_print_format
        return modify_print_format(params, frappe.session.user)
    
    if action == "delete_print_format":
        from ai_assistant.action_handlers.print_actions import delete_print_format
        return delete_print_format(params, frappe.session.user)
    
    if action == "list_print_formats":
        from ai_assistant.action_handlers.print_actions import list_print_formats
        return list_print_formats(params, frappe.session.user)
    
    # ============================================
    # PERMISSION ACTIONS
    # ============================================
    if action == "manage_permissions":
        from ai_assistant.action_handlers.permission_actions import manage_permissions
        return manage_permissions(params, frappe.session.user)
    
    # ============================================
    # NOTIFICATION ACTIONS
    # ============================================
    if action == "manage_notifications":
        from ai_assistant.action_handlers.notification_actions import manage_notifications
        return manage_notifications(params, frappe.session.user)
    
    # ============================================
    # SYSTEM ACTIONS
    # ============================================
    if action == "manage_system":
        from ai_assistant.action_handlers.system_actions import manage_system
        return manage_system(params, frappe.session.user)
    
    # ============================================
    # FIELD ACTIONS
    # ============================================
    if action == "manage_fields":
        from ai_assistant.action_handlers.field_actions import manage_fields
        return manage_fields(params, frappe.session.user)
    
    # ============================================
    # EMAIL ACTIONS
    # ============================================
    if action == "manage_email":
        from ai_assistant.action_handlers.email_actions import manage_email
        return manage_email(params, frappe.session.user)
    
    # ============================================
    # DATA IMPORT ACTIONS
    # ============================================
    if action == "manage_data_import":
        from ai_assistant.action_handlers.data_import_actions import manage_data_import
        return manage_data_import(params, frappe.session.user)
    
    # ============================================
    # DASHBOARD ACTIONS
    # ============================================
    if action == "manage_dashboard":
        from ai_assistant.action_handlers.dashboard_actions import manage_dashboard
        return manage_dashboard(params, frappe.session.user)
    
    # ============================================
    # CORE ACTIONS (Built-in)
    # ============================================
    handlers = {
        "create_doctype": handle_create_doctype,
        "create_document": handle_create_document,
        "query_data": handle_query_data,
        "delete_doctype": handle_delete_doctype,
        "delete_document": handle_delete_document,
        "update_document": handle_update_document,
        "modify_doctype": handle_modify_doctype,
    }
    
    handler = handlers.get(action)
    if handler:
        return handler(params, frappe.session.user)
    else:
        return {"error": f"Action '{action}' is not supported"}

# ============================================
# MAIN API ENDPOINTS
# ============================================

@frappe.whitelist()
def ask(query, history=None, pending_action=None, pending_params=None):
    """
    Universal entry point for all AI actions
    """
    try:
        history_list = json.loads(history) if history else []
        
        if pending_params and isinstance(pending_params, str):
            try:
                pending_params = json.loads(pending_params)
            except:
                pending_params = {}
        
        if pending_action:
            return execute_pending_action(pending_action, pending_params, query)
        
        intent = classify_intent(query, history_list)
        
        if not intent:
            return {"error": "Could not understand the request"}
        
        action = intent.get("action")
        params = intent.get("parameters", {})
        
        if intent.get("clarification_needed"):
            return {
                "status": "clarify",
                "question": intent.get("question", "Could you provide more details?"),
                "pending_action": action,
                "pending_params": params
            }
        
        if intent.get("requires_confirmation") and not is_confirmed(history_list):
            question = intent.get("question", f"Are you sure you want to {action}?")
            return {
                "status": "confirm",
                "question": question,
                "pending_action": action,
                "pending_params": params
            }
        
        return execute_action(action, params)
        
    except Exception as e:
        frappe.log_error(f"API Error: {str(e)}", "AI Assistant")
        return {"error": f"API Error: {str(e)}"}

def execute_pending_action(action, params, query):
    """Execute a pending action with additional info from user"""
    try:
        if isinstance(params, str):
            try:
                params = json.loads(params)
            except:
                params = {}
        elif params is None:
            params = {}
        
        if query:
            if action == "create_doctype":
                fields = extract_fields_from_text(query)
                if fields:
                    existing_fields = params.get("fields", [])
                    params["fields"] = existing_fields + fields
            elif action == "create_document":
                values = extract_values_from_text(query)
                if values:
                    if "values" not in params:
                        params["values"] = {}
                    params["values"].update(values)
            elif action == "manage_fields":
                if "add" in params.get("action", ""):
                    fieldname = extract_fields_from_text(query)
                    if fieldname:
                        params["fields"] = fieldname
        
        return execute_action(action, params)
        
    except Exception as e:
        frappe.log_error(f"Execute Pending Action Error: {str(e)}", "AI Assistant")
        return {"error": f"Error executing action: {str(e)}"}

@frappe.whitelist()
def set_model(model):
    """Set the AI model to use"""
    try:
        frappe.db.set_value("System Settings", "System Settings", {"ai_model": model})
        frappe.db.commit()
        return {"status": "success", "message": f"Model set to {model}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@frappe.whitelist()
def get_settings():
    """Get AI assistant settings"""
    try:
        model = frappe.db.get_single_value("System Settings", "ai_model") or "llama-3.3-70b"
        return {"status": "success", "model": model}
    except Exception as e:
        return {"status": "error", "message": str(e)}