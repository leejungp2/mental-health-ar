# Mental Health Chatbot - Baseline System

직장인 스트레스 상담을 위한 AI 챗봇 (Single-Agent Baseline)

---

## 📌 프로젝트 개요

직장인의 직장 내 스트레스와 부정적 감정 완화를 돕는 AI 심리 상담 챗봇의 **Baseline 버전**입니다.

### 브랜치 구조

- **`pilot` / `master`**: Multi-agent 시스템 (Attribution Reframing 치료 기법)
- **`baseline`** (현재): Single-agent 시스템 (실험 비교용 기준선)

---

## 🎯 Baseline Chatbot 특징

### 아키텍처
```
User Input → Single GPT-4.1 Agent → Response
```

- **Single-agent**: GPT-4.1 모델 1개만 사용
- **Direct conversation**: 복잡한 workflow 없이 직접 LLM 호출
- **Simple state**: 메시지 히스토리만 저장

### 제거된 기능 (Multi-agent 대비)
- ❌ LangGraph workflow (ANALYZER → PLANNER → RESPONDER)
- ❌ Attribution analysis (locus, controllability, stability scoring)
- ❌ Therapy mapping (6가지 AR 시나리오)
- ❌ 복잡한 상태 관리 (ConversationState)

### 유지된 기능
- ✅ MI Style (OARS) 공감 상담
- ✅ 대화 히스토리 관리
- ✅ 대화 종료 요약
- ✅ WebSocket 실시간 통신

---

## 🚀 실행 방법

### 1. 환경 설정

**Python 환경 (pilot과 동일):**
```bash
# Python 3.11+ with conda environment
conda activate atbot4

# 의존성 설치
pip install -r requirements.txt
```

**환경 변수 (`.env`):**
```env
OPENAI_API_KEY=your_openai_api_key
```

### 2. 서버 실행

```bash
# baseline 브랜치 실행
python -m backend.baseline_main
```

또는

```bash
# uvicorn 직접 실행
python -m uvicorn backend.baseline_main:app --reload --host 0.0.0.0 --port 8001
```

### 3. 접속

브라우저: `http://localhost:8001`

---

## 🔬 Multi-Agent vs Baseline 비교

| 항목 | Multi-Agent (pilot) | Baseline (현재) |
|------|---------------------|-----------------|
| **아키텍처** | LangGraph 3-node | 직접 LLM 호출 |
| **에이전트** | 3개 (분석+계획+응답) | 1개 |
| **LLM 호출** | 3회+ / 응답 | 1회 / 응답 |
| **프롬프트** | 5+ specialized | 1개 (SYSTEM) |
| **상태 관리** | ConversationState | 메시지 리스트 |
| **Attribution** | ✅ 명시적 scoring | ❌ 없음 |
| **치료 기법** | ✅ AR 6가지 | ❌ 일반 상담 |
| **응답 시간** | ~6-10초 | ~2-3초 |

---

## 🛠️ WebSocket API

**Frontend → Backend:**
```javascript
// 초기화
{type: 'init'}

// 사용자 메시지
{message: '직장에서 스트레스가 심해요'}

// 종료 요청
{type: 'exit_request'}

// 계속 대화
{type: 'continue_request'}
```

**Backend → Frontend:**
```javascript
// 봇 메시지
{
  type: 'bot_message',
  content: '응답 내용',
  session_id: 'user_123',
  therapy_turn_count: 3
}

// 처리 중
{type: 'processing'}
```

## 📁 Project Structure

```
mental-health-llm/
├── backend/
│   ├── baseline_main.py          # FastAPI WebSocket server (baseline)
│   ├── llm/
│   │   └── baseline_agent.py     # Single GPT-4.1 agent
│   └── memory/
│       └── simple_store.py       # Simple session storage
├── prompts/
│   └── baseline_prompts.py       # System prompt, risk assessment, summary
└── frontend/
    ├── static/
    │   ├── css/
    │   └── js/
    └── templates/
        └── index.html            # Chat interface
```

**Key Files:**
- [baseline_main.py](backend/baseline_main.py): Main server with WebSocket endpoints
- [baseline_agent.py](backend/llm/baseline_agent.py): Single GPT-4.1 agent wrapper
- [simple_store.py](backend/memory/simple_store.py): Message history storage
- [baseline_prompts.py](prompts/baseline_prompts.py): SYSTEM_PROMPT, RISK_ASSESSMENT, CONVERSATION_SUMMARY

---

## 📊 실험 설계

### A/B Testing Setup

**동일한 환경에서 실행:**
```bash
# 환경 활성화 (두 브랜치 공통)
conda activate atbot4
```

**Control Group (Baseline):**
```bash
git checkout baseline
python backend/baseline_main.py
```

**Treatment Group (Multi-Agent):**
```bash
git checkout pilot
python backend/main.py
```

### 측정 지표
- 응답 시간 (response latency)
- 대화 만족도 (user satisfaction)
- 치료 기법 적용 빈도 (therapy technique usage)
- 상담 효과성 (therapeutic effectiveness)

---

## 🔧 Configuration

### Python Environment (pilot과 동일)
- **Python**: 3.11+
- **Conda Environment**: `atbot4`
- **Dependencies**: requirements.txt (fastapi, uvicorn, langgraph, litellm, pyyaml, typing-extensions, python-dotenv)

### Model Settings
- **Model**: `gpt-4.1`
- **Temperature**: `0.7`
- **Max tokens**: `800`

### Session Management
- **메모리**: In-memory dictionary (no persistence)
- **세션 ID**: WebSocket connection 기반 자동 생성
- **히스토리**: 전체 대화 유지 (제한 없음)

---

## 📝 Logging

로그 파일: `logs/atbot_YYYY-MM-DD.log`

**로그 포맷:**
```json
{
  "timestamp": "2025-10-30T14:23:45.123Z",
  "session_id": "user_123",
  "turn_count": 3,
  "user_message": "직장에서 스트레스가...",
  "bot_response": "많이 힘드시겠어요...",
  "response_time_ms": 2341
}
```

**Multi-agent 브랜치와의 차이:**
- ❌ Attribution scores (locus, controllability, stability)
- ❌ Therapy mapping (technique selection)
- ❌ Workflow stages (ANALYZER → PLANNER → RESPONDER)
- ✅ Simple request-response logging만 포함

---

## 🐛 Troubleshooting

### 서버가 시작되지 않는 경우
```bash
# Conda 환경 확인
conda activate atbot4
python --version  # Python 3.11+ 확인

# 의존성 재설치
pip install -r requirements.txt

# 환경 변수 확인
cat .env  # OPENAI_API_KEY 확인
```

### WebSocket 연결 실패
- 브라우저 콘솔에서 에러 확인: `F12` → Console
- 포트 충돌 확인: `lsof -i :8001`

### 응답이 느린 경우
- OpenAI API 상태 확인: https://status.openai.com
- max_tokens 조정 (baseline_agent.py)
- 네트워크 연결 확인

---

## 📚 Multi-Agent 브랜치 비교

Baseline 시스템의 목적은 Multi-agent 시스템과의 성능 비교입니다.

**Multi-agent 시스템을 사용하려면:**
```bash
git checkout pilot  # or master
python backend/main.py
```

**Multi-agent 시스템 특징:**
- LangGraph 기반 3-node workflow
- Attribution Reframing 치료 기법 명시적 적용
- ANALYZER → PLANNER → RESPONDER 순차 처리
- 상세한 로깅 (attribution scores, therapy mapping)

자세한 내용은 `pilot` 브랜치의 README를 참고하세요.

---

## 📄 License

MIT License

## 📖 Citation

```bibtex
@software{mental_health_chatbot_baseline,
  title={Mental Health Chatbot - Baseline System},
  author={HCC Lab},
  year={2025},
  description={Single-agent baseline system for workplace mental health counseling}
}
```

