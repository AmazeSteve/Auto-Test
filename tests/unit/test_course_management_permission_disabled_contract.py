from copy import deepcopy
import hashlib
import json
from pathlib import Path
import socket

import pytest
import requests
import requests.sessions
import yaml

from wizbank_api_test.core.assertions import Assertor
from wizbank_api_test.core.case_loader import CaseLoader
from wizbank_api_test.core.case_normalizer import CaseNormalizer
from wizbank_api_test.core.case_validator import CaseValidator
from wizbank_api_test.core.endpoint_registry import EndpointRegistry


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENDPOINT_DIR = PROJECT_ROOT / "data" / "endpoints"
CASE_DIR = PROJECT_ROOT / "data" / "cases"
ENDPOINT_FILE = ENDPOINT_DIR / "course_management_permission_endpoints.yaml"
CASE_FILE = CASE_DIR / "course_management_permission_cases.yaml"

EXPECTED_ENDPOINT_HASH = (
    "FCD88AE3A1364501FBB8A2936A4EF4D6CCFCD7FDDC9A124C8567F8D81302709A"
)
EXPECTED_CASE_HASH = (
    "E25FA9CA19FCACB56F958C850D5A4977349D7100EE71AB0F5FDB4A53F9B30677"
)

ENDPOINT_ID = "EP_COURSE_MANAGEMENT_PERMISSION"
CASE_ID = "WB_COURSE_MANAGEMENT_PERMISSION_001"
PATH = "/app/v2/admin/course/course-management/permission"


class NetworkAccessForbidden(RuntimeError):
    pass


@pytest.fixture(autouse=True)
def forbid_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise NetworkAccessForbidden(
            "Network access is forbidden in static contract tests"
        )

    blocked.__wb_network_guard__ = True
    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)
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
    endpoints = _read_yaml(ENDPOINT_FILE)
    assert len(endpoints) == 1
    return endpoints[0]


def _single_case():
    cases = _read_yaml(CASE_FILE)
    assert len(cases) == 1
    return cases[0]


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def _json_response(payload):
    response = requests.Response()
    response.status_code = 200
    response.headers["Content-Type"] = "application/json"
    response._content = json.dumps(payload).encode("utf-8")
    return response


def test_course_management_permission_yaml_identity_and_contract():
    assert _sha256(ENDPOINT_FILE) == EXPECTED_ENDPOINT_HASH
    assert _sha256(CASE_FILE) == EXPECTED_CASE_HASH

    assert _single_endpoint() == {
        "id": ENDPOINT_ID,
        "name": "Query course management permission",
        "module": "Course Management",
        "host": "Host-be",
        "method": "GET",
        "path": PATH,
        "auth": "admin",
    }

    assert _single_case() == {
        "id": CASE_ID,
        "enabled": False,
        "order": 237,
        "endpoint": ENDPOINT_ID,
        "priority": "P1",
        "owner": "QA",
        "case_type": "api",
        "name": "Course management permission disabled static contract",
        "tags": [
            "readonly",
            "c7",
            "course-management",
            "s0-static",
            "security-review-required",
        ],
        "params": {
            "ftnExtId": "FTN_AMD_TM_INTEGRATED_COURSE",
        },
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
                "expected_type": "bool",
            },
        ],
    }


def test_course_management_permission_normalizes_and_validates():
    case = _single_case()
    registry = EndpointRegistry(ENDPOINT_DIR)
    normalized = CaseNormalizer.normalize_case(case, registry)

    assert normalized["_endpoint_id"] == ENDPOINT_ID
    assert normalized["method"] == "GET"
    assert normalized["path"] == PATH
    assert normalized["host"] == "Host-be"
    assert normalized["auth"] == "admin"
    assert normalized["enabled"] is False
    assert normalized["params"] == {
        "ftnExtId": "FTN_AMD_TM_INTEGRATED_COURSE",
    }
    assert "depends_on" not in normalized
    CaseValidator.validate_all([normalized])


def test_course_management_permission_loader_excludes_disabled_case(tmp_path):
    disabled_target = deepcopy(_single_case())
    enabled_control = {
        "id": "WB_COURSE_MANAGEMENT_PERMISSION_ENABLED_CONTROL",
        "enabled": True,
        "order": 999,
        "name": "Offline enabled loader control",
        "method": "GET",
        "path": "/offline/control",
        "validate": [],
    }
    case_file = tmp_path / "permission_loader_cases.yaml"
    case_file.write_text(
        yaml.safe_dump(
            [disabled_target, enabled_control],
            sort_keys=False,
            allow_unicode=True,
        ),
        encoding="utf-8",
    )

    loaded = CaseLoader.load_cases(tmp_path)

    assert [case["id"] for case in loaded] == [
        "WB_COURSE_MANAGEMENT_PERMISSION_ENABLED_CONTROL"
    ]


@pytest.mark.parametrize(
    "target_name",
    [
        "socket.create_connection",
        "socket.socket.connect",
        "requests.sessions.Session.send",
    ],
)
def test_network_guard_raises_distinct_failure(target_name):
    assert not issubclass(NetworkAccessForbidden, AssertionError)

    if target_name == "socket.create_connection":
        guard = socket.create_connection
        assert getattr(guard, "__wb_network_guard__", False)
        with pytest.raises(NetworkAccessForbidden):
            guard(("127.0.0.1", 9), timeout=0.01)
    elif target_name == "socket.socket.connect":
        guard = socket.socket.connect
        assert getattr(guard, "__wb_network_guard__", False)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as connection:
            with pytest.raises(NetworkAccessForbidden):
                connection.connect(("127.0.0.1", 9))
    else:
        guard = requests.sessions.Session.send
        assert getattr(guard, "__wb_network_guard__", False)
        request = requests.Request(
            method="GET",
            url="http://127.0.0.1/",
        ).prepare()
        with pytest.raises(NetworkAccessForbidden):
            requests.sessions.Session().send(request, timeout=0.01)


@pytest.mark.parametrize("permission_value", [True, False])
def test_course_management_permission_accepts_boolean_data(permission_value):
    case = _single_case()
    response = _json_response(
        {
            "code": 200,
            "message": "success",
            "data": permission_value,
        }
    )

    Assertor.run_validations(response, case["validate"])


@pytest.mark.parametrize("invalid_data", ["true", 0, 1, None])
def test_course_management_permission_rejects_non_boolean_data(invalid_data):
    case = _single_case()
    response = _json_response(
        {
            "code": 200,
            "message": "success",
            "data": invalid_data,
        }
    )

    with pytest.raises(AssertionError, match="JSONPath"):
        Assertor.run_validations(response, case["validate"])


def test_course_management_permission_rejects_missing_data():
    case = _single_case()
    response = _json_response({"code": 200, "message": "success"})

    with pytest.raises(AssertionError, match="JSONPath"):
        Assertor.run_validations(response, case["validate"])


@pytest.mark.parametrize(
    "payload",
    [
        {"code": 201, "message": "success", "data": True},
        {"message": "success", "data": True},
        {"code": 200, "message": "failed", "data": True},
        {"code": 200, "data": True},
    ],
)
def test_course_management_permission_rejects_invalid_envelope(payload):
    case = _single_case()
    response = _json_response(payload)

    with pytest.raises(AssertionError, match="JSONPath"):
        Assertor.run_validations(response, case["validate"])
