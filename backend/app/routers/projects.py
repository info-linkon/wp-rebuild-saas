from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.models import Job, JobStatus, User
from app.auth import get_current_user
from pydantic import BaseModel

router = APIRouter()


class ProjectStats(BaseModel):
    total_jobs: int
    completed_jobs: int
    failed_jobs: int
    in_progress_jobs: int


@router.get("/stats", response_model=ProjectStats)
async def get_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    base_query = select(func.count()).select_from(Job).where(Job.user_id == current_user.id)

    total = (await db.execute(base_query)).scalar() or 0
    completed = (
        await db.execute(base_query.where(Job.status == JobStatus.COMPLETED))
    ).scalar() or 0
    failed = (
        await db.execute(base_query.where(Job.status == JobStatus.FAILED))
    ).scalar() or 0

    return ProjectStats(
        total_jobs=total,
        completed_jobs=completed,
        failed_jobs=failed,
        in_progress_jobs=total - completed - failed,
    )
