# action_handlers/query_actions.py
import frappe
import json
from datetime import datetime, timedelta

def query_data(doctype, filters=None, fields=None, group_by=None, 
               order_by=None, limit=20, user=None):
    """Query data with advanced filtering"""
    
    if not frappe.db.exists("DocType", doctype):
        return {"error": f"DocType '{doctype}' not found"}
    
    # Build query
    filters = filters or {}
    fields = fields or ["*"]
    
    try:
        data = frappe.get_list(
            doctype,
            fields=fields,
            filters=filters,
            group_by=group_by,
            order_by=order_by,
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

def generate_analytics(report_type, date_range=None, group_by=None, user=None):
    """Generate analytics reports"""
    
    if not date_range:
        # Default to last 30 days
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        date_range = {"from": start_date, "to": end_date}
    
    # Different report types
    if report_type == "sales":
        return generate_sales_report(date_range, group_by)
    elif report_type == "inventory":
        return generate_inventory_report()
    elif report_type == "financial":
        return generate_financial_report(date_range)
    elif report_type == "employee":
        return generate_employee_report()
    else:
        return {"error": f"Unknown report type: {report_type}"}

def generate_sales_report(date_range, group_by):
    """Generate sales report"""
    
    filters = {
        "transaction_date": ["between", [date_range["from"], date_range["to"]]],
        "docstatus": 1
    }
    
    if group_by:
        # Group by customer, item, etc.
        group_field = group_by
        sales_data = frappe.db.get_list(
            "Sales Invoice",
            fields=[f"sum(grand_total) as total, {group_field}"],
            filters=filters,
            group_by=group_field
        )
    else:
        # Overall sales
        sales_data = frappe.db.get_value("Sales Invoice", filters, ["sum(grand_total) as total"])
    
    return {
        "report": "Sales Report",
        "date_range": date_range,
        "data": sales_data,
        "message": f"Sales report generated for {date_range['from']} to {date_range['to']}"
    }