# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log analysis report routes: predict count / preview / start / query / cancel.

Analysis runs in a background thread; the endpoint immediately returns running status, and the frontend polls report progress.
Reports belong only to the initiator: both list and detail are filtered by the current account.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from i18n.catalog import translate
from i18n.context import current_locale
from web_api.api.deps import get_current_admin, get_db
from web_api.schemas.common import PageData, ResponseModel
from web_api.schemas.log_analysis import (
    AnalysisPreviewOut,
    AnalysisReportOut,
    AnalysisStartRequest,
)
from web_api.service import log_analysis_service

router = APIRouter(prefix="/analysis-reports", tags=["Analysis Reports"])


@router.post("/predict", summary="Estimate the number of logs matching filters")
def predict(
    req: AnalysisStartRequest,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    return ResponseModel(data=log_analysis_service.predict_total(db, current, req))


@router.post("/preview", summary="Log preview (corner tab, latest 8)")
def preview(
    req: AnalysisStartRequest,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    data = log_analysis_service.preview(db, current, req)
    return ResponseModel(data=AnalysisPreviewOut.model_validate(data))


@router.post("", summary="Start analysis (runs in background, returns immediately)")
def start(
    req: AnalysisStartRequest,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    data = log_analysis_service.start_analysis(db, current, req)
    return ResponseModel(message=translate("ok.analysis_started", current_locale()), data=AnalysisReportOut.model_validate(data))


@router.get("", summary="Visible analysis reports (own + accessible projects')")
def list_reports(
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=200),
    mine: bool = False,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    rows, total = log_analysis_service.list_reports(
        db, current, skip=skip, limit=limit, mine=mine
    )
    items = [AnalysisReportOut.model_validate(r) for r in rows]
    return ResponseModel(
        data=PageData[AnalysisReportOut](items=items, total=total, skip=skip, limit=limit)
    )


@router.get("/{report_id}", summary="Analysis report detail (incl. groups and progress)")
def get_report(
    report_id: str,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    data = log_analysis_service.get_report(db, current, report_id)
    return ResponseModel(data=AnalysisReportOut.model_validate(data))


@router.post("/{report_id}/cancel", summary="Cancel analysis")
def cancel(
    report_id: str,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    data = log_analysis_service.cancel_report(db, current, report_id)
    return ResponseModel(message=translate("ok.cancelled", current_locale()), data=AnalysisReportOut.model_validate(data))
