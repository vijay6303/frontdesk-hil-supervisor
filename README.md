# FrontDesk Human-in-the-Loop AI Supervisor

A human-in-the-loop system that allows AI agents to escalate unknown questions to human supervisors, learn from their responses, and automatically update their knowledge base.

## 🎯 Overview

This system enables AI receptionists to:
- Handle customer calls and answer known questions
- Escalate unknown questions to human supervisors
- Learn from supervisor responses and update the knowledge base
- Use learned answers for future interactions

## 🏗️ Architecture

### Components

```
frontdesk-hil/
├── livekit-agent/          # AI Voice Agent (LiveKit + Deepgram)
│   ├── agent.py            # Main agent logic
│   ├── firestore_db.py     # Database operations
│   ├── supervisor_notifier.py  # Notification handling
│   └── generate_token.py   # LiveKit token generator
├── backend/                # FastAPI REST API
│   └── main.py            # API endpoints
├── ui/                    # Streamlit Supervisor Dashboard
│   └── app.py            # UI for supervisors
└── firestore_db.json      # Firebase credentials
```

### Data Model

**Firestore Collections:**

1. **help_requests/** - Escalated questions
```json
{
  "customerId": "caller1",
  "question_text": "Do you offer spa services?",
  "status": "pending|resolved|unresolved",
  "answer_text": null,
  "created_at": "2024-11-01T10:00:00Z",
  "resolved_at": null
}
```

2. **knowledge_base/** - Learned answers
```json
{
  "question_pattern": "Do you offer spa services?",
  "answer_text": "Yes, we offer massage, facials, and body treatments",
  "source": "supervisor",
  "created_at": "2024-11-01T10:00:00Z"
}
```

## 🚀 Setup & Installation

### Prerequisites
- Python 3.10+
- Node.js (for LiveKit server)
- Google Cloud Firestore account
- Deepgram API key

### Step 1: Install LiveKit Server

```bash
# Download LiveKit server
# Windows: https://github.com/livekit/livekit/releases
# Extract to D:\livekit-server\
```

### Step 2: Setup Environment Variables

Create `.env` in `livekit-agent/`:

```env
LIVEKIT_URL=ws://localhost:7880
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret
DEEPGRAM_API_KEY=your_deepgram_key
GOOGLE_APPLICATION_CREDENTIALS=../firestore_db.json
```

### Step 3: Install Dependencies

**Backend:**
```bash
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**UI:**
```bash
cd ui
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Agent:**
```bash
cd livekit-agent
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install livekit livekit-agents livekit-plugins-deepgram python-dotenv google-cloud-firestore
```

## ▶️ Running the System

You need 4 terminals running simultaneously:

**Terminal 1 - LiveKit Server:**
```bash
cd D:\livekit-server
.\livekit-server.exe --dev
```

**Terminal 2 - FastAPI Backend:**
```bash
cd backend
.\venv\Scripts\Activate.ps1
$env:GOOGLE_APPLICATION_CREDENTIALS="C:\Users\...\firestore_db.json"
python main.py
# Runs on http://localhost:8000
```

**Terminal 3 - Streamlit UI:**
```bash
cd ui
.\venv\Scripts\Activate.ps1
streamlit run app.py
# Opens browser at http://localhost:8501
```

**Terminal 4 - AI Agent:**
```bash
cd livekit-agent
.\venv\Scripts\Activate.ps1
python agent.py dev
```

## 🧪 Testing the System

### 1. Generate Access Token
```bash
cd livekit-agent
python generate_token.py
```

### 2. Connect to Agent
1. Open: https://meet.livekit.io/custom
2. Server URL: `ws://localhost:7880`
3. Paste the generated token
4. Allow microphone access

### 3. Test Known Question
**Say:** "What are your hours?"
**Expected:** Agent responds immediately with answer

### 4. Test Unknown Question (Escalation)
**Say:** "Do you offer spa services?"
**Expected:**
- Agent says: "Let me check with my supervisor and get back to you."
- Help request created in Firestore
- Console shows supervisor notification

### 5. Supervisor Response
1. Open Streamlit UI: http://localhost:8501
2. Go to "Pending Requests"
3. Enter answer: "Yes, we offer massage, facials, and body treatments"
4. Check "Add to Knowledge Base"
5. Click "Submit Answer"

**Expected:**
- Request marked as resolved
- Answer added to knowledge base
- Console shows follow-up message to caller

### 6. Verify Learning
Reconnect to agent and ask: "Do you offer spa services?"
**Expected:** Agent now answers directly using learned knowledge

## 🔑 Key Design Decisions

### 1. Database Choice: Firestore
**Why:** Fast iteration, free tier, good for MVP, easy to scale
- Supports real-time updates
- No infrastructure management
- Natural fit for document-based help requests

### 2. Knowledge Base Matching
**Strategy:** Hardcoded KB first, then Firestore KB
```python
def answer_question(text):
    # Check hardcoded KB
    for q, ans in knowledge_base.items():
        if q in text:
            return ans
    
    # Check learned KB from Firestore
    learned_kb = get_knowledge_base()
    for entry in learned_kb:
        if question in entry['question_pattern']:
            return entry['answer_text']
    
    return "NEED_HELP"
```

**Trade-off:** Simple substring matching vs. semantic search
- Chosen for simplicity and speed
- Would use embeddings (OpenAI/Pinecone) for production

### 3. Request Lifecycle
**Flow:** Pending → Resolved/Unresolved (manual)
- Supervisor explicitly marks status
- Console log simulates follow-up to caller
- Clean state transitions in Firestore

### 4. Modularization
**Separation:**
- `agent.py` - Call handling & transcription
- `firestore_db.py` - All database operations
- `supervisor_notifier.py` - Notification logic
- `backend/main.py` - REST API
- `ui/app.py` - Supervisor interface

**Benefit:** Easy to swap components (e.g., different DB, different LLM)

## 📊 Scaling Considerations (10/day → 1,000/day)

### Current Limitations
1. **Knowledge Base Lookup:** Fetches from Firestore on every question
2. **No Caching:** Repeated queries hit database
3. **Synchronous Operations:** Blocking calls in async context

### Proposed Solutions

**For 100/day:**
- Add in-memory cache for KB (TTL: 5 minutes)
- Use Firestore composite indexes
- Batch read operations

**For 1,000/day:**
- Redis cache layer for hot KB entries
- Background job to refresh cache
- Use async Firestore client
- Implement rate limiting

**For 10,000+/day:**
- Migrate to PostgreSQL with pgvector for semantic search
- Use message queue (RabbitMQ/Redis) for async processing
- Add load balancer for multiple agent instances
- Implement horizontal scaling with Kubernetes

## 🔮 Future Work

### Production Features (Not Implemented)
1. **Automatic Timeout Handling**
   - Background job to mark old pending requests as unresolved
   - Use APScheduler or Celery
   - Send reminder notifications after 30 minutes

2. **Real Follow-up to Caller**
   - Store `room_name` in help_requests
   - Agent rejoins LiveKit room when supervisor responds
   - Send actual voice/text message to customer
   - Currently: console log simulation only

3. **Enhanced Error Handling**
   - Retry logic for Firestore operations (exponential backoff)
   - Dead letter queue for failed operations
   - Circuit breaker pattern for external APIs
   - Structured logging with ELK stack

4. **Performance Optimizations**
   - KB caching with Redis
   - Async Firestore operations
   - Connection pooling
   - Query result pagination

5. **Security Improvements**
   - API authentication (JWT tokens)
   - Rate limiting per customer
   - Input sanitization
   - Encrypted credentials in vault

## 📝 Notes

### Why Console Logs Instead of Real SMS?
The brief specified "simulate texting" - console logs demonstrate the concept without requiring Twilio integration. Production implementation would use:
- Twilio for SMS
- Slack webhooks for internal notifications
- Email for async follow-ups

### Why Manual Request Resolution?
Automatic timeout handling is a production feature. For MVP, manual resolution:
- Validates the full workflow
- Allows supervisor discretion
- Simpler to demo and debug

### Testing Recommendations
1. Test with clear speech near microphone
2. Wait 3-4 seconds after speaking (chunk processing)
3. Check all 4 terminal windows for logs
4. Verify Firestore console for data persistence

## 🔐 Setting Up Credentials

**Important:** `firestore_db.json` is not included in this repository for security.

To run this project, you need to:

1. Create a Firebase/Firestore project at https://console.firebase.google.com/
2. Generate a service account key
3. Download the JSON file
4. Save it as `firestore_db.json` in the project root
5. Update `.env` file with the path:
   ```
   GOOGLE_APPLICATION_CREDENTIALS=./firestore_db.json
   ```
