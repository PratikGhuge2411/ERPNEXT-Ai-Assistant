import frappe


def _pick_valid_fields(doctype, requested_fields):
    """Keep only fields that actually exist on this doctype; fall back sensibly."""
    meta = frappe.get_meta(doctype)
    valid_fieldnames = {df.fieldname for df in meta.fields}
    valid_fieldnames.add("name")

    good_fields = [f for f in requested_fields if f in valid_fieldnames and f != "*"]

    if not good_fields:
        if meta.title_field and meta.title_field in valid_fieldnames:
            good_fields = [meta.title_field]
        else:
            data_field = next(
                (df.fieldname for df in meta.fields if df.fieldtype in ("Data", "Small Text")),
                None
            )
            good_fields = [data_field] if data_field else ["name"]

    return good_fields


def run_query(parsed):
    if not parsed:
        return {"error": "Could not understand the request."}

    doctype = parsed.get("doctype")
    filters = parsed.get("filters", {}) or {}
    requested_fields = parsed.get("fields", ["name"]) or ["name"]
    limit = parsed.get("limit", 20) or 20

    if not doctype or not frappe.db.exists("DocType", doctype):
        return {"error": f"I don't recognize the doctype '{doctype}'."}

    fields = _pick_valid_fields(doctype, requested_fields)

    if doctype == "Attendance" and filters.get("status") == "Present":
        filters["attendance_date"] = frappe.utils.today()

    try:
        # TRUE total count, independent of the display limit
        true_count = frappe.db.count(doctype, filters=filters)

        # Sample of records for display (capped at `limit`)
        records = frappe.get_list(
            doctype,
            filters=filters,
            fields=fields,
            limit_page_length=limit
        )
    except Exception as e:
        frappe.log_error(str(e), "AI Assistant query error")
        return {"error": "Something went wrong running that query."}

    names = [r.get(fields[0]) for r in records]

    return {
        "count": true_count,
        "shown": len(names),
        "names": names,
        "doctype": doctype,
        "fields_used": fields,
        "filters_used": filters,
        "truncated": true_count > len(names)
    }