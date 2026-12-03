"""
Baseline single-agent for experiment comparison
Simple GPT-5.1 agent without multi-agent workflow
"""
import os
import litellm
from litellm import acompletion

# Set LiteLLM logging via environment variable (replaces deprecated set_verbose)
os.environ['LITELLM_LOG'] = 'DEBUG'
litellm.drop_params = True


class BaselineAgent:
    """Single GPT-5.1 agent for baseline comparison"""
    model = "gpt-5.1"
    temperature = 0.7
    max_tokens = 800
    reasoning_effort = "none"

    async def call(self, messages: list) -> str:
        """
        Call LLM with conversation history

        Args:
            messages: List of {role, content} dicts

        Returns:
            Response text from LLM
        """
        response = await acompletion(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            reasoning_effort=self.reasoning_effort
        )
        return response.choices[0].message.content


class SafetyAgent:
    """Safety check agent for risk assessment"""
    model = "gpt-5.1"
    temperature = 0.1
    max_tokens = 50
    reasoning_effort = "none"

    async def call(self, messages: list) -> str:
        """
        Call LLM for risk assessment

        Args:
            messages: List of {role, content} dicts

        Returns:
            Risk level: "high", "medium", or "low"
        """
        response = await acompletion(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            reasoning_effort=self.reasoning_effort
        )
        return response.choices[0].message.content
