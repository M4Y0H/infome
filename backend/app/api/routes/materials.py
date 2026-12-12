from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.modules.materials import repository
from app.modules.materials.schemas import MaterialEvidenceRead, MaterialPage, MaterialRead

router = APIRouter(prefix="/api/v1/materials", tags=["materials"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=MaterialPage)
def list_materials(
    session: DatabaseSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> MaterialPage:
    materials, total = repository.list_materials(session, limit=limit, offset=offset)
    return MaterialPage(items=materials, total=total, limit=limit, offset=offset)


@router.get("/{material_id}", response_model=MaterialRead)
def get_material(material_id: UUID, session: DatabaseSession) -> MaterialRead:
    material = repository.get_material(session, material_id)
    if material is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material not found.")
    return material


@router.get("/{material_id}/evidence", response_model=list[MaterialEvidenceRead])
def get_material_evidence(
    material_id: UUID, session: DatabaseSession
) -> list[MaterialEvidenceRead]:
    if repository.get_material(session, material_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material not found.")
    return list(repository.list_material_evidence(session, material_id))
