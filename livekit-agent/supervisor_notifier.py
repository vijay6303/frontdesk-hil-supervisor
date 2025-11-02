import requests

def notify_supervisor(request_id: str, question: str):
    """Simulate notifying a human supervisor."""
    print(f"\n{'='*60}")
    print(f"📩 NOTIFY SUPERVISOR")
    print(f"Request ID: {request_id}")
    print(f"Question: '{question}'")
    print(f"Status: Need help answering this question")
    print(f"{'='*60}\n")
    
    # Optional: Simulate webhook (uncomment if you want)
    # try:
    #     webhook_url = "http://localhost:8001/webhook"
    #     payload = {
    #         "request_id": request_id,
    #         "question_text": question,
    #         "type": "supervisor_notification"
    #     }
    #     requests.post(webhook_url, json=payload, timeout=2)
    # except:
    #     pass  # Webhook is optional
