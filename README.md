# 🎙️ Voice Conversation Agent

A real-time voice conversation assistant powered by LangChain and Groq AI. Talk naturally with an AI that listens, thinks, and responds with voice.

## ✨ Features

- 🎤 **Real-time voice conversations** - Speak and get instant AI responses
- 🗣️ **Browser-based speech recognition** - No server-side STT needed (uses Web Speech API)
- 🔊 **Natural text-to-speech** - Adjustable voice speed using pyttsx3
- 🧠 **Context-aware** - Remembers previous conversation points (10 message window)
- 🛠️ **Built-in tools** - Time, calculator, and web search capabilities
- ⚡ **Fast response** - Powered by Groq's lightning-fast inference
- 💾 **Persistent memory** - Conversations saved as JSON locally
- 🔒 **Secure** - API keys stored in .env file
- 🌐 **Web interface** - Clean, modern UI with real-time status updates

## 🏗️ Tech Stack

- **Backend**: FastAPI + WebSocket for real-time communication
- **AI Model**: Groq API with openai/gpt-oss-20b model
- **Agent Framework**: LangChain with ReAct agent pattern
- **Speech-to-Text**: Web Speech API (browser-native)
- **Text-to-Speech**: pyttsx3 (cross-platform)
- **Frontend**: Vanilla JavaScript with Web Audio API

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.11 or higher
- Groq API key ([Get one free here](https://console.groq.com))
- Modern browser (Chrome, Edge, or Safari for speech recognition)

### 2. Installation

```bash
# Navigate to project directory
cd "voice conservation agent"

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

Create a `.env` file in the project root:

```bash
# Groq API Key
GROQ_API_KEY=your_groq_api_key_here
```

Get your free Groq API key at: https://console.groq.com

### 4. Run the Application

```bash
# Start the server
python app.py
```

Open your browser and navigate to: `http://localhost:8000`

## 🎯 How to Use

1. **Allow microphone access** when prompted by your browser
2. **Click the microphone button** 🎤 to start recording
3. **Speak your question** naturally (browser will transcribe)
4. **Release or click again** to stop recording
5. **The AI responds** with both text and voice
6. **Continue the conversation** - the AI remembers context!

### Keyboard Shortcuts
- **Click and release** - Record and send
- **Voice-activated** - Browser automatically detects speech end

## 🧰 Built With

- **LangChain** - Agent framework for tool use and memory
- **Groq API** - Ultra-fast AI inference (openai/gpt-oss-20b model)
- **FastAPI** - High-performance async backend server
- **WebSocket** - Real-time bidirectional communication
- **Web Speech API** - Browser-native speech recognition (STT)
- **pyttsx3** - Cross-platform text-to-speech synthesis
- **Uvicorn** - ASGI server with auto-reload

## 📁 Project Structure

```
voice conservation agent/
├── app.py                 # FastAPI backend with WebSocket endpoints
├── agent.py               # LangChain ReAct agent with Groq
├── audio_io/
│   ├── __init__.py       # Package exports
│   ├── stt.py            # Speech-to-text (optional Whisper support)
│   └── tts.py            # Text-to-speech with pyttsx3
├── web/
│   ├── index.html        # Frontend UI with status indicators
│   └── client.js         # WebSocket client, audio handling
├── storage/              # Conversation history (JSON, auto-generated)
│   ├── current_session.json
│   └── session_*.json    # Archived conversations
├── .env                  # Environment variables (API keys)
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

## 🛠️ Available AI Tools

The assistant can intelligently use these tools during conversation:

- **get_time()** - Get current date and time
  - Example: *"What time is it?"*
- **calculator()** - Perform mathematical calculations
  - Example: *"What's 125 times 37?"*
- **search_web()** - Search DuckDuckGo for current information
  - Example: *"Who won the latest Nobel Prize?"*
  - **Note**: Requires `pip install duckduckgo-search`

## ⚙️ Configuration Options

### Agent Settings (`agent.py`)

```python
VoiceAgent(
    model_name="openai/gpt-oss-20b",  # Groq model
    temperature=0.7,                   # Response creativity
    memory_window=10                   # Messages to remember
)
```

### TTS Settings (`app.py`)

```python
get_tts_service(
    rate=180,      # Words per minute (150-200 recommended)
    volume=0.9     # Volume level (0.0 to 1.0)
)
```

### Audio Playback Speed (`web/client.js`)

```javascript
source.playbackRate.value = 1.2;  // 1.0 = normal, 1.2 = 20% faster
```

## 🐛 Troubleshooting

**Browser speech recognition not working?**
- Use Chrome, Edge, or Safari (Firefox has limited support)
- Ensure microphone permissions are allowed
- Check if you're on `http://localhost` or `https://` (required for getUserMedia)

**No audio playback?**
- Check browser console for errors (F12)
- Try hard refresh: `Ctrl + Shift + R` (Windows/Linux) or `Cmd + Shift + R` (Mac)
- Verify TTS service initialized successfully in server logs

**"Agent stopped" errors?**
- These should be resolved with the direct LLM chat for simple queries
- Check terminal logs for specific error messages
- Verify Groq API key is correctly set in `.env`

**Slow responses?**
- Groq should be very fast (<1 second for most queries)
- Check your internet connection
- Verify API key is valid at https://console.groq.com

**Import errors?**
- Make sure virtual environment is activated
- Reinstall dependencies: `pip install -r requirements.txt`

**Connection refused errors?**
- Server might not be running - check terminal for errors
- Port 8000 might be in use - change port in `app.py` if needed

## 📊 Dependencies

### Core Requirements
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `langchain` - Agent framework
- `langchain-groq` - Groq API integration
- `pyttsx3` - Text-to-speech
- `python-dotenv` - Environment variables
- `numpy` - Audio processing

### Optional Dependencies
- `openai-whisper` - Server-side STT (requires PyTorch, ~900MB)
- `duckduckgo-search` - Web search tool

## 🌟 Features Highlights

### Smart Conversation Routing
The agent intelligently decides when to use tools:
- **Simple questions** → Direct LLM response (fast)
- **Time/date queries** → Uses time tool
- **Math problems** → Uses calculator
- **Current info** → Uses web search

### Memory Management
- Maintains context of last 10 conversational exchanges
- Automatically saves conversations to `storage/` directory
- Can reset conversation via "Reset Conversation" button

### Voice Optimization
- Responses optimized for speech (under 3 sentences when possible)
- Natural, conversational tone
- Adjustable playback speed for comfort

## 📝 License

This project is open source and available for educational purposes.

## 🤝 Contributing

Feel free to fork, modify, and improve this project!

## 🙏 Acknowledgments

- **Groq** for providing lightning-fast AI inference
- **LangChain** for the excellent agent framework
- **FastAPI** for the modern web framework
- **pyttsx3** for cross-platform TTS

---

**Built with ❤️ for natural voice conversations with AI**
