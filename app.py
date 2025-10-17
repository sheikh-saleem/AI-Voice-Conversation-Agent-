"""
FastAPI Backend with WebSocket for Voice Conversation
Handles real-time audio streaming, STT, agent processing, and TTS
"""
import asyncio
import base64
import logging
from typing import Dict, Set
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from audio_io import get_stt_service, get_tts_service
from agent import get_agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================================
# FASTAPI APP SETUP
# ============================================================================

app = FastAPI(
    title="Voice Conversation Agent",
    description="Real-time voice assistant powered by LangChain and Gemini",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files (web frontend)
web_dir = Path(__file__).parent / "web"
app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")

# ============================================================================
# SERVICES INITIALIZATION
# ============================================================================

# Initialize services (lazy loading)
stt_service = None
tts_service = None
agent = None

# Active WebSocket connections
active_connections: Set[WebSocket] = set()


def initialize_services():
    """
    Initialize all services (STT, TTS, Agent)
    """
    global stt_service, tts_service, agent
    
    if stt_service is None:
        logger.info("Initializing services...")
        stt_service = get_stt_service(model_size="base")
        tts_service = get_tts_service(rate=180, volume=0.9)  # Normal conversational speed
        agent = get_agent()
        logger.info("All services initialized!")


# ============================================================================
# ROUTES
# ============================================================================

@app.get("/")
async def root():
    """
    Serve the main HTML page
    """
    html_file = web_dir / "index.html"
    if html_file.exists():
        return FileResponse(html_file)
    return HTMLResponse(
        content="<h1>Voice Agent</h1><p>Frontend not found. Check web/index.html</p>",
        status_code=404
    )


@app.get("/health")
async def health_check():
    """
    Health check endpoint
    """
    return {
        "status": "healthy",
        "services": {
            "stt": stt_service is not None,
            "tts": tts_service is not None,
            "agent": agent is not None
        }
    }


@app.post("/api/reset")
async def reset_conversation():
    """
    Reset conversation memory
    """
    try:
        initialize_services()
        agent.reset_memory()
        return {"status": "success", "message": "Conversation reset"}
    except Exception as e:
        logger.error(f"Reset error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/history")
async def get_history():
    """
    Get conversation history
    """
    try:
        initialize_services()
        history = agent.get_conversation_history()
        return {"history": history}
    except Exception as e:
        logger.error(f"History error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# WEBSOCKET ENDPOINT
# ============================================================================

@app.websocket("/ws/voice")
async def voice_websocket(websocket: WebSocket):
    """
    WebSocket endpoint for real-time voice conversation
    
    Message format (from client):
    {
        "type": "audio",
        "data": "base64_encoded_audio_bytes"
    }
    
    Response format (to client):
    {
        "type": "transcription",
        "text": "user's transcribed text"
    }
    {
        "type": "response",
        "text": "agent's text response"
    }
    {
        "type": "audio",
        "data": "base64_encoded_audio_bytes"
    }
    {
        "type": "error",
        "message": "error message"
    }
    """
    await websocket.accept()
    active_connections.add(websocket)
    logger.info("WebSocket connection established")
    
    # Initialize services
    initialize_services()
    
    try:
        while True:
            # Receive message from client
            message = await websocket.receive_json()
            
            message_type = message.get("type")
            
            if message_type == "audio":
                # Process audio input
                await process_audio_message(websocket, message)
            
            elif message_type == "text":
                # Process text input (for testing)
                await process_text_message(websocket, message)
            
            elif message_type == "stop":
                # Stop current TTS playback
                tts_service.stop()
                await websocket.send_json({
                    "type": "stopped",
                    "message": "Speech stopped"
                })
            
            else:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Unknown message type: {message_type}"
                })
    
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
        active_connections.discard(websocket)
    
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
        try:
            await websocket.send_json({
                "type": "error",
                "message": str(e)
            })
        except:
            pass
        active_connections.discard(websocket)


async def process_audio_message(websocket: WebSocket, message: Dict):
    """
    Process audio message: STT -> Agent -> TTS
    
    Args:
        websocket: WebSocket connection
        message: Message containing audio data
    """
    try:
        # Decode audio data
        audio_data_base64 = message.get("data", "")
        audio_bytes = base64.b64decode(audio_data_base64)
        
        logger.info(f"Received audio: {len(audio_bytes)} bytes")
        
        # Step 1: Speech-to-Text
        await websocket.send_json({
            "type": "status",
            "message": "Transcribing..."
        })
        
        transcription = stt_service.transcribe_audio(audio_bytes)
        
        if not transcription:
            await websocket.send_json({
                "type": "error",
                "message": "Could not transcribe audio"
            })
            return
        
        # Send transcription to client
        await websocket.send_json({
            "type": "transcription",
            "text": transcription
        })
        
        # Step 2: Get agent response
        await websocket.send_json({
            "type": "status",
            "message": "Thinking..."
        })
        
        response_text = agent.chat(transcription)
        
        # Send text response
        await websocket.send_json({
            "type": "response",
            "text": response_text
        })
        
        # Step 3: Text-to-Speech
        await websocket.send_json({
            "type": "status",
            "message": "Speaking..."
        })
        
        audio_response = tts_service.text_to_audio_bytes(response_text)
        
        if audio_response:
            # Send audio response
            audio_base64 = base64.b64encode(audio_response).decode('utf-8')
            await websocket.send_json({
                "type": "audio",
                "data": audio_base64
            })
        
        # Done
        await websocket.send_json({
            "type": "complete",
            "message": "Response complete"
        })
    
    except Exception as e:
        logger.error(f"Audio processing error: {str(e)}")
        await websocket.send_json({
            "type": "error",
            "message": f"Processing error: {str(e)}"
        })


async def process_text_message(websocket: WebSocket, message: Dict):
    """
    Process text message (for testing without audio)
    
    Args:
        websocket: WebSocket connection
        message: Message containing text
    """
    try:
        user_text = message.get("text", "")
        
        if not user_text:
            await websocket.send_json({
                "type": "error",
                "message": "Empty text message"
            })
            return
        
        # Send echo
        await websocket.send_json({
            "type": "transcription",
            "text": user_text
        })
        
        # Get agent response
        response_text = agent.chat(user_text)
        
        # Send response
        await websocket.send_json({
            "type": "response",
            "text": response_text
        })
        
        # Generate audio
        audio_response = tts_service.text_to_audio_bytes(response_text)
        
        if audio_response:
            audio_base64 = base64.b64encode(audio_response).decode('utf-8')
            await websocket.send_json({
                "type": "audio",
                "data": audio_base64
            })
    
    except Exception as e:
        logger.error(f"Text processing error: {str(e)}")
        await websocket.send_json({
            "type": "error",
            "message": str(e)
        })


# ============================================================================
# STARTUP AND SHUTDOWN
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """
    Run on application startup
    """
    logger.info("🚀 Voice Conversation Agent starting...")
    logger.info("Services will be initialized on first use")


@app.on_event("shutdown")
async def shutdown_event():
    """
    Run on application shutdown
    """
    logger.info("👋 Voice Conversation Agent shutting down...")
    
    # Close all WebSocket connections
    for connection in active_connections:
        try:
            await connection.close()
        except:
            pass


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    print("\n" + "=" * 60)
    print("🎙️  VOICE CONVERSATION AGENT")
    print("=" * 60)
    print("\n📍 Server starting at: http://localhost:8000")
    print("📖 API docs at: http://localhost:8000/docs")
    print("\n💡 Make sure you have set GROQ_API_KEY in your .env file")
    print("=" * 60 + "\n")
    
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
