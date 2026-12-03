import os
import litellm
import asyncio
from litellm import acompletion, responses
from backend.config import AgentConfig

os.environ['LITELLM_LOG'] = 'DEBUG'
litellm.drop_params = True


class BaseAgent:
    model: str
    temperature: float
    max_tokens: int
    effort: str = "none"
    verbosity: str = "low"

    async def call(self, messages: list | str) -> str:
        if self.model == "gpt-5.1":
            if isinstance(messages, list):
                input_text = "\n".join([
                    f"{msg.get('role', 'user')}: {msg.get('content', '')}" 
                    for msg in messages
                ])
            else:
                input_text = messages
                
            response = await asyncio.to_thread(
                litellm.responses,
                model="openai/gpt-5.1",
                max_tokens=self.max_tokens,
                text={"verbosity": self.verbosity},
                reasoning={"effort": self.effort},
                input=input_text,
            )
            
            try:
                for item in response.output:
                    item_type = item.get('type') if isinstance(item, dict) else getattr(item, 'type', None)
                    
                    if item_type == 'message':
                        content = item.get('content') if isinstance(item, dict) else getattr(item, 'content', None)
                        
                        if content:
                            for content_item in content:
                                if isinstance(content_item, dict):
                                    if content_item.get('type') == 'output_text' and 'text' in content_item:
                                        return content_item['text'].strip()
                                        
                                elif hasattr(content_item, 'text'):
                                    return content_item.text.strip()
            except (AttributeError, IndexError, TypeError, KeyError) as e:
                pass
            
            return str(response)
        
        else:
            response = await acompletion(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            return response.choices[0].message.content


class AnalyzerAgent(BaseAgent):
    model = AgentConfig.ANALYZER["model"]
    max_tokens = AgentConfig.ANALYZER["max_tokens"]
    temperature = AgentConfig.ANALYZER["temperature"]
    effort = AgentConfig.ANALYZER["effort"]


class PlannerAgent(BaseAgent):
    model = AgentConfig.PLANNER["model"]
    max_tokens = AgentConfig.PLANNER["max_tokens"]
    temperature = AgentConfig.PLANNER["temperature"]
    effort = AgentConfig.PLANNER["effort"]


class ResponderAgent(BaseAgent):
    model = AgentConfig.RESPONDER["model"]
    max_tokens = AgentConfig.RESPONDER["max_tokens"]
    temperature = AgentConfig.RESPONDER["temperature"]
    effort = AgentConfig.RESPONDER["effort"]


class FeedbackAgent(BaseAgent):
    model = AgentConfig.FEEDBACK["model"]
    max_tokens = AgentConfig.FEEDBACK["max_tokens"]
    temperature = AgentConfig.FEEDBACK["temperature"]
    effort = AgentConfig.FEEDBACK["effort"]


class SafetyAgent(BaseAgent):
    model = AgentConfig.SAFETY["model"]
    max_tokens = AgentConfig.SAFETY["max_tokens"]
    temperature = AgentConfig.SAFETY["temperature"]
    effort = AgentConfig.SAFETY["effort"]
