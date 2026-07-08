import os
import json
import logging
from typing import Any
from agentlens.config import settings

logger = logging.getLogger("agentlens.blob_store")

class FileBlobStore:
    def __init__(self):
        self.base_path = settings.BLOB_STORAGE_PATH
        os.makedirs(self.base_path, exist_ok=True)

    def _get_path(self, trace_id: str) -> str:
        path = os.path.join(self.base_path, trace_id)
        os.makedirs(path, exist_ok=True)
        return path

    def put_payload(self, trace_id: str, span_id: str, payload_type: str, data: Any) -> str:
        """
        Stores input or output payload to disk.
        Returns a string reference key: 'local://<trace_id>/<span_id>_<payload_type>.json'
        """
        try:
            folder = self._get_path(trace_id)
            filename = f"{span_id}_{payload_type}.json"
            filepath = os.path.join(folder, filename)
            
            # Convert dict/list/etc. to json string if not string
            if isinstance(data, (dict, list)):
                content = json.dumps(data, indent=2)
            else:
                content = str(data)
                
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
                
            return f"local://{trace_id}/{filename}"
        except Exception as e:
            logger.error(f"Failed to write blob storage payload: {e}")
            raise e

    def get_payload(self, ref: str) -> str:
        """
        Retrieves payload content given the storage reference key.
        """
        if not ref.startswith("local://"):
            raise ValueError(f"Unsupported blob storage reference protocol in reference: {ref}")
            
        try:
            parts = ref[8:].split("/", 1)
            if len(parts) != 2:
                raise ValueError("Invalid blob reference format.")
            trace_id, filename = parts
            filepath = os.path.join(self.base_path, trace_id, filename)
            
            if not os.path.exists(filepath):
                raise FileNotFoundError(f"Blob payload not found at {filepath}")
                
            with open(filepath, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            logger.error(f"Failed to read blob storage payload for ref {ref}: {e}")
            raise e

blob_store = FileBlobStore()
