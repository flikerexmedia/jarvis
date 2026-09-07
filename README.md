# Jarvis AI Assistant UI

A local web interface for interacting with Free Claude Code (FCC) with a Jarvis-style design.

## Features

- Dark Jarvis-style interface
- Real-time chat with AI assistant
- Text input with Enter-to-send (Shift+Enter for new line)
- Streaming assistant responses
- Voice input (browser speech recognition)
- Voice output (browser speech synthesis)
- Conversation history
- Connection status indicator
- Clear conversation with confirmation
- Loading indicators
- Responsive design
- Local-only operation (no external dependencies)

## Architecture

This implementation uses a bridge architecture to avoid CORS issues:

1. **Jarvis Server** (`server.py`): Runs on `http://127.0.0.1:8083`
   - Serves static HTML/CSS/JS files
   - Proxies API requests to FCC
   - Handles health checks

2. **FCC Server**: Runs on `http://127.0.0.1:8082` (existing installation)
   - Provides the actual AI capabilities
   - Not modified in any way

3. **Browser UI**: Communicates only with the Jarvis server
   - Uses relative URLs for all requests
   - No direct browser-to-FCC communication (avoids CORS)
   - All API calls go through the bridge

## Setup

1. Ensure FCC is running on `http://127.0.0.1:8082`
2. Navigate to the Jarvis directory: `cd /Users/ankitchowdhury/Jarvis`
3. Start the Jarvis server: `python3 server.py`
4. Open your browser to: `http://127.0.0.1:8083`

## Files

- `index.html` - Main HTML structure
- `style.css` - Dark Jarvis-style styling
- `script.js` - Application logic and UI interactions
- `server.py` - Python bridge server (uses only standard library)
- `README.md` - This file

## Usage

- Type messages in the input box and press Enter to send
- Use Shift+Enter for new lines in the input box
- Click the microphone button to use voice input (if supported)
- Toggle voice features with the voice button
- Click the clear chat button to start a new conversation
- Connection status shows in the header

## Voice Features

- **Input**: Uses browser's SpeechRecognition API when available
- **Output**: Uses browser's SpeechSynthesis API when enabled
- Both features are optional and have graceful fallbacks
- No external voice software installed or required

## Security

- All servers bind only to `127.0.0.1` (localhost-only)
- No exposure to external networks
- No modification to existing FCC installation
- No installation of additional dependencies
- No API keys stored in or exposed by the UI
- All content is properly escaped to prevent XSS

## Requirements

- Python 3.x (for the bridge server)
- Modern web browser with JavaScript enabled
- Existing FCC installation running on port 8082
- macOS (for optimal voice features, though voice works on any platform with browser support)

## Notes

- The UI is designed to work with the existing FCC installation exactly as-is
- No changes are made to FCC configuration, files, or settings
- If voice features are not supported in your browser, text input/output still works fully
- The bridge server adds minimal overhead and only forwards necessary requests
- All processing happens locally on your machine