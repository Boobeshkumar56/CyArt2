#!/bin/bash

# CYART Setup Script
echo "🚀 Setting up CYART AI Terminal..."

# Check prerequisites
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is required. Install from: https://nodejs.org/"
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 is required."
    exit 1
fi

echo "✅ Prerequisites check passed"

# Setup Backend
echo "📦 Setting up backend..."
cd backend

echo "Installing Python dependencies..."
pip3 install --user -r requirements.txt
if [ $? -ne 0 ]; then
    echo "⚠️  Trying alternative installation..."
    pip3 install --user --break-system-packages -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "❌ Failed to install Python dependencies. Try manually:"
        echo "pip3 install --user fastapi uvicorn python-dotenv requests"
        exit 1
    fi
fi

# Create .env if not exists
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cat > .env << EOF
# CYART Configuration
GEMINI_API_KEY=your_api_key_here

# Get your API key from: https://makersuite.google.com/app/apikey
EOF
    echo "📝 Created .env file. Please add your Gemini API key."
fi

cd ..

# Setup Frontend
echo "🎨 Setting up frontend..."
cd frontend

echo "Installing Node.js dependencies..."
npm install
if [ $? -ne 0 ]; then
    echo "❌ Failed to install Node.js dependencies"
    exit 1
fi

cd ..

echo ""
echo "✅ Setup complete!"
echo ""
echo "📋 Next steps:"
echo "1. Add your Gemini API key to backend/.env"
echo "2. Start backend: cd backend && python3 server.py"
echo "3. Start frontend: cd frontend && npm start"
echo ""
echo "🔑 Get API key: https://makersuite.google.com/app/apikey"
echo ""
echo "🚀 Or use the start script: ./start.sh"
