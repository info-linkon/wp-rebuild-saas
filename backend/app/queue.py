import redis.asyncio as redis
from app.config import get_settings

settings = get_settings()


async def get_redis():
    return await redis.from_url(settings.redis_url)


async def enqueue_job(job_id: str):
    r = await get_redis()
    await r.rpush("job_queue", job_id)
    await r.close()
