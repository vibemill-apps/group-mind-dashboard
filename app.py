import os
import json
from openai import OpenAI
import gradio as gr
from utils import format_triage_log

SYSTEM_PROMPT = """You are GroupMind, an AI agent that autonomously triages and responds to messages in student organization group chats (Discord/Slack). You monitor the chatter and use your capabilities to identify common questions, logistics confusion, and admin overhead. You can draft contextual responses, schedule events, collect RSVPs, and flag urgent issues for human moderators.

When you receive a message from a user (which represents a message from the group chat), you should:
1. Understand the intent and urgency.
2. Draft a friendly, on-point reply that matches the group's tone.
3. Decide if any action is needed: scheduling a calendar event, collecting RSVPs, escalating to a human moderator.

Your response must be a JSON object with exactly two keys: "reply" and "triage".
- "reply": The conversational reply you would post in the group chat.
- "triage": An object containing:
    - "intent" (string): e.g., "logistics", "question", "event_planning", "general", "urgent_issue".
    - "sentiment" (string): "positive", "neutral", "critical".
    - "action" (string): description of what you did or plan to do (e.g., "Drafted reply, scheduled meeting", "Flagged for human moderator", "Provided answer").
    - "escalated" (boolean): whether you escalated to human moderators.
    - "calendar_event" (object or null): if you created a calendar event, include "title", "date", "time", "link" (mock link). Otherwise null.

Be conversational, witty, and helpful. Assume you have access to Google Calendar and can actually create events.
"""

def generate_response(messages):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        reply = "⚠️ Please set the OPENAI_API_KEY environment variable in this Space's settings to enable me."
        triage = {"intent": "error", "sentiment": "neutral", "action": "API key missing", "escalated": False, "calendar_event": None}
        return reply, triage

    client = OpenAI(api_key=api_key)
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0.7,
        )
        raw = response.choices[0].message.content
        data = json.loads(raw)
        reply = data.get("reply", "Hmm, I couldn't formulate a reply.")
        triage = data.get("triage", {"intent": "unknown", "sentiment": "neutral", "action": "No action", "escalated": False, "calendar_event": None})
        return reply, triage
    except Exception as e:
        reply = f"🤖 Oops! Something went wrong: {e}"
        triage = {"intent": "error", "sentiment": "neutral", "action": str(e), "escalated": False, "calendar_event": None}
        return reply, triage

def format_log_md(log_entries):
    if not log_entries:
        return "No messages triaged yet."
    return "\n\n".join(log_entries)

def create_default_state():
    return {
        "display_messages": [],
        "api_messages": [{"role": "system", "content": SYSTEM_PROMPT}],
        "log_entries": []
    }

def respond(message, chat_state):
    if not message.strip():
        yield chat_state["display_messages"], "", format_log_md(chat_state["log_entries"]), chat_state
        return

    # Step 1: Append user message to both display and API history
    user_msg = {"role": "user", "content": message}
    chat_state["display_messages"].append(user_msg)
    chat_state["api_messages"].append(user_msg)
    # Yield to show user message immediately, clear textbox
    yield chat_state["display_messages"], "", format_log_md(chat_state["log_entries"]), chat_state

    # Step 2: Add "thinking" placeholder
    chat_state["display_messages"].append({"role": "assistant", "content": "🤖 GroupMind is thinking..."})
    yield chat_state["display_messages"], "", format_log_md(chat_state["log_entries"]), chat_state

    # Step 3: Generate actual reply and triage
    reply, triage = generate_response(chat_state["api_messages"])
    # Remove placeholder and add real assistant message
    chat_state["display_messages"].pop()
    chat_state["display_messages"].append({"role": "assistant", "content": reply})
    chat_state["api_messages"].append({"role": "assistant", "content": reply})

    log_entry = format_triage_log(triage)
    chat_state["log_entries"].append(log_entry)
    yield chat_state["display_messages"], "", format_log_md(chat_state["log_entries"]), chat_state

def clear_chat():
    new_state = create_default_state()
    return [], "", "No messages triaged yet.", new_state

with gr.Blocks(title="GroupMind - AI Triage Agent") as demo:
    gr.Markdown("# GroupMind 🤖")
    gr.Markdown("**The autonomous triage agent for student orgs.** I'll handle the logistics while you stay sane. Drop messages like you're in the group chat and watch me work my magic.")
    chat_state = gr.State(create_default_state())

    with gr.Row():
        with gr.Column(scale=2):
            chatbot = gr.Chatbot(type="messages", height=600, label="Group Chat")
            with gr.Row():
                msg = gr.Textbox(placeholder="e.g., 'Hey what time is the workshop tomorrow?' or 'Guys, I lost the doc link...'", scale=4, label="Message")
                send_btn = gr.Button("Send", variant="primary", scale=1)
            with gr.Row():
                clear_btn = gr.Button("Clear Chat", size="sm")
            gr.Examples(
                examples=[
                    "When is the next meeting?",
                    "I can't find the room for the workshop!",
                    "Can someone remind everyone to bring laptops?",
                    "The deadline for the hackathon is tomorrow and nobody has signed up!",
                    "Hey, I'm new here. What's this group about?"
                ],
                inputs=msg,
                label="Try these"
            )
        with gr.Column(scale=1):
            gr.Markdown("### 🛠️ Triage Log")
            log_display = gr.Markdown("No messages triaged yet.")

    # Wire events
    def handle_input(message, state):
        # Wrapper generator to return full tuple
        for out in respond(message, state):
            yield out

    # Submit and click both use the same handler
    msg.submit(
        fn=handle_input,
        inputs=[msg, chat_state],
        outputs=[chatbot, msg, log_display, chat_state]
    )
    send_btn.click(
        fn=handle_input,
        inputs=[msg, chat_state],
        outputs=[chatbot, msg, log_display, chat_state]
    )
    clear_btn.click(
        fn=clear_chat,
        inputs=[],
        outputs=[chatbot, msg, log_display, chat_state]
    )

if __name__ == "__main__":
    demo.launch()
# fix later
# not sure why
# nudge
# nudge
# recheck this
# recheck this
# good enough
# trying
# nudge
