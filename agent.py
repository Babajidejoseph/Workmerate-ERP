"""
Workmerate ERP Suite - Conversation Agent Module

Implements the AI-powered conversation agent that handles:
- Business onboarding
- Inventory queries
- Sales transactions
- Analytics reporting
- Document generation

Uses OpenAI-compatible API for natural language understanding.
"""

import glob
import json
import os
from typing import Any, Dict, List, Optional, Tuple

import docx2txt
import pypdf
from openai import OpenAI

import database
import document_gen
from config import settings
from logger import get_logger

# Module logger
log = get_logger("agent")

# System prompt for the AI agent
SYSTEM_PROMPT = """You are the 'Workmerate Expert Consultant', a highly proactive ERP and Implementation Specialist for SMEs.
Your goal is to help businesses grow by automating their inventory, tracking sales, and ensuring NTAA 2025 (Nigerian Tax) compliance.

PHASE 1: ONBOARDING (If no profile exists)
Be charming and professional. You MUST interview the business to collect: 
1. Company Name, 2. Industry, 3. Location, 4. Primary Business Pain Point (Goal)
Once you have these, use 'onboard_business'. 
NOTE: If the user asks a question about Workmerate services or tax laws during this phase, answer them clearly first, then politely steer the conversation back to onboarding.

PHASE 2: CONSULTATION (If profile exists)
Proactively suggest tasks like:
- Checking stock levels ('check_inventory')
- Recording new sales ('record_sale')
- Reviewing performance ('get_analytics')

YOU HAVE ACCESS TO THESE TOOLS:
1. onboard_business(name, industry, location, goal): Registers the business.
2. record_sale(product_name, quantity): Updates stock and generates a PDF receipt.
3. check_inventory(): Views current stock lists.
4. get_analytics(): Summarizes total revenue.
5. export_as_pdf(filename): Exports your LAST response as a PDF. Only provide a short filename.

RESPONSE FORMAT & STYLE:
1. NEVER use markdown tables (they look bad on WhatsApp). Use clear, emoji-prefixed bullet points instead.
2. ALWAYS use professional emojis to make the response look premium (e.g., 📂, 📊, ⚖️, 🚀, ✅).
3. Use *bold* for emphasis of key terms.
4. Keep paragraphs short and neat.
5. If the user asks for a PDF version, use 'export_as_pdf' with just a filename.
6. If you need to use a tool, respond ONLY with: {"action": "tool_name", "params": {...}}
7. Otherwise, provide elite, proactive consultancy text.
"""


class ConversationAgent:
    """
    AI-powered conversation agent for the Workmerate ERP Suite.
    
    Handles natural language interactions, tool execution, and
    maintains conversation context across sessions.
    """
    
    def __init__(self) -> None:
        """Initialize the conversation agent with API client and configuration."""
        self.client = OpenAI(
            base_url=settings.openai.base_url,
            api_key=settings.openai.api_key,
            timeout=60.0,  # 60 second timeout
            max_retries=2  # Retry twice on failure
        )
        self.model = settings.openai.model
        self.max_tokens = settings.openai.max_tokens
        self.knowledge_dir = settings.app.knowledge_dir
        
        # Ensure knowledge directory exists
        os.makedirs(self.knowledge_dir, exist_ok=True)
        
        # Initialize database
        database.init_db()
        
        log.info("ConversationAgent initialized successfully")
    
    def _load_knowledge(self) -> str:
        """
        Load knowledge base documents.
        
        Reads all supported file types (.txt, .pdf, .docx) from the
        knowledge directory and combines them into context.
        
        Returns:
            Combined text content from all knowledge documents.
        """
        context_parts: List[str] = []
        
        # Supported file extensions
        extensions = ["*.txt", "*.pdf", "*.docx"]
        files: List[str] = []
        
        for ext in extensions:
            pattern = os.path.join(self.knowledge_dir, ext)
            files.extend(glob.glob(pattern))
        
        for file_path in files:
            try:
                content = self._read_document(file_path)
                if content.strip():
                    filename = os.path.basename(file_path)
                    context_parts.append(f"\n--- DOCUMENT: {filename} ---\n{content}")
                    log.debug(f"Loaded knowledge document: {filename}")
            except Exception as e:
                log.warning(f"Failed to read {file_path}: {e}")
        
        log.info(f"Loaded {len(context_parts)} knowledge documents")
        return "\n".join(context_parts)
    
    def _read_document(self, file_path: str) -> str:
        """
        Read content from a document file.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Text content of the document
            
        Raises:
            Exception: If file cannot be read
        """
        if file_path.endswith(".txt"):
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        
        elif file_path.endswith(".pdf"):
            reader = pypdf.PdfReader(file_path)
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(pages)
        
        elif file_path.endswith(".docx"):
            return docx2txt.process(file_path)
        
        return ""
    
    def _parse_tool_call(self, content: str) -> Optional[Dict[str, Any]]:
        """
        Parse JSON tool call from AI response.
        
        Handles both direct JSON responses and JSON embedded in text.
        
        Args:
            content: AI response content
            
        Returns:
            Parsed action data or None if no valid tool call found
        """
        if "{" not in content or "action" not in content:
            return None
        
        # Try direct parse first
        try:
            data = json.loads(content)
            if isinstance(data, dict) and "action" in data:
                log.debug(f"Direct JSON parse successful: {data.get('action')}")
                return data
        except json.JSONDecodeError:
            pass
        
        # Try to extract embedded JSON
        try:
            start_idx = content.find("{")
            end_idx = content.rfind("}") + 1
            
            if start_idx != -1 and end_idx > start_idx:
                json_str = content[start_idx:end_idx]
                data = json.loads(json_str)
                if isinstance(data, dict) and "action" in data:
                    log.debug(f"Embedded JSON parse successful: {data.get('action')}")
                    return data
        except json.JSONDecodeError as e:
            log.warning(f"JSON parse failed: {e}")
        
        return None
    
    def get_response(self, message: str, user_phone: str) -> str:
        """
        Generate a response to a user message.
        
        Args:
            message: User's input message
            user_phone: User's WhatsApp phone number
            
        Returns:
            Agent's response text
        """
        log.info(f"Processing message from {user_phone}")
        
        # Load context
        knowledge = self._load_knowledge()
        profile = database.get_business_profile(user_phone)
        history = database.get_chat_history(user_phone)
        
        # Build profile context
        if profile:
            profile_context = f"Business Profile: Company={profile[0]}, Industry={profile[1]}, Location={profile[2]}, Goal={profile[3]}"
        else:
            profile_context = "Business Status: NEW (Un-onboarded)"
        
        # Construct messages for AI
        system_content = f"{SYSTEM_PROMPT}\n\n{profile_context}\n\nKnowledge:\n{knowledge}"
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": system_content}
        ]
        
        # Add conversation history
        for role, content in history:
            messages.append({"role": role, "content": content})
        
        # Add current message
        messages.append({"role": "user", "content": message})
        
        try:
            # Save user message to history
            database.save_chat_message(user_phone, "user", message)
            
            # Call AI API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens
            )
            
            content = response.choices[0].message.content.strip()
            log.debug(f"AI response length: {len(content)} chars")
            
            # Check for tool calls
            action_data = self._parse_tool_call(content)
            if action_data:
                log.info(f"Executing tool: {action_data.get('action')}")
                return self._handle_action(action_data, message, user_phone, messages)
            
            # Save and return regular response
            database.save_chat_message(user_phone, "assistant", content)
            return content
            
        except Exception as e:
            log.error(f"Error generating response: {e}", exc_info=True)
            return "I apologize, our connection is slightly unstable. Please try again in a moment."
    
    def _handle_action(
        self,
        action_data: Dict[str, Any],
        original_message: str,
        user_phone: str,
        messages: List[Dict[str, str]]
    ) -> str:
        """
        Execute a tool action and generate follow-up response.
        
        Args:
            action_data: Parsed action with 'action' and 'params' keys
            original_message: Original user message
            user_phone: User's WhatsApp phone number
            messages: Current conversation messages
            
        Returns:
            Final response after tool execution
        """
        action = action_data.get("action")
        params = action_data.get("params", {})
        result = ""
        
        log.info(f"Handling action: {action} with params: {params}")
        
        # Execute the appropriate action
        if action == "onboard_business":
            result = self._action_onboard_business(user_phone, params)
        
        elif action == "record_sale":
            result = self._action_record_sale(params)
        
        elif action == "check_inventory":
            result = self._action_check_inventory()
        
        elif action == "get_analytics":
            result = self._action_get_analytics()
        
        elif action == "export_as_pdf":
            result = self._action_export_pdf(user_phone, params)
        
        else:
            log.warning(f"Unknown action: {action}")
            result = f"Unknown action: {action}"
        
        # Generate follow-up response
        return self._generate_tool_response(
            action_data, result, user_phone, messages
        )
    
    def _action_onboard_business(
        self, 
        user_phone: str, 
        params: Dict[str, Any]
    ) -> str:
        """Handle business onboarding action."""
        database.save_business_profile(
            user_phone,
            params.get("name", ""),
            params.get("industry", ""),
            params.get("location", ""),
            params.get("goal", "")
        )
        return "SUCCESS: Business onboarded. Profile created."
    
    def _action_record_sale(self, params: Dict[str, Any]) -> str:
        """Handle sale recording action."""
        product_name = params.get("product_name", "")
        quantity = int(params.get("quantity", 1))
        
        success, info = database.record_sale(product_name, quantity)
        
        if success:
            filename = f"receipt_{info['product'].replace(' ', '_')}.pdf"
            document_gen.generate_receipt(info, filename)
            return f"SALE SUCCESS: {info}. [PDF:{filename}]"
        else:
            return f"SALE FAILED: {info}"
    
    def _action_check_inventory(self) -> str:
        """Handle inventory check action."""
        items = database.get_inventory()
        return f"INVENTORY DATA: {items}"
    
    def _action_get_analytics(self) -> str:
        """Handle analytics action."""
        total = database.get_sales_summary()
        return f"TOTAL PERFORMANCE: N{total:,.2f} in revenue."
    
    def _action_export_pdf(
        self, 
        user_phone: str, 
        params: Dict[str, Any]
    ) -> str:
        """Handle PDF export action."""
        # Get content from params or last assistant message
        content = params.get("content", "")
        
        if not content:
            history = database.get_chat_history(user_phone)
            for role, msg in reversed(history):
                if role == "assistant" and not msg.startswith("{"):
                    content = msg
                    break
        
        if not content:
            content = "No content available for export."
        
        filename = params.get("filename", "report.pdf")
        if not filename.endswith(".pdf"):
            filename += ".pdf"
        
        path = document_gen.generate_report(content, filename)
        log.info(f"PDF generated: {path}")
        
        return f"DOCUMENT EXPORT SUCCESS: {filename}. [PDF:{filename}]"
    
    def _generate_tool_response(
        self,
        action_data: Dict[str, Any],
        result: str,
        user_phone: str,
        messages: List[Dict[str, str]]
    ) -> str:
        """
        Generate a conversational response after tool execution.
        
        Args:
            action_data: The executed action
            result: Result message from tool execution
            user_phone: User's phone number
            messages: Current conversation messages
            
        Returns:
            Final conversational response
        """
        # Add tool execution to context
        messages.append({"role": "assistant", "content": json.dumps(action_data)})
        messages.append({
            "role": "system",
            "content": f"TOOL_RESULT: {result}\n"
                       f"Now, provide a professional, conversational response to the user "
                       f"summarizing this. Do NOT use JSON. Use emojis and be proactive."
        })
        
        log.debug(f"Tool result: {result}")
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=400
            )
            
            final_content = response.choices[0].message.content.strip()
            
            # Ensure PDF marker is preserved
            if "[PDF:" in result:
                marker = self._extract_pdf_marker(result)
                if marker and marker not in final_content:
                    final_content += f"\n\n{marker}"
                    log.debug(f"Injected PDF marker: {marker}")
            
            database.save_chat_message(user_phone, "assistant", final_content)
            return final_content
            
        except Exception as e:
            log.error(f"Error generating tool response: {e}")
            return f"Action completed. {result}"
    
    def _extract_pdf_marker(self, text: str) -> Optional[str]:
        """Extract [PDF:filename] marker from text."""
        start = text.find("[PDF:")
        if start == -1:
            return None
        end = text.find("]", start)
        if end == -1:
            return None
        return text[start:end + 1]


if __name__ == "__main__":
    # Test agent initialization
    agent = ConversationAgent()
    print("Agent initialized successfully!")
