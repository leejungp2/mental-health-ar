# “What Can I Control?”

**Designing an Attribution Reframing Chatbot for Early-Career Employees’ Workplace Stress Management**

Jung Lee, Jaehoon Choi, Hyungwoo Song, Minjeong Shin, and Bongwon Suh · Seoul National University

CHI EA ’26 · [Read the paper](https://doi.org/10.1145/3772363.3798873)

## About the study

- **Chatbot.** The attribution reframing (AR) chatbot helps early-career employees explore what caused a stressful workplace experience and which parts of it they can influence.
- **Study.** Interviews with 11 employees informed the design. In a separate study, 14 employees each discussed two experiences with the chatbot, one work-related and one interpersonal.
- **Findings.** After the conversations, participants reported less stress and greater perceived control, confidence, and readiness to act for work-related experiences. For interpersonal experiences, only confidence increased significantly.

## Code

- [AR chatbot](mental-health-llm/) — the system used in the study. Figure 1 in the paper illustrates the conversation flow. The [architecture overview](mental-health-llm/README.md#system-architecture) describes each node.
- [Single-agent baseline](mental-health-llm-baseline/) — a separate implementation provided for reference. Participants used the AR chatbot in both study conversations.

## Run the study chatbot locally

From the repository root, use Python 3.12 and an OpenAI API key with access to GPT-5.1.

```bash
cd mental-health-llm
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Create a `.env` file in that directory containing `OPENAI_API_KEY=your-key`. Start the server with `python -m backend.main`, then open [the local chat interface](http://localhost:8000).
