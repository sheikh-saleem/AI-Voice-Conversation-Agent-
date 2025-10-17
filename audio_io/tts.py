"""
Text-to-Speech (TTS) Module
Uses pyttsx3 for voice synthesis
"""
import pyttsx3
import io
import wave
import logging
from typing import Optional
import tempfile
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TextToSpeech:
    """
    Text-to-Speech service using pyttsx3
    """
    
    def __init__(self, rate: int = 175, volume: float = 0.9):
        """
        Initialize TTS engine
        
        Args:
            rate: Speech rate (words per minute), default 175 for natural speed
            volume: Volume level (0.0 to 1.0)
        """
        logger.info("Initializing TTS engine...")
        self.engine = pyttsx3.init()
        
        # Configure voice properties
        self.engine.setProperty('rate', rate)
        self.engine.setProperty('volume', volume)
        
        # Try to set a good voice (prefer female voice if available)
        voices = self.engine.getProperty('voices')
        if voices:
            # Try to find an English voice
            for voice in voices:
                if 'english' in voice.name.lower():
                    self.engine.setProperty('voice', voice.id)
                    logger.info(f"Using voice: {voice.name}")
                    break
        
        logger.info("TTS engine initialized")
    
    def speak(self, text: str) -> None:
        """
        Speak text immediately (blocking)
        
        Args:
            text: Text to speak
        """
        try:
            logger.info(f"Speaking: {text}")
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            logger.error(f"TTS speak error: {str(e)}")
    
    def text_to_audio_bytes(self, text: str) -> Optional[bytes]:
        """
        Convert text to audio bytes (WAV format)
        
        Args:
            text: Text to convert
        
        Returns:
            Audio bytes in WAV format or None if conversion fails
        """
        try:
            # Create temporary file for audio output
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                temp_path = temp_file.name
            
            # Save to file
            self.engine.save_to_file(text, temp_path)
            self.engine.runAndWait()
            
            # Read the audio file
            with open(temp_path, 'rb') as f:
                audio_bytes = f.read()
            
            # Clean up
            os.unlink(temp_path)
            
            logger.info(f"Generated audio: {len(audio_bytes)} bytes")
            return audio_bytes
            
        except Exception as e:
            logger.error(f"TTS conversion error: {str(e)}")
            return None
    
    def stop(self) -> None:
        """
        Stop current speech
        """
        try:
            self.engine.stop()
        except Exception as e:
            logger.error(f"TTS stop error: {str(e)}")
    
    def set_rate(self, rate: int) -> None:
        """
        Set speech rate
        
        Args:
            rate: Words per minute (100-300 recommended)
        """
        self.engine.setProperty('rate', rate)
        logger.info(f"Speech rate set to: {rate}")
    
    def set_volume(self, volume: float) -> None:
        """
        Set volume level
        
        Args:
            volume: Volume (0.0 to 1.0)
        """
        volume = max(0.0, min(1.0, volume))  # Clamp to valid range
        self.engine.setProperty('volume', volume)
        logger.info(f"Volume set to: {volume}")


# Singleton instance
_tts_instance: Optional[TextToSpeech] = None


def get_tts_service(rate: int = 175, volume: float = 0.9) -> TextToSpeech:
    """
    Get or create TTS service singleton
    
    Args:
        rate: Speech rate
        volume: Volume level
    
    Returns:
        TextToSpeech instance
    """
    global _tts_instance
    if _tts_instance is None:
        _tts_instance = TextToSpeech(rate, volume)
    return _tts_instance
