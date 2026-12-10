# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""AI-assisted routes: use the currently active model provider to infer log parsing config / suggest which classifications to create.

- Requires a configured and enabled model provider, otherwise a readable business exception is returned
- Calls an external large model, which takes a long time; the frontend request timeout should be relaxed
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from web_api.api.deps import get_current_admin, get_db
from web_api.schemas.ai import (
    ClassificationSuggestOut,
    ClassificationSuggestRequest,
    FilenamePatternSuggestOut,
    FilenamePatternSuggestRequest,
    RuleSuggestOut,
    RuleSuggestRequest,
)
from web_api.schemas.common import ResponseModel
from web_api.service import admin_service, ai_service
from i18n.catalog import translate
from i18n.context import current_locale

router = APIRouter(prefix="/ai", tags=["AI Assist"])


@router.post("/rule_suggest", summary="Paste log text; AI infers rule engine config")
def rule_suggest(
    req: RuleSuggestRequest,
    _: object = Depends(get_current_admin),
) -> ResponseModel:
    result = ai_service.suggest_rule(req.log_text)
    return ResponseModel(
        message=translate("ok.ai_rule_filled", current_locale()), data=RuleSuggestOut.model_validate(result)
    )


@router.post("/classification_suggest", summary="Paste log text; AI suggests classifications")
def classification_suggest(
    req: ClassificationSuggestRequest,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    # Suggestions fold the project's rule / host path context into the model prompt, so project visibility must be checked first; otherwise it is unauthorized probing
    admin_service.ensure_project_readable(current, req.project_id)
    result = ai_service.suggest_classifications(db, req.project_id, req.log_text, req.requirement)
    return ResponseModel(
        message=translate("ok.ai_classification_count", current_locale(), count=len(result.items)),
        data=ClassificationSuggestOut.model_validate(result),
    )


@router.post("/filename_pattern_suggest", summary="From filename examples, AI infers a filename match regex")
def filename_pattern_suggest(
    req: FilenamePatternSuggestRequest,
    _: object = Depends(get_current_admin),
) -> ResponseModel:
    result = ai_service.suggest_filename_pattern(req.include_names, req.exclude_names)
    return ResponseModel(
        message=translate("ok.ai_filename_generated", current_locale()),
        data=FilenamePatternSuggestOut.model_validate(result),
    )
