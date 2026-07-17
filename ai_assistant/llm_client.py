# llm_client.py - Complete Working Version
import requests
import json
import frappe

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
            # Try to extract JSON from text
            import re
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