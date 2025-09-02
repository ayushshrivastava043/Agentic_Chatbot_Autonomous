#!/bin/bash
# 🚀 Launch Script for Standalone Agentic Chatbot
# Completely independent system - no dependencies on existing chatbots

echo "🤖 STANDALONE AGENTIC CHATBOT LAUNCHER"
echo "========================================"
echo ""

# Check if we're in the right directory
if [ ! -f "agentic_chatbot.py" ]; then
    echo "❌ Error: Please run this script from the Agentic_Chatbot directory"
    echo "   Current directory: $(pwd)"
    echo "   Expected: Agentic_Chatbot - autonomous AI assistant system/"
    exit 1
fi

echo "📍 Current directory: $(pwd)"
echo "✅ Found standalone agentic chatbot files"
echo ""

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1)
echo "🐍 Python version: $PYTHON_VERSION"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "🔧 Creating new virtual environment..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate
echo "✅ Virtual environment activated"

# Install required packages
echo "📦 Installing required packages..."
pip install flask flask-cors requests

echo "✅ Package installation completed"
echo ""

# Launch the standalone agentic chatbot
echo "🚀 Launching Standalone Agentic Chatbot..."
echo "========================================"
echo "🌐 Web Interface: http://localhost:5001"
echo "🔧 API Endpoints:"
echo "   POST /chat - Send message"
echo "   GET  /status - System status"
echo "   GET  /tools - Available tools"
echo "   GET  /session/<id> - Session info"
echo ""
echo "💡 Try these example commands:"
echo "   • 'Hello' (simple conversation)"
echo "   • 'List files in the current directory' (file operations)"
echo "   • 'Search for AI trends and analyze the results' (complex task)"
echo "   • 'What can you do?' (capabilities overview)"
echo ""
echo "🎯 This is a COMPLETELY STANDALONE system:"
echo "   ✅ No dependencies on existing chatbots"
echo "   ✅ Self-contained agentic capabilities"
echo "   ✅ Independent tool system"
echo "   ✅ Clean, simple architecture"
echo ""
echo "Press Ctrl+C to stop the chatbot"
echo "========================================"

# Run the standalone chatbot
python3 agentic_chatbot.py
