import asyncio
import logging
from typing import Annotated
from livekit import agents, rtc
from livekit.agents import JobContext, WorkerOptions, cli, llm
from livekit.plugins import deepgram
from dotenv import load_dotenv
from firestore_db import create_help_request, get_knowledge_base
from supervisor_notifier import notify_supervisor

load_dotenv()

logger = logging.getLogger("voice-agent")
logger.setLevel(logging.INFO)

# -------------------------------
# Knowledge base
# -------------------------------
knowledge_base = {
    "what are your hours": "We are open from 9 AM to 7 PM every day.",
    "where are you located": "We are located at 123 Main Street.",
    "do you offer hair coloring": "Yes, we offer professional hair coloring services."
}

def answer_question(text: str) -> str:
    """Return known answer or NEED_HELP if not found"""
    text = text.lower().strip("?!.")
    
    # First check hardcoded KB
    for q, ans in knowledge_base.items():
        if q in text:
            return ans
    
    # Then check Firestore KB
    learned_kb = get_knowledge_base()
    for entry in learned_kb:
        question_pattern = entry.get('question_pattern', '').lower()
        if question_pattern in text or text in question_pattern:
            return entry.get('answer_text', 'NEED_HELP')
    
    return "NEED_HELP"  # ← Returns NEED_HELP when no match found


async def entrypoint(ctx: JobContext):
    """Main entry point for the agent"""
    
    logger.info("✅ Agent starting...")
    
    # Connect to room
    await ctx.connect(auto_subscribe=agents.AutoSubscribe.AUDIO_ONLY)
    logger.info(f"Connected to room: {ctx.room.name}")
    
    # Components - Deepgram for STT only (no TTS for now)
    stt = deepgram.STT()
    
    # Handle incoming audio
    @ctx.room.on("track_subscribed")
    def on_track_subscribed(
        track: rtc.Track,
        publication: rtc.TrackPublication,
        participant: rtc.RemoteParticipant,
    ):
        if track.kind == rtc.TrackKind.KIND_AUDIO:
            logger.info(f"🎤 Audio track received from {participant.identity}")
            asyncio.create_task(process_audio(track, participant, stt, ctx))
    
    # Greet when participant connects
    @ctx.room.on("participant_connected")
    def on_participant_connected(participant: rtc.RemoteParticipant):
        if participant.identity != ctx.room.local_participant.identity:
            logger.info(f"👤 Participant joined: {participant.identity}")
            logger.info("🤖 Agent would say: Hello! Welcome to our front desk. How can I help you today?")
    
    logger.info("🎙️ Voice agent is ready and listening")


async def process_audio(track, participant, stt, ctx):
    """Process incoming audio from participant"""
    try:
        audio_stream = rtc.AudioStream(track)
        audio_buffer = []
        frame_count = 0
        max_frames = 150
        
        async for frame_event in audio_stream:
            audio_buffer.append(frame_event.frame)
            frame_count += 1
            
            if frame_count >= max_frames:
                try:
                    result = await stt.recognize(
                        buffer=rtc.combine_audio_frames(audio_buffer),
                        language="en"
                    )
                    
                    if result and hasattr(result, 'alternatives') and result.alternatives:
                        text = result.alternatives[0].text.strip()
                        if text:
                            logger.info(f"🗣 Caller said: {text}")
                            
                            response = answer_question(text)
                            
                            if response == "NEED_HELP":
                                logger.warning(f"⚠️ [NEED_HELP] Question not in knowledge base: {text}")
                                response_text = "Let me check with my supervisor and get back to you."
                                
                                # Create help request in Firestore
                                customer_id = participant.identity
                                request_id = create_help_request(customer_id, text)
                                notify_supervisor(request_id, text)
                            else:
                                response_text = response
                            
                            logger.info(f"🤖 Agent responds: {response_text}")
                            
                            # Send as data channel message
                            await ctx.room.local_participant.publish_data(
                                response_text.encode('utf-8'),
                                reliable=True
                            )
                
                except Exception as e:
                    logger.error(f"Error during transcription: {e}")
                
                audio_buffer = []
                frame_count = 0
                
    except Exception as e:
        logger.error(f"Error processing audio: {e}")


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
