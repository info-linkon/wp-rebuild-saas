from fastapi import APIRouter, BackgroundTasks
from sqlalchemy import select
from pydantic import BaseModel, HttpUrl
from app.database import AsyncSessionLocal
from app.models import Job, JobStatus

router = APIRouter()


class CreateJobRequest(BaseModel):
    wordpress_url: HttpUrl
    output_stack: str = "nextjs"


class JobResponse(BaseModel):
    id: str
    wordpress_url: str
    status: str
    progress: dict
    result_url: str | None
    report: dict | None
    created_at: str


def job_to_response(job: Job) -> JobResponse:
    return JobResponse(
        id=str(job.id),
        wordpress_url=job.wordpress_url,
        status=job.status.value,
        progress=job.progress or {},
        result_url=job.result_url,
        report=job.report,
        created_at=job.created_at.isoformat(),
    )


async def run_job_inline(job_id: str):
    """Process a job directly without Redis queue."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

    from agents.orchestrator import OrchestratorAgent

    async with AsyncSessionLocal() as db:
        job = await db.get(Job, job_id)
        if not job:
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

        await db.commit()


@router.post("/", response_model=JobResponse)
async def create_job(
    request: CreateJobRequest,
    background_tasks: BackgroundTasks,
):
    async with AsyncSessionLocal() as db:
        job = Job(
            user_id="anonymous",
            wordpress_url=str(request.wordpress_url),
            output_stack=request.output_stack,
            status=JobStatus.PENDING,
            progress={"step": "queued", "percent": 0, "message": "Waiting..."},
        )
        db.add(job)
        await db.commit()
        await db.refresh(job)
        job_id = str(job.id)
        response = job_to_response(job)

    background_tasks.add_task(run_job_inline, job_id)
    return response


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: str):
    async with AsyncSessionLocal() as db:
        job = await db.get(Job, job_id)
        if not job:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Job not found")
        return job_to_response(job)


@router.get("/", response_model=list[JobResponse])
async def list_jobs():
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Job).order_by(Job.created_at.desc()).limit(50)
        )
        return [job_to_response(j) for j in result.scalars().all()]
