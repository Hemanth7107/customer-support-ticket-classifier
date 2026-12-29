"""Redis LLM prompt caching with graceful fallback."""

import redis
from langchain_core.globals import set_llm_cache
from langchain_redis import RedisCache

from ticket_classifier.config import CACHE_SECONDS, REDIS_URL

CACHE_ENABLED = False

# If Redis is unreachable or lacks JSON support, the app still runs without caching
if REDIS_URL:
    try:
        client = redis.from_url(REDIS_URL, socket_connect_timeout=3)
        client.execute_command("JSON.GET", "check")  # requires Redis with JSON (Redis 8+)
        set_llm_cache(RedisCache(redis_client=client, ttl=CACHE_SECONDS))
        CACHE_ENABLED = True
        print("Redis cache is ON")
    except (redis.RedisError, ValueError, OSError) as error:
        print("Redis cache is OFF:", error)
else:
    print("Redis cache is OFF: REDIS_URL not configured")
