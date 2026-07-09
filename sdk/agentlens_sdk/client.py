import requests
import logging
from typing import Dict, Any, List

logger = logging.getLogger("agentlens.sdk.client")

class AgentLensClient:
    def __init__(self, api_key: str, host: str):
        self.api_key = api_key
        self.host = host.rstrip("/")
        self.headers = {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json"
        }
        
    def send_batch(self, batch: List[Dict[str, Any]]) -> bool:
        if not batch:
            return True
            
        url = f"{self.host}/api/v1/traces"
        payload = {"batch": batch}
        
        try:
            response = requests.post(url, json=payload, headers=self.headers, timeout=5)
            if response.status_code in [200, 202]:
                return True
            logger.error(f"Failed to upload traces. Status: {response.status_code}, Response: {response.text}")
            return False
        except Exception as e:
            logger.error(f"Error sending trace batch to AgentLens: {e}")
            return False
            
    def send_feedback(self, trace_id: str, score: int, text: str = "") -> bool:
        url = f"{self.host}/api/v1/traces/{trace_id}/feedback"
        payload = {"score": score, "text": text}
        try:
            response = requests.post(url, json=payload, headers=self.headers, timeout=5)
            return response.status_code in [200, 201, 202]
        except Exception as e:
            logger.error(f"Error sending feedback to AgentLens: {e}")
            return False
