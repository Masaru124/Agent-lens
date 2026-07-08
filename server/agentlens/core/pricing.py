def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """
    Statically calculate cost in USD based on model and token counts.
    Default pricing defaults to $0.0 if unknown.
    """
    if not model:
        return 0.0
        
    model_lower = model.lower()
    if "gpt-4o" in model_lower:
        # Input: $5.00 / 1M tokens, Output: $15.00 / 1M tokens
        return (prompt_tokens * 0.000005) + (completion_tokens * 0.000015)
    elif "claude-3-5-sonnet" in model_lower:
        # Input: $3.00 / 1M tokens, Output: $15.00 / 1M tokens
        return (prompt_tokens * 0.000003) + (completion_tokens * 0.000015)
    elif "gpt-3.5-turbo" in model_lower:
        # Input: $0.50 / 1M tokens, Output: $1.50 / 1M tokens
        return (prompt_tokens * 0.0000005) + (completion_tokens * 0.0000015)
        
    return 0.0
