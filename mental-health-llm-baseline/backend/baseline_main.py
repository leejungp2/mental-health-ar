"""
Baseline single-agent chatbot for experiment comparison
Simplified version without multi-agent workflow or AR therapy
"""
import json
import logging
import os
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from backend.llm.baseline_agent import BaselineAgent, SafetyAgent
from backend.memory.simple_store import simple_store
from prompts.baseline_prompts import BaselinePrompts

load_dotenv()

# Create logs directory
os.makedirs('logs', exist_ok=True)
log_filename = f"logs/baseline_{datetime.now().strftime('%Y-%m-%d')}.log"

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(log_filename, encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI()

# CORS 설정 (ngrok 사용을 위해 필요)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # ngrok 사용 시 모든 origin 허용 (프로덕션에서는 특정 도메인으로 제한 권장)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

# Initialize agents
agent = BaselineAgent()
safety_agent = SafetyAgent()


@app.get("/")
async def serve_frontend():
    """Serve the frontend HTML"""
    return FileResponse("frontend/templates/index.html")


@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    """
    WebSocket endpoint for baseline chatbot
    Simple conversation flow without workflow complexity
    """
    await websocket.accept()
    session_id = user_id

    try:
        while True:
            # Receive message from frontend
            data = await websocket.receive_text()
            message_data = json.loads(data)

            # Handle initial greeting
            if message_data.get("type") == "init":
                greeting = "안녕하세요! 직장에서의 스트레스나 고민을 함께 나눠보는 상담 챗봇입니다. 편하게 이야기 나눠주세요."
                await websocket.send_json({
                    "type": "bot_message",
                    "content": greeting,
                    "session_id": session_id,
                    "total_turns": 0
                })
                continue

            # Handle exit request
            if message_data.get("type") == "exit_request":
                await handle_exit(websocket, session_id)
                break

            # Handle reset request (clear conversation and send initial greeting)
            if message_data.get("type") == "reset_request":
                simple_store.clear(session_id)
                greeting = "안녕하세요! 직장에서의 스트레스나 고민을 함께 나눠보는 상담 챗봇입니다. 편하게 이야기 나눠주세요."
                await websocket.send_json({
                    "type": "bot_message",
                    "content": greeting,
                    "session_id": session_id,
                    "total_turns": 0
                })
                continue

            # Handle regular user message
            user_message = message_data.get("message")
            if not user_message:
                continue

            # Show processing indicator
            await websocket.send_json({"type": "processing"})

            # Start timing
            start_time = datetime.now()

            try:
                # Get conversation history
                messages = simple_store.get(session_id)

                # Add user message to history
                simple_store.add_message(session_id, "user", user_message)

                # Safety check: Assess risk level before processing
                conversation = "\n".join([
                    f"{msg['role']}: {msg['content']}"
                    for msg in messages
                ]) if messages else "(대화 시작)"
                
                risk_prompt = BaselinePrompts.RISK_ASSESSMENT.format(
                    conversation=conversation,
                    user_message=user_message
                )
                
                # SafetyAgent에 system prompt와 함께 호출
                risk_level = await safety_agent.call([
                    {"role": "system", "content": "You are a safety assessment agent. Your only task is to evaluate psychological risk level and respond with exactly one word: 'high', 'medium', or 'low'."},
                    {"role": "user", "content": risk_prompt}
                ])
                risk_level = risk_level.strip().lower()

                # Log safety check result
                logger.info(json.dumps({
                    "event": "safety_check",
                    "session_id": session_id,
                    "risk_level": risk_level,
                    "user_message": user_message
                }, ensure_ascii=False))

                # Handle high-risk situation (check if "high" is in the response)
                if "high" in risk_level:
                    emergency_prompt = BaselinePrompts.EMERGENCY_RESPONSE.format(
                        user_message=user_message
                    )
                    bot_response = await agent.call([{"role": "user", "content": emergency_prompt}])
                    
                    # Store emergency response
                    simple_store.add_message(session_id, "assistant", bot_response)
                    
                    # Calculate response time
                    end_time = datetime.now()
                    response_time_ms = int((end_time - start_time).total_seconds() * 1000)
                    
                    # Calculate total turns for emergency response
                    emergency_total_turns = len([m for m in messages if m["role"] == "user"]) + 1

                    # Send emergency response and close session
                    await websocket.send_json({
                        "type": "bot_message",
                        "content": bot_response,
                        "session_id": session_id,
                        "total_turns": emergency_total_turns,
                        "session_closed": True
                    })
                    
                    # Log emergency response
                    logger.warning(json.dumps({
                        "event": "emergency_response",
                        "timestamp": start_time.isoformat(),
                        "session_id": session_id,
                        "user_message": user_message,
                        "bot_response": bot_response,
                        "response_time_ms": response_time_ms
                    }, ensure_ascii=False))
                    
                    # Clear session after high-risk response
                    simple_store.clear(session_id)
                    break

                # Normal flow: Build LLM messages with system prompt
                llm_messages = [
                    {"role": "system", "content": BaselinePrompts.SYSTEM_PROMPT}
                ]
                # Add conversation history (user and assistant messages only)
                llm_messages.extend([
                    msg for msg in messages
                    if msg["role"] in ["user", "assistant"]
                ])
                # Add current user message
                llm_messages.append({"role": "user", "content": user_message})

                # Call single agent (no workflow, no routing)
                bot_response = await agent.call(llm_messages)

                # Store bot response in history
                simple_store.add_message(session_id, "assistant", bot_response)

                # Calculate total turn count (based on user messages)
                total_turns = len([m for m in messages if m["role"] == "user"]) + 1

                # Calculate response time
                end_time = datetime.now()
                response_time_ms = int((end_time - start_time).total_seconds() * 1000)

                # Send response to frontend
                await websocket.send_json({
                    "type": "bot_message",
                    "content": bot_response,
                    "session_id": session_id,
                    "total_turns": total_turns
                })

                # Log full interaction
                logger.info(json.dumps({
                    "timestamp": start_time.isoformat(),
                    "session_id": session_id,
                    "total_turns": total_turns,
                    "user_message": user_message,
                    "bot_response": bot_response,
                    "response_time_ms": response_time_ms,
                    "risk_level": risk_level
                }, ensure_ascii=False))

            except Exception as e:
                logger.error(f"Error processing message: {str(e)}")
                await websocket.send_json({
                    "type": "error",
                    "content": f"처리 중 오류가 발생했습니다: {str(e)}"
                })

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {user_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")


async def handle_exit(websocket: WebSocket, session_id: str):
    """
    Generate conversation summary and close session

    Args:
        websocket: WebSocket connection
        session_id: Session identifier
    """
    messages = simple_store.get(session_id)

    if messages:
        await websocket.send_json({"type": "processing"})

        # Build conversation string for summary
        conversation = "\n".join([
            f"{msg['role']}: {msg['content']}"
            for msg in messages
        ])

        # Generate summary using agent
        summary_messages = [{
            "role": "user",
            "content": BaselinePrompts.CONVERSATION_SUMMARY.format(
                conversation=conversation
            )
        }]

        summary = await agent.call(summary_messages)
    else:
        summary = "대화를 종료합니다. 이용해 주셔서 감사합니다."

    # Calculate total turns for exit summary
    exit_total_turns = len([m for m in messages if m["role"] == "user"]) if messages else 0

    # Send final summary
    await websocket.send_json({
        "type": "bot_message",
        "content": summary,
        "session_id": session_id,
        "total_turns": exit_total_turns,
        "session_closed": True
    })

    # Clear session
    simple_store.clear(session_id)
    logger.info(f"Session closed: {session_id}")


if __name__ == "__main__":
    import uvicorn
    logger.info("Starting baseline chatbot server...")
    uvicorn.run(app, host="0.0.0.0", port=8001)
