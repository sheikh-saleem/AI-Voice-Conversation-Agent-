"""
LangChain Agent with Groq
Includes tools, memory, and conversation management
"""
import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
import logging

from langchain.agents import AgentExecutor, create_react_agent
from langchain.memory import ConversationBufferWindowMemory
from langchain.prompts import PromptTemplate
from langchain.tools import Tool
from langchain_groq import ChatGroq
from langchain_community.tools import DuckDuckGoSearchRun

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# TOOLS DEFINITION
# ============================================================================

def get_current_time() -> str:
    """
    Get the current date and time
    
    Returns:
        Current date and time as a formatted string
    """
    now = datetime.now()
    return now.strftime("%A, %B %d, %Y at %I:%M %p")


def calculator(expression: str) -> str:
    """
    Evaluate a mathematical expression
    
    Args:
        expression: Mathematical expression to evaluate (e.g., "2 + 2", "10 * 5")
    
    Returns:
        Result of the calculation
    """
    try:
        # Safe evaluation of mathematical expressions
        # Remove any potentially dangerous characters
        allowed_chars = set("0123456789+-*/()%. ")
        if not all(c in allowed_chars for c in expression):
            return "Error: Invalid characters in expression"
        
        result = eval(expression, {"__builtins__": {}}, {})
        return f"The result is {result}"
    except Exception as e:
        return f"Error calculating: {str(e)}"


# Initialize search tool (optional)
try:
    search_tool = DuckDuckGoSearchRun()
    SEARCH_AVAILABLE = True
except Exception as e:
    logger.warning(f"DuckDuckGo search not available: {str(e)}")
    logger.warning("Install with: pip install -U duckduckgo-search")
    search_tool = None
    SEARCH_AVAILABLE = False


def search_web(query: str) -> str:
    """
    Search the web using DuckDuckGo
    
    Args:
        query: Search query
    
    Returns:
        Search results summary
    """
    if not SEARCH_AVAILABLE or search_tool is None:
        return "Web search is not available. Install duckduckgo-search package to enable this feature."
        
    try:
        results = search_tool.run(query)
        # Limit results for voice output
        if len(results) > 500:
            results = results[:500] + "..."
        return results
    except Exception as e:
        return f"Search error: {str(e)}"


# ============================================================================
# CONVERSATION MEMORY MANAGEMENT
# ============================================================================

class ConversationStorage:
    """
    Manages conversation history persistence
    """
    
    def __init__(self, storage_dir: str = "storage"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
        self.current_session_file = self.storage_dir / "current_session.json"
    
    def save_conversation(self, history: List[Dict[str, str]]) -> None:
        """
        Save conversation history to JSON
        
        Args:
            history: List of conversation messages
        """
        try:
            data = {
                "timestamp": datetime.now().isoformat(),
                "messages": history
            }
            with open(self.current_session_file, 'w') as f:
                json.dump(data, f, indent=2)
            logger.info("Conversation saved")
        except Exception as e:
            logger.error(f"Error saving conversation: {str(e)}")
    
    def load_conversation(self) -> List[Dict[str, str]]:
        """
        Load conversation history from JSON
        
        Returns:
            List of conversation messages
        """
        try:
            if self.current_session_file.exists():
                with open(self.current_session_file, 'r') as f:
                    data = json.load(f)
                logger.info("Conversation loaded")
                return data.get("messages", [])
        except Exception as e:
            logger.error(f"Error loading conversation: {str(e)}")
        return []
    
    def archive_session(self) -> None:
        """
        Archive current session with timestamp
        """
        try:
            if self.current_session_file.exists():
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                archive_file = self.storage_dir / f"session_{timestamp}.json"
                self.current_session_file.rename(archive_file)
                logger.info(f"Session archived: {archive_file}")
        except Exception as e:
            logger.error(f"Error archiving session: {str(e)}")


# ============================================================================
# VOICE-OPTIMIZED AGENT
# ============================================================================

class VoiceAgent:
    """
    LangChain agent optimized for voice conversations
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: str = "openai/gpt-oss-20b",  # Groq model
        temperature: float = 0.7,
        memory_window: int = 10
    ):
        """
        Initialize the voice agent
        
        Args:
            api_key: Groq API key (reads from env if not provided)
            model_name: Groq model to use
            temperature: Response creativity (0.0 to 1.0)
            memory_window: Number of recent exchanges to remember
        """
        # Get API key
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("GROQ_API_KEY not found in environment variables")
        
        # Initialize LLM
        logger.info(f"Initializing Groq model: {model_name}")
        self.llm = ChatGroq(
            model=model_name,
            groq_api_key=self.api_key,
            temperature=temperature
        )
        
        # Initialize storage
        self.storage = ConversationStorage()
        
        # Initialize memory
        self.memory = ConversationBufferWindowMemory(
            k=memory_window,
            memory_key="chat_history",
            return_messages=True
        )
        
        # Create tools
        self.tools = [
            Tool(
                name="get_time",
                func=get_current_time,
                description="Get the current date and time. Use this when the user asks about the time, date, or day."
            ),
            Tool(
                name="calculator",
                func=calculator,
                description="Calculate mathematical expressions. Input should be a valid mathematical expression like '2+2' or '10*5'."
            )
        ]
        
        # Add search tool only if available
        if SEARCH_AVAILABLE:
            self.tools.append(
                Tool(
                    name="search_web",
                    func=search_web,
                    description="Search the web for current information. Use this when you need recent facts, news, or information you don't have."
                )
            )
        
        # Create prompt template optimized for voice
        self.prompt = PromptTemplate.from_template(
            """You are a helpful voice assistant. Keep your responses conversational, concise, and natural for speech output.

You have access to the following tools:
{tools}

Tool Names: {tool_names}

When using tools, follow this format:
Question: the input question you must answer
Thought: think about what to do
Action: the tool to use (must be one of [{tool_names}])
Action Input: the input for the tool
Observation: the result of the tool
... (repeat Thought/Action/Action Input/Observation as needed)
Thought: I now know the final answer
Final Answer: your conversational response to the user

IMPORTANT RULES FOR VOICE:
- Keep responses under 3 sentences when possible
- Be conversational and friendly
- Avoid listing items; use natural language
- Don't use special formatting (bold, italics, etc.)
- If using a tool, explain results in simple terms

Chat History:
{chat_history}

Question: {input}
{agent_scratchpad}"""
        )
        
        # Create agent
        self.agent = create_react_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=self.prompt
        )
        
        # Create executor
        self.agent_executor = AgentExecutor(
            agent=self.agent,
            tools=self.tools,
            memory=self.memory,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=5,  # Increased for better handling
            return_intermediate_steps=False,
            early_stopping_method="generate"  # Stop early and generate final answer
        )
        
        logger.info("Voice agent initialized successfully")
    
    def chat(self, user_input: str) -> str:
        """
        Process user input and generate response
        
        Args:
            user_input: User's message
        
        Returns:
            Agent's response
        """
        try:
            logger.info(f"User input: {user_input}")
            
            # For simple conversational queries, use the LLM directly
            # to avoid ReAct parsing issues
            needs_tools = any(keyword in user_input.lower() for keyword in [
                'time', 'date', 'calculate', 'search', 'find', 'look up',
                'what is the current', 'today', 'now', 'weather'
            ])
            
            if not needs_tools:
                # Direct conversation without tools
                from langchain.schema import HumanMessage, AIMessage, SystemMessage
                
                # Build message history
                messages = [
                    SystemMessage(content="You are a helpful, friendly voice assistant. Keep responses conversational, concise (under 3 sentences), and natural for speech. Be warm and engaging.")
                ]
                
                # Add chat history from memory
                if hasattr(self.memory, 'chat_memory') and self.memory.chat_memory.messages:
                    messages.extend(self.memory.chat_memory.messages[-10:])  # Last 10 messages
                
                # Add current input
                messages.append(HumanMessage(content=user_input))
                
                # Get response
                response = self.llm.invoke(messages)
                answer = response.content
                
                # Update memory manually
                self.memory.chat_memory.add_user_message(user_input)
                self.memory.chat_memory.add_ai_message(answer)
            else:
                # Use agent with tools for complex queries
                response = self.agent_executor.invoke({"input": user_input})
                answer = response.get("output", "I'm sorry, I couldn't process that.")
            
            logger.info(f"Agent response: {answer}")
            
            # Save conversation
            self._save_to_storage(user_input, answer)
            
            return answer
            
        except Exception as e:
            logger.error(f"Agent error: {str(e)}")
            return "I apologize, but I encountered an error processing your request. Could you try again?"
    
    def _save_to_storage(self, user_input: str, agent_response: str) -> None:
        """
        Save conversation turn to storage
        
        Args:
            user_input: User's message
            agent_response: Agent's response
        """
        try:
            history = self.storage.load_conversation()
            history.append({
                "timestamp": datetime.now().isoformat(),
                "user": user_input,
                "agent": agent_response
            })
            self.storage.save_conversation(history)
        except Exception as e:
            logger.error(f"Error saving to storage: {str(e)}")
    
    def reset_memory(self) -> None:
        """
        Clear conversation memory
        """
        self.memory.clear()
        self.storage.archive_session()
        logger.info("Memory reset and session archived")
    
    def get_conversation_history(self) -> List[Dict[str, str]]:
        """
        Get full conversation history
        
        Returns:
            List of conversation messages
        """
        return self.storage.load_conversation()


# ============================================================================
# SINGLETON INSTANCE
# ============================================================================

_agent_instance: Optional[VoiceAgent] = None


def get_agent() -> VoiceAgent:
    """
    Get or create agent singleton
    
    Returns:
        VoiceAgent instance
    """
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = VoiceAgent()
    return _agent_instance


# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    # Test the agent
    agent = get_agent()
    
    print("\n🎙️ Voice Agent Test Mode")
    print("=" * 50)
    print("Type 'quit' to exit, 'reset' to clear memory\n")
    
    while True:
        user_input = input("You: ").strip()
        
        if user_input.lower() == 'quit':
            break
        elif user_input.lower() == 'reset':
            agent.reset_memory()
            print("Memory cleared!\n")
            continue
        elif not user_input:
            continue
        
        response = agent.chat(user_input)
        print(f"\nAgent: {response}\n")
