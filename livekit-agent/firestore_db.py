from google.cloud import firestore
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set credentials path from environment
credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
if credentials_path:
    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = credentials_path

# Initialize Firestore client with explicit project ID
db = firestore.Client(project='frontdesk-hil-demo')

def create_help_request(customer_id: str, question_text: str) -> str:
    """Create a pending help request in Firestore."""
    doc = {
        "customerId": customer_id,
        "question_text": question_text,
        "status": "pending",
        "assigned_supervisor": None,
        "supervisor_response": None,
        "ai_followup_done": False,
        "created_at": datetime.utcnow(),
    }
    ref = db.collection("help_requests").add(doc)
    print(f"[DB] Help request created for '{question_text}'")
    return ref[1].id  # returns document ID

def get_knowledge_base():
    """Get all knowledge base entries from Firestore"""
    kb_ref = db.collection("knowledge_base")
    entries = kb_ref.stream()
    
    results = []
    for doc in entries:
        data = doc.to_dict()
        data['id'] = doc.id
        results.append(data)
    
    return results
