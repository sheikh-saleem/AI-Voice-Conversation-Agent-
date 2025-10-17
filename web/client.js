/**
 * Voice Conversation Agent - Frontend Client
 * Handles audio recording, WebSocket communication, and audio playback
 */

// ============================================================================
// CONFIGURATION
// ============================================================================

const WS_URL = `ws://${window.location.host}/ws/voice`;
const SAMPLE_RATE = 16000; // 16kHz for Whisper

// ============================================================================
// STATE MANAGEMENT
// ============================================================================

let ws = null;
let mediaRecorder = null;
let audioChunks = [];
let isRecording = false;
let audioContext = null;
let currentAudio = null;

// Speech recognition (browser-based alternative to Whisper)
let recognition = null;
const USE_BROWSER_STT = true; // Set to true to use browser speech recognition instead of server-side Whisper
let isProcessing = false; // Prevent duplicate message processing

// ============================================================================
// DOM ELEMENTS
// ============================================================================

const micButton = document.getElementById('micButton');
const resetButton = document.getElementById('resetButton');
const statusDiv = document.getElementById('status');
const conversationDiv = document.getElementById('conversation');

// ============================================================================
// WEBSOCKET CONNECTION
// ============================================================================

function connectWebSocket() {
    console.log('Connecting to WebSocket...');
    updateStatus('Connecting...', 'processing');
    
    ws = new WebSocket(WS_URL);
    
    ws.onopen = () => {
        console.log('WebSocket connected');
        updateStatus('Ready to talk', 'idle');
    };
    
    ws.onmessage = (event) => {
        const message = JSON.parse(event.data);
        handleWebSocketMessage(message);
    };
    
    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        updateStatus('Connection error - retrying...', 'error');
        setTimeout(connectWebSocket, 2000);
    };
    
    ws.onclose = () => {
        console.log('WebSocket closed');
        updateStatus('Disconnected - reconnecting...', 'error');
        setTimeout(connectWebSocket, 2000);
    };
}

function handleWebSocketMessage(message) {
    console.log('Received message:', message.type);
    
    switch (message.type) {
        case 'status':
            updateStatus(message.message, 'processing');
            break;
        
        case 'transcription':
            addMessage('user', message.text);
            updateStatus('Thinking...', 'processing');
            break;
        
        case 'response':
            addMessage('agent', message.text);
            updateStatus('Speaking...', 'speaking');
            break;
        
        case 'audio':
            playAudioResponse(message.data);
            // Reset processing flag when audio response is received
            isProcessing = false;
            break;
        
        case 'complete':
            updateStatus('Ready to talk', 'idle');
            isProcessing = false;
            break;
        
        case 'error':
            console.error('Server error:', message.message);
            updateStatus(`Error: ${message.message}`, 'error');
            isProcessing = false;
            setTimeout(() => updateStatus('Ready to talk', 'idle'), 3000);
            break;
        
        case 'stopped':
            updateStatus('Stopped', 'idle');
            isProcessing = false;
            break;
    }
}

// ============================================================================
// AUDIO RECORDING
// ============================================================================

// Initialize browser speech recognition if available
function initSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    
    if (!SpeechRecognition) {
        console.warn('Browser speech recognition not supported');
        return null;
    }
    
    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = 'en-US';
    
    recognition.onstart = () => {
        console.log('Speech recognition started');
        updateStatus('Listening...', 'listening');
        micButton.textContent = '🔴 Listening...';
        micButton.classList.add('recording');
    };
    
    recognition.onresult = async (event) => {
        // Prevent duplicate processing
        if (isProcessing) {
            console.log('Already processing, ignoring duplicate result');
            return;
        }
        
        isProcessing = true;
        const transcript = event.results[0][0].transcript;
        console.log('Transcribed:', transcript);
        
        // Don't add message here - let the server echo it back
        // This prevents duplicate messages
        
        // Send text directly to server (bypass STT)
        if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({
                type: 'text',
                text: transcript
            }));
        }
        
        isRecording = false;
        micButton.textContent = '🎤 Start Recording';
        micButton.classList.remove('recording');
    };
    
    recognition.onerror = (event) => {
        console.error('Speech recognition error:', event.error);
        updateStatus(`Error: ${event.error}`, 'error');
        isRecording = false;
        micButton.textContent = '🎤 Start Recording';
        micButton.classList.remove('recording');
    };
    
    recognition.onend = () => {
        console.log('Speech recognition ended');
        isRecording = false;
        micButton.textContent = '🎤 Start Recording';
        micButton.classList.remove('recording');
    };
    
    return recognition;
}

async function startRecording() {
    if (isRecording) return;
    
    try {
        console.log('Starting recording...');
        
        // Use browser speech recognition if enabled
        if (USE_BROWSER_STT) {
            if (!recognition) {
                recognition = initSpeechRecognition();
            }
            
            if (!recognition) {
                throw new Error('Speech recognition not supported in this browser. Please use Chrome or Edge.');
            }
            
            isRecording = true;
            recognition.start();
            return;
        }
        
        // Otherwise use audio recording (requires Whisper on server)
        // Check if mediaDevices API is available
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            throw new Error('Your browser does not support audio recording. Please use Chrome, Firefox, or Edge.');
        }
        
        updateStatus('Listening...', 'listening');
        
        // Request microphone access
        const stream = await navigator.mediaDevices.getUserMedia({
            audio: {
                channelCount: 1,
                sampleRate: SAMPLE_RATE,
                echoCancellation: true,
                noiseSuppression: true,
                autoGainControl: true
            }
        });
        
        // Create MediaRecorder
        audioChunks = [];
        mediaRecorder = new MediaRecorder(stream, {
            mimeType: 'audio/webm;codecs=opus'
        });
        
        mediaRecorder.ondataavailable = (event) => {
            if (event.data.size > 0) {
                audioChunks.push(event.data);
            }
        };
        
        mediaRecorder.onstop = async () => {
            console.log('Recording stopped');
            
            // Stop all tracks
            stream.getTracks().forEach(track => track.stop());
            
            // Create audio blob
            const audioBlob = new Blob(audioChunks, { type: 'audio/webm' });
            console.log('Audio blob size:', audioBlob.size);
            
            // Convert to base64 and send
            await sendAudioToServer(audioBlob);
            
            audioChunks = [];
        };
        
        // Start recording
        mediaRecorder.start();
        isRecording = true;
        micButton.textContent = '🔴 Recording...';
        micButton.classList.add('recording');
        
    } catch (error) {
        console.error('Recording error:', error);
        updateStatus('Microphone error - check permissions', 'error');
        setTimeout(() => updateStatus('Ready to talk', 'idle'), 3000);
    }
}

function stopRecording() {
    if (!isRecording) return;
    
    console.log('Stopping recording...');
    
    if (USE_BROWSER_STT && recognition) {
        // Browser speech recognition stops automatically
        // Just update the state
        isRecording = false;
        return;
    }
    
    if (!mediaRecorder) return;
    
    updateStatus('Processing...', 'processing');
    
    mediaRecorder.stop();
    isRecording = false;
    micButton.textContent = '🎤 Hold to Talk';
    micButton.classList.remove('recording');
}

async function sendAudioToServer(audioBlob) {
    try {
        // Convert blob to base64
        const arrayBuffer = await audioBlob.arrayBuffer();
        const base64Audio = arrayBufferToBase64(arrayBuffer);
        
        // Send via WebSocket
        if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({
                type: 'audio',
                data: base64Audio
            }));
        } else {
            console.error('WebSocket not connected');
            updateStatus('Connection error', 'error');
        }
        
    } catch (error) {
        console.error('Error sending audio:', error);
        updateStatus('Error sending audio', 'error');
    }
}

// ============================================================================
// AUDIO PLAYBACK
// ============================================================================

async function playAudioResponse(base64Audio) {
    try {
        // Stop any currently playing audio
        if (currentAudio) {
            try {
                currentAudio.stop();
            } catch (e) {
                // Already stopped or doesn't exist
            }
            currentAudio = null;
        }
        
        // Decode base64 to array buffer
        const audioData = base64ToArrayBuffer(base64Audio);
        
        // Create audio context if needed
        if (!audioContext) {
            audioContext = new (window.AudioContext || window.webkitAudioContext)();
        }
        
        // Decode audio data
        const audioBuffer = await audioContext.decodeAudioData(audioData);
        
        // Create source
        const source = audioContext.createBufferSource();
        source.buffer = audioBuffer;
        
        // Set playback rate to normal speed (1.0 = normal, 1.5 = faster, 0.8 = slower)
        source.playbackRate.value = 1.2; // Slightly faster for more natural conversation
        
        source.connect(audioContext.destination);
        
        // Play
        source.start(0);
        
        // When finished
        source.onended = () => {
            console.log('Audio playback finished');
            updateStatus('Ready to talk', 'idle');
            currentAudio = null;
        };
        
        // Store reference
        currentAudio = source;
        
    } catch (error) {
        console.error('Audio playback error:', error);
        updateStatus('Ready to talk', 'idle');
    }
}

function stopAudioPlayback() {
    if (currentAudio) {
        try {
            currentAudio.stop();
            currentAudio = null;
        } catch (error) {
            console.error('Error stopping audio:', error);
        }
    }
    
    // Send stop message to server
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: 'stop' }));
    }
}

// ============================================================================
// UI UPDATES
// ============================================================================

function updateStatus(message, statusClass) {
    statusDiv.textContent = message;
    statusDiv.className = `status ${statusClass}`;
}

function addMessage(sender, text) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}`;
    messageDiv.textContent = text;
    
    conversationDiv.appendChild(messageDiv);
    
    // Scroll to bottom
    conversationDiv.scrollTop = conversationDiv.scrollHeight;
}

// ============================================================================
// EVENT HANDLERS
// ============================================================================

// Mouse events for mic button
micButton.addEventListener('mousedown', () => {
    if (!isRecording) {
        startRecording();
    }
});

micButton.addEventListener('mouseup', () => {
    if (isRecording) {
        stopRecording();
    }
});

micButton.addEventListener('mouseleave', () => {
    if (isRecording) {
        stopRecording();
    }
});

// Touch events for mobile
micButton.addEventListener('touchstart', (e) => {
    e.preventDefault();
    if (!isRecording) {
        startRecording();
    }
});

micButton.addEventListener('touchend', (e) => {
    e.preventDefault();
    if (isRecording) {
        stopRecording();
    }
});

// Keyboard shortcut (Spacebar)
document.addEventListener('keydown', (e) => {
    if (e.code === 'Space' && !isRecording && e.target === document.body) {
        e.preventDefault();
        startRecording();
    }
});

document.addEventListener('keyup', (e) => {
    if (e.code === 'Space' && isRecording) {
        e.preventDefault();
        stopRecording();
    }
});

// Reset button
resetButton.addEventListener('click', async () => {
    try {
        const response = await fetch('/api/reset', { method: 'POST' });
        if (response.ok) {
            conversationDiv.innerHTML = `
                <div class="message agent">
                    Conversation reset! Let's start fresh.
                </div>
            `;
            updateStatus('Ready to talk', 'idle');
        }
    } catch (error) {
        console.error('Reset error:', error);
    }
});

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

function arrayBufferToBase64(buffer) {
    const bytes = new Uint8Array(buffer);
    let binary = '';
    for (let i = 0; i < bytes.byteLength; i++) {
        binary += String.fromCharCode(bytes[i]);
    }
    return btoa(binary);
}

function base64ToArrayBuffer(base64) {
    const binaryString = atob(base64);
    const bytes = new Uint8Array(binaryString.length);
    for (let i = 0; i < binaryString.length; i++) {
        bytes[i] = binaryString.charCodeAt(i);
    }
    return bytes.buffer;
}

// ============================================================================
// INITIALIZATION
// ============================================================================

// Connect to WebSocket on page load
window.addEventListener('load', () => {
    console.log('Page loaded, connecting...');
    connectWebSocket();
});

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    if (ws) {
        ws.close();
    }
    if (mediaRecorder && isRecording) {
        mediaRecorder.stop();
    }
});

console.log('🎙️ Voice Conversation Agent initialized');
