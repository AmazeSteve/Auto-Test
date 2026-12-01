from pathlib import Path
import hashlib
import shutil
import socket

import pytest
import requests.sessions
import yaml

from wizbank_api_test.core.case_loader import CaseLoader
from wizbank_api_test.core.case_normalizer import CaseNormalizer
from wizbank_api_test.core.case_validator import CaseValidator
from wizbank_api_test.core.endpoint_registry import EndpointRegistry


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENDPOINT_DIR = PROJECT_ROOT / "data" / "endpoints"
CASE_DIR = PROJECT_ROOT / "data" / "cases"
S0_ENDPOINT_FILE = (
    ENDPOINT_DIR / "learner_my_training_center_s0_endpoints.yaml"
)
S0_CASE_FILE = CASE_DIR / "learner_my_training_center_s0_cases.yaml"

EXPECTED_ENDPOINT_HASH = (
    "65D4DC161442C91F63C71476C32830F21250627717AB043B3E26062D59F28681"
)
EXPECTED_CASE_HASH = (
    "E31FDAB5A106F3D982E7FFAE9D15AE5C64AC2FABE743CD394E287E0ABD18A9FF"
)

ENDPOINT_ID = "EP_LEARNER_MY_TRAINING_CENTER_LIST"
CASE_ID = "WB_LEARNER_MY_TRAINING_CENTER_001"
PATH = "/app/v2/training-center/list-my-training-center"


@pytest.fixture(autouse=True)
def forbid_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Network access is forbidden in static contract tests")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(requests.sessions.Session, "send", blocked)


@pytest.fixture(autouse=True)
def isolate_endpoint_registry():
    previous = EndpointRegistry._instance
    EndpointRegistry._instance = None
    try:
        yield
    finally:
        EndpointRegistry._instance = previous


def _read_yaml(path):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, list)
    return data


def _single_endpoint():
    endpoints = _read_yaml(S0_ENDPOINT_FILE)
    assert len(endpoints) == 1
    return endpoints[0]


def _single_case():
    cases = _read_yaml(S0_CASE_FILE)
    assert len(cases) == 1
    return cases[0]


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def test_learner_training_center_yaml_identity_and_contract():
    assert _sha256(S0_ENDPOINT_FILE) == EXPECTED_ENDPOINT_HASH
    assert _sha256(S0_CASE_FILE) == EXPECTED_CASE_HASH

    assert _single_endpoint() == {
        "id": ENDPOINT_ID,
        "name": "List my training centers for learner",
        "module": "Learner Training Center",
        "host": "Host-be",
        "method": "GET",
        "path": PATH,
        "auth": "learner",
    }

    assert _single_case() == {
        "id": CASE_ID,
        "enabled": False,
        "order": 236,
        "endpoint": ENDPOINT_ID,
        "priority": "P1",
        "owner": "QA",
        "case_type": "api",
        "name": "Learner my training-center list disabled static contract",
        "tags": [
            "readonly",
            "c7",
            "learner-training-center",
            "s0-static",
            "security-review-required",
            "privacy-review-required",
        ],
        "validate": [
            {
                "type": "json_path_equals",
                "expression": "$.code",
                "expected": 200,
            },
            {
                "type": "json_path_equals",
                "expression": "$.message",
                "expected": "success",
            },
            {
                "type": "json_path_type",
                "expression": "$.data",
                "expected_type": "list",
            },
        ],
    }


def test_learner_training_center_normalizes_and_validates():
    case = _single_case()
    registry = EndpointRegistry(ENDPOINT_DIR)
    normalized = CaseNormalizer.normalize_case(case, registry)

    assert normalized["_endpoint_id"] == ENDPOINT_ID
    assert normalized["method"] == "GET"
    assert normalized["path"] == PATH
    assert normalized["host"] == "Host-be"
    assert normalized["auth"] == "learner"
    assert normalized["enabled"] is False
    assert "depends_on" not in normalized
    CaseValidator.validate_all([normalized])


def test_learner_training_center_case_loader_excludes_disabled_case(tmp_path):
    shutil.copyfile(S0_CASE_FILE, tmp_path / S0_CASE_FILE.name)
    loaded = CaseLoader.load_cases(tmp_path)
    assert loaded == []
