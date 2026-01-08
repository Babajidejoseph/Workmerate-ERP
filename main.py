"""
Workmerate ERP Suite - Main Application

FastAPI-based WhatsApp webhook server that handles:
- Incoming WhatsApp messages via Twilio
- Media file uploads
- AI agent interactions
- PDF document delivery

Author: Workmerate Engineering Team
Version: 2.0.0
"""

import json
import os
import time
from typing import Optional

import requests
import uvicorn
from fastapi import BackgroundTasks, FastAPI, Form, Request, Response
from fastapi.staticfiles import StaticFiles
from twilio.rest import Client
from twilio.twiml.messaging_response import MessagingResponse

from agent import ConversationAgent
from config import settings
from logger import get_logger

# Application metadata
APP_TITLE = "Workmerate ERP Suite"
APP_DESCRIPTION = "AI-powered WhatsApp ERP Agent for SME business automation"
APP_VERSION = "2.0.0"

# Module logger
log = get_logger("main")

# Initialize FastAPI application
app = FastAPI(
    title=APP_TITLE,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
)

# Initialize conversation agent
agent = ConversationAgent()

# Initialize Twilio client
twilio_client = Client(
    settings.twilio.account_sid,
    settings.twilio.auth_token
)

# Ensure directories exist
os.makedirs(settings.app.receipts_dir, exist_ok=True)
os.makedirs(settings.app.knowledge_dir, exist_ok=True)

# Mount static files for serving generated PDFs
app.mount(
    "/receipts",
    StaticFiles(directory=settings.app.receipts_dir),
    name="receipts"
)


# =============================================================================
# Helper Functions
# =============================================================================

async def send_typing_indicator(to_phone: str, message_sid: str) -> None:
    """
    Send a typing indicator to the user via Twilio's Beta API.
    
    Args:
        to_phone: Recipient's WhatsApp phone number
        message_sid: SID of the incoming message being responded to
    
    Note:
        This is a Beta feature and may not work in all environments.
    """
    try:
        payload = {
            'from': settings.twilio.whatsapp_number,
            'to': to_phone,
            'messageId': message_sid,
            'channel': 'whatsapp'
        }
        
        response = requests.post(
            settings.twilio.typing_indicator_url,
            data=payload,
            auth=(settings.twilio.account_sid, settings.twilio.auth_token),
            timeout=5
        )
        
        log.debug(f"Typing indicator response: {response.status_code}")
        
    except Exception as e:
        log.warning(f"Failed to send typing indicator: {e}")


def determine_file_extension(content_type: Optional[str]) -> str:
    """
    Determine file extension from MIME content type.
    
    Args:
        content_type: MIME type of the file
        
    Returns:
        Appropriate file extension
    """
    if not content_type:
        return ".bin"
    
    content_type = content_type.lower()
    
    if "pdf" in content_type:
        return ".pdf"
    elif "msword" in content_type or "officedocument" in content_type:
        return ".docx"
    elif "text/plain" in content_type:
        return ".txt"
    elif "image" in content_type:
        return ".jpg"
    else:
        return ".bin"


async def download_media_file(
    media_url: str,
    content_type: Optional[str]
) -> Optional[str]:
    """
    Download media file from Twilio and save to knowledge directory.
    
    Args:
        media_url: URL to download the media from
        content_type: MIME type of the media
        
    Returns:
        Filename of saved file or None if download failed
    """
    try:
        extension = determine_file_extension(content_type)
        filename = f"upload_{int(time.time())}{extension}"
        file_path = os.path.join(settings.app.knowledge_dir, filename)
        
        response = requests.get(
            media_url,
            auth=(settings.twilio.account_sid, settings.twilio.auth_token),
            timeout=30
        )
        
        if response.status_code == 200:
            with open(file_path, "wb") as f:
                f.write(response.content)
            
            log.info(f"Saved uploaded file: {filename}")
            return filename
        else:
            log.warning(f"Failed to download media: HTTP {response.status_code}")
            return None
            
    except Exception as e:
        log.error(f"Error downloading media: {e}")
        return None


def extract_pdf_marker(text: str) -> Optional[str]:
    """
    Extract PDF filename from [PDF:filename] marker in text.
    
    Args:
        text: Text containing potential PDF marker
        
    Returns:
        Filename or None if no marker found
    """
    if "[PDF:" not in text:
        return None
    
    start_idx = text.find("[PDF:") + 5
    end_idx = text.find("]", start_idx)
    
    if end_idx == -1:
        return None
    
    return text[start_idx:end_idx]


def clean_response_text(text: str) -> str:
    """
    Clean response text by removing PDF markers and handling JSON.
    
    Args:
        text: Raw response text
        
    Returns:
        Cleaned text suitable for display
    """
    # Remove PDF marker
    if "[PDF:" in text:
        start = text.find("[PDF:")
        end = text.find("]", start) + 1
        if end > start:
            text = text[:start] + text[end:]
    
    # Handle accidental JSON responses
    try:
        data = json.loads(text.strip())
        if isinstance(data, dict):
            if "content" in data:
                return data["content"]
            elif "params" in data and "content" in data["params"]:
                return data["params"]["content"]
    except (json.JSONDecodeError, TypeError):
        pass
    
    return text.strip()


def construct_media_url(request: Request, filename: str) -> str:
    """
    Construct publicly accessible URL for media files.
    
    Handles both ngrok and direct access scenarios.
    
    Args:
        request: FastAPI request object
        filename: Name of the file to serve
        
    Returns:
        Full URL to the media file
    """
    # Check for forwarded headers (ngrok/proxy)
    forwarded_host = (
        request.headers.get("X-Forwarded-Host") or 
        request.headers.get("Host", "")
    )
    forwarded_proto = request.headers.get("X-Forwarded-Proto", "https")
    
    if forwarded_host and "ngrok" in forwarded_host:
        return f"{forwarded_proto}://{forwarded_host}/receipts/{filename}"
    
    # Fallback to base URL
    base_url = str(request.base_url).rstrip('/')
    return f"{base_url}/receipts/{filename}"


# =============================================================================
# API Endpoints
# =============================================================================

@app.get("/health")
async def health_check() -> dict:
    """
    Health check endpoint for monitoring.
    
    Returns:
        Status information
    """
    return {
        "status": "healthy",
        "service": APP_TITLE,
        "version": APP_VERSION,
    }


@app.post("/whatsapp")
async def whatsapp_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    Body: Optional[str] = Form(None),
    From: str = Form(...),
    MessageSid: Optional[str] = Form(None),
    NumMedia: int = Form(0),
    MediaUrl0: Optional[str] = Form(None),
    MediaContentType0: Optional[str] = Form(None),
) -> Response:
    """
    Handle incoming WhatsApp messages from Twilio.
    
    Args:
        request: FastAPI request object
        background_tasks: Background task manager
        Body: Message text content
        From: Sender's WhatsApp number
        MessageSid: Twilio message SID
        NumMedia: Number of media attachments
        MediaUrl0: URL of first media attachment
        MediaContentType0: Content type of first attachment
        
    Returns:
        TwiML response for Twilio
    """
    user_message = Body or ""
    user_phone = From
    start_time = time.time()
    
    log.info(f"Received message from {user_phone} (media: {NumMedia})")
    
    # Handle media uploads
    if NumMedia > 0 and MediaUrl0:
        filename = await download_media_file(MediaUrl0, MediaContentType0)
        if filename:
            user_message += f"\n[Document Uploaded: {filename}]"
    
    # Trigger typing indicator (disabled - Beta API issues)
    # if MessageSid:
    #     background_tasks.add_task(send_typing_indicator, user_phone, MessageSid)
    
    # Generate AI response
    try:
        response_text = agent.get_response(user_message, user_phone)
    except Exception as e:
        log.error(f"Agent error: {e}", exc_info=True)
        response_text = "I'm having trouble processing that. Please try again."
    
    duration = time.time() - start_time
    log.info(f"Response generated in {duration:.2f}s")
    log.info(f"Raw response preview: {response_text[:150]}...")
    
    # Build TwiML response
    twiml = MessagingResponse()
    msg = twiml.message()
    
    # Extract PDF marker if present
    pdf_filename = extract_pdf_marker(response_text)
    
    # Clean and set message body
    clean_text = clean_response_text(response_text)
    
    # If clean_text looks like broken JSON, provide fallback
    if clean_text.startswith("{") and "action" in clean_text:
        log.warning("Response appears to be raw JSON - providing fallback")
        clean_text = "I'm processing your request. Please try again or rephrase your question."
    
    log.info(f"Clean response preview: {clean_text[:100]}...")
    msg.body(clean_text)
    
    # Attach PDF if available
    if pdf_filename:
        media_url = construct_media_url(request, pdf_filename)
        log.info(f"Attaching media: {media_url}")
        msg.media(media_url)
    
    twiml_str = str(twiml)
    log.info(f"TwiML body length: {len(clean_text)} chars")
    
    return Response(content=twiml_str, media_type="application/xml")



# =============================================================================
# Application Entry Point
# =============================================================================

if __name__ == "__main__":
    log.info(f"Starting {APP_TITLE} v{APP_VERSION}")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )