
class AgentConfig:
    
    ANALYZER = {
        "model": "gpt-5.1",
        "max_tokens": 800,
        "temperature": 0.7,
        "effort": "none",
    }
    
    PLANNER = {
        "model": "gpt-5.1",
        "max_tokens": 1000,
        "temperature": 0.3,
        "effort": "medium",
    }
    
    RESPONDER = {
        "model": "gpt-5.1",
        "max_tokens": 500,
        "temperature": 0.7,
        "effort": "none",
    }
    
    FEEDBACK = {
        "model": "gpt-5.1",
        "max_tokens": 1000,
        "temperature": 0.3,
        "effort": "medium",
    }
    
    SAFETY = {
        "model": "gpt-5.1",
        "max_tokens": 50,
        "temperature": 0.1,
        "effort": "none",
    }

