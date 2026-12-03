### 여기는 졸려서 claude 시키고 아직 제대로 못 봤습니다 ㅠ
import json
import logging
import os
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from backend.graph.workflow import app as workflow_app
from backend.graph.nodes import get_message_role
from backend.memory.store import session_store
from prompts.prompt_templates import PromptTemplates
from backend.llm.agents import ResponderAgent

load_dotenv()

# logs 디렉토리 확인/생성
os.makedirs('logs', exist_ok=True)

# 날짜별 로그 파일명
log_filename = f"logs/atbot_{datetime.now().strftime('%Y-%m-%d')}.log"

# 기본 로거 설정 (사용자 대화용)
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.StreamHandler(),  # 터미널
        logging.FileHandler(log_filename, encoding='utf-8')  # 파일
    ]
)
logger = logging.getLogger(__name__)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

@app.get("/")
async def serve_frontend():
    return FileResponse("frontend/templates/index.html")

@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await websocket.accept()
    session_id = user_id  # user_id를 session_id로 사용
    
    try:
        while True:
            # 메시지 수신
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # 초기 인사 메시지 처리
            if message_data.get("type") == "init":
                greeting_message = "안녕하세요! 직장에서의 스트레스나 고민을 함께 나눠보는 상담 챗봇입니다. 편하게 이야기 나눠주세요."
                await websocket.send_json({
                    "type": "bot_message",
                    "content": greeting_message,
                    "session_id": session_id,
                    "therapy_turn_count": 0
                })
                continue
            
            # exit 요청 처리
            if message_data.get("type") == "exit_request":
                await handle_exit(websocket, session_id)
                break
            
            # reset 요청 처리 (세션 초기화)
            if message_data.get("type") == "reset_request":
                await handle_reset(websocket, session_id)
                continue
            
            # 일반 메시지 처리
            user_message = message_data.get("message")
            if not user_message:
                continue

            # processing 표시
            await websocket.send_json({"type": "processing"})

            try:
                # 세션 가져오기
                state = session_store.get(session_id)

                # 사용자 메시지 추가
                state["messages"].append({
                    "role": "user",
                    "content": user_message
                })

                # Workflow 실행
                result = await workflow_app.ainvoke(state)

                # 세션 업데이트
                session_store.update(session_id, result)

                # 응답 추출
                bot_message = result["messages"][-1].content
                risk_level = result.get("risk_level", "low")

                # 전체 대화 턴 수 계산 (사용자 메시지 수 기준)
                total_turns = len([
                    m for m in result["messages"]
                    if (isinstance(m, dict) and m.get("role") == "user") or (hasattr(m, 'type') and m.type == "human")
                ])

                # 응답 데이터 구성
                response_data = {
                    "type": "bot_message",
                    "content": bot_message,
                    "session_id": session_id,
                    "therapy_turn_count": total_turns
                }

                if risk_level == "high":
                    response_data["session_closed"] = True
                    logger.warning(f"High risk detected for session {session_id}. Closing session.")

                await websocket.send_json(response_data)

                if risk_level == "high":
                    session_store.delete(session_id)
                
            except Exception as e:
                logger.error(f"ERROR: {str(e)}")
                await websocket.send_json({
                    "type": "error",
                    "content": "죄송해요, 답변을 준비하는 데 시간이 걸리고 있어요. 다시 한번 말씀해주시겠어요?"
                })
                
    except WebSocketDisconnect:
        print(f"WebSocket disconnected: {user_id}")
    except Exception as e:
        print(f"WebSocket error: {e}")
        try:
            await websocket.send_json({
                "type": "error",
                "content": "연결 오류가 발생했습니다."
            })
        except:
            pass

async def handle_exit(websocket: WebSocket, session_id: str):
    state = session_store.get(session_id)

    if state["messages"]:
        await websocket.send_json({"type": "processing"})
        conversation = "\n".join([f"{get_message_role(m)}: {m.content}" for m in state["messages"]])
        content = await ResponderAgent().call([{"role": "user", "content": PromptTemplates.CONVERSATION_SUMMARY.format(conversation=conversation)}])
    else:
        content = "대화를 종료합니다. 이용해 주셔서 감사합니다."

    await websocket.send_json({"type": "bot_message", "content": content, "session_id": session_id, "therapy_turn_count": 0, "session_closed": True})
    session_store.delete(session_id)

async def handle_reset(websocket: WebSocket, session_id: str):
    """대화를 완전히 초기화"""
    # 세션을 완전히 삭제하고 새로 생성
    session_store.delete(session_id)
    state = session_store.get(session_id)  # 새로운 세션 자동 생성
    
    # 초기화 완료 메시지
    reset_message = "안녕하세요! 직장에서의 스트레스나 고민을 함께 나눠보는 상담 챗봇입니다. 편하게 이야기 나눠주세요."
    
    await websocket.send_json({
        "type": "bot_message",
        "content": reset_message,
        "session_id": session_id,
        "therapy_turn_count": 0
    })

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)