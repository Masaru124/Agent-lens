# SDK Client-side Cost Estimation Table (updated monthly)
# Rates represent cost per 1,000,000 tokens in USD

MODEL_PRICING = {
    "gpt-4o": {"prompt": 5.00, "completion": 15.00},
    "gpt-4o-mini": {"prompt": 0.150, "completion": 0.600},
    "gpt-4-turbo": {"prompt": 10.00, "completion": 30.00},
    "gpt-4": {"prompt": 30.00, "completion": 60.00},
    "gpt-3.5-turbo": {"prompt": 0.50, "completion": 1.50},
    "claude-3-5-sonnet": {"prompt": 3.00, "completion": 15.00},
    "claude-3-opus": {"prompt": 15.00, "completion": 75.00},
    "claude-3-haiku": {"prompt": 0.25, "completion": 1.25},
}

def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    if not model:
        return 0.0
        
    normalized = model.lower()
    
    # Check for prefix matches e.g. gpt-4o-2024-08-06 starts with gpt-4o
    for key, rates in MODEL_PRICING.items():
        if normalized.startswith(key):
            prompt_cost = (prompt_tokens * rates["prompt"]) / 1_000_000.0
            completion_cost = (completion_tokens * rates["completion"]) / 1_000_000.0
            return prompt_cost + completion_cost
            
    return 0.0
