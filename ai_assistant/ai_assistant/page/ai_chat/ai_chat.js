// ai_chat.js - Fully Fixed Version
/* ============================================ */

frappe.pages['ai-chat'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'AI Assistant',
        single_column: true
    });

    // ============================================
    // GET USER INFO SAFELY
    // ============================================
    function getUserInfo() {
        try {
            const user = frappe.session.user || 'Guest';
            const userInitial = user.charAt(0).toUpperCase();
            
            let roles = ['User'];
            try {
                if (frappe.session && frappe.session.user_info) {
                    if (frappe.session.user_info.roles) {
                        roles = frappe.session.user_info.roles;
                    }
                }
                if (frappe.boot && frappe.boot.user && frappe.boot.user.roles) {
                    roles = frappe.boot.user.roles.map(r => r.role || r);
                }
            } catch (e) {
                console.warn('Could not get roles:', e);
            }
            
            return {
                user: user,
                initial: userInitial,
                role: roles[0] || 'User'
            };
        } catch (e) {
            console.warn('Error getting user info:', e);
            return {
                user: 'User',
                initial: 'U',
                role: 'User'
            };
        }
    }

    const userInfo = getUserInfo();

    // ============================================
    // HTML TEMPLATE
    // ============================================
    const chatHTML = `
        <div class="ai-assistant-wrapper">
            <!-- Sidebar -->
            <aside class="ai-sidebar" id="aiSidebar">
                <div class="sidebar-header">
                    <div class="logo-container">
                        <span class="logo-icon">🧠</span>
                        <span class="logo-text">AI Assistant</span>
                        <span class="logo-badge">v2.0</span>
                    </div>
                    <button class="sidebar-toggle" id="sidebarToggle">☰</button>
                </div>
                
                <nav class="sidebar-nav">
                    <div class="nav-section">
                        <div class="nav-section-title">Recent Chats</div>
                        <div class="chat-list" id="chatHistoryList">
                            <div class="chat-item active">
                                <span class="chat-icon">💬</span>
                                <span class="chat-title">New Conversation</span>
                                <span class="chat-time">Now</span>
                            </div>
                        </div>
                    </div>
                    
                    <div class="nav-section">
                        <div class="nav-section-title">Quick Actions</div>
                        <button class="quick-action-btn" data-prompt="Create a new DocType">
                            <span>📋</span> New DocType
                        </button>
                        <button class="quick-action-btn" data-prompt="Create a new record">
                            <span>📄</span> New Record
                        </button>
                        <button class="quick-action-btn" data-prompt="Generate a sales report">
                            <span>📊</span> Generate Report
                        </button>
                        <button class="quick-action-btn" data-prompt="Show me all customers">
                            <span>👥</span> View Customers
                        </button>
                    </div>
                </nav>
                
                <div class="sidebar-footer">
                    <div class="user-info">
                        <div class="user-avatar">${userInfo.initial}</div>
                        <div class="user-details">
                            <div class="user-name">${userInfo.user}</div>
                            <div class="user-role">${userInfo.role}</div>
                        </div>
                    </div>
                    <button class="settings-btn" id="settingsBtn" title="Settings">⚙️</button>
                </div>
            </aside>

            <!-- Main Chat Area -->
            <main class="ai-main">
                <!-- Header -->
                <header class="chat-header">
                    <div class="header-left">
                        <h1 class="chat-title">
                            <span class="status-dot online"></span>
                            AI Assistant
                            <span class="subtitle">• Groq Llama 3.3</span>
                        </h1>
                    </div>
                    <div class="header-right">
                        <button class="header-btn" id="clearChatBtn" title="Clear Conversation">🗑️</button>
                        <button class="header-btn" id="exportChatBtn" title="Export Chat">📥</button>
                    </div>
                </header>

                <!-- Chat Window -->
                <div class="chat-window-container" id="chatWindowContainer">
                    <div class="chat-window" id="chatWindow">
                        <!-- Empty State -->
                        <div class="empty-state" id="emptyState">
                            <div class="empty-icon">🤖</div>
                            <div class="empty-title">How can I help you today?</div>
                            <div class="empty-subtitle">
                                I can create DocTypes, manage records, generate reports, 
                                and handle any Frappe/ERPNext task you need.
                            </div>
                            <div class="empty-actions">
                                <button class="empty-action-btn" data-prompt="Create a new DocType">📋 New DocType</button>
                                <button class="empty-action-btn" data-prompt="Show all customers">👥 View Customers</button>
                                <button class="empty-action-btn" data-prompt="Generate sales report">📊 Sales Report</button>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Input Area -->
                <div class="chat-input-area">
                    <div class="input-container">
                        <textarea 
                            id="chat-input" 
                            placeholder="Ask me anything about Frappe/ERPNext..." 
                            rows="1"
                        ></textarea>
                        <div class="input-actions">
                            <button class="input-btn mic-btn" id="micBtn" title="Voice Input">🎤</button>
                            <button class="input-btn send-btn" id="sendBtn" title="Send Message">➤</button>
                        </div>
                    </div>
                </div>
            </main>
        </div>
    `;

    // ============================================
    // SAFELY SET HTML CONTENT
    // ============================================
    try {
        // Get the page body element
        const pageBody = page.body;
        
        // If pageBody is a jQuery object, use .html()
        if (pageBody && typeof pageBody.html === 'function') {
            pageBody.html(chatHTML);
        } else if (pageBody) {
            // Fallback: set innerHTML
            pageBody.innerHTML = chatHTML;
        } else {
            // Ultimate fallback: use wrapper
            wrapper.innerHTML = chatHTML;
        }
    } catch (e) {
        console.error('Error setting HTML:', e);
        // Fallback to wrapper
        wrapper.innerHTML = chatHTML;
    }

    // ============================================
    // STATE MANAGEMENT
    // ============================================
    let conversationHistory = [];
    let pendingAction = null;
    let pendingParams = null;
    let isProcessing = false;

    // ============================================
    // DOM REFS (with safety checks)
    // ============================================
    const chatWindow = document.getElementById('chatWindow');
    const chatContainer = document.getElementById('chatWindowContainer');
    const emptyState = document.getElementById('emptyState');
    const chatInput = document.getElementById('chat-input');
    const sendBtn = document.getElementById('sendBtn');
    const micBtn = document.getElementById('micBtn');
    const clearBtn = document.getElementById('clearChatBtn');
    const exportBtn = document.getElementById('exportChatBtn');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('aiSidebar');

    // ============================================
    // CORE FUNCTIONS
    // ============================================

    // Scroll to bottom of chat
    function scrollToBottom() {
        if (chatContainer) {
            chatContainer.scrollTop = chatContainer.scrollHeight;
        }
    }

    // Hide empty state
    function hideEmptyState() {
        if (emptyState) {
            emptyState.style.display = 'none';
        }
    }

    // Add message to chat
    function addMessage(content, isUser, timestamp = null) {
        if (!chatWindow) {
            console.error('Chat window not found');
            return;
        }
        
        hideEmptyState();
        
        const contentStr = typeof content === 'string' ? content : String(content || '');
        
        const row = document.createElement('div');
        row.className = `message-row ${isUser ? 'user' : 'bot'}`;
        
        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = isUser ? userInfo.initial : '🤖';
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.innerHTML = contentStr;
        
        const time = document.createElement('div');
        time.className = 'message-timestamp';
        time.textContent = timestamp || new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        contentDiv.appendChild(time);
        
        row.appendChild(avatar);
        row.appendChild(contentDiv);
        
        chatWindow.appendChild(row);
        scrollToBottom();
        
        return row;
    }

    // Show typing indicator
    function showTyping() {
        if (!chatWindow) return;
        
        hideEmptyState();
        
        const existing = document.getElementById('typingIndicator');
        if (existing) existing.remove();
        
        const typingRow = document.createElement('div');
        typingRow.className = 'message-row bot';
        typingRow.id = 'typingIndicator';
        
        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = '🤖';
        
        const content = document.createElement('div');
        content.className = 'typing-indicator';
        
        const dots = document.createElement('div');
        dots.className = 'typing-dots';
        for (let i = 0; i < 3; i++) {
            const dot = document.createElement('span');
            dots.appendChild(dot);
        }
        
        content.appendChild(dots);
        typingRow.appendChild(avatar);
        typingRow.appendChild(content);
        
        chatWindow.appendChild(typingRow);
        scrollToBottom();
    }

    // Hide typing indicator
    function hideTyping() {
        const typing = document.getElementById('typingIndicator');
        if (typing) {
            typing.remove();
        }
    }

    // Speak response
    function speak(text) {
        try {
            if (!window.speechSynthesis) return;
            const plainText = text ? text.replace(/<[^>]*>/g, '') : '';
            if (!plainText) return;
            
            const utterance = new SpeechSynthesisUtterance(plainText);
            utterance.rate = 1;
            utterance.pitch = 1;
            utterance.volume = 0.8;
            window.speechSynthesis.cancel();
            window.speechSynthesis.speak(utterance);
        } catch (e) {
            console.warn('Speech synthesis error:', e);
        }
    }

    // Show toast notification
    function showToast(message, type = 'info') {
        try {
            if (frappe && frappe.show_alert) {
                const indicator = type === 'error' ? 'red' : type === 'success' ? 'green' : 'blue';
                frappe.show_alert({
                    message: message,
                    indicator: indicator
                });
                return;
            }
            
            // Fallback alert
            alert(message);
        } catch (e) {
            console.warn('Toast error:', e);
        }
    }

    // ============================================
    // SEND MESSAGE
    // ============================================
    function sendMessage() {
        if (!chatInput) return;
        
        const query = chatInput.value.trim();
        if (!query || isProcessing) return;
        
        addMessage(frappe.utils.escape_html(query), true);
        chatInput.value = '';
        chatInput.style.height = 'auto';
        
        showTyping();
        isProcessing = true;
        
        conversationHistory.push({ role: 'user', content: query });
        
        frappe.call({
            method: 'ai_assistant.api.ask',
            args: {
                query: query,
                history: JSON.stringify(conversationHistory.slice(0, -1)),
                pending_action: pendingAction,
                pending_params: pendingParams
            },
            callback: function(response) {
                isProcessing = false;
                hideTyping();
                
                if (response && response.message) {
                    renderResponse(response.message);
                } else {
                    addMessage('❌ No response received.', false);
                    speak('No response received.');
                }
            },
            error: function(err) {
                isProcessing = false;
                hideTyping();
                const errorMsg = '❌ Something went wrong. Please try again.';
                addMessage(errorMsg, false);
                speak('Something went wrong. Please try again.');
                console.error('API Error:', err);
                showToast('Error connecting to AI service', 'error');
            }
        });
    }

    // ============================================
    // RENDER RESPONSE
    // ============================================
    function renderResponse(data) {
        try {
            if (!data) {
                addMessage('❌ No response data.', false);
                return;
            }

            if (data.error) {
                addMessage(`❌ ${data.error}`, false);
                speak(data.error);
                pendingAction = null;
                pendingParams = null;
                return;
            }

            if (data.status === 'clarify' || data.status === 'confirm') {
                const question = data.question || 'Please provide more information.';
                addMessage(question, false);
                speak(question);
                conversationHistory.push({ role: 'assistant', content: question });
                pendingAction = data.pending_action || data.pending_intent || null;
                pendingParams = data.pending_params || null;
                return;
            }

            if (data.created) {
                const link = data.link || '#';
                const message = `✅ ${data.message || 'Created successfully'}<br><a href="${link}" target="_blank">🔗 Open it →</a>`;
                addMessage(message, false);
                speak(data.message || 'Created successfully');
                resetConversation();
                return;
            }

            if (data.deleted) {
                addMessage(`🗑️ ${data.message || 'Deleted successfully'}`, false);
                speak(data.message || 'Deleted successfully');
                resetConversation();
                return;
            }

            if (data.updated) {
                const link = data.link || '#';
                const message = `✅ ${data.message || 'Updated successfully'}<br><a href="${link}" target="_blank">🔗 View →</a>`;
                addMessage(message, false);
                speak(data.message || 'Updated successfully');
                resetConversation();
                return;
            }

            if (data.query_result || data.data) {
                const items = data.data || [];
                let listHTML = '';
                
                if (items.length === 0) {
                    listHTML = '<i>No records found.</i>';
                } else {
                    listHTML = `<ul>${items.slice(0, 10).map(item => {
                        const values = Object.values(item).filter(v => v !== undefined && v !== null);
                        return `<li>${values.join(' • ')}</li>`;
                    }).join('')}</ul>`;
                    if (items.length > 10) {
                        listHTML += `<i>Showing first 10 of ${items.length} records</i>`;
                    }
                }
                
                const count = data.count || items.length;
                const message = `<b>📊 ${data.message || 'Results'}</b> (${count} found)${listHTML}`;
                addMessage(message, false);
                speak(`Found ${count} records.`);
                return;
            }

            if (data.report) {
                const reportData = JSON.stringify(data.data, null, 2);
                const message = `<b>📊 ${data.report}</b><pre>${reportData}</pre>`;
                addMessage(message, false);
                speak(`Generated ${data.report}`);
                return;
            }

            if (data.message) {
                addMessage(`✅ ${data.message}`, false);
                speak(data.message);
                return;
            }

            addMessage('✅ Done.', false);
            
        } catch (e) {
            console.error('Error rendering response:', e);
            addMessage('❌ Error displaying response.', false);
        }
    }

    // ============================================
    // CONVERSATION MANAGEMENT
    // ============================================
    function resetConversation() {
        conversationHistory = [];
        pendingAction = null;
        pendingParams = null;
    }

    function clearChat() {
        if (!chatWindow) return;
        
        if (chatWindow.children.length === 0) return;
        
        if (confirm('Are you sure you want to clear this conversation?')) {
            const messages = chatWindow.querySelectorAll('.message-row');
            messages.forEach(msg => msg.remove());
            
            if (emptyState) {
                emptyState.style.display = 'flex';
            }
            
            resetConversation();
            showToast('Conversation cleared', 'success');
        }
    }

    function exportChat() {
        if (!chatWindow) return;
        
        const messages = chatWindow.querySelectorAll('.message-row');
        if (messages.length === 0) {
            showToast('No messages to export', 'error');
            return;
        }
        
        let exportText = 'AI Assistant Chat Export\n';
        exportText += `Date: ${new Date().toLocaleString()}\n`;
        exportText += '='.repeat(50) + '\n\n';
        
        messages.forEach(msg => {
            const isUser = msg.classList.contains('user');
            const content = msg.querySelector('.message-content');
            const text = content ? content.textContent.trim() : '';
            const label = isUser ? '🧑 User' : '🤖 AI';
            exportText += `${label}: ${text}\n\n`;
        });
        
        try {
            const blob = new Blob([exportText], { type: 'text/plain' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `ai-chat-${new Date().toISOString().slice(0,10)}.txt`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
            showToast('Chat exported successfully', 'success');
        } catch (e) {
            showToast('Error exporting chat', 'error');
        }
    }

    // ============================================
    // VOICE INPUT
    // ============================================
    function setupVoiceInput() {
        if (!micBtn) return;
        
        try {
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            
            if (!SpeechRecognition) {
                micBtn.style.opacity = '0.4';
                micBtn.title = 'Voice input not supported';
                micBtn.onclick = () => showToast('Voice input not supported in this browser', 'error');
                return;
            }
            
            if (location.protocol !== 'https:' && location.hostname !== 'localhost' && location.hostname !== '127.0.0.1') {
                micBtn.style.opacity = '0.4';
                micBtn.title = 'Voice requires HTTPS';
                micBtn.onclick = () => showToast('Voice input requires HTTPS connection', 'error');
                return;
            }
            
            const recognition = new SpeechRecognition();
            recognition.lang = 'en-US';
            recognition.continuous = false;
            recognition.interimResults = false;
            recognition.maxAlternatives = 1;
            
            let isListening = false;
            
            micBtn.onclick = function() {
                if (isListening) {
                    recognition.stop();
                    return;
                }
                
                isListening = true;
                this.classList.add('listening');
                this.textContent = '🔴';
                showToast('Listening... Speak now', 'info');
                
                try {
                    recognition.start();
                } catch (e) {
                    isListening = false;
                    this.classList.remove('listening');
                    this.textContent = '🎤';
                    showToast('Error starting voice input', 'error');
                }
            };
            
            recognition.onresult = function(event) {
                if (event.results && event.results[0] && event.results[0][0]) {
                    const transcript = event.results[0][0].transcript;
                    if (chatInput) {
                        chatInput.value = transcript;
                        chatInput.dispatchEvent(new Event('input'));
                        sendMessage();
                    }
                }
            };
            
            recognition.onerror = function(event) {
                isListening = false;
                if (micBtn) {
                    micBtn.classList.remove('listening');
                    micBtn.textContent = '🎤';
                }
                
                if (event.error === 'not-allowed') {
                    showToast('Microphone access denied', 'error');
                } else if (event.error !== 'no-speech') {
                    showToast(`Voice error: ${event.error}`, 'error');
                }
            };
            
            recognition.onend = function() {
                isListening = false;
                if (micBtn) {
                    micBtn.classList.remove('listening');
                    micBtn.textContent = '🎤';
                }
            };
            
        } catch (e) {
            console.warn('Voice setup error:', e);
            micBtn.style.opacity = '0.4';
            micBtn.title = 'Voice not available';
        }
    }

    // ============================================
    // AUTO-RESIZE TEXTAREA
    // ============================================
    function autoResize() {
        if (chatInput) {
            chatInput.style.height = 'auto';
            chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + 'px';
        }
    }

    // ============================================
    // QUICK ACTIONS
    // ============================================
    function setupQuickActions() {
        document.querySelectorAll('.quick-action-btn, .empty-action-btn').forEach(btn => {
            btn.onclick = function() {
                const prompt = this.dataset.prompt;
                if (prompt && chatInput) {
                    chatInput.value = prompt;
                    chatInput.dispatchEvent(new Event('input'));
                    sendMessage();
                }
            };
        });
    }

    // ============================================
    // KEYBOARD SHORTCUTS
    // ============================================
    document.addEventListener('keydown', function(e) {
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            e.preventDefault();
            sendMessage();
        }
        
        if (e.key === 'Escape' && document.activeElement === chatInput) {
            if (chatInput) {
                chatInput.value = '';
                chatInput.style.height = 'auto';
                chatInput.blur();
            }
        }
        
        if ((e.ctrlKey || e.metaKey) && e.key === '/') {
            e.preventDefault();
            if (chatInput) chatInput.focus();
        }
    });

    // ============================================
    // SIDEBAR TOGGLE (Mobile)
    // ============================================
    if (sidebarToggle && sidebar) {
        sidebarToggle.onclick = function() {
            sidebar.classList.toggle('open');
        };
    }

    document.addEventListener('click', function(e) {
        if (window.innerWidth <= 768) {
            if (sidebar && sidebarToggle && 
                !sidebar.contains(e.target) && 
                !sidebarToggle.contains(e.target)) {
                sidebar.classList.remove('open');
            }
        }
    });

    // ============================================
    // EVENT LISTENERS
    // ============================================
    if (sendBtn) {
        sendBtn.onclick = sendMessage;
    }
    
    if (chatInput) {
        chatInput.addEventListener('keydown', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });
        
        chatInput.addEventListener('input', autoResize);
        
        // Focus input after a short delay
        setTimeout(function() {
            chatInput.focus();
        }, 500);
    }
    
    if (clearBtn) {
        clearBtn.onclick = clearChat;
    }
    
    if (exportBtn) {
        exportBtn.onclick = exportChat;
    }

    // ============================================
    // SETUP
    // ============================================
    setupVoiceInput();
    setupQuickActions();

    // ============================================
    // HANDLE WINDOW RESIZE
    // ============================================
    let resizeTimer;
    window.addEventListener('resize', function() {
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(function() {
            if (window.innerWidth > 768 && sidebar) {
                sidebar.classList.remove('open');
            }
        }, 250);
    });

    console.log('AI Assistant loaded successfully!');
};