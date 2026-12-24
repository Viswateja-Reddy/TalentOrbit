"""Interview bookmarking, personal notes, and revision collections service (Phase 10.3, Improvement 11)."""

from typing import Optional
import uuid

from fastapi import HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.interview import Interview, InterviewResponse
from models.interview_extensions import (
    InterviewBookmark,
    InterviewCollection,
    InterviewCollectionItem,
)
from models.user import User


def _serialize_bookmark(bm: InterviewBookmark) -> dict:
    return {
        "id": str(bm.id),
        "response_id": str(bm.response_id) if bm.response_id else None,
        "question_bank_id": bm.question_bank_id,
        "question_text": bm.question_text,
        "question_category": bm.question_category,
        "rubric_type": bm.rubric_type,
        "skill_names": bm.skill_names or [],
        "difficulty": bm.difficulty,
        "is_difficult": bm.is_difficult,
        "note": bm.note,
        "saved_improved_answer": bm.saved_improved_answer,
        "revision_attempts": bm.revision_attempts,
        "mastery_status": bm.mastery_status,
        "last_practiced_at": bm.last_practiced_at.isoformat() if bm.last_practiced_at else None,
        "created_at": bm.created_at.isoformat() if bm.created_at else None,
        "updated_at": bm.updated_at.isoformat() if bm.updated_at else None,
    }


async def create_bookmark(
    db: AsyncSession,
    *,
    user: User,
    response_id: Optional[uuid.UUID] = None,
    question_bank_id: Optional[str] = None,
    question_text: Optional[str] = None,
    question_category: Optional[str] = None,
    rubric_type: str = "technical",
    skill_names: Optional[list[str]] = None,
    difficulty: str = "medium",
    is_difficult: bool = False,
    note: Optional[str] = None,
) -> dict:
    if response_id is not None:
        row = (
            await db.execute(
                select(InterviewResponse)
                .join(Interview, Interview.id == InterviewResponse.interview_id)
                .where(InterviewResponse.id == response_id, Interview.user_id == user.id)
            )
        ).scalar_one_or_none()
        if row is None:
            raise HTTPException(status_code=404, detail="Interview question not found.")
        question_bank_id = row.question_bank_id
        question_text = row.question_text
        question_category = row.question_category
        rubric_type = row.rubric_type
        skill_names = row.skill_names
        difficulty = row.difficulty

        dup = (
            await db.execute(
                select(InterviewBookmark).where(
                    InterviewBookmark.user_id == user.id,
                    InterviewBookmark.response_id == response_id,
                )
            )
        ).scalar_one_or_none()
        if dup is not None:
            return _serialize_bookmark(dup)

    if question_bank_id:
        dup = (
            await db.execute(
                select(InterviewBookmark).where(
                    InterviewBookmark.user_id == user.id,
                    InterviewBookmark.question_bank_id == question_bank_id,
                )
            )
        ).scalar_one_or_none()
        if dup is not None:
            return _serialize_bookmark(dup)

    if not question_text or not question_text.strip():
        raise HTTPException(status_code=400, detail="Question text is required to create a bookmark.")

    bm = InterviewBookmark(
        user_id=user.id,
        response_id=response_id,
        question_bank_id=question_bank_id,
        question_text=question_text.strip(),
        question_category=question_category,
        rubric_type=rubric_type,
        skill_names=skill_names or [],
        difficulty=difficulty,
        is_difficult=is_difficult,
        note=note,
    )
    db.add(bm)
    await db.commit()
    await db.refresh(bm)
    return _serialize_bookmark(bm)


async def list_bookmarks(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    search: Optional[str] = None,
    difficulty: Optional[str] = None,
    is_difficult: Optional[bool] = None,
) -> list[dict]:
    stmt = select(InterviewBookmark).where(InterviewBookmark.user_id == user_id)
    if difficulty:
        stmt = stmt.where(InterviewBookmark.difficulty == difficulty)
    if is_difficult is not None:
        stmt = stmt.where(InterviewBookmark.is_difficult == is_difficult)
    stmt = stmt.order_by(desc(InterviewBookmark.updated_at))
    rows = (await db.execute(stmt)).scalars().all()
    items = [_serialize_bookmark(b) for b in rows]
    if search and search.strip():
        q = search.strip().lower()
        items = [
            i for i in items
            if q in i["question_text"].lower()
            or q in (i["note"] or "").lower()
            or any(q in s.lower() for s in i["skill_names"])
        ]
    return items


async def update_bookmark(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    bookmark_id: uuid.UUID,
    note: Optional[str] = None,
    is_difficult: Optional[bool] = None,
    saved_improved_answer: Optional[str] = None,
    mastery_status: Optional[str] = None,
) -> dict:
    bm = (
        await db.execute(
            select(InterviewBookmark).where(
                InterviewBookmark.id == bookmark_id, InterviewBookmark.user_id == user_id
            )
        )
    ).scalar_one_or_none()
    if bm is None:
        raise HTTPException(status_code=404, detail="Bookmark not found.")
    if note is not None:
        bm.note = note
    if is_difficult is not None:
        bm.is_difficult = is_difficult
    if saved_improved_answer is not None:
        bm.saved_improved_answer = saved_improved_answer
    if mastery_status is not None:
        bm.mastery_status = mastery_status
    await db.commit()
    await db.refresh(bm)
    return _serialize_bookmark(bm)


async def delete_bookmark(db: AsyncSession, *, user_id: uuid.UUID, bookmark_id: uuid.UUID) -> dict:
    bm = (
        await db.execute(
            select(InterviewBookmark).where(
                InterviewBookmark.id == bookmark_id, InterviewBookmark.user_id == user_id
            )
        )
    ).scalar_one_or_none()
    if bm is None:
        raise HTTPException(status_code=404, detail="Bookmark not found.")
    await db.delete(bm)
    await db.commit()
    return {"id": str(bookmark_id), "deleted": True}


async def list_collections(db: AsyncSession, *, user_id: uuid.UUID) -> list[dict]:
    cols = (
        await db.execute(
            select(InterviewCollection)
            .options(selectinload(InterviewCollection.items))
            .where(InterviewCollection.user_id == user_id)
            .order_by(InterviewCollection.name)
        )
    ).scalars().all()
    return [
        {
            "id": str(c.id),
            "name": c.name,
            "description": c.description,
            "bookmark_ids": [str(i.bookmark_id) for i in (c.items or [])],
            "item_count": len(c.items or []),
        }
        for c in cols
    ]


async def create_collection(
    db: AsyncSession, *, user_id: uuid.UUID, name: str, description: Optional[str] = None
) -> dict:
    clean = (name or "").strip()
    if not clean:
        raise HTTPException(status_code=400, detail="Collection name is required.")
    existing = (
        await db.execute(
            select(InterviewCollection).where(
                InterviewCollection.user_id == user_id, InterviewCollection.name == clean
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=409, detail="A collection with that name already exists.")
    col = InterviewCollection(user_id=user_id, name=clean, description=description)
    db.add(col)
    await db.commit()
    await db.refresh(col)
    return {"id": str(col.id), "name": col.name, "description": col.description, "bookmark_ids": [], "item_count": 0}


async def add_bookmark_to_collection(
    db: AsyncSession, *, user_id: uuid.UUID, collection_id: uuid.UUID, bookmark_id: uuid.UUID
) -> dict:
    col = (
        await db.execute(
            select(InterviewCollection).where(
                InterviewCollection.id == collection_id, InterviewCollection.user_id == user_id
            )
        )
    ).scalar_one_or_none()
    bm = (
        await db.execute(
            select(InterviewBookmark).where(
                InterviewBookmark.id == bookmark_id, InterviewBookmark.user_id == user_id
            )
        )
    ).scalar_one_or_none()
    if col is None or bm is None:
        raise HTTPException(status_code=404, detail="Collection or bookmark not found.")
    exists = (
        await db.execute(
            select(InterviewCollectionItem).where(
                InterviewCollectionItem.collection_id == collection_id,
                InterviewCollectionItem.bookmark_id == bookmark_id,
            )
        )
    ).scalar_one_or_none()
    if exists is None:
        db.add(InterviewCollectionItem(collection_id=collection_id, bookmark_id=bookmark_id))
        await db.commit()
    return {"collection_id": str(collection_id), "bookmark_id": str(bookmark_id), "added": True}


async def delete_collection(db: AsyncSession, *, user_id: uuid.UUID, collection_id: uuid.UUID) -> dict:
    col = (
        await db.execute(
            select(InterviewCollection).where(
                InterviewCollection.id == collection_id, InterviewCollection.user_id == user_id
            )
        )
    ).scalar_one_or_none()
    if col is None:
        raise HTTPException(status_code=404, detail="Collection not found.")
    await db.delete(col)
    await db.commit()
    return {"id": str(collection_id), "deleted": True}
