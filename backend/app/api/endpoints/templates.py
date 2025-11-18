"""
Template management endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.models.template import Template
from app.api.endpoints.auth import get_current_user

router = APIRouter()


@router.get("/")
async def list_templates(
    template_type: str = None,
    include_system: bool = True,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List available templates"""
    query = select(Template).where(
        (Template.user_id == current_user.id) |
        (Template.is_system == True) |
        (Template.is_public == True)
    )

    if template_type:
        query = query.where(Template.template_type == template_type)

    if not include_system:
        query = query.where(Template.is_system == False)

    result = await db.execute(query.order_by(Template.name))
    templates = result.scalars().all()

    return {"items": templates, "total": len(templates)}


@router.post("/")
async def create_template(
    name: str,
    template_type: str,
    config: dict,
    description: str = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a custom template"""
    template = Template(
        user_id=current_user.id,
        name=name,
        template_type=template_type,
        config=config,
        description=description
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)

    return template


@router.get("/{template_id}")
async def get_template(
    template_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get template details"""
    result = await db.execute(
        select(Template).where(Template.id == template_id)
    )
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )

    # Check access
    if not template.is_system and not template.is_public and template.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    return template


@router.patch("/{template_id}")
async def update_template(
    template_id: int,
    name: str = None,
    config: dict = None,
    description: str = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a custom template"""
    result = await db.execute(
        select(Template).where(
            Template.id == template_id,
            Template.user_id == current_user.id
        )
    )
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found or access denied"
        )

    if name:
        template.name = name
    if config:
        template.config = config
    if description:
        template.description = description

    await db.commit()
    await db.refresh(template)

    return template


@router.delete("/{template_id}")
async def delete_template(
    template_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a custom template"""
    result = await db.execute(
        select(Template).where(
            Template.id == template_id,
            Template.user_id == current_user.id
        )
    )
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found or access denied"
        )

    await db.delete(template)
    await db.commit()

    return {"message": "Template deleted"}
