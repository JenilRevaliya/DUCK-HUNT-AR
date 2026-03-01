#!/bin/bash

# Port definitions
VISION_PORT=8765
GAME_PORT=3000

echo "🦆 Starting Duck Hunt AR Environment..."

# 1. Cleanup old processes
echo "🧹 Cleaning up existing processes on $VISION_PORT and $GAME_PORT..."
lsof -ti:$VISION_PORT | xargs kill -9 2>/dev/null
lsof -ti:$GAME_PORT | xargs kill -9 2>/dev/null

# Function to stop everything when script exits
function cleanup() {
    echo -e "\n🛑 Stopping servers..."
    kill $VISION_PID $JS_PID 2>/dev/null
    exit
}
trap cleanup SIGINT SIGTERM EXIT

# 2. Start Vision Server (Python)
echo "📡 Starting AR Vision Server (Port $VISION_PORT)..."
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo "⚠️ Warning: venv folder not found. Running with system python..."
fi

python3 main.py &
VISION_PID=$!

# 3. Start Game Server (JS Static)
echo "🎮 Starting JS Game Server (Port $GAME_PORT)..."
cd DuckHunt-JS-master
# We use serve to correctly expose the dist/ folder with our AR bridge
npx serve -l $GAME_PORT dist &
JS_PID=$!
cd ..

# 4. Final status
sleep 3
echo "------------------------------------------------"
echo "✅ ALL SYSTEMS GO!"
echo "🕹️  Web Game: http://localhost:$GAME_PORT"
echo "📡 Vision: ws://localhost:$VISION_PORT"
echo "------------------------------------------------"
echo "🚀 Opening your browser..."
open http://localhost:$GAME_PORT

# Keep the script alive so the background processes stay alive
wait
