from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User, GridArea
from app.schemas.schemas import GridAreaResponse
from app.auth import get_current_user

router = APIRouter(prefix="/api/grids", tags=["网格管理"])


@router.get("/", response_model=List[GridAreaResponse])
def get_grid_list(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    grids = db.query(GridArea).order_by(GridArea.id).all()
    return grids


@router.get("/my", response_model=List[GridAreaResponse])
def get_my_grids(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.grid_id:
        grids = db.query(GridArea).filter(
            (GridArea.id == current_user.grid_id) |
            (GridArea.parent_id == current_user.grid_id)
        ).all()
        return grids
    return []


@router.get("/{grid_id}", response_model=GridAreaResponse)
def get_grid_detail(
    grid_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    from fastapi import HTTPException, status
    grid = db.query(GridArea).filter(GridArea.id == grid_id).first()
    if not grid:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="网格不存在")
    return grid
