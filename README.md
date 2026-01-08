# Workmerate ERP Suite

An AI-powered WhatsApp ERP Agent for SME business automation, built with FastAPI and OpenAI.

## Features

- 🤖 **AI Conversation Agent** - Natural language business assistant
- 📦 **Inventory Management** - Track stock levels in real-time
- 💰 **Sales Recording** - Process transactions and update inventory
- 📊 **Analytics** - Revenue summaries and performance metrics
- 📄 **PDF Generation** - Professional receipts and reports
- 📱 **WhatsApp Integration** - Chat via Twilio WhatsApp API
- 🇳🇬 **Nigerian Tax Compliance** - NTA 2025 knowledge base

## Tech Stack

- **Backend**: FastAPI + Uvicorn
- **AI**: OpenAI-compatible API
- **Database**: SQLite
- **Messaging**: Twilio WhatsApp API
- **PDF**: FPDF2

## Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/YOUR_USERNAME/workmerate-erp.git
   cd workmerate-erp
   ```

2. Create virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   source venv/bin/activate  # Linux/Mac
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Create `.env` file:
   ```env
   TWILIO_ACCOUNT_SID=your_account_sid
   TWILIO_AUTH_TOKEN=your_auth_token
   TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886
   OPENAI_API_KEY=your_api_key
   ```

5. Add knowledge documents to `knowledge/` folder

6. Run the server:
   ```bash
   python main.py
   ```

7. Expose with ngrok:
   ```bash
   ngrok http 8000
   ```

8. Configure Twilio webhook to: `https://your-ngrok-url/whatsapp`

## Project Structure

```
├── main.py           # FastAPI application
├── agent.py          # AI conversation agent
├── database.py       # SQLite database operations
├── document_gen.py   # PDF generation
├── config.py         # Configuration management
├── logger.py         # Logging setup
├── knowledge/        # Knowledge base documents
└── receipts/         # Generated PDFs
```

## API Endpoints

- `POST /whatsapp` - Twilio webhook for incoming messages
- `GET /health` - Health check endpoint

## License

MIT License
