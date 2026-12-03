class MentalHealthChatbot {
    constructor() {
        this.userId = this.generateUserId();
        this.sessionId = null;
        this.websocket = null;
        this.messageQueue = [];
        this.isConnected = false;
        this.isSending = false; // 전송 중 플래그 추가
        this.totalTurns = 0; // 전체 대화 턴 수 추적
        this.shouldReconnect = true; // 종료 후 재연결 방지 플래그

        this.initializeElements();
        this.bindEvents();
        this.connectWebSocket();
        this.createExitButton();
    }
    
    generateUserId() {
        // 로컬 스토리지에서 기존 사용자 ID 확인
        let userId = localStorage.getItem('mental_health_user_id');
        if (!userId) {
            userId = 'user_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
            localStorage.setItem('mental_health_user_id', userId);
        }
        return userId;
    }
    
    initializeElements() {
        this.chatMessages = document.getElementById('chatMessages');
        this.messageInput = document.getElementById('messageInput');
        this.sendButton = document.getElementById('sendButton');
        this.typingIndicator = document.getElementById('typingIndicator');
        this.charCount = document.getElementById('charCount');
        this.turnCountElement = document.getElementById('turnCount');

        // 자동 높이 조절을 위한 textarea 설정
        this.messageInput.style.height = 'auto';
    }

    createExitButton() {
        this.exitBtn = document.createElement('button');
        this.exitBtn.id = 'exitButton';
        this.exitBtn.textContent = '대화 종료';
        this.exitBtn.style.display = 'block'; // 항상 표시
        this.exitBtn.onclick = () => this.sendExitRequest();
        document.body.appendChild(this.exitBtn);
        
        // 초기화 버튼 비활성화
        // this.resetBtn = document.createElement('button');
        // this.resetBtn.id = 'resetButton';
        // this.resetBtn.textContent = '초기화';
        // this.resetBtn.style.display = 'block'; // 항상 표시
        // this.resetBtn.onclick = () => this.sendResetRequest();
        // document.body.appendChild(this.resetBtn);
    }

    showExitButton() {
        if (this.exitBtn) this.exitBtn.style.display = 'block';
        // if (this.resetBtn) this.resetBtn.style.display = 'block';
    }

    hideExitButton() {
        if (this.exitBtn) this.exitBtn.style.display = 'none';
        // if (this.resetBtn) this.resetBtn.style.display = 'none';
    }

    sendExitRequest() {
        if (!this.websocket || this.websocket.readyState !== WebSocket.OPEN) return;
        this.websocket.send(JSON.stringify({ type: 'exit_request', timestamp: new Date().toISOString() }));
        this.showTypingIndicator();
    }

    sendResetRequest() {
        if (!this.websocket || this.websocket.readyState !== WebSocket.OPEN) return;

        // 채팅창 초기화
        this.chatMessages.innerHTML = '';

        // 백엔드에 초기화 요청
        this.websocket.send(JSON.stringify({ type: 'reset_request', timestamp: new Date().toISOString() }));
        this.showTypingIndicator();

        // 전체 대화 턴 수 초기화
        this.totalTurns = 0;
        this.updateTurnCount();
    }
    
    bindEvents() {
        // 전송 버튼 클릭
        this.sendButton.addEventListener('click', () => this.sendMessage());
        
        // 엔터키로 전송 (Shift+Enter는 줄바꿈)
        this.messageInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                e.stopPropagation();
                this.sendMessage();
                return false;
            }
        });
        
        // 텍스트 입력 시 문자 수 카운트 및 자동 높이 조절
        this.messageInput.addEventListener('input', (e) => {
            this.updateCharCount();
            this.autoResize(e.target);
            this.toggleSendButton();
        });
        
        // 페이지 언로드 시 WebSocket 정리
        window.addEventListener('beforeunload', () => {
            if (this.websocket) {
                this.websocket.close();
            }
        });
    }
    
    updateCharCount() {
        const count = this.messageInput.value.length;
        this.charCount.textContent = count;

        if (count > 500) {
            this.charCount.style.color = '#dc3545';
        } else if (count > 400) {
            this.charCount.style.color = '#ffc107';
        } else {
            this.charCount.style.color = '#6c757d';
        }
    }

    updateTurnCount() {
        if (this.turnCountElement) {
            this.turnCountElement.textContent = `${this.totalTurns} turn`;
        }
    }
    
    autoResize(textarea) {
        textarea.style.height = 'auto';
        textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
    }
    
    toggleSendButton() {
        const hasText = this.messageInput.value.trim().length > 0;
        const isUnderLimit = this.messageInput.value.length <= 500;
        this.sendButton.disabled = !hasText || !isUnderLimit || !this.isConnected;
    }
    
    // 입력 필드 완전 초기화 메서드
    clearInputField() {
        this.messageInput.value = '';
        this.messageInput.style.height = 'auto';
        
        // 강제 리렌더링을 위해 잠시 비활성화 후 재활성화
        this.messageInput.disabled = true;
        setTimeout(() => {
            this.messageInput.disabled = false;
            this.messageInput.focus();
            this.messageInput.setSelectionRange(0, 0);
        }, 10);
        
        this.updateCharCount();
        this.toggleSendButton();
    }
    
    connectWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/${this.userId}`;
        
        this.websocket = new WebSocket(wsUrl);
        
        this.websocket.onopen = (event) => {
            console.log('WebSocket 연결됨');
            this.isConnected = true;
            this.toggleSendButton();
            
            // 초기 인사 메시지 요청 및 타이핑 인디케이터 표시
            this.showTypingIndicator();
            this.websocket.send(JSON.stringify({ type: 'init' }));
            
            // 대기 중인 메시지가 있으면 전송
            while (this.messageQueue.length > 0) {
                const message = this.messageQueue.shift();
                this.websocket.send(JSON.stringify(message));
            }
        };
        
        this.websocket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleWebSocketMessage(data);
        };
        
        this.websocket.onclose = (event) => {
            console.log('WebSocket 연결 종료:', event.code, event.reason);
            this.isConnected = false;
            this.toggleSendButton();
            
            // 재연결 시도 (5초 후) - 사용자가 종료한 경우에는 재연결하지 않음
            if (this.shouldReconnect) {
                setTimeout(() => {
                    console.log('WebSocket 재연결 시도...');
                    this.connectWebSocket();
                }, 5000);
            }
        };
        
        this.websocket.onerror = (error) => {
            console.error('WebSocket 오류:', error);
            this.isConnected = false;
            this.toggleSendButton();
        };
    }
    
    handleWebSocketMessage(data) {
        switch (data.type) {
            case 'bot_message':
                this.hideTypingIndicator();
                this.addMessage(data.content, 'bot');
                this.sessionId = data.session_id;
                this.isSending = false;

                // 세션 종료 처리
                if (data.session_closed) {
                    this.shouldReconnect = false;
                    this.isConnected = false;
                    this.hideExitButton(); // 세션 종료 시에만 버튼 숨김
                    this.messageInput.disabled = true;
                    this.sendButton.disabled = true;
                    try { this.websocket && this.websocket.close(); } catch (e) {}
                    break;
                }

                // 전체 대화 턴 수 추적
                if (typeof data.total_turns === 'number') {
                    this.totalTurns = data.total_turns;
                    this.updateTurnCount();
                }
                break;
                
            case 'processing':
                this.showTypingIndicator();
                break;
                
            case 'error':
                this.hideTypingIndicator();
                this.addMessage(data.content, 'bot', true);
                // 에러 시에도 전송 플래그 해제
                this.isSending = false;
                break;
                
            default:
                console.log('알 수 없는 메시지 타입:', data.type);
        }
    }
    
    sendMessage() {
        console.log('sendMessage 호출됨'); // 디버그 로그 추가
        
        // 이미 전송 중이면 중복 방지
        if (this.isSending) {
            console.log('이미 전송 중입니다. 중복 전송 방지.');
            return;
        }
        
        const message = this.messageInput.value.trim();
        
        if (!message || message.length > 500) {
            return;
        }
        
        if (!this.isConnected) {
            this.addMessage('연결이 끊어졌습니다. 재연결을 시도하고 있습니다...', 'bot', true);
            return;
        }
        
        // 전송 중 플래그 설정
        this.isSending = true;
        
        console.log('사용자 메시지 화면에 추가:', message); // 디버그 로그 추가
        // 사용자 메시지를 화면에 즉시 표시
        this.addMessage(message, 'user');
        
        // WebSocket으로 메시지 전송
        const messageData = {
            message: message,
            timestamp: new Date().toISOString()
        };
        
        if (this.websocket.readyState === WebSocket.OPEN) {
            this.websocket.send(JSON.stringify(messageData));
        } else {
            // 연결이 안 되어 있으면 큐에 저장
            this.messageQueue.push(messageData);
        }
        
        // 입력 필드 완전 초기화 (새로운 메서드 사용)
        this.clearInputField();
        
        // 타이핑 인디케이터 표시
        this.showTypingIndicator();
        
        // 전송 완료 후 플래그 해제 (약간의 딜레이 후)
        setTimeout(() => {
            this.isSending = false;
        }, 500);
    }
    
    addMessage(content, sender, isError = false) {
        console.log(`addMessage 호출: sender=${sender}, content=${content.substring(0, 50)}...`); // 디버그 로그 추가
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}`;
        
        const messageContent = document.createElement('div');
        messageContent.className = 'message-content';
        
        if (isError) {
            messageContent.style.background = '#fee';
            messageContent.style.borderColor = '#f5c6cb';
            messageContent.style.color = '#721c24';
        }
        
        // 버튼이 있는 메시지인지 확인
        if (sender === 'bot' && content.includes('<BUTTONS>')) {
            this.addBotMessageWithButtons(messageContent, content);
        } else {
            // 줄바꿈 보존
            messageContent.style.whiteSpace = 'pre-wrap';
            messageContent.textContent = content;
        }
        
        const messageTime = document.createElement('div');
        messageTime.className = 'message-time';
        messageTime.textContent = new Date().toLocaleTimeString('ko-KR', {
            hour: '2-digit',
            minute: '2-digit'
        });
        
        messageContent.appendChild(messageTime);
        messageDiv.appendChild(messageContent);
        
        this.chatMessages.appendChild(messageDiv);
        this.scrollToBottom();
    }
    
    addBotMessageWithButtons(messageContent, content) {
        // 버튼 마크업 분리
        const parts = content.split('<BUTTONS>');
        const textPart = parts[0].trim();
        
        // 텍스트 부분 추가
        const textNode = document.createElement('div');
        textNode.textContent = textPart;
        messageContent.appendChild(textNode);
        
        if (parts.length > 1) {
            const buttonPart = parts[1].split('</BUTTONS>')[0].trim();
            const buttons = buttonPart.split('|');
            
            // 버튼 컨테이너 생성
            const buttonContainer = document.createElement('div');
            buttonContainer.className = 'button-container';
            
            buttons.forEach(buttonText => {
                const button = document.createElement('button');
                button.className = 'choice-button';
                button.textContent = buttonText.trim();
                button.onclick = () => this.handleButtonClick(buttonText.trim(), buttonContainer);
                buttonContainer.appendChild(button);
            });
            
            messageContent.appendChild(buttonContainer);
        }
    }
    
    handleButtonClick(buttonText, buttonContainer) {
        // 버튼 클릭 후 비활성화
        const buttons = buttonContainer.querySelectorAll('.choice-button');
        buttons.forEach(btn => {
            btn.disabled = true;
            if (btn.textContent === buttonText) {
                btn.classList.add('selected');
            } else {
                btn.classList.add('unselected');
            }
        });
        
        // 사용자 메시지로 선택 사항 전송
        this.sendButtonResponse(buttonText);
    }
    
    sendButtonResponse(buttonText) {
        // 사용자 메시지로 표시
        this.addMessage(buttonText, 'user');
        
        // WebSocket으로 전송
        const messageData = {
            message: buttonText,
            timestamp: new Date().toISOString(),
            type: 'button_response'  // 버튼 응답임을 표시
        };
        
        if (this.websocket.readyState === WebSocket.OPEN) {
            this.websocket.send(JSON.stringify(messageData));
        } else {
            this.messageQueue.push(messageData);
        }
        
        // 타이핑 인디케이터 표시
        this.showTypingIndicator();
    }
    
    showTypingIndicator(customText = '') {
        this.typingIndicator.style.display = 'flex';
        const typingText = this.typingIndicator.querySelector('.typing-text');
        const typingDots = this.typingIndicator.querySelector('.typing-dots');
        
        if (customText && customText.trim() !== '') {
            // 텍스트가 있을 때
            typingText.textContent = customText;
            typingText.style.display = 'inline';
            typingDots.style.marginRight = '8px';
        } else {
            // 점만 표시할 때 (텍스트 없음)
            typingText.textContent = '';
            typingText.style.display = 'none';
            typingDots.style.marginRight = '0';
        }
        this.scrollToBottom();
    }
    
    hideTypingIndicator() {
        this.typingIndicator.style.display = 'none';
    }
    
    scrollToBottom() {
        setTimeout(() => {
            this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
        }, 100);
    }
    
    getMessageCount() {
        return this.chatMessages.querySelectorAll('.message.bot').length;
    }
    
    // 유틸리티 메소드들
    async fetchSessionHistory() {
        if (!this.sessionId) return;
        
        try {
            const response = await fetch(`/api/session/${this.sessionId}/history?user_id=${this.userId}`);
            const data = await response.json();
            return data.history || [];
        } catch (error) {
            console.error('세션 히스토리 조회 오류:', error);
            return [];
        }
    }
    
    async fetchUserInsights() {
        try {
            const response = await fetch(`/api/user/${this.userId}/insights`);
            const insights = await response.json();
            return insights;
        } catch (error) {
            console.error('사용자 인사이트 조회 오류:', error);
            return null;
        }
    }
}

// 페이지 로드 시 챗봇 초기화
document.addEventListener('DOMContentLoaded', () => {
    window.chatbot = new MentalHealthChatbot();
    
    // 개발자 도구용 헬퍼 함수들
    window.chatbotHelpers = {
        getInsights: () => window.chatbot.fetchUserInsights(),
        getHistory: () => window.chatbot.fetchSessionHistory(),
        clearStorage: () => {
            localStorage.removeItem('mental_health_user_id');
            location.reload();
        }
    };
    
    console.log('멘탈 헬스 챗봇이 준비되었습니다.');
    console.log('개발자 도구에서 window.chatbotHelpers를 사용해 추가 기능을 이용할 수 있습니다.');
});
