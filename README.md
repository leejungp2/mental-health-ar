# “What Can I Control?”

**Designing an Attribution Reframing Chatbot for Early-Career Employees’ Workplace Stress Management**

Jung Lee, Jaehoon Choi, Hyungwoo Song, Minjeong Shin, and Bongwon Suh · Seoul National University

CHI EA ’26 · [Read the paper](https://doi.org/10.1145/3772363.3798873)

Early-career employees often have little say over the procedures they follow or how supervisors communicate with them. When the source of stress is difficult to change, what can an employee still influence? We designed the attribution reframing (AR) chatbot around this question.

The chatbot guides a conversation about a specific workplace experience. It asks what the employee thinks caused the stress and uses two dimensions of that explanation to guide its response. *Locus* describes whether the employee sees the cause as internal or external. *Controllability* describes how much influence they believe they have over it. The chatbot uses these judgments to help the employee reconsider an explanation, identify a possible action, or work through their emotional response.

## Study and findings

Interviews with 11 early-career employees informed the design. In a separate, single-session study, 14 early-career employees each discussed two experiences with the AR chatbot, one about the work itself and one about an interpersonal difficulty. Participants rated each experience before and after the conversations.

For work-related experiences, participants reported significantly lower stress and greater perceived control, confidence, and readiness to act. For interpersonal experiences, confidence was the only measure that changed significantly. In interviews, some participants described finding a concrete next step. Others wanted help coping with situations they still saw little room to change.

## Explore the implementation

- [AR chatbot](mental-health-llm/) — the system evaluated in the paper. The [LangGraph workflow](mental-health-llm/backend/graph/workflow.py) connects risk detection, problem analysis, strategy selection, response generation, and feedback. The [prompts](mental-health-llm/prompts/prompt_templates.py) show how the chatbot asks about causes and guides reframing in Korean.
- [Single-agent baseline](mental-health-llm-baseline/) — an additional implementation included with the source code. The published study used the AR chatbot for both conversations and compared pre- and post-conversation ratings within each situation.

## Run the study chatbot locally

From the repository root, use Python 3.12 and an OpenAI API key with access to GPT-5.1.

```bash
cd mental-health-llm
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Create a `.env` file in that directory containing `OPENAI_API_KEY=your-key`. Start the server with `python -m backend.main`, then open [the local chat interface](http://localhost:8000).
