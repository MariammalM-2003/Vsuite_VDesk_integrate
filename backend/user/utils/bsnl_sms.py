import requests

# ===============================
# BSNL CONFIG
# ===============================
BSNL_SEND_SMS_URL = "https://bulksms.bsnl.in:5010/api/Send_SMS"

BSNL_JWT_TOKEN = "YOUR_BSNL_JWT_TOKEN"

BSNL_HEADER = "VNITSD"
BSNL_ENTITY_ID = "1401397270000076962"

# ===============================
# TEMPLATE IDS (AFTER APPROVAL)
# ===============================
BSNL_OTP_TEMPLATE_ID = "1407XXXXXXXXXXXXXXX"

BSNL_COMPLAINT_REG_TEMPLATE_ID = "1407XXXXXXXXXXXXXXX"
BSNL_ASSIGN_CUSTOMER_TEMPLATE_ID = "1407XXXXXXXXXXXXXXX"
BSNL_COMPLETED_TEMPLATE_ID = "1407XXXXXXXXXXXXXXX"
BSNL_CANCEL_ASSIGN_STAFF_TEMPLATE_ID = "1407XXXXXXXXXXXXXXX"
BSNL_REASSIGN_CUSTOMER_TEMPLATE_ID = "1407XXXXXXXXXXXXXXX"
BSNL_REASSIGN_STAFF_TEMPLATE_ID = "1407XXXXXXXXXXXXXXX"


# ===============================
# COMMON HEADERS
# ===============================
def _headers():
    return {
        "Authorization": f"Bearer {BSNL_JWT_TOKEN}",
        "Content-Type": "application/json"
    }


# ===============================
# OTP SMS
# ===============================
def send_otp_sms(mobile, otp):
    payload = {
        "Header": BSNL_HEADER,
        "Target": mobile,
        "Is_Unicode": "0",
        "Is_Flash": "0",
        "Message_Type": "SI",
        "Entity_Id": BSNL_ENTITY_ID,
        "Content_Template_Id": BSNL_OTP_TEMPLATE_ID,
        "Template_Keys_and_Values": [
            {"Key": "OTP", "Value": str(otp)}
        ]
    }
    return requests.post(BSNL_SEND_SMS_URL, json=payload, headers=_headers()).json()


# ===============================
# COMPLAINT REGISTERED (CUSTOMER)
# ===============================
def send_complaint_registered_sms(mobile, cname, cno, pid, comp, addi, addii):
    payload = {
        "Header": BSNL_HEADER,
        "Target": mobile,
        "Message_Type": "SI",
        "Entity_Id": BSNL_ENTITY_ID,
        "Content_Template_Id": BSNL_COMPLAINT_REG_TEMPLATE_ID,
        "Template_Keys_and_Values": [
            {"Key": "cname", "Value": cname},
            {"Key": "cno", "Value": cno},
            {"Key": "pid", "Value": pid},
            {"Key": "comp", "Value": comp},
            {"Key": "addi", "Value": addi},
            {"Key": "addii", "Value": addii}
        ]
    }
    return requests.post(BSNL_SEND_SMS_URL, json=payload, headers=_headers()).json()


# ===============================
# COMPLAINT ASSIGNED (CUSTOMER)
# ===============================
def send_assign_customer_sms(mobile, cname, cno, sname, sphone):
    payload = {
        "Header": BSNL_HEADER,
        "Target": mobile,
        "Message_Type": "SI",
        "Entity_Id": BSNL_ENTITY_ID,
        "Content_Template_Id": BSNL_ASSIGN_CUSTOMER_TEMPLATE_ID,
        "Template_Keys_and_Values": [
            {"Key": "cname", "Value": cname},
            {"Key": "cno", "Value": cno},
            {"Key": "sname", "Value": sname},
            {"Key": "sphone", "Value": sphone}
        ]
    }
    return requests.post(BSNL_SEND_SMS_URL, json=payload, headers=_headers()).json()


# ===============================
# COMPLAINT COMPLETED (CUSTOMER)
# ===============================
def send_completed_sms(mobile, cname, cno, pay, remark):
    payload = {
        "Header": BSNL_HEADER,
        "Target": mobile,
        "Message_Type": "SI",
        "Entity_Id": BSNL_ENTITY_ID,
        "Content_Template_Id": BSNL_COMPLETED_TEMPLATE_ID,
        "Template_Keys_and_Values": [
            {"Key": "cname", "Value": cname},
            {"Key": "cno", "Value": cno},
            {"Key": "pay", "Value": pay},
            {"Key": "remark", "Value": remark}
        ]
    }
    return requests.post(BSNL_SEND_SMS_URL, json=payload, headers=_headers()).json()


# ===============================
# ASSIGNMENT CANCELLED (STAFF)
# ===============================
def send_cancel_assign_staff_sms(mobile, sname, cno, cname, comp, addi, addii, cphone):
    payload = {
        "Header": BSNL_HEADER,
        "Target": mobile,
        "Message_Type": "SI",
        "Entity_Id": BSNL_ENTITY_ID,
        "Content_Template_Id": BSNL_CANCEL_ASSIGN_STAFF_TEMPLATE_ID,
        "Template_Keys_and_Values": [
            {"Key": "sname", "Value": sname},
            {"Key": "cno", "Value": cno},
            {"Key": "cname", "Value": cname},
            {"Key": "comp", "Value": comp},
            {"Key": "addi", "Value": addi},
            {"Key": "addii", "Value": addii},
            {"Key": "cphone", "Value": cphone}
        ]
    }
    return requests.post(BSNL_SEND_SMS_URL, json=payload, headers=_headers()).json()


# ===============================
# REASSIGNED (CUSTOMER)
# ===============================
def send_reassign_customer_sms(mobile, cname, cno, sname, sphone):
    payload = {
        "Header": BSNL_HEADER,
        "Target": mobile,
        "Message_Type": "SI",
        "Entity_Id": BSNL_ENTITY_ID,
        "Content_Template_Id": BSNL_REASSIGN_CUSTOMER_TEMPLATE_ID,
        "Template_Keys_and_Values": [
            {"Key": "cname", "Value": cname},
            {"Key": "cno", "Value": cno},
            {"Key": "sname", "Value": sname},
            {"Key": "sphone", "Value": sphone}
        ]
    }
    return requests.post(BSNL_SEND_SMS_URL, json=payload, headers=_headers()).json()


# ===============================
# REASSIGNED (STAFF)
# ===============================
def send_reassign_staff_sms(mobile, sname, cno, cname, comp, addi, addii, cphone):
    payload = {
        "Header": BSNL_HEADER,
        "Target": mobile,
        "Message_Type": "SI",
        "Entity_Id": BSNL_ENTITY_ID,
        "Content_Template_Id": BSNL_REASSIGN_STAFF_TEMPLATE_ID,
        "Template_Keys_and_Values": [
            {"Key": "sname", "Value": sname},
            {"Key": "cno", "Value": cno},
            {"Key": "cname", "Value": cname},
            {"Key": "comp", "Value": comp},
            {"Key": "addi", "Value": addi},
            {"Key": "addii", "Value": addii},
            {"Key": "cphone", "Value": cphone}
        ]
    }
    return requests.post(BSNL_SEND_SMS_URL, json=payload, headers=_headers()).json()
