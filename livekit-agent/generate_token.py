from livekit import api
from dotenv import load_dotenv
import os
from datetime import timedelta

# Load environment variables from .env file
load_dotenv()

# Get credentials from environment
api_key = os.getenv("LIVEKIT_API_KEY", "devkey")
api_secret = os.getenv("LIVEKIT_API_SECRET", "secret")

# Create a token generator with 24 hour expiration
token = (
    api.AccessToken(api_key, api_secret)
    .with_identity("caller1")
    .with_name("Test Caller")
    .with_ttl(timedelta(hours=24))  # 24 hours as timedelta
    .with_grants(
        api.VideoGrants(
            room_join=True,
            room="testroom",
            can_publish=True,
            can_subscribe=True,
        )
    )
    .to_jwt()
)

print("\n" + "="*60)
print("🎫 Your LiveKit Room Token (Valid for 24 hours)")
print("="*60)
print(f"\nRoom: testroom")
print(f"Identity: caller1")
print(f"\nToken:\n{token}")
print("\n" + "="*60)
print("\n📋 Use this token in LiveKit Playground:")
print("   1. Go to: https://meet.livekit.io/custom")
print("   2. Server URL: ws://localhost:7880")
print("   3. Paste the token above")
print("   4. Click 'Connect'")
print("="*60 + "\n")
