from copy import deepcopy
import hashlib
from pathlib import Path
import re
import socket

import pytest
import yaml

from wizbank_api_test.core.assertions import Assertor
from wizbank_api_test.core.case_loader import CaseLoader
from wizbank_api_test.core.case_normalizer import CaseNormalizer
from wizbank_api_test.core.case_validator import CaseValidator
from wizbank_api_test.core.endpoint_registry import EndpointRegistry


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENDPOINT_DIR = PROJECT_ROOT / "data" / "endpoints"
CASE_DIR = PROJECT_ROOT / "data" / "cases"

NEW_ENDPOINT_FILE = ENDPOINT_DIR / "course_lesson_lecturer_endpoints.yaml"
NEW_CASE_FILE = CASE_DIR / "course_lesson_lecturer_cases.yaml"
EXISTING_ENDPOINT_FILE = ENDPOINT_DIR / "course_lesson_endpoints.yaml"
EXISTING_CASE_FILE = CASE_DIR / "course_lesson_cases.yaml"

EXPECTED_ENDPOINT_HASH = (
    "B3B2E6DB8108C9EF4B36ADF5751A55A3D08F48B6DAACB6E76DB2DD7DFBFE0DE3"
)
EXPECTED_CASE_HASH = (
    "18006DEC8C15368D04B2378DF9FBEE9B814927576534460DAA05D851B700F8F4"
)
EXPECTED_EXISTING_ENDPOINT_HASH = (
    "74A7BAA1D7842D1D97C709C15D8DEB44AB75260B0D3AB0F00B940FF1C7C863E4"
)
EXPECTED_EXISTING_CASE_HASH = (
    "ED56C072DB158E8E6392D27EA76F78151C54CFE4DCC8D02D5E079E7703C5C09C"
)

ASSIGNED_ENDPOINT_ID = "EP_COURSE_LESSON_LECTURER_ASSIGNED_LIST"
CLASSROOM_ENDPOINT_ID = "EP_COURSE_LESSON_CLASSROOM_LECTURER_LIST"
ASSIGNED_CASE_ID = "WB_COURSE_LESSON_LECTURER_ASSIGNED_LIST_001"
CLASSROOM_CASE_ID = "WB_COURSE_LESSON_CLASSROOM_LECTURER_LIST_001"
ASSIGNED_PATH = "/app/v2/admin/course/lesson/lecturer/list"
CLASSROOM_PATH = "/app/v2/admin/course/lesson/classroom/lecturer/list"


class NetworkAccessForbidden(RuntimeError):
    pass


class FakeResponse:
    status_code = 200
    headers = {"Content-Type": "application/json"}

    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


@pytest.fixture(autouse=True)
def forbid_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise NetworkAccessForbidden(
            "Network access is forbidden in static contract tests"
        )

    blocked.__wb_network_guard__ = True
    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)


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


def _by_id(records):
    return {record["id"]: record for record in records}


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def _canonical_path(path):
    return re.sub(r"\{[^/{}]+\}", "{}", path)


def _new_cases():
    return _by_id(_read_yaml(NEW_CASE_FILE))


def test_new_yaml_identity_and_exact_contracts():
    assert _sha256(NEW_ENDPOINT_FILE) == EXPECTED_ENDPOINT_HASH
    assert _sha256(NEW_CASE_FILE) == EXPECTED_CASE_HASH

    assert _by_id(_read_yaml(NEW_ENDPOINT_FILE)) == {
        ASSIGNED_ENDPOINT_ID: {
            "id": ASSIGNED_ENDPOINT_ID,
            "name": "查询课时已分配讲师",
            "module": "培训管理/课程课时",
            "host": "Host-be",
            "method": "GET",
            "path": ASSIGNED_PATH,
            "auth": "admin",
        },
        CLASSROOM_ENDPOINT_ID: {
            "id": CLASSROOM_ENDPOINT_ID,
            "name": "查询课程可选讲师列表",
            "module": "培训管理/课程课时",
            "host": "Host-be",
            "method": "GET",
            "path": CLASSROOM_PATH,
            "auth": "admin",
        },
    }

    assert _new_cases() == {
        ASSIGNED_CASE_ID: {
            "id": ASSIGNED_CASE_ID,
            "enabled": False,
            "order": 238,
            "endpoint": ASSIGNED_ENDPOINT_ID,
            "depends_on": ["WB_COURSE_LESSON_001"],
            "priority": "P1",
            "owner": "QA",
            "case_type": "api",
            "name": "查询课时已分配讲师ID",
            "tags": [
                "readonly",
                "c7",
                "course-lesson",
                "lecturer",
                "s0-static",
                "security-review-required",
                "privacy-review-required",
            ],
            "params": {"encIlsId": "{{target_enc_ils_id}}"},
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
        },
        CLASSROOM_CASE_ID: {
            "id": CLASSROOM_CASE_ID,
            "enabled": False,
            "order": 239,
            "endpoint": CLASSROOM_ENDPOINT_ID,
            "priority": "P1",
            "owner": "QA",
            "case_type": "api",
            "name": "查询课程可选讲师列表",
            "tags": [
                "readonly",
                "c7",
                "course-lesson",
                "lecturer",
                "s0-static",
                "security-review-required",
                "privacy-review-required",
            ],
            "params": {
                "encItmId": "{{.lesson_course_enc_itm_id}}",
                "pageNum": 1,
                "pageSize": 10,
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
                    "expected_type": "dict",
                },
                {
                    "type": "json_path_type",
                    "expression": "$.data.list",
                    "expected_type": "list",
                },
            ],
        },
    }
    assert "depends_on" not in _new_cases()[CLASSROOM_CASE_ID]


def test_discovery_identity_and_existing_lesson_protection():
    assert _sha256(EXISTING_ENDPOINT_FILE) == EXPECTED_EXISTING_ENDPOINT_HASH
    assert _sha256(EXISTING_CASE_FILE) == EXPECTED_EXISTING_CASE_HASH

    endpoint_rows = []
    for path in sorted(ENDPOINT_DIR.rglob("*.yaml")):
        endpoint_rows.extend(_read_yaml(path))
    endpoint_ids = [row["id"] for row in endpoint_rows]
    endpoint_signatures = [
        (row["method"], _canonical_path(row["path"]))
        for row in endpoint_rows
    ]

    assert len(endpoint_ids) == len(set(endpoint_ids))
    assert len(endpoint_signatures) == len(set(endpoint_signatures))
    assert ASSIGNED_ENDPOINT_ID in endpoint_ids
    assert CLASSROOM_ENDPOINT_ID in endpoint_ids

    case_rows = []
    for path in sorted(CASE_DIR.rglob("*.yaml")):
        case_rows.extend(_read_yaml(path))
    case_ids = [row["id"] for row in case_rows]
    assert len(case_ids) == len(set(case_ids))
    assert ASSIGNED_CASE_ID in case_ids
    assert CLASSROOM_CASE_ID in case_ids

    existing_endpoints = _by_id(_read_yaml(EXISTING_ENDPOINT_FILE))
    assert existing_endpoints["EP_COURSE_LESSON_LIST"] == {
        "id": "EP_COURSE_LESSON_LIST",
        "name": "查询课程课时列表",
        "module": "培训管理/课程课时",
        "host": "Host-be",
        "method": "GET",
        "path": "/app/v2/admin/course/lesson/list",
        "auth": "admin",
    }
    assert existing_endpoints["EP_COURSE_LESSON_DETAIL"] == {
        "id": "EP_COURSE_LESSON_DETAIL",
        "name": "查询课时详情",
        "module": "培训管理/课程课时",
        "host": "Host-be",
        "method": "GET",
        "path": "/app/v2/admin/course/lesson/detail",
        "auth": "admin",
    }

    existing_cases = _by_id(_read_yaml(EXISTING_CASE_FILE))
    lesson_list = existing_cases["WB_COURSE_LESSON_001"]
    lesson_detail = existing_cases["WB_COURSE_LESSON_002"]
    assert lesson_list["enabled"] is False
    assert lesson_list["order"] == 73
    assert lesson_list["endpoint"] == "EP_COURSE_LESSON_LIST"
    assert lesson_list["extract"]["target_enc_ils_id"]["get"] == "enc_ils_id"
    assert lesson_detail["enabled"] is False
    assert lesson_detail["order"] == 74
    assert lesson_detail["endpoint"] == "EP_COURSE_LESSON_DETAIL"
    assert lesson_detail["depends_on"] == ["WB_COURSE_LESSON_001"]


def test_new_cases_normalize_and_validate_with_dependency():
    registry = EndpointRegistry(ENDPOINT_DIR)
    existing_list = CaseNormalizer.normalize_case(
        _by_id(_read_yaml(EXISTING_CASE_FILE))["WB_COURSE_LESSON_001"],
        registry,
    )
    new_cases = [
        CaseNormalizer.normalize_case(case, registry)
        for case in _read_yaml(NEW_CASE_FILE)
    ]

    assigned, classroom = new_cases
    assert assigned["_endpoint_id"] == ASSIGNED_ENDPOINT_ID
    assert assigned["path"] == ASSIGNED_PATH
    assert assigned["enabled"] is False
    assert assigned["depends_on"] == ["WB_COURSE_LESSON_001"]
    assert classroom["_endpoint_id"] == CLASSROOM_ENDPOINT_ID
    assert classroom["path"] == CLASSROOM_PATH
    assert classroom["enabled"] is False
    assert "depends_on" not in classroom
    CaseValidator.validate_all([existing_list, assigned, classroom])


def test_loader_excludes_both_new_disabled_cases(tmp_path):
    disabled_targets = deepcopy(_read_yaml(NEW_CASE_FILE))
    enabled_control = {
        "id": "WB_COURSE_LESSON_LECTURER_ENABLED_CONTROL",
        "enabled": True,
        "order": 999,
        "name": "Offline enabled lecturer control",
        "method": "GET",
        "path": "/offline/lecturer-control",
        "validate": [],
    }
    case_file = tmp_path / "lecturer_loader_cases.yaml"
    case_file.write_text(
        yaml.safe_dump(
            disabled_targets + [enabled_control],
            sort_keys=False,
            allow_unicode=True,
        ),
        encoding="utf-8",
    )

    loaded = CaseLoader.load_cases(tmp_path)

    assert [case["id"] for case in loaded] == [
        "WB_COURSE_LESSON_LECTURER_ENABLED_CONTROL"
    ]


@pytest.mark.parametrize(
    "target_name",
    ["socket.create_connection", "socket.socket.connect"],
)
def test_network_guard_raises_distinct_failure(target_name):
    assert not issubclass(NetworkAccessForbidden, AssertionError)

    if target_name == "socket.create_connection":
        guard = socket.create_connection
        assert getattr(guard, "__wb_network_guard__", False)
        with pytest.raises(NetworkAccessForbidden):
            guard(("127.0.0.1", 9), timeout=0.01)
    else:
        guard = socket.socket.connect
        assert getattr(guard, "__wb_network_guard__", False)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as connection:
            with pytest.raises(NetworkAccessForbidden):
                connection.connect(("127.0.0.1", 9))


@pytest.mark.parametrize("data", [[], ["SYNTHETIC_OPAQUE_ID_1"]])
def test_assigned_lecturer_synthetic_shapes(data):
    case = _new_cases()[ASSIGNED_CASE_ID]
    response = FakeResponse(
        {
            "code": 200,
            "message": "success",
            "data": data,
        }
    )

    Assertor.run_validations(response, case["validate"])
    assert isinstance(response.json()["data"], list)
    assert all(isinstance(item, str) for item in response.json()["data"])


@pytest.mark.parametrize(
    "rows",
    [
        [],
        [{"iti_ent_id_encrypt": "SYNTHETIC_OPAQUE_INSTRUCTOR"}],
    ],
)
def test_classroom_lecturer_synthetic_shapes(rows):
    case = _new_cases()[CLASSROOM_CASE_ID]
    response = FakeResponse(
        {
            "code": 200,
            "message": "success",
            "data": {"list": rows},
        }
    )

    Assertor.run_validations(response, case["validate"])
    assert isinstance(response.json()["data"], dict)
    assert isinstance(response.json()["data"]["list"], list)
    assert all(isinstance(row, dict) for row in response.json()["data"]["list"])


@pytest.mark.parametrize(
    ("case_id", "payload"),
    [
        (
            ASSIGNED_CASE_ID,
            {"code": 200, "message": "success", "data": "not-a-list"},
        ),
        (
            CLASSROOM_CASE_ID,
            {"code": 200, "message": "success", "data": []},
        ),
        (
            CLASSROOM_CASE_ID,
            {"code": 200, "message": "success", "data": {"list": {}}},
        ),
    ],
)
def test_synthetic_shape_rejections_are_jsonpath_failures(case_id, payload):
    case = _new_cases()[case_id]
    with pytest.raises(AssertionError, match="JSONPath"):
        Assertor.run_validations(FakeResponse(payload), case["validate"])
