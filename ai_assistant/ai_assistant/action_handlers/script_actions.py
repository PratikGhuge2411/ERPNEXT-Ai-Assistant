# action_handlers/script_actions.py
import frappe
import json
import sys
from io import StringIO

def execute_script(params, user):
    """
    Execute a Python script with safety restrictions
    """
    try:
        script = params.get("script")
        context = params.get("context", {})
        
        if not script:
            return {
                "status": "clarify",
                "question": "What script would you like me to execute?",
                "pending_action": "run_script",
                "pending_params": params
            }
        
        # Check permissions
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required to execute scripts"}
        
        # Safety: Prevent dangerous operations
        dangerous_keywords = [
            'os.system', 'os.popen', 'subprocess', 'eval', 'exec', 'compile',
            '__import__', 'open', 'file', 'input', 'raw_input', 'globals', 'locals'
        ]
        
        for keyword in dangerous_keywords:
            if keyword in script:
                return {"error": f"Script contains restricted keyword: {keyword}"}
        
        # Create a safe execution environment
        safe_globals = {
            '__builtins__': {
                'print': print,
                'len': len,
                'str': str,
                'int': int,
                'float': float,
                'list': list,
                'dict': dict,
                'tuple': tuple,
                'set': set,
                'range': range,
                'enumerate': enumerate,
                'zip': zip,
                'map': map,
                'filter': filter,
                'sum': sum,
                'max': max,
                'min': min,
                'sorted': sorted,
                'reversed': reversed,
                'type': type,
                'isinstance': isinstance,
                'hasattr': hasattr,
                'getattr': getattr,
                'setattr': setattr,
            },
            'frappe': frappe,
            'context': context,
        }
        
        # Capture output
        old_stdout = sys.stdout
        sys.stdout = StringIO()
        
        try:
            # Execute the script
            exec(script, safe_globals, {})
            output = sys.stdout.getvalue()
        finally:
            sys.stdout = old_stdout
        
        return {
            "executed": True,
            "script": script[:100] + "..." if len(script) > 100 else script,
            "output": output or "Script executed successfully (no output)",
            "message": "Script executed successfully"
        }
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Script Execution Error")
        return {"error": f"Script execution failed: {str(e)}"}

def run_report_script(params, user):
    """
    Run a report script (similar to execute_script but with report context)
    """
    try:
        script = params.get("script")
        doctype = params.get("doctype")
        filters = params.get("filters", {})
        
        if not script:
            return {
                "status": "clarify",
                "question": "What report script would you like to run?",
                "pending_action": "run_report_script",
                "pending_params": params
            }
        
        # Check permissions
        if "System Manager" not in frappe.get_roles(user):
            return {"error": "System Manager role required"}
        
        # Prepare report context
        report_context = {
            "doctype": doctype,
            "filters": filters,
            "data": [],
            "columns": []
        }
        
        # Execute the script
        safe_globals = {
            '__builtins__': {
                'print': print,
                'len': len,
                'str': str,
                'int': int,
                'float': float,
                'list': list,
                'dict': dict,
                'tuple': tuple,
                'set': set,
                'range': range,
                'enumerate': enumerate,
                'zip': zip,
                'sum': sum,
                'max': max,
                'min': min,
                'sorted': sorted,
                'type': type,
            },
            'frappe': frappe,
            'context': report_context,
            'doctype': doctype,
            'filters': filters,
        }
        
        old_stdout = sys.stdout
        sys.stdout = StringIO()
        
        try:
            exec(script, safe_globals, {})
            output = sys.stdout.getvalue()
        finally:
            sys.stdout = old_stdout
        
        # Build result
        result = {
            "report": True,
            "doctype": doctype,
            "data": report_context.get("data", []),
            "columns": report_context.get("columns", []),
            "output": output,
            "message": f"Report generated for {doctype}"
        }
        
        return result
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Report Script Error")
        return {"error": f"Report script failed: {str(e)}"}