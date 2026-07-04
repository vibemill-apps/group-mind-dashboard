def format_triage_log(triage):
    intent = triage.get("intent", "unknown")
    sentiment = triage.get("sentiment", "neutral")
    action = triage.get("action", "No action taken")
    escalated = triage.get("escalated", False)
    calendar = triage.get("calendar_event")
    log = "**🔍 Triage Decision**\n"
    log += f"- Intent: *{intent}*\n"
    log += f"- Sentiment: *{sentiment}*\n"
    log += f"- Action: {action}\n"
    log += f"- Escalated: {'🚨 Yes' if escalated else '✅ No'}\n"
    if calendar and isinstance(calendar, dict):
        log += f"- 📅 Calendar Event: **{calendar.get('title','Event')}** on {calendar.get('date','?')} at {calendar.get('time','?')} ([Link]({calendar.get('link','#')}))\n"
    else:
        log += "- No calendar event created.\n"
    return log
