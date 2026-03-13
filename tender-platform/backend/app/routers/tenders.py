"""
Tenders router — list and get single tender.
GET /api/v1/tenders
GET /api/v1/tenders/{tender_id}
"""
import uuid
from typing import Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.middleware.auth import get_current_user, require_any
from app.models.models import Tender, TenderStatus, User
from app.schemas.schemas import TenderOut, TenderListResponse, TenderListOut

router = APIRouter()
log = structlog.get_logger()

@router.get("", response_model=TenderListResponse)
async def list_tenders(
    status: Optional[TenderStatus] = Query(None, description="Filter by status"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_any),
):
    """List tenders with optional status filter, paginated."""
    query = select(Tender)
    
    if status:
        query = query.where(Tender.status == status)
        
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar()
    
    # Get paginated data
    query = query.order_by(desc(Tender.created_at)).offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    tenders = result.scalars().all()
    
    return TenderListResponse(
        items=[TenderListOut.model_validate(t) for t in tenders],
        total=total,
        page=page,
        limit=limit
    )

@router.get("/{tender_id}", response_model=TenderOut)
async def get_tender(
    tender_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_any),
):
    """Get a single tender by ID with all its relations."""
    result = await db.execute(
        select(Tender)
        .options(selectinload(Tender.uploader))
        .where(Tender.id == tender_id)
    )
    tender = result.scalar_one_or_none()
    
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")
        
    return TenderOut.model_validate(tender)
