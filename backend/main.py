from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google.cloud import firestore
from datetime import datetime
from typing import Optional, List
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="FrontDesk HIL Backend")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Firestore client
db = firestore.Client(project='frontdesk-hil-demo')

# ==================== Models ====================
class ResolveRequest(BaseModel):
    answer_text: str
    link_to_kb: bool = False
    unresolved: bool = False
    unresolved_reason: Optional[str] = None

class KnowledgeBaseEntry(BaseModel):
    question_pattern: str
    answer_text: str

# ==================== Endpoints ====================

@app.get("/")
def root():
    return {"message": "FrontDesk HIL Backend API", "status": "running"}

@app.get("/requests/pending")
def get_pending_requests():
    """Get all pending help requests"""
    requests_ref = db.collection("help_requests")
    pending = requests_ref.where("status", "==", "pending").stream()
    
    results = []
    for doc in pending:
        data = doc.to_dict()
        data['id'] = doc.id
        results.append(data)
    
    return {"pending_requests": results, "count": len(results)}

@app.get("/requests/history")
def get_request_history(status: Optional[str] = None):
    """Get resolved/unresolved requests"""
    requests_ref = db.collection("help_requests")
    
    if status and status in ["resolved", "unresolved"]:
        query = requests_ref.where("status", "==", status)
    else:
        query = requests_ref.where("status", "in", ["resolved", "unresolved"])
    
    history = query.stream()
    
    results = []
    for doc in history:
        data = doc.to_dict()
        data['id'] = doc.id
        results.append(data)
    
    return {"history": results, "count": len(results)}

@app.post("/requests/{request_id}/resolve")
def resolve_request(request_id: str, resolve_data: ResolveRequest):
    """Supervisor resolves a help request"""
    request_ref = db.collection("help_requests").document(request_id)
    request_doc = request_ref.get()
    
    if not request_doc.exists:
        raise HTTPException(status_code=404, detail="Request not found")
    
    request_data = request_doc.to_dict()
    
    # Mark as resolved or unresolved
    if resolve_data.unresolved:
        status = "unresolved"
        update_data = {
            "status": status,
            "unresolved_reason": resolve_data.unresolved_reason,
            "resolved_at": datetime.utcnow()
        }
    else:
        status = "resolved"
        update_data = {
            "status": status,
            "answer_text": resolve_data.answer_text,
            "resolved_at": datetime.utcnow()
        }
        
        # Add to knowledge base if requested
        if resolve_data.link_to_kb:
            kb_ref = db.collection("knowledge_base").add({
                "question_pattern": request_data['question_text'],
                "answer_text": resolve_data.answer_text,
                "source": "supervisor",
                "created_at": datetime.utcnow()
            })
            print(f"[KB] Added new entry: {request_data['question_text']}")
        
        # Simulate follow-up to caller
        customer_id = request_data.get('customerId', 'unknown')
        print(f"\n{'='*60}")
        print(f"📱 TO CALLER (customer: {customer_id})")
        print(f"Request ID: {request_id}")
        print(f"Follow-up message: Hello! Following up on your question.")
        print(f"Answer: {resolve_data.answer_text}")
        print(f"{'='*60}\n")
    
    request_ref.update(update_data)
    
    return {
        "success": True,
        "request_id": request_id,
        "status": status,
        "message": f"Request {status}"
    }

@app.get("/knowledge_base")
def get_knowledge_base():
    """Get all knowledge base entries"""
    kb_ref = db.collection("knowledge_base")
    entries = kb_ref.stream()
    
    results = []
    for doc in entries:
        data = doc.to_dict()
        data['id'] = doc.id
        results.append(data)
    
    return {"knowledge_base": results, "count": len(results)}

@app.post("/knowledge_base/add")
def add_knowledge_base_entry(entry: KnowledgeBaseEntry):
    """Manually add a knowledge base entry"""
    kb_ref = db.collection("knowledge_base").add({
        "question_pattern": entry.question_pattern,
        "answer_text": entry.answer_text,
        "source": "manual",
        "created_at": datetime.utcnow()
    })
    
    return {
        "success": True,
        "id": kb_ref[1].id,
        "message": "Knowledge base entry added"
    }

@app.delete("/knowledge_base/{entry_id}")
def delete_knowledge_base_entry(entry_id: str):
    """Delete a knowledge base entry"""
    kb_ref = db.collection("knowledge_base").document(entry_id)
    
    if not kb_ref.get().exists:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    kb_ref.delete()
    
    return {
        "success": True,
        "message": "Knowledge base entry deleted"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
