// Jarvis UI - Main application logic
class JarvisApp {
    constructor() {
        this.apiBaseUrl = 'http://127.0.0.1:8083'; // Our bridge server
        this.fccBaseUrl = 'http://127.0.0.1:8082'; // Direct FCC access for testing
        this.currentSessionId = null;
        this.expectedRevision = 1;
        this.voiceEnabled = false;
        this.speechRecognition = null;
        this.synthesis = window.speechSynthesis;
        this.isListening = false;
        this.isGenerating = false;
        this.currentOperationId = null;

        // DOM elements
        this.chatMessages = document.getElementById('chat-messages');
        this.chatInput = document.getElementById('chat-input');
        this.sendBtn = document.getElementById('send-btn');
        this.microphoneBtn = document.getElementById('microphone-btn');
        this.voiceToggleBtn = document.getElementById('voice-toggle');
        this.voiceStatus = document.getElementById('voice-status');
        this.connectionStatus = document.getElementById('connection-status');
        this.voiceIndicator = document.getElementById('voice-indicator');
        this.loadingIndicator = document.getElementById('loading-indicator');
        this.clearChatBtn = document.getElementById('clear-chat-btn');

        // Initialize
        this.init();
    }

    init() {
        // Check if speech recognition is available
        if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            this.speechRecognition = new SpeechRecognition();
            this.speechRecognition.continuous = false;
            this.speechRecognition.interimResults = false;
            this.speechRecognition.lang = 'en-US';

            this.speechRecognition.onresult = (event) => {
                const transcript = event.results[0][0].transcript;
                this.chatInput.value = transcript;
                this.isListening = false;
                this.updateVoiceUI();
            };

            this.speechRecognition.onend = () => {
                this.isListening = false;
                this.updateVoiceUI();
            };

            this.speechRecognition.onerror = (event) => {
                console.error('Speech recognition error:', event.error);
                this.isListening = false;
                this.updateVoiceUI();
            };
        } else {
            // Speech recognition not available
            this.microphoneBtn.disabled = true;
            this.microphoneBtn.title = 'Speech recognition not supported in this browser';
        }

        // Event listeners
        this.sendBtn.addEventListener('click', () => this.sendMessage());
        this.chatInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        this.chatInput.addEventListener('input', () => this.autoResize());
        this.microphoneBtn.addEventListener('click', () => this.toggleMicrophone());
        this.voiceToggleBtn.addEventListener('click', () => this.toggleVoiceFeatures());
        this.clearChatBtn.addEventListener('click', () => this.clearChat());

        // Initial setup
        this.autoResize();
        this.checkConnection();
        this.createNewSession();
    }

    autoResize() {
        this.chatInput.style.height = 'auto';
        this.chatInput.style.height = (this.chatInput.scrollHeight) + 'px';
    }

    async checkConnection() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/health`);
            if (response.ok) {
                this.connectionStatus.textContent = 'Connected';
                this.connectionStatus.className = 'status-connected';
            } else {
                throw new Error('Health check failed');
            }
        } catch (error) {
            console.error('Connection check failed:', error);
            this.connectionStatus.textContent = 'Disconnected';
            this.connectionStatus.className = 'status-disconnected';
            // Try direct FCC connection as fallback
            try {
                const fccResponse = await fetch(`${this.fccBaseUrl}/`);
                if (fccResponse.ok) {
                    this.connectionStatus.textContent = 'FCC Direct';
                    this.connectionStatus.className = 'status-connected';
                }
            } catch (fccError) {
                // Keep as disconnected
            }
        }
    }

    async createNewSession() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/sessions`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });

            if (response.ok) {
                const data = await response.json();
                this.currentSessionId = data.id;
                this.expectedRevision = data.revision;
                this.addSystemMessage('New conversation started');
            } else {
                throw new Error('Failed to create session');
            }
        } catch (error) {
            console.error('Session creation error:', error);
            this.addSystemMessage('Error: Could not start conversation', 'error');
        }
    }

    async sendMessage() {
        const text = this.chatInput.value.trim();
        if (!text || this.isGenerating) return;

        // Add user message
        this.addMessage(text, 'user');
        this.chatInput.value = '';
        this.autoResize();

        // Disable UI during generation
        this.setGenerating(true);

        try {
            const response = await fetch(`${this.apiBaseUrl}/sessions/${this.currentSessionId}/send`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    text: text,
                    operation_id: this.generateOperationId(),
                    expected_revision: this.expectedRevision
                })
            });

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const result = await response.json();
            this.expectedRevision = result.revision || this.expectedRevision + 1;
            this.currentOperationId = result.operation_id;

            // Set up streaming response
            await this.handleStreamingResponse();

        } catch (error) {
            console.error('Send message error:', error);
            this.addMessage('Sorry, I encountered an error. Please try again.', 'assistant', true);
        } finally {
            this.setGenerating(false);
        }
    }

    async handleStreamingResponse() {
        // For now, we'll use polling approach since we saw the SSE endpoint works
        // In a production app, we'd use EventSource for true streaming
        this.showLoading(true);

        let lastKnownRevision = this.expectedRevision - 1;
        const startTime = Date.now();
        const timeout = 30000; // 30 second timeout

        while (Date.now() - startTime < timeout) {
            try {
                const response = await fetch(
                    `${this.apiBaseUrl}/sessions/${this.currentSessionId}?revision=${lastKnownRevision}`
                );

                if (response.ok) {
                    const data = await response.json();

                    if data.turns && data.turns.length > 0) {
                        const latestTurn = data.turns[data.turns.length - 1];
                        if (latestTurn.operation_id === this.currentOperationId) {
                            // Found our operation's response
                            if (latestTurn.generation && latestTurn.generation.status === 'completed') {
                                const assistantText = latestTurn.generation.segments
                                    .filter(s => s.kind === 'text')
                                    .map(s => s.text)
                                    .join('');

                                this.addMessage(assistantText, 'assistant');

                                // Speak if voice enabled
                                if (this.voiceEnabled && this.synthesis) {
                                    this.speakText(assistantText);
                                }

                                this.showLoading(false);
                                return;
                            }
                        }
                    }

                    // If we have turns but not our operation yet, wait a bit
                    await new Promise(resolve => setTimeout(resolve, 500));
                } else {
                    await new Promise(resolve => setTimeout(resolve, 1000));
                }
            } catch (error) {
                console.error('Polling error:', error);
                await new Promise(resolve => setTimeout(resolve, 1000));
            }
        }

        // Timeout
        this.showLoading(false);
        this.addMessage('Response timed out. Please try again.', 'assistant', true);
    }

    addMessage(text, type, isError = false) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${type}`;

        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';

        if (isError) {
            contentDiv.style.color = var(--error-color);
        }

        // For safety, we'll escape HTML content
        contentDiv.textContent = text;
        messageDiv.appendChild(contentDiv);

        const metaDiv = document.createElement('div');
        metaDiv.className = 'message-meta';
        metaDiv.textContent = new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
        messageDiv.appendChild(metaDiv);

        this.chatMessages.appendChild(messageDiv);
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
    }

    addSystemMessage(text, type = 'system') {
        this.addMessage(`*${text}*`, type);
    }

    setGenerating(isGenerating) {
        this.isGenerating = isGenerating;
        this.sendBtn.disabled = isGenerating;
        this.chatInput.disabled = isGenerating;
        this.microphoneBtn.disabled = isGenerating;

        if (isGenerating) {
            this.showLoading(true);
        } else {
            this.showLoading(false);
        }
    }

    showLoading(show) {
        if (show) {
            this.loadingIndicator.classList.remove('hidden');
        } else {
            this.loadingIndicator.classList.add('hidden');
        }
    }

    toggleMicrophone() {
        if (!this.speechRecognition) return;

        if (this.isListening) {
            this.speechRecognition.stop();
            this.isListening = false;
        } else {
            this.speechRecognition.start();
            this.isListening = true;
        }

        this.updateVoiceUI();
    }

    updateVoiceUI() {
        if (this.isListening) {
            this.microphoneBtn.classList.add('active');
            this.voiceIndicator.classList.remove('hidden');
        } else {
            this.microphoneBtn.classList.remove('active');
            this.voiceIndicator.classList.add('hidden');
        }
    }

    toggleVoiceFeatures() {
        this.voiceEnabled = !this.voiceEnabled;
        this.voiceStatus.textContent = this.voiceEnabled ? 'On' : 'Off';
        this.voiceToggleBtn.style.backgroundColor = this.voiceEnabled
            ? 'var(--success-color)'
            : 'var(--bg-tertiary)';
        this.voiceToggleBtn.style.color = this.voiceEnabled
            ? 'var(--bg-primary)'
            : 'var(--text-secondary)';
    }

    speakText(text) {
        if (!this.synthesis || !this.voiceEnabled) return;

        // Cancel any ongoing speech
        this.synthesis.cancel();

        const utterance = new SpeechSynthesisUtterance(text);
        utterance.rate = 0.9;
        utterance.pitch = 1.0;
        utterance.volume = 0.8;

        this.synthesis.speak(utterance);
    }

    clearChat() {
        if (confirm('Are you sure you want to clear the conversation?')) {
            this.chatMessages.innerHTML = '';
            this.createNewSession();
        }
    }

    generateOperationId() {
        return Math.random().toString(36).substring(2, 15) +
               Math.random().toString(36).substring(2, 15);
    }
}

// Initialize the app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.jarvisApp = new JarvisApp();
});