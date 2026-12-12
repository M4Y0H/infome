from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.materials.models import Material, MaterialEvidence


def get_product_material_evidence(
    session: Session, product_id: UUID
) -> Sequence[MaterialEvidence]:
    return session.scalars(
        select(MaterialEvidence)
        .where(MaterialEvidence.product_id == product_id)
        .order_by(MaterialEvidence.material_name, MaterialEvidence.retrieved_at.desc())
    ).all()


def list_materials(
    session: Session, *, limit: int, offset: int
) -> tuple[Sequence[Material], int]:
    total = session.scalar(select(func.count()).select_from(Material)) or 0
    materials = session.scalars(
        select(Material).order_by(Material.name, Material.id).limit(limit).offset(offset)
    ).all()
    return materials, total


def get_material(session: Session, material_id: UUID) -> Material | None:
    return session.get(Material, material_id)


def list_material_evidence(
    session: Session, material_id: UUID
) -> Sequence[MaterialEvidence]:
    return session.scalars(
        select(MaterialEvidence)
        .where(MaterialEvidence.material_id == material_id)
        .order_by(MaterialEvidence.retrieved_at.desc(), MaterialEvidence.id)
    ).all()


