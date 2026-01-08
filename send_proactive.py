import os
from twilio.rest import Client
from dotenv import load_dotenv

load_dotenv(override=True)

# Twilio Configuration
account_sid = os.environ.get("TWILIO_ACCOUNT_SID")
auth_token = os.environ.get("TWILIO_AUTH_TOKEN")
client = Client(account_sid, auth_token)

# Receiver and Sender
to_number = "whatsapp:+2349164927191"
from_number = os.environ.get("TWILIO_WHATSAPP_NUMBER", "whatsapp:+14155238886")

# Message Content
message_body = """Hello! This is Workmerate ERP Suite. 🚀 

We are here to help your business stay compliant with the new Nigerian Tax Law (NTAA 2025). 

How can we assist you with your ERP needs today?"""

try:
    message = client.messages.create(
        body=message_body,
        from_=from_number,
        to=to_number
    )
    print(f"Message sent successfully! SID: {message.sid}")
except Exception as e:
    print(f"Failed to send message: {e}")
