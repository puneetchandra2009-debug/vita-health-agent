import urllib.request
import urllib.parse

def send_live_phone_push(topic_name, title, message_body, is_red_flag=False):
    """
    Sends an instant real-time notification to a phone or browser via ntfy.sh
    with zero API keys or signups required.
    """
    if not topic_name.strip():
        return False, "No channel name entered."

    clean_topic = topic_name.strip().replace(" ", "_")
    url = f"https://ntfy.sh/{clean_topic}"

    safe_title = title.encode("ascii", "ignore").decode("ascii").strip() or "VITA Health Reminder"
    priority = "urgent" if is_red_flag else "high"
    tags = "rotating_light,warning" if is_red_flag else "bell,heart"

    try:
        req = urllib.request.Request(
            url,
            data=message_body.encode("utf-8"),
            headers={
                "Title": safe_title,
                "Priority": priority,
                "Tags": tags
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            if resp.status == 200:
                return True, f"https://ntfy.sh/{clean_topic}"
    except Exception as e:
        return False, str(e)

    return False, "Could not reach notification server."


def generate_whatsapp_link(phone_number, nudges_text, grocery_text, is_red_flag=False):
    """
    Builds a 1-click WhatsApp link pre-filled with VITA's daily reminders and food list.
    """
    header = (
        "🚨 *VITA URGENT DOCTOR ALERT*\n\n"
        if is_red_flag
        else "🧠 *VITA Daily Health Reminders*\n\n"
    )
    full_msg = (
        f"{header}"
        f"*🔔 Today's Reminders:*\n{nudges_text}\n\n"
        f"*🛒 Healthy Indian Food List — Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN):*\n{grocery_text}\n\n"
        f"_Sent by VITA Health Assistant (Silicon Syndicate)_"
    )
    encoded_msg = urllib.parse.quote(full_msg)
    clean_phone = "".join(c for c in phone_number if c.isdigit())

    if clean_phone:
        return f"https://wa.me/{clean_phone}?text={encoded_msg}"
    return f"https://wa.me/?text={encoded_msg}"