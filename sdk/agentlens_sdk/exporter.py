import time
import queue
import threading
import logging
from typing import Optional, Dict, Any, List
from agentlens_sdk.client import AgentLensClient

logger = logging.getLogger("agentlens.sdk.exporter")

class BatchExporter:
    def __init__(self, client: AgentLensClient, max_queue_size: int = 1000, batch_size: int = 50, flush_interval_ms: float = 100.0):
        self.client = client
        self.max_queue_size = max_queue_size
        self.batch_size = batch_size
        self.flush_interval_seconds = flush_interval_ms / 1000.0
        
        self.queue: queue.Queue = queue.Queue(maxsize=max_queue_size)
        self.lock = threading.Lock()
        self.thread: Optional[threading.Thread] = None
        self.running = False
        
    def start(self) -> None:
        with self.lock:
            if self.running:
                return
            self.running = True
            self.thread = threading.Thread(target=self._export_loop, name="agentlens-exporter", daemon=True)
            self.thread.start()
            
    def stop(self) -> None:
        with self.lock:
            if not self.running:
                return
            self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
            
    def enqueue_trace(self, trace_data: Dict[str, Any]) -> None:
        try:
            self.queue.put_nowait(trace_data)
        except queue.Full:
            logger.warning("AgentLens trace queue is full! Dropping span telemetry payload to avoid backpressure on host.")
            
    def _export_loop(self) -> None:
        batch = []
        last_flush_time = time.time()
        
        while self.running or not self.queue.empty():
            try:
                # Calculate time to wait until next flush deadline
                elapsed = time.time() - last_flush_time
                timeout = max(0.01, self.flush_interval_seconds - elapsed)
                
                # Retrieve item (block up to timeout)
                item = self.queue.get(timeout=timeout)
                batch.append(item)
                self.queue.task_done()
            except queue.Empty:
                pass
                
            now = time.time()
            # Flush if batch size exceeded or elapsed flush time is up
            if batch and (len(batch) >= self.batch_size or (now - last_flush_time) >= self.flush_interval_seconds):
                self.client.send_batch(batch)
                batch = []
                last_flush_time = now
                
            # If not running and queue is empty, exit loop
            if not self.running and self.queue.empty():
                break
                
        # Final flush on termination
        if batch:
            self.client.send_batch(batch)
