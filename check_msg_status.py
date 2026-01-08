import os
from twilio.rest import Client
from dotenv import load_dotenv

load_dotenv(override=True)

account_sid = os.environ.get("TWILIO_ACCOUNT_SID")
auth_token = os.environ.get("TWILIO_AUTH_TOKEN")
client = Client(account_sid, auth_token)

# SID from the previous successful call
message_sid = "SMb746ac5ab1f81927be10fb2788fd2137"

try:
    message = client.messages(message_sid).fetch()
    print(f"Status: {message.status}")
    print(f"Error Code: {message.error_code}")
    print(f"Error Message: {message.error_message}")
except Exception as e:
    print(f"Failed to fetch message status: {e}")
