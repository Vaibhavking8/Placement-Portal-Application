import redis
import json
import os
from dotenv import load_dotenv

load_dotenv()

redis_client = redis.Redis.from_url(os.getenv('REDIS_URL', 'redis://localhost:6379/0'), decode_responses=True)

def cache_get(key):
    try:
        data = redis_client.get(key)
        return json.loads(data) if data else None
    except:
        return None

def cache_set(key, value, timeout=300):
    try:
        redis_client.setex(key, timeout, json.dumps(value))
        return True
    except:
        return False

def cache_delete(key):
    try:
        redis_client.delete(key)
        return True
    except:
        return False

def cache_delete_pattern(pattern):
    """Delete all keys matching a glob pattern (e.g. 'admin:students:*')."""
    try:
        keys = redis_client.keys(pattern)
        if keys:
            redis_client.delete(*keys)
        return True
    except:
        return False
