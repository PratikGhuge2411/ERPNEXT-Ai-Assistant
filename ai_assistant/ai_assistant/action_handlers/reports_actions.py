# action_handlers/report_actions.py
import frappe
import json
from datetime import datetime, timedelta

def generate_report(params, user):
    """
    Generate various types of reports
    """
    try:
        report_type = params.get("type")
        doctype = params.get("doctype")
        filters = params.get("filters", {})
        columns = params.get("columns", [])
        group_by = params.get("group_by")
        order_by = params.get("order_by")
        limit = params.get("limit", 100)
        
        # Check if we need more info
        if not doctype:
            return {
                "status": "clarify",
                "question": "Which doctype would you like to generate a report for?",
                "pending_action": "generate_report",
                "pending_params": params
            }
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"DocType '{doctype}' not found"}
        
        # Build the report
        if report_type == "sales":
            return generate_sales_report(doctype, filters, group_by, limit)
        elif report_type == "inventory":
            return generate_inventory_report(doctype, filters, group_by, limit)
        elif report_type == "financial":
            return generate_financial_report(doctype, filters, group_by, limit)
        elif report_type == "employee":
            return generate_employee_report(doctype, filters, group_by, limit)
        else:
            # Generic report
            return generate_generic_report(doctype, filters, columns, group_by, order_by, limit)
        
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant - Report Generation Error")
        return {"error": f"Report generation failed: {str(e)}"}

def generate_generic_report(doctype, filters, columns, group_by, order_by, limit):
    """Generate a generic report with custom columns"""
    try:
        # If no columns specified, get all fields
        if not columns:
            meta = frappe.get_meta(doctype)
            columns = [df.fieldname for df in meta.fields if df.in_list_view]
            if not columns:
                columns = ["name", "creation", "modified_by"]
        
        # Query data
        data = frappe.get_list(
            doctype,
            fields=columns,
            filters=filters,
            group_by=group_by,
            order_by=order_by or "creation desc",
            limit=limit,
            ignore_permissions=False
        )
        
        return {
            "report": True,
            "report_type": "generic",
            "doctype": doctype,
            "columns": columns,
            "data": data,
            "count": len(data),
            "filters": filters,
            "message": f"Generated report for {doctype} with {len(data)} records"
        }
        
    except Exception as e:
        return {"error": f"Generic report failed: {str(e)}"}

def generate_sales_report(doctype, filters, group_by, limit):
    """Generate sales report"""
    try:
        # Default to Sales Order or Sales Invoice
        if not doctype or doctype == "DocType":
            doctype = "Sales Invoice"
        
        if not frappe.db.exists("DocType", doctype):
            doctype = "Sales Order"
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": "No sales doctype found"}
        
        # Set default filters
        if not filters:
            filters = {
                "docstatus": 1,  # Submitted
                "creation": [">", (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")]
            }
        
        # Build fields for sales report
        fields = [
            "name", "customer", "customer_name", "grand_total", 
            "total", "net_total", "status", "transaction_date"
        ]
        
        # Get sales data
        data = frappe.get_list(
            doctype,
            fields=fields,
            filters=filters,
            order_by="transaction_date desc",
            limit=limit
        )
        
        # Calculate summary
        total_sales = sum(d.get("grand_total", 0) for d in data)
        total_count = len(data)
        avg_sales = total_sales / total_count if total_count > 0 else 0
        
        return {
            "report": True,
            "report_type": "sales",
            "doctype": doctype,
            "data": data,
            "summary": {
                "total_sales": total_sales,
                "total_count": total_count,
                "average_sales": avg_sales,
                "period": "Last 30 days"
            },
            "columns": fields,
            "message": f"Sales Report: {total_count} transactions, Total: {total_sales}"
        }
        
    except Exception as e:
        return {"error": f"Sales report failed: {str(e)}"}

def generate_inventory_report(doctype, filters, group_by, limit):
    """Generate inventory report"""
    try:
        doctype = "Item" if not doctype or doctype == "DocType" else doctype
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"Doctype '{doctype}' not found"}
        
        fields = [
            "name", "item_name", "item_code", "stock_uom", "standard_rate",
            "last_purchase_rate", "valuation_rate", "description"
        ]
        
        data = frappe.get_list(
            doctype,
            fields=fields,
            filters=filters,
            order_by="name",
            limit=limit
        )
        
        return {
            "report": True,
            "report_type": "inventory",
            "doctype": doctype,
            "data": data,
            "columns": fields,
            "count": len(data),
            "message": f"Inventory Report: {len(data)} items"
        }
        
    except Exception as e:
        return {"error": f"Inventory report failed: {str(e)}"}

def generate_financial_report(doctype, filters, group_by, limit):
    """Generate financial report"""
    try:
        doctypes = ["Sales Invoice", "Purchase Invoice", "Payment Entry", "Journal Entry"]
        
        report_data = {}
        
        for dt in doctypes:
            if frappe.db.exists("DocType", dt):
                data = frappe.get_list(
                    dt,
                    fields=["name", "grand_total", "posting_date", "status"],
                    filters={
                        "docstatus": 1,
                        "posting_date": [">", (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")]
                    },
                    limit=50
                )
                report_data[dt] = data
        
        summary = {}
        for dt, data in report_data.items():
            total = sum(d.get("grand_total", 0) for d in data)
            summary[dt] = {
                "total_amount": total,
                "count": len(data),
                "records": data
            }
        
        return {
            "report": True,
            "report_type": "financial",
            "data": report_data,
            "summary": summary,
            "message": "Financial summary generated"
        }
        
    except Exception as e:
        return {"error": f"Financial report failed: {str(e)}"}

def generate_employee_report(doctype, filters, group_by, limit):
    """Generate employee report"""
    try:
        doctype = "Employee" if not doctype or doctype == "DocType" else doctype
        
        if not frappe.db.exists("DocType", doctype):
            return {"error": f"Doctype '{doctype}' not found"}
        
        fields = [
            "name", "employee_name", "department", "designation", "status",
            "date_of_joining", "date_of_birth", "gender", "reports_to"
        ]
        
        data = frappe.get_list(
            doctype,
            fields=fields,
            filters=filters,
            order_by="department",
            limit=limit
        )
        
        # Group by department
        dept_summary = {}
        for emp in data:
            dept = emp.get("department", "Unassigned")
            if dept not in dept_summary:
                dept_summary[dept] = 0
            dept_summary[dept] += 1
        
        return {
            "report": True,
            "report_type": "employee",
            "doctype": doctype,
            "data": data,
            "department_summary": dept_summary,
            "columns": fields,
            "count": len(data),
            "message": f"Employee Report: {len(data)} employees across {len(dept_summary)} departments"
        }
        
    except Exception as e:
        return {"error": f"Employee report failed: {str(e)}"}