"""
Speech-to-Text (STT) Module
Uses OpenAI Whisper for audio transcription
"""
from typing import Optional
import logging

# Optional imports - only needed if using Whisper
try:
    import whisper
    import numpy as np
    import io
    import soundfile as sf
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    whisper = None
    np = None
    sf = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SpeechToText:
    """
    Speech-to-Text service using OpenAI Whisper
    """
    
    def __init__(self, model_size: str = "base"):
        """
        Initialize Whisper model
        
        Args:
            model_size: Whisper model size (tiny, base, small, medium, large)
                       'base' is a good balance between speed and accuracy
        """
        if not WHISPER_AVAILABLE:
            logger.warning("Whisper not installed. STT functionality disabled.")
            logger.warning("Install with: pip install openai-whisper soundfile")
            self.model = None
            return
            
        logger.info(f"Loading Whisper model: {model_size}")
        self.model = whisper.load_model(model_size)
        logger.info("Whisper model loaded successfully")
    
    def transcribe_audio(self, audio_data: bytes, language: str = "en") -> Optional[str]:
        """
        Transcribe audio bytes to text
        
        Args:
            audio_data: Audio file bytes (WAV, MP3, etc.)
            language: Language code (default: 'en' for English)
        
        Returns:
            Transcribed text or None if transcription fails
        """
        if not WHISPER_AVAILABLE or self.model is None:
            logger.error("Whisper not available. Cannot transcribe audio.")
            return None
            
        try:
            # Convert bytes to audio array
            audio_io = io.BytesIO(audio_data)
            audio_array, sample_rate = sf.read(audio_io)
            
            # Convert to mono if stereo
            if len(audio_array.shape) > 1:
                audio_array = audio_array.mean(axis=1)
            
            # Normalize audio to float32
            audio_array = audio_array.astype(np.float32)
            
            # Transcribe with Whisper
            logger.info("Transcribing audio...")
            result = self.model.transcribe(
                audio_array,
                language=language,
                fp16=False  # Use FP32 for CPU compatibility
            )
            
            text = result["text"].strip()
            logger.info(f"Transcription: {text}")
            
            return text
            
        except Exception as e:
            logger.error(f"Transcription error: {str(e)}")
            return None
    
    def transcribe_file(self, file_path: str, language: str = "en") -> Optional[str]:
        """
        Transcribe audio from file path
        
        Args:
            file_path: Path to audio file
            language: Language code
        
        Returns:
            Transcribed text or None if transcription fails
        """
        if not WHISPER_AVAILABLE or self.model is None:
            logger.error("Whisper not available. Cannot transcribe audio.")
            return None
            
        try:
            with open(file_path, "rb") as f:
                audio_data = f.read()
            return self.transcribe_audio(audio_data, language)
        except Exception as e:
            logger.error(f"File transcription error: {str(e)}")
            return None


# Singleton instance
_stt_instance: Optional[SpeechToText] = None


def get_stt_service(model_size: str = "base") -> SpeechToText:
    """
    Get or create STT service singleton
    
    Args:
        model_size: Whisper model size
    
    Returns:
        SpeechToText instance
    """
    global _stt_instance
    if _stt_instance is None:
        _stt_instance = SpeechToText(model_size)
    return _stt_instance
