# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Generic CRUD base class: business CRUD classes inherit it and implement their own queries."""

from typing import Any, Generic, TypeVar

from sqlalchemy.orm import Session

from models.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class CRUDBase(Generic[ModelType]):
    """Provides generic create/read/update/delete; upper layers must not write SQL or touch the Session directly."""

    def __init__(self, model: type[ModelType]) -> None:
        self.model = model

    def get(self, db: Session, pk: Any) -> ModelType | None:
        return db.get(self.model, pk)

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 100,
        **filters: Any,
    ) -> list[ModelType]:
        query = db.query(self.model)
        if filters:
            query = query.filter_by(**filters)
        return query.offset(skip).limit(limit).all()

    def create(self, db: Session, obj_in: dict[str, Any]) -> ModelType:
        obj = self.model(**obj_in)
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    def create_many(self, db: Session, objs_in: list[dict[str, Any]]) -> list[ModelType]:
        objs = [self.model(**data) for data in objs_in]
        db.add_all(objs)
        db.commit()
        return objs

    def update(self, db: Session, obj: ModelType, obj_in: dict[str, Any]) -> ModelType:
        for field, value in obj_in.items():
            setattr(obj, field, value)
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    def delete(self, db: Session, pk: Any) -> None:
        obj = db.get(self.model, pk)
        if obj is not None:
            db.delete(obj)
            db.commit()
