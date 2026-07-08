import json
import time
import logging
from datetime import datetime
import redis
from agentlens.config import settings
from agentlens.core.clickhouse import ch_manager
from agentlens.ingestion.processor import process_payload
from agentlens.ingestion.batcher import batch_insert_traces_and_spans

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("agentlens.worker")

class DateTimeEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

def run_worker():
    logger.info("Starting ingestion worker...")
    
    # Initialize clients
    redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)
    ch_manager.connect()
    
    queue_key = "agentlens:ingestion_queue"
    pubsub_channel = "agentlens:live_traces"
    
    while True:
        try:
            # Block pop from queue
            # brpop returns a tuple: (key, value)
            result = redis_client.brpop(queue_key, timeout=2)
            if not result:
                continue
                
            _, payload_str = result
            batch = json.loads(payload_str)
            
            traces_to_insert = []
            spans_to_insert = []
            
            for trace in batch.get("batch", []):
                try:
                    processed_trace, processed_spans = process_payload(trace)
                    traces_to_insert.append(processed_trace)
                    spans_to_insert.extend(processed_spans)
                except Exception as ex:
                    logger.error(f"Error processing trace payload: {ex}", exc_info=True)
            
            # Batch write to ClickHouse
            if traces_to_insert or spans_to_insert:
                batch_insert_traces_and_spans(traces_to_insert, spans_to_insert)
                
                # Publish updates to pubsub for WebSocket clients
                for trace in traces_to_insert:
                    try:
                        redis_client.publish(
                            pubsub_channel,
                            json.dumps(trace, cls=DateTimeEncoder)
                        )
                    except Exception as pub_ex:
                        logger.warning(f"Failed to publish trace update to PubSub: {pub_ex}")
                        
        except redis.ConnectionError as r_err:
            logger.error(f"Redis connection error in worker: {r_err}. Retrying in 5 seconds...")
            time.sleep(5)
        except Exception as e:
            logger.error(f"Unexpected error in worker loop: {e}", exc_info=True)
            time.sleep(1)

if __name__ == "__main__":
    run_worker()
