import json
import time
import logging
import re
from backend.graph.state import ConversationState
from backend.llm.agents import AnalyzerAgent, PlannerAgent, ResponderAgent, FeedbackAgent, SafetyAgent
from prompts.prompt_templates import PromptTemplates

logger = logging.getLogger(__name__)

# JSON parsing helper functions
def clean_json_text(text: str) -> str:
    """Remove markdown code blocks and whitespace from LLM output"""
    return text.strip().removeprefix('```json').removeprefix('```').removesuffix('```').strip()

def safe_json_loads(text: str, node_name: str) -> dict:
    """Parse JSON with cleaning, auto-repair, and error logging"""
    # Remove markdown wrappers and trailing commas
    text = clean_json_text(text)
    text = re.sub(r',(\s*[}\]])', r'\1', text)

    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        # Auto-repair: fix unclosed braces
        if text.count('{') > text.count('}'):
            repaired = text + '}' * (text.count('{') - text.count('}'))
            try:
                logger.warning(f"[{node_name}] Auto-repaired unclosed braces")
                return json.loads(repaired)
            except json.JSONDecodeError:
                pass

        # Clean special characters and retry
        cleaned = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)  # Remove control chars
        if cleaned != text:
            try:
                logger.warning(f"[{node_name}] Cleaned special characters, retrying")
                return json.loads(cleaned)
            except json.JSONDecodeError:
                pass

        # Failed - log and raise
        logger.error(f"[{node_name}] JSON parse failed at position {e.pos}")
        logger.error(f"Context: ...{text[max(0, e.pos-50):e.pos+50]}...")
        logger.error(f"Full JSON output (first 1000 chars): {text[:1000]}")
        raise

# Agent 인스턴스
analyzer = AnalyzerAgent()
planner = PlannerAgent()
responder = ResponderAgent()
feedback_agent = FeedbackAgent()
safety_agent = SafetyAgent()

# analysis turns 설정
MIN_ANALYSIS_TURNS = 5
MAX_ANALYSIS_TURNS = 10
MIN_THERAPY_TURNS = 5
MAX_THERAPY_TURNS = 15

def get_message_role(m):
    # dict 형태의 메시지 지원
    if isinstance(m, dict):
        return m.get("role", "user")
    # LangChain Message 객체
    role_map = {"human": "user", "ai": "assistant", "system": "system"}
    return role_map.get(m.type, "user")

# logging용 decorator 추가
def log_node(node_name: str):
    def decorator(func):
        async def wrapper(state: ConversationState):
            # JSON 로그: 사용자 메시지 (ANALYZER와 RESPONDER만, 실제 사용자 입력일 때만)
            if node_name in ["ANALYZER", "RESPONDER"] and state.get("messages"):
                last_message = state["messages"][-1]
                # 마지막 메시지가 실제로 사용자 메시지인지 확인
                if get_message_role(last_message) == "user":
                    user_message = last_message.content
                    logger.info(json.dumps({
                        "event": "user_input",
                        "content": user_message
                    }, ensure_ascii=False))

            # JSON 로그: 노드 시작
            logger.info(json.dumps({
                "event": "node_start",
                "node": node_name
            }, ensure_ascii=False))

            start = time.time()
            result = await func(state)
            elapsed = time.time() - start

            # JSON 로그: 노드 결과
            if node_name == "SAFETY":
                log_entry = {
                    "event": "safety_result",
                    "elapsed": round(elapsed, 2),
                    "risk_level": result.get('risk_level', 'unknown')
                }
                # SAFETY가 high risk로 응답을 생성한 경우
                if result.get('messages'):
                    log_entry["response"] = result['messages'][-1]['content']
                logger.info(json.dumps(log_entry, ensure_ascii=False))

            elif node_name == "ANALYZER":
                log_entry = {
                    "event": "analyzer_result",
                    "elapsed": round(elapsed, 2),
                    "analysis": result['current_analysis']
                }
                # ANALYZER의 응답 추가
                if result.get('messages'):
                    log_entry["response"] = result['messages'][-1]['content']
                logger.info(json.dumps(log_entry, ensure_ascii=False))

            elif node_name == "PLANNER":
                logger.info(json.dumps({
                    "event": "planner_result",
                    "elapsed": round(elapsed, 2),
                    "plan": result['current_plan']
                }, ensure_ascii=False))

            elif node_name == "RESPONDER":
                stage_metadata = result.get("_stage_metadata", {})
                stage = stage_metadata.get("stage")
                stage_name = stage_metadata.get("stage_name")
                stage_reasoning = stage_metadata.get("stage_reasoning")

                log_entry = {
                    "event": "responder_result",
                    "elapsed": round(elapsed, 2)
                }

                # RESPONDER의 응답 추가
                if result.get('messages'):
                    log_entry["response"] = result['messages'][-1]['content']

                if stage is not None:
                    log_entry["therapy_stage"] = stage
                    log_entry["stage_name"] = stage_name
                    if stage_reasoning:
                        log_entry["stage_reasoning"] = stage_reasoning

                logger.info(json.dumps(log_entry, ensure_ascii=False))

            elif node_name == "FEEDBACK":
                logger.info(json.dumps({
                    "event": "feedback_result",
                    "elapsed": round(elapsed, 2),
                    "feedback": result['current_feedback']
                }, ensure_ascii=False))

            return result
        return wrapper
    return decorator

@log_node("SAFETY")
async def safety_check_node(state: ConversationState) -> dict:
    conversation = "\n".join([
        f"{get_message_role(m)}: {m.content}" for m in state["messages"]
    ])
    user_message = state["messages"][-1].content

    risk_prompt = PromptTemplates.RISK_ASSESSMENT.format(
        conversation=conversation,
        user_message=user_message
    )

    risk_level = await safety_agent.call([{"role": "user", "content": risk_prompt}])
    risk_level = risk_level.strip().lower()

    if risk_level == "high":
        emergency_prompt = PromptTemplates.EMERGENCY_RESPONSE.format(
            user_message=user_message
        )
        emergency_response = await responder.call([{"role": "user", "content": emergency_prompt}])

        return {
            "risk_level": "high",
            "messages": [{"role": "assistant", "content": emergency_response}]
        }

    return {"risk_level": risk_level}

@log_node("ANALYZER")
async def analyze_node(state: ConversationState) -> dict:
    conversation = "\n".join([
        f"{get_message_role(m)}: {m.content}" for m in state["messages"]
    ])
    user_message = state["messages"][-1].content
    # Escape special characters to prevent JSON parsing errors
    user_message = user_message.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')

    # 이전 analysis 처리 부분 추가했슴니다
    past_analysis = state["current_analysis"]
    if past_analysis is None:
        past_analysis_str = "None (첫 분석입니다)"
    else:
        past_analysis_str = json.dumps(past_analysis, ensure_ascii=False, indent=2)
    
    try:
        combined_prompt = PromptTemplates.ANALYSIS_WITH_RESPONSE.format(
            conversation=conversation,
            user_message=user_message,
            turn_count=len(state["messages"]),
            past_analysis=past_analysis_str
        )

    except KeyError as e:
        logger.error(f"[FORMAT_ERROR] in ANALYSIS_WITH_RESPONSE: {e}")
        raise
    
    messages = [
        {"role": "system", "content": PromptTemplates.SYSTEM_PROMPT},
        {"role": "user", "content": combined_prompt}
    ]
    
    result = await analyzer.call(messages)
    parsed = safe_json_loads(result, "ANALYZER")

    analysis = parsed.get("analysis", {})
    # Fallback: 외부 response → analysis 내부 response → 기본값
    response_text = parsed.get("response") or analysis.pop("response", None) or "조금 더 구체적으로 말씀해주시겠어요?"

    # is_complete 로직: LLM 판단을 무시하고 객관적 조건으로 판단
    is_complete = (
        analysis.get("is_complete", False) and
        analysis.get("emotion") and
        analysis.get("situation") and
        analysis.get("attribution_scores", {}).get("locus_score") is not None and
        analysis.get("attribution_scores", {}).get("controllability_score") is not None and
        (state["analysis_turn"] + 1) >= MIN_ANALYSIS_TURNS
    ) or (state["analysis_turn"] + 1) >= MAX_ANALYSIS_TURNS

    analysis["is_complete"] = is_complete

    return {
        "current_analysis": analysis,
        "analysis_turn": state["analysis_turn"] + 1,
        "messages": [{"role": "assistant", "content": response_text}]
    }

# ------------------------------------------------------------------------------------------------

# therapy plan node
@log_node("PLANNER")
async def plan_node(state: ConversationState) -> dict:

    analysis = state["current_analysis"]
    conversation = "\n".join([
        f"{get_message_role(m)}: {m.content}" for m in state["messages"]
    ])

    try:
        mapping_prompt = PromptTemplates.THERAPY_MAPPING.format(
            conversation=conversation,
            situation=analysis.get("situation", ""),
            emotion=analysis.get("emotion", ""),
            stress_level=analysis.get("stress_level", ""),
            locus_score=analysis["attribution_scores"]["locus_score"],
            locus_reasoning=analysis["attribution_scores"]["locus_reasoning"],
            controllability_score=analysis["attribution_scores"]["controllability_score"],
            controllability_reasoning=analysis["attribution_scores"]["controllability_reasoning"],
            turn_count=len(state["messages"])
        )
    except KeyError as e:
        logger.error(f"[FORMAT_ERROR] in THERAPY_MAPPING: {e}")
        raise

    mapping_messages = [
        {"role": "system", "content": "Select appropriate therapy technique based on attribution analysis. Output JSON only."},
        {"role": "user", "content": mapping_prompt}
    ]
    
    mapping_result = await planner.call(mapping_messages)

    try:
        mapping = safe_json_loads(mapping_result, "PLANNER")
    except (json.JSONDecodeError, ValueError, KeyError) as e:
        logger.error(f"[PLANNER] JSON parse failed: {e}")
        # Fallback: 기본 시나리오 선택
        locus = analysis["attribution_scores"]["locus_score"]
        control = analysis["attribution_scores"]["controllability_score"]

        if locus >= 0.5 and control >= 0.5:
            scenario = "internal_controllability_shift"
        elif locus >= 0.5:
            scenario = "internal_locus_shift"
        elif control >= 0.5:
            scenario = "external_controllability_shift"
        else:
            scenario = "external_controllability_shift"

        mapping = {
            "scenario_type": scenario,
            "emotion_regulation_type": "none",
            "therapy_goal": "기본 치료 목표",
            "dialogue_guide": {
                "stage_1": ["어떻게 지내셨나요?"],
                "stage_2": ["다른 관점에서 생각해보면 어떨까요?"],
                "stage_4": ["앞으로 어떻게 해보고 싶으세요?"]
            }
        }

    return {
        "current_plan": mapping  # scenario_type, emotion_regulation_type, therapy_goal, dialogue_guide 포함
    }

# ------------------------------------------------------------------------------------------------

@log_node("FEEDBACK")
async def feedback_node(state: ConversationState) -> dict:
    analysis = state["current_analysis"]
    plan = state["current_plan"]

    conversation = "\n".join([
        f"{get_message_role(m)}: {m.content if isinstance(m, dict) else m.content}"
        for m in state["messages"]
    ])

    # Format stage_history for the prompt
    stage_history_str = ", ".join([
        f"Turn {t}: Stage {s} ({n})" for t, s, n in state.get("stage_history", [])
    ]) or "No stage history yet"

    feedback_input = PromptTemplates.THERAPY_FEEDBACK.format(
        analysis=json.dumps(analysis, ensure_ascii=False, indent=2),
        plan=json.dumps(plan, ensure_ascii=False, indent=2),
        therapy_turn=state["therapy_turn"],
        stage_history=stage_history_str,
        conversation=conversation
    )

    feedback_text = await feedback_agent.call(feedback_input)

    return {"current_feedback": feedback_text}



# ------------------------------------------------------------------------------------------------

# respond node
@log_node("RESPONDER")
async def respond_therapy_node(state: ConversationState) -> dict:

    plan = state["current_plan"]
    conversation = "\n".join([
        f"{get_message_role(m)}: {m.content}" for m in state["messages"]
    ])

    # 최근 5개 봇 응답 추출 (반복 방지)
    recent_bot = [m.content for m in state["messages"][-10:] if get_message_role(m) == "assistant"][-5:]

    # dialogue_guide를 formatted string으로 변환 (JSON object → pretty-printed string)
    dialogue_guide = plan.get("dialogue_guide", {})
    if isinstance(dialogue_guide, dict):
        dialogue_guide_str = json.dumps(dialogue_guide, ensure_ascii=False, indent=2)
    else:
        dialogue_guide_str = str(dialogue_guide)

    # 현재 치료 단계 가져오기
    current_therapy_stage = state.get("current_therapy_stage")
    current_therapy_stage_str = str(current_therapy_stage) if current_therapy_stage else "None"

    try:
        therapy_prompt = PromptTemplates.THERAPEUTIC_RESPONSE.format(
            conversation=conversation,
            user_message=state["messages"][-1].content,
            scenario_type=plan["scenario_type"],
            emotion_regulation_type=plan["emotion_regulation_type"],
            therapy_goal=plan.get("therapy_goal", ""),
            dialogue_guide=dialogue_guide_str,
            recent_responses="\n".join(recent_bot),
            therapy_turn=state["therapy_turn"],
            current_therapy_stage=current_therapy_stage_str
        )
    except KeyError as e:
        logger.error(f"[FORMAT_ERROR] in THERAPEUTIC_RESPONSE: {e}")
        logger.error(f"[DEBUG] plan keys: {plan.keys()}")
        logger.error(f"[DEBUG] plan: {plan}")
        raise

    if state.get("current_feedback"):
        therapy_prompt += f"""

        # Strategic Guidance (Internal Reference Only)
        The following meta-analysis provides insights into the current therapeutic progress and strategic recommendations.
        Use this feedback to inform your response strategy, but do not directly mention or reference this feedback to the user.
        Maintain natural, empathetic conversation while incorporating these insights subtly.

        {state['current_feedback']}
        """

    therapy_messages = [
        {"role": "system", "content": PromptTemplates.SYSTEM_PROMPT},
        {"role": "user", "content": therapy_prompt}
    ]
    
    response_text = await responder.call(therapy_messages)

    # JSON 파싱 시도
    try:
        response_json = safe_json_loads(response_text, "RESPONDER")
        stage = response_json.get("stage")
        stage_name = response_json.get("stage_name")
        stage_reasoning = response_json.get("stage_reasoning")
        response_content = response_json.get("response")
    except (json.JSONDecodeError, KeyError) as e:
        logger.warning(f"[RESPONDER] JSON parse failed, using raw text: {e}")
        # Fallback: raw text 사용
        stage = None
        stage_name = None
        stage_reasoning = None
        response_content = response_text

    # 기존 regex cleaning
    cleaned_response = re.sub(r'Style [A-Z]:\s*(THERAPEUTIC|GENERAL_CHAT)\s*\n*', '', response_content)
    cleaned_response = re.sub(r'\*\*Style [A-Z]:\s*(THERAPEUTIC|GENERAL_CHAT)\*\*\s*\n*', '', cleaned_response)

    if (state["therapy_turn"] + 1) >= MAX_THERAPY_TURNS:
        cleaned_response += "\n\n오늘 대화가 충분히 진행되었네요. 마무리해볼까요?"

    # Update stage_history (keep last 10 entries)
    new_entry = [(state["therapy_turn"] + 1, stage, stage_name)] if stage and stage_name else []
    updated_stage_history = (state.get("stage_history", []) + new_entry)[-10:]

    return {
        "therapy_turn": state["therapy_turn"] + 1,
        "current_therapy_stage": stage,
        "stage_history": updated_stage_history,
        "messages": [{"role": "assistant", "content": cleaned_response}],
        "_stage_metadata": {
            "stage": stage,
            "stage_name": stage_name,
            "stage_reasoning": stage_reasoning
        }
    }

