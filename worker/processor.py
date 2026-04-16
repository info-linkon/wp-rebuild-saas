import asyncio
import os
import sys
import uuid

import redis.asyncio as redis
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

# Add parent dir so we can import agents and backend models
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.app.models import Job, JobStatus, Base
from agents.orchestrator import OrchestratorAgent

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+asyncpg://admin:secret@localhost/wprebuilder"
)
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def process_job(job_id: str):
    async with AsyncSessionLocal() as db:
        job = await db.get(Job, uuid.UUID(job_id))
        if not job:
            print(f"Job {job_id} not found")
            return

        async def on_progress(progress: dict):
            step = progress["step"]
            if step in [s.value for s in JobStatus]:
                job.status = JobStatus(step)
            job.progress = progress
            await db.commit()

        try:
            orchestrator = OrchestratorAgent(
                job_id=job_id,
                wordpress_url=job.wordpress_url,
                output_stack=job.output_stack,
            )

            result = await orchestrator.run(on_progress=on_progress)

            job.status = JobStatus.COMPLETED
            job.result_url = result["result_url"]
            job.report = result["report"]
            job.progress = {"step": "completed", "percent": 100, "message": "Done!"}

        except Exception as e:
            job.status = JobStatus.FAILED
            job.error = str(e)
            job.progress = {"step": "failed", "percent": 0, "message": str(e)}
            print(f"Job {job_id} failed: {e}")

        await db.commit()
        print(f"Job {job_id} finished with status: {job.status.value}")


async def worker_loop():
    r = redis.from_url(REDIS_URL)
    print("Worker started, waiting for jobs...")

    while True:
        try:
            result = await r.blpop("job_queue", timeout=5)
            if result:
                _, job_id_bytes = result
                job_id = job_id_bytes.decode()
                print(f"Processing job: {job_id}")
                await process_job(job_id)
        except redis.ConnectionError:
            print("Redis connection lost, reconnecting in 5s...")
            await asyncio.sleep(5)
        except Exception as e:
            print(f"Worker error: {e}")
            await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(worker_loop())
