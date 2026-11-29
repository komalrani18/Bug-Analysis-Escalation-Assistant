import pytest
from pydantic import ValidationError

from app.schemas.models import LLMTriage, TriageRequest
from tests.conftest import FAKE


def test_empty_request_rejected():
    with pytest.raises(ValidationError):
        TriageRequest()


def test_bucket_and_confidence_validated():
    d = FAKE.model_dump()
    with pytest.raises(ValidationError):
        LLMTriage(**{**d, "bucket": "Other"})
    with pytest.raises(ValidationError):
        LLMTriage(**{**d, "confidence": 1.5})
