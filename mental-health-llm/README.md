# Mental Health Chatbot: Attribution Reframing Therapy System

A conversational AI system implementing Attribution Reframing (AR) therapy techniques for mental health support. The system analyzes users' attribution patterns and applies appropriate therapeutic interventions through a multi-agent pipeline with meta-level feedback.

## System Architecture

```
User Input → Safety Check → Problem Analysis → Therapy Planning → Therapeutic Response → Meta Feedback (every 5 turns)
                ↓ (high risk)
           Emergency Response
```

![Workflow Graph](workflow_graph.png)

### Core Components

- **Safety Agent** (GPT-4.1/5.1): Assesses psychological risk level (high/medium/low) and provides immediate emergency response for high-risk situations
- **Analyzer Agent** (GPT-4.1/5.1): Analyzes emotional state, situation context, and attribution patterns (internal/external locus, controllability). Incrementally builds analysis across turns using previous results
- **Planner Agent** (GPT-4.1/5.1): Maps attribution patterns to appropriate therapy techniques (locus_shift, controllability_shift, emotion_regulation)
- **Responder Agent** (GPT-4.1/5.1): Generates empathetic, conversational responses following Motivational Interviewing (MI) principles
- **Feedback Agent** (GPT-5.1): Performs meta-level analysis of therapeutic progress every 5 turns, providing strategic guidance for subsequent responses
- **LangGraph Workflow**: Orchestrates the multi-agent pipeline with conditional routing and state management

## Installation

### Prerequisites

- Python 3.12+
- OpenAI API key
- uv (recommended) or pip
- ngrok (optional, for external access)

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd mental-health-llm
```

2. Install dependencies:
```bash
# Using uv (recommended)
uv sync

# Or using pip
pip install -r requirements.txt
```

3. Configure environment variables:

Create a `.env` file in the project root:
```bash
# .env file
OPENAI_API_KEY=your-openai-api-key-here
HOST=0.0.0.0
PORT=8000
```

Or export directly:
```bash
export OPENAI_API_KEY="your-api-key-here"
```

## Usage

### Running the Server Locally

```bash
# Using uv
uv run python -m backend.main

# Or directly
python -m backend.main

# Or using uvicorn directly
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

The server will start on `http://localhost:8000`

### Exposing Server with ngrok (for External Access)

To make the server accessible from external networks (e.g., for mobile testing or remote access):

1. **Install ngrok**:
   ```bash
   # macOS
   brew install ngrok/ngrok/ngrok
   
   # Or download from https://ngrok.com/download
   ```

2. **Sign up and get authtoken** (if first time):
   - Visit https://dashboard.ngrok.com/signup
   - Get your authtoken from https://dashboard.ngrok.com/get-started/your-authtoken
   - Configure: `ngrok config add-authtoken YOUR_AUTHTOKEN`

3. **Start the local server** (in one terminal):
   ```bash
   python -m backend.main
   ```

4. **Start ngrok tunnel** (in another terminal):
   ```bash
   # HTTP tunnel (for WebSocket support)
   ngrok http 8000
   
   # Or with custom domain (if you have a paid plan)
   ngrok http 8000 --domain=your-custom-domain.ngrok.io
   ```

5. **Access the application**:
   - ngrok will display a forwarding URL like: `https://xxxx-xxx-xxx-xxx.ngrok-free.app`
   - Open this URL in your browser to access the chatbot
   - **Note**: For WebSocket connections, use the HTTPS URL provided by ngrok

6. **Update frontend WebSocket URL** (if needed):
   - The frontend automatically uses the current host, so it should work with ngrok URLs
   - If you need to hardcode, edit `frontend/static/script.js`:
   ```javascript
   const wsUrl = `wss://your-ngrok-url.ngrok-free.app/ws/${this.userId}`;
   ```

**Troubleshooting ngrok**:
- If WebSocket connections fail, ensure you're using the HTTPS URL (not HTTP)
- Free ngrok accounts have connection limits and may require ngrok tunnel inspection
- For production use, consider using a paid ngrok plan or deploying to a cloud service

### API Endpoint

**WebSocket Connection**

Local:
```
ws://localhost:8000/ws/{user_id}
```

With ngrok:
```
wss://your-ngrok-url.ngrok-free.app/ws/{user_id}
```

**Note**: When using ngrok, always use `wss://` (secure WebSocket) instead of `ws://`

**Message Format (Client → Server)**
```json
{
  "message": "user message text",
  "timestamp": "ISO 8601 timestamp"
}
```

**Response Format (Server → Client)**
```json
{
  "type": "bot_message",
  "content": "response text",
  "session_id": "session identifier",
  "therapy_turn_count": 5
}
```

## Project Structure

```
mental-health-llm/
├── backend/
│   ├── config.py             # Agent configuration (model selection: GPT-4.1 or GPT-5.1)
│   ├── graph/
│   │   ├── state.py          # ConversationState TypedDict (includes risk_level)
│   │   ├── nodes.py          # safety_check, analyze, plan, respond, feedback nodes
│   │   └── workflow.py       # LangGraph workflow with conditional routing
│   ├── llm/
│   │   └── agents.py         # SafetyAgent, AnalyzerAgent, PlannerAgent, ResponderAgent, FeedbackAgent
│   ├── memory/
│   │   └── store.py          # In-memory session storage
│   └── main.py               # FastAPI server (HTTP + WebSocket)
├── prompts/
│   ├── prompt_templates.py   # All prompt templates (SYSTEM, ANALYSIS, THERAPY_MAPPING, etc.)
│   └── therapy_techniques.yaml  # (Legacy) AR therapy definitions
├── frontend/
│   ├── static/               # CSS, JavaScript
│   └── templates/            # HTML templates
├── logs/                     # JSON-formatted conversation logs
├── workflow_graph.png        # Visual workflow diagram
├── requirements.txt          # Python dependencies
└── pyproject.toml            # uv project configuration
```

## Workflow Details

### Conversation Flow

1. **Safety Check Phase** (every user message)
   - User input → Safety Agent → Risk assessment (high/medium/low)
   - If high risk → Emergency Response → End conversation
   - Otherwise → Proceed to Analysis or Therapy

2. **Analysis Phase** (turns 1-8+)
   - User input → Analyzer → Generate exploratory question
   - **Incremental analysis**: Each turn builds on previous analysis results
   - Previous analysis is passed to the Analyzer to avoid redundant questions
   - Repeats until emotion, situation, and attribution patterns are identified
   - When complete → proceeds to Planning

3. **Planning Phase** (one-time)
   - Analyzer output → Planner → Select therapy technique
   - Maps attribution pattern to intervention strategy

4. **Therapy Phase** (turns 9+)
   - User input → Responder → Generate therapeutic response
   - Every 5 turns: Response → Feedback Agent → Meta-analysis
   - Feedback informs subsequent responses (available from next turn)

### Feedback Mechanism

**Timing**: Executes after therapy turns 5, 10, 15, etc.

**Analysis Dimensions**:
- Therapeutic Alliance & User Engagement
- Attribution Shift & Emotional Change
- Strategy Effectiveness & Stuck Points
- Risk Assessment & Readiness for Closure

**Output**: Strategic guidance for adjusting therapeutic approach

**Integration**: Feedback appended to response prompt as "Strategic Guidance (Internal Reference Only)"

## Therapy Techniques

The system implements 6 therapeutic interventions based on Attribution Reframing theory:

**Internal Attribution (Self-blame patterns)**
- Locus Shift: Recognize external factors
- Controllability Shift: Distinguish controllable vs. uncontrollable aspects
- Emotion Regulation: Self-compassion and perspective-taking

**External Attribution (Other-blame patterns)**
- Locus Shift: Acknowledge partial responsibility
- Controllability Shift: Restore sense of agency
- Emotion Regulation: Acceptance and problem-solving focus

## Configuration

### Model Selection (in `backend/config.py`)

각 에이전트의 모델을 **GPT-4.1** 또는 **GPT-5.1**로 자유롭게 변경할 수 있습니다:

```python
class AgentConfig:
    ANALYZER = {
        "model": "gpt-4.1",  # 또는 "gpt-5.1"
        "max_tokens": 800,
        "temperature": 0.3,  # GPT-4.1용
        "effort": "none",     # GPT-5.1용 (none/low/medium/high)
    }
    # ... 다른 에이전트들
```

**기본 설정**:
- SafetyAgent, AnalyzerAgent, PlannerAgent, ResponderAgent: **GPT-5.1**
- FeedbackAgent: **GPT-5.1** (메타 레벨 분석에 적합)

### Stage Settings (in `backend/graph/nodes.py`)

**Analysis Stage**
- Min turns: 5
- Max turns: 15
- Completion criteria: Emotion, situation, and attribution scores all identified
- **Incremental analysis**: Previous analysis results are preserved and updated

**Therapy Stage**
- Min turns: 5
- Max turns: 15
- Feedback frequency: Every 5 turns

### Agent Settings

| Agent | Default Model | Temperature (GPT-4.1) | Effort (GPT-5.1) | Max Tokens | Purpose |
|-------|---------------|----------------------|------------------|------------|---------|
| SafetyAgent | gpt-5.1 | 0.1 | none | 50 | Psychological risk assessment |
| AnalyzerAgent | gpt-5.1 | 0.5 | none | 800 | Emotion & attribution analysis |
| PlannerAgent | gpt-5.1 | 0.3 | medium | 1000 | Therapy technique mapping |
| ResponderAgent | gpt-5.1 | 0.7 | none | 500 | Conversational response generation |
| FeedbackAgent | gpt-5.1 | 0.3 | medium | 1000 | Meta-level progress evaluation |

### Logging
- Format: JSON
- Location: `logs/atbot_YYYY-MM-DD.log`
- Contents: User input, node execution times, analysis results, plans, responses, feedback

## License

[Specify license]

## Citation

[Add citation information if applicable]

