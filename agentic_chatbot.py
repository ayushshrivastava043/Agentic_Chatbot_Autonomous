#!/usr/bin/env python3
"""
Standalone Agentic Chatbot - Autonomous AI assistant
"""

import asyncio
import json
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional
from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import logging

# Import our standalone components
from agentic_core import AgenticCore, AgentState
from agentic_tools import AgenticToolsRegistry

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AgenticChatbot:
    """Standalone agentic chatbot"""
    
    def __init__(self):
        self.agentic_core = AgenticCore()
        self.tools_registry = AgenticToolsRegistry()
        self.sessions = {}
        self.conversation_history = []
        
        # Setup enhanced tools
        self._setup_enhanced_tools()
        
        logger.info("✅ Standalone Agentic Chatbot initialized")
    
    def _setup_enhanced_tools(self):
        """Setup enhanced tools for the agentic core"""
        from agentic_core import Tool
        
        for tool_name, tool in self.tools_registry.tools.items():
            agentic_tool = Tool(
                name=tool_name,
                description=f"Enhanced {tool_name}",
                function=self._execute_tool_wrapper,
                parameters={"tool_name": "string", "method": "string", "params": "dict"},
                required_params=["tool_name", "method"],
                return_type="any"
            )
            
            self.agentic_core.tool_registry.register_tool(agentic_tool)
        
        logger.info(f"✅ Enhanced tools registered")
    
    def _execute_tool_wrapper(self, **kwargs):
        """Wrapper to execute tools from the agentic core"""
        try:
            # Handle different parameter formats
            if 'tool_name' in kwargs and 'method' in kwargs:
                # Old format
                tool_name = kwargs['tool_name']
                method = kwargs['method']
                params = kwargs.get('params', {})
            elif 'operation' in kwargs:
                # New format from agentic core
                operation = kwargs['operation']
                if operation == 'generate':
                    tool_name = 'llm_tool'
                    method = 'execute'
                    params = {'operation': 'generate', 'prompt': kwargs.get('prompt', '')}
                elif operation == 'list':
                    tool_name = 'file_tool'
                    method = 'execute'
                    params = {'operation': 'list', 'dir_path': kwargs.get('dir_path', '.')}
                else:
                    tool_name = 'llm_tool'
                    method = 'execute'
                    params = kwargs
            else:
                # Default fallback
                tool_name = 'llm_tool'
                method = 'execute'
                params = kwargs
            
            tool = self.tools_registry.get_tool(tool_name)
            if not tool:
                raise ValueError(f"Tool {tool_name} not found")
            
            if not hasattr(tool, method):
                raise ValueError(f"Method {method} not found in tool {tool_name}")
            
            method_func = getattr(tool, method)
            if params:
                result = method_func(**params)
            else:
                result = method_func()
            
            return result
            
        except Exception as e:
            logger.error(f"Tool execution failed: {e}")
            return {"error": str(e)}
    
    async def process_message(self, user_message: str, session_id: str = None) -> Dict[str, Any]:
        """Process user message using agentic capabilities"""
        
        # Create or get session
        if not session_id:
            session_id = str(uuid.uuid4())
        
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "session_id": session_id,
                "created_at": datetime.now().isoformat(),
                "messages": []
            }
        
        session = self.sessions[session_id]
        
        # Determine if this is a simple query or complex task
        is_complex_task = self._is_complex_task(user_message)
        
        if is_complex_task:
            # Use agentic core for complex tasks
            logger.info(f"🤖 Processing complex task: {user_message}")
            
            context = {
                "session_id": session_id,
                "timestamp": datetime.now().isoformat()
            }
            
            # Process with agentic core
            agentic_result = await self.agentic_core.process_request(user_message, context)
            
            if agentic_result["success"]:
                bot_response = agentic_result["response"]
                metadata = {
                    "agentic": True,
                    "plan_id": agentic_result["plan_id"],
                    "tasks_completed": len(agentic_result["results"]["task_results"])
                }
            else:
                bot_response = agentic_result["response"]
                metadata = {
                    "agentic": True,
                    "error": agentic_result["error"]
                }
        
        else:
            # Use simple chatbot for basic queries
            logger.info(f"💬 Processing simple query: {user_message}")
            
            bot_response = self._generate_simple_response(user_message)
            metadata = {
                "agentic": False,
                "response_type": "simple"
            }
        
        # Store message in session
        message = {
            "id": str(uuid.uuid4()),
            "user_message": user_message,
            "bot_response": bot_response,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata
        }
        
        session["messages"].append(message)
        
        # Store in conversation history
        self.conversation_history.append({
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "user_message": user_message,
            "bot_response": bot_response,
            "metadata": metadata
        })
        
        return {
            "session_id": session_id,
            "response": bot_response,
            "metadata": metadata,
            "timestamp": datetime.now().isoformat()
        }
    
    def _is_complex_task(self, message: str) -> bool:
        """Determine if a message requires agentic processing"""
        complex_keywords = [
            "search", "find", "analyze", "research", "investigate", "compare",
            "create", "generate", "build", "organize", "plan", "schedule",
            "monitor", "track", "update", "modify", "integrate", "connect",
            "file", "folder", "database", "api", "web", "weather", "news",
            "backend", "process", "execute", "task", "system", "architecture",
            "how", "what", "why", "explain", "describe", "show", "demonstrate"
        ]
        
        message_lower = message.lower()
        
        # Check for complex task indicators
        has_complex_keywords = any(keyword in message_lower for keyword in complex_keywords)
        has_multiple_requests = message.count("and") > 1 or message.count(",") > 2
        is_long_request = len(message.split()) > 10
        is_question_about_system = any(word in message_lower for word in ["backend", "process", "system", "architecture", "execute", "task"])
        
        return has_complex_keywords or has_multiple_requests or is_long_request or is_question_about_system
    
    def _generate_simple_response(self, user_message: str) -> str:
        """Generate simple response for basic queries"""
        message_lower = user_message.lower()
        
        if "hello" in message_lower or "hi" in message_lower:
            return "Hello! I'm your standalone agentic chatbot. How can I help you today?"
        
        elif "help" in message_lower:
            return """I can help you with:
            • Simple questions and conversations
            • Complex tasks like searching, analyzing, and organizing
            • File operations and web searches
            • And much more!
            
            Try asking me to do something complex like 'Search for AI chatbot trends and analyze the results'!"""
        
        elif "capabilities" in message_lower or "what can you do" in message_lower:
            return """I'm a standalone agentic chatbot with these capabilities:
            🔍 **Search & Research**: File search, database queries
            📊 **Analysis**: Text analysis, data processing
            📁 **File Operations**: Read, write, organize files
            🧠 **Learning**: Remember preferences, learn from interactions
            📋 **Planning**: Break down complex tasks into executable steps
            
            Try asking me to do something complex!"""
        
        elif "status" in message_lower:
            status = self.agentic_core.get_status()
            return f"""Current Status:
            • State: {status['state']}
            • Tools Available: {status['tools_available']}
            • Memory: {status['memory_stats']['short_term_count']} short-term, {status['memory_stats']['long_term_count']} long-term
            • Learned Patterns: {status['memory_stats']['learned_patterns_count']}"""
        
        else:
            return f"I understand you said: '{user_message}'. This seems like a simple query, so I'm responding directly. If you need me to perform a complex task or explain my capabilities in detail, try asking about my 'backend process', 'system architecture', or ask me to 'execute a task'!"
    
    def get_session_info(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a session"""
        if session_id in self.sessions:
            session = self.sessions[session_id]
            return {
                "session_id": session["session_id"],
                "created_at": session["created_at"],
                "message_count": len(session["messages"])
            }
        return None
    
    def get_agent_status(self) -> Dict[str, Any]:
        """Get current agent status"""
        return self.agentic_core.get_status()
    
    def get_available_tools(self) -> List[Dict[str, Any]]:
        """Get list of available tools"""
        tools_info = []
        for tool_name in self.tools_registry.list_tools():
            tools_info.append({
                "name": tool_name,
                "type": type(self.tools_registry.get_tool(tool_name)).__name__,
                "available": True
            })
        return tools_info

# Flask application
app = Flask(__name__)
CORS(app)

# Global chatbot instance
chatbot = None

@app.route('/')
def home():
    """Home page with chatbot interface"""
    html_template = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Standalone Agentic Chatbot</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 0; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; }
            .container { max-width: 800px; margin: 0 auto; }
            .header { text-align: center; margin-bottom: 30px; }
            .chat-container { background: rgba(255,255,255,0.1); border-radius: 10px; padding: 20px; margin-bottom: 20px; }
            .chat-messages { height: 400px; overflow-y: auto; border: 1px solid rgba(255,255,255,0.3); border-radius: 5px; padding: 15px; margin-bottom: 20px; background: rgba(0,0,0,0.2); }
            .message { margin-bottom: 15px; padding: 10px; border-radius: 5px; }
            .user-message { background: rgba(255,255,255,0.2); text-align: right; }
            .bot-message { background: rgba(0,0,255,0.2); }
            .input-container { display: flex; gap: 10px; }
            #messageInput { flex: 1; padding: 10px; border: none; border-radius: 5px; }
            button { padding: 10px 20px; background: #28a745; color: white; border: none; border-radius: 5px; cursor: pointer; }
            button:hover { background: #218838; }
            .status { background: rgba(255,255,255,0.1); border-radius: 5px; padding: 15px; margin-bottom: 20px; }
            .tools { background: rgba(255,255,255,0.1); border-radius: 5px; padding: 15px; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🤖 Standalone Agentic Chatbot</h1>
                <p>Autonomous AI assistant - No dependencies on existing systems</p>
            </div>
            
            <div class="status">
                <h3>System Status</h3>
                <div id="statusInfo">Loading...</div>
            </div>
            
            <div class="tools">
                <h3>Available Tools</h3>
                <div id="toolsInfo">Loading...</div>
            </div>
            
            <div class="chat-container">
                <h3>Chat Interface</h3>
                <div class="chat-messages" id="chatMessages">
                    <div class="message bot-message">
                        Hello! I'm your standalone agentic chatbot. I can handle both simple conversations and complex tasks independently!
                    </div>
                </div>
                
                <div class="input-container">
                    <input type="text" id="messageInput" placeholder="Type your message here..." onkeypress="handleKeyPress(event)">
                    <button onclick="sendMessage()">Send</button>
                </div>
            </div>
        </div>
        
        <script>
            let currentSessionId = null;
            
            // Load status and tools info
            async function loadSystemInfo() {
                try {
                    const [statusResponse, toolsResponse] = await Promise.all([
                        fetch('/status'),
                        fetch('/tools')
                    ]);
                    
                    const status = await statusResponse.json();
                    const tools = await toolsResponse.json();
                    
                    document.getElementById('statusInfo').innerHTML = `
                        <strong>State:</strong> ${status.state}<br>
                        <strong>Tools:</strong> ${status.tools_available}<br>
                        <strong>Memory:</strong> ${status.memory_stats.short_term_count} short-term, ${status.memory_stats.long_term_count} long-term
                    `;
                    
                    document.getElementById('toolsInfo').innerHTML = tools.map(tool => 
                        `<span style="background: rgba(255,255,255,0.2); padding: 5px 10px; margin: 2px; border-radius: 3px; display: inline-block;">${tool.name}</span>`
                    ).join('');
                    
                } catch (error) {
                    console.error('Error loading system info:', error);
                }
            }
            
            // Send message
            async function sendMessage() {
                const input = document.getElementById('messageInput');
                const message = input.value.trim();
                
                if (!message) return;
                
                // Add user message to chat
                addMessage(message, 'user');
                input.value = '';
                
                try {
                    const response = await fetch('/chat', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            message: message,
                            session_id: currentSessionId
                        })
                    });
                    
                    const result = await response.json();
                    
                    if (result.success) {
                        currentSessionId = result.session_id;
                        addMessage(result.response, 'bot');
                        
                        // Update status if it's an agentic response
                        if (result.metadata && result.metadata.agentic) {
                            loadSystemInfo();
                        }
                    } else {
                        addMessage('Error: ' + result.error, 'bot');
                    }
                    
                } catch (error) {
                    addMessage('Error: Could not send message', 'bot');
                    console.error('Error:', error);
                }
            }
            
            // Handle Enter key
            function handleKeyPress(event) {
                if (event.key === 'Enter') {
                    sendMessage();
                }
            }
            
            // Add message to chat
            function addMessage(text, sender) {
                const chatMessages = document.getElementById('chatMessages');
                const messageDiv = document.createElement('div');
                messageDiv.className = `message ${sender}-message`;
                messageDiv.textContent = text;
                chatMessages.appendChild(messageDiv);
                chatMessages.scrollTop = chatMessages.scrollHeight;
            }
            
            // Load system info on page load
            window.onload = function() {
                loadSystemInfo();
                setInterval(loadSystemInfo, 30000);
            };
        </script>
    </body>
    </html>
    """
    return render_template_string(html_template)

@app.route('/chat', methods=['POST'])
def chat():
    """Chat endpoint"""
    try:
        data = request.get_json()
        message = data.get('message', '')
        session_id = data.get('session_id')
        
        if not message:
            return jsonify({'success': False, 'error': 'Message is required'})
        
        # Process message
        result = asyncio.run(chatbot.process_message(message, session_id))
        
        return jsonify({
            'success': True,
            'session_id': result['session_id'],
            'response': result['response'],
            'metadata': result['metadata']
        })
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/status')
def status():
    """Get system status"""
    try:
        status_info = chatbot.get_agent_status()
        return jsonify(status_info)
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/tools')
def tools():
    """Get available tools"""
    try:
        tools_info = chatbot.get_available_tools()
        return jsonify(tools_info)
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/session/<session_id>')
def session_info(session_id):
    """Get session information"""
    try:
        session_info = chatbot.get_session_info(session_id)
        if session_info:
            return jsonify(session_info)
        else:
            return jsonify({'error': 'Session not found'})
    except Exception as e:
        return jsonify({'error': str(e)})

def create_app():
    """Create and configure the Flask app"""
    global chatbot
    
    # Initialize chatbot
    chatbot = AgenticChatbot()
    
    return app

if __name__ == '__main__':
    # Create app and run
    app = create_app()
    
    print("🚀 Starting Standalone Agentic Chatbot...")
    print("=" * 50)
    print("📱 Web Interface: http://localhost:5001")
    print("🔧 API Endpoints:")
    print("   POST /chat - Send message")
    print("   GET  /status - System status")
    print("   GET  /tools - Available tools")
    print("   GET  /session/<id> - Session info")
    print("=" * 50)
    
    app.run(debug=True, host='0.0.0.0', port=5001)
