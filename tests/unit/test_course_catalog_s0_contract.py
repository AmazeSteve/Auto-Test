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
S0_ENDPOINT_FILE = ENDPOINT_DIR / "course_catalog_s0_endpoints.yaml"
S0_CASE_FILE = CASE_DIR / "course_catalog_s0_cases.yaml"

EXPECTED_ENDPOINT_HASH = (
    "438C55BB2AC60E509BC46ABBC63256D5052E78E9FD1AE5AB4CC7B56F58AE97EF"
)
EXPECTED_CASE_HASH = (
    "D49FF5D3A5D6D3092046599B3B7EFAE6F4E25A72ED6F6CB22C36825757733797"
)

S0_ENDPOINT_PATHS = {
    "EP_COURSE_CATALOG_INDEX_LIST": (
        "GET",
        "/app/v2/admin/course/course-catalog/list",
    ),
    "EP_COURSE_CATALOG_AEITEM_SEARCH": (
        "GET",
        "/app/v2/admin/course/course-catalog/list/aeitem/search",
    ),
    "EP_COURSE_CATALOG_ADVANCED_AEITEM_SEARCH": (
        "POST",
        "/app/v2/admin/course/course-catalog/list/aeitem/advanced_search",
    ),
    "EP_COURSE_CATALOG_TREE_GENERAL": (
        "GET",
        "/app/v2/admin/course/course-catalog/tree",
    ),
    "EP_COURSE_CATALOG_TREE_LIST_BY_TCR": (
        "GET",
        "/app/v2/admin/course/course-catalog/tree/list",
    ),
    "EP_TRAINING_CENTER_TREE_LIST": (
        "GET",
        "/app/v2/training/training_center/tree/list",
    ),
}

# Derived from wizbank_api_test(20261130-042856).zip.
# Additive registry growth is allowed; baseline membership and fields are
# immutable regression protection. Changing a protected record requires a
# separately authorized, reviewed baseline update.
BASELINE_ENDPOINT_IDENTITIES = {
    "EP_COURSE_CATALOG_ADVANCED_AEITEM_SEARCH": (
        "POST",
        "/app/v2/admin/course/course-catalog/list/aeitem/advanced_search",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_CATALOG_AEITEM_SEARCH": (
        "GET",
        "/app/v2/admin/course/course-catalog/list/aeitem/search",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_CATALOG_DETAIL": (
        "GET",
        "/app/v2/admin/course/course-catalog/detail",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_CATALOG_INDEX_LIST": (
        "GET",
        "/app/v2/admin/course/course-catalog/list",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_CATALOG_SEARCH_MANAGE": (
        "GET",
        "/app/v2/admin/course/course-catalog/list/search",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_CATALOG_TREE_GENERAL": (
        "GET",
        "/app/v2/admin/course/course-catalog/tree",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_CATALOG_TREE_LIST": (
        "GET",
        "/app/v2/admin/course/course-catalog/tree/list/itemisnot",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_CATALOG_TREE_LIST_BY_TCR": (
        "GET",
        "/app/v2/admin/course/course-catalog/tree/list",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_LESSON_DETAIL": (
        "GET",
        "/app/v2/admin/course/lesson/detail",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_LESSON_LIST": (
        "GET",
        "/app/v2/admin/course/lesson/list",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_MANAGEMENT_DETAIL": (
        "GET",
        "/app/v2/admin/course/course-management/{encItemId}",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_MANAGEMENT_LIST": (
        "POST",
        "/app/v2/admin/course/course-management/list",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_MANAGEMENT_VERIFICATION": (
        "GET",
        "/app/v2/admin/course/course-management/verification/{encItemId}",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_RESULT_EVALUATION_RECORD": (
        "GET",
        "/app/v2/admin/course/result-management/evaluation-record",
        "Host-be",
        "admin",
    ),
    "EP_COURSE_RESULT_EVALUATION_RECORD_COUNT": (
        "GET",
        "/app/v2/admin/course/result-management/evaluation-record-count",
        "Host-be",
        "admin",
    ),
    "EP_EVALUATING_RESULT_ASS_LIST": (
        "GET",
        "/app/v2/admin/course/evaluating/result/ass/list",
        "Host-be",
        "admin",
    ),
    "EP_EVALUATING_RESULT_MODULE_LIST": (
        "GET",
        "/app/v2/admin/course/evaluating/result/module/list",
        "Host-be",
        "admin",
    ),
    "EP_EVALUATING_TEST_STATISTICS": (
        "GET",
        "/app/v2/admin/course/evaluating/test/statistics",
        "Host-be",
        "admin",
    ),
    "EP_EVALUATING_TEST_USER_LIST": (
        "GET",
        "/app/v2/admin/course/evaluating/test/user/list",
        "Host-be",
        "admin",
    ),
    "EP_SERVICE_SYS_PERMISSION_STATUS": (
        "GET",
        "/app/v2/service/sysPermission/status",
        "Host-be",
        "admin",
    ),
    "EP_SUBSCRIBE_REPORT_CPT_HAS_SYS_FUNCTION": (
        "GET",
        "/app/v2/report/subscribe-report/cptHasSysFunction",
        "Host-be",
        "admin",
    ),
    "EP_SYSTEM_SETTING_VOD_GET": (
        "GET",
        "/app/v2/system/setting/vod/get",
        "Host-be",
        "admin",
    ),
    "EP_SYS_MODULE_PERMISSION_ENABLE_AUTHORITY": (
        "GET",
        "/app/sysModulePermission/getEnableAuthority",
        "Host-be",
        "admin",
    ),
    "EP_TRAINING_CENTER_TREE": (
        "GET",
        "/app/v2/training/training_center/tree",
        "Host-be",
        "admin",
    ),
    "EP_TRAINING_CENTER_TREE_LIST": (
        "GET",
        "/app/v2/training/training_center/tree/list",
        "Host-be",
        "admin",
    ),
    "EP_USER_AC_ENTITY_ROLE_BY_ENT_ID": (
        "GET",
        "/app/v2/admin/user/acRole/acEntityRole/ByEntId",
        "Host-be",
        "admin",
    ),
    "EP_USER_AC_ROLE_FUNCTION_BY_FTN_EXT_ID": (
        "GET",
        "/app/v2/admin/user/acRole/acRoleFunction/ByFtnExtId",
        "Host-be",
        "admin",
    ),
    "EP_USER_GET_FORM": (
        "POST",
        "/app/v2/admin/user/get_user_excel_form",
        "Host-be",
        "admin",
    ),
    "EP_USER_GRADE_TREE": (
        "GET",
        "/app/v2/admin/user/user_grade/plugin/tree",
        "Host-be",
        "admin",
    ),
    "EP_USER_GROUP_ANCESTORS": (
        "POST",
        "/app/v2/admin/user/user_group/ancestors",
        "Host-be",
        "admin",
    ),
    "EP_USER_GROUP_DETAIL": (
        "GET",
        "/app/v2/admin/user/user_group/detail/{{target_usg_ent_id}}",
        "Host-be",
        "admin",
    ),
    "EP_USER_GROUP_MAINTENANCE": (
        "POST",
        "/app/v2/admin/user/user_group/maintenance",
        "Host-be",
        "admin",
    ),
    "EP_USER_GROUP_RELATION": (
        "GET",
        "/app/v2/admin/user/user_manager/group/{{target_usr_ent_id}}",
        "Host-be",
        "admin",
    ),
    "EP_USER_GROUP_ROOT": (
        "GET",
        "/app/v2/admin/user/user_group/0",
        "Host-be",
        "admin",
    ),
    "EP_USER_GROUP_SIMPLE_INFO": (
        "GET",
        "/app/v2/admin/user/user_group/simple/{{target_usg_ent_id}}",
        "Host-be",
        "admin",
    ),
    "EP_USER_GROUP_TREE": (
        "GET",
        "/app/v2/admin/user/user_group/plugin/tree",
        "Host-be",
        "admin",
    ),
    "EP_USER_GROUP_USERS": (
        "GET",
        "/app/v2/admin/user/user_group/user/{{target_usg_ent_id}}",
        "Host-be",
        "admin",
    ),
    "EP_USER_MANAGER_PURVIEW": (
        "GET",
        "/app/v2/admin/user/user_manager/purview/{{target_usr_ent_id}}",
        "Host-be",
        "admin",
    ),
    "EP_USER_POSITION_TREE": (
        "GET",
        "/app/v2/admin/user/user_position/plugin/tree",
        "Host-be",
        "admin",
    ),
    "EP_USER_PREVIEW": (
        "GET",
        "/app/v2/admin/user/user_manager/preview/{{first_usr_ent_id}}",
        "Host-be",
        "admin",
    ),
    "EP_USER_ROLE_LIST": (
        "POST",
        "/app/v2/admin/user/list_current_ac_role",
        "Host-be",
        "admin",
    ),
    "EP_USER_SINGLE_FUNCTION": (
        "GET",
        "/app/user/single/function",
        "Host-be",
        "admin",
    ),
    "EP_USER_TAG_COMMON_LIST": (
        "GET",
        "/app/v2/admin/usertag/commonList",
        "Host-be",
        "admin",
    ),
    "EP_USER_UPDATE": (
        "POST",
        "/app/v2/admin/user/upd_user",
        "Host-be",
        "admin",
    ),
}

BASELINE_CASE_IDENTITIES = {
    "DEMO_POST_FORM_001": (None, False),
    "DEMO_POST_JSON_001": (None, False),
    "WB_CATALOG_ADVANCED_AEITEM_SEARCH_001": (
        "EP_COURSE_CATALOG_ADVANCED_AEITEM_SEARCH",
        False,
    ),
    "WB_CATALOG_AEITEM_SEARCH_TA_001": (
        "EP_COURSE_CATALOG_AEITEM_SEARCH",
        False,
    ),
    "WB_CATALOG_INDEX_LIST_001": ("EP_COURSE_CATALOG_INDEX_LIST", False),
    "WB_CATALOG_TREE_GENERAL_TA_001": (
        "EP_COURSE_CATALOG_TREE_GENERAL",
        False,
    ),
    "WB_CATALOG_TREE_LIST_001": ("EP_COURSE_CATALOG_TREE_LIST_BY_TCR", False),
    "WB_COURSE_CATALOG_DETAIL_001": ("EP_COURSE_CATALOG_DETAIL", True),
    "WB_COURSE_CATALOG_SEARCH_MANAGE_001": (
        "EP_COURSE_CATALOG_SEARCH_MANAGE",
        False,
    ),
    "WB_COURSE_CATALOG_SEARCH_MANAGE_R1B_001": (
        "EP_COURSE_CATALOG_SEARCH_MANAGE",
        True,
    ),
    "WB_COURSE_CATALOG_SEARCH_PRODUCER_001": (
        "EP_COURSE_CATALOG_SEARCH_MANAGE",
        True,
    ),
    "WB_COURSE_LESSON_001": ("EP_COURSE_LESSON_LIST", False),
    "WB_COURSE_LESSON_002": ("EP_COURSE_LESSON_DETAIL", False),
    "WB_LRM_ASS_STATISTICS_001": ("EP_EVALUATING_TEST_STATISTICS", False),
    "WB_LRM_ASS_USER_LIST_001": ("EP_EVALUATING_RESULT_ASS_LIST", False),
    "WB_LRM_CATALOG_TREE_001": ("EP_COURSE_CATALOG_TREE_LIST", False),
    "WB_LRM_COMPLETION_RECORD_001": (
        "EP_COURSE_RESULT_EVALUATION_RECORD",
        False,
    ),
    "WB_LRM_COMPLETION_RECORD_COUNT_001": (
        "EP_COURSE_RESULT_EVALUATION_RECORD_COUNT",
        False,
    ),
    "WB_LRM_COURSE_DETAIL_001": ("EP_COURSE_MANAGEMENT_DETAIL", False),
    "WB_LRM_COURSE_DETAIL_CLASSROOM_PARENT_001": (
        "EP_COURSE_MANAGEMENT_DETAIL",
        False,
    ),
    "WB_LRM_COURSE_LIST_001": ("EP_COURSE_MANAGEMENT_LIST", False),
    "WB_LRM_COURSE_VERIFY_001": ("EP_COURSE_MANAGEMENT_VERIFICATION", False),
    "WB_LRM_EVAL_MODULE_LIST_001": (
        "EP_EVALUATING_RESULT_MODULE_LIST",
        False,
    ),
    "WB_LRM_SEC_ASS_LIST_NO_AUTH_001": (
        "EP_EVALUATING_RESULT_ASS_LIST",
        False,
    ),
    "WB_LRM_SEC_ASS_STATUS_NO_AUTH_001": (
        "EP_EVALUATING_RESULT_ASS_LIST",
        False,
    ),
    "WB_LRM_SEC_COURSE_AUTH_MISSING_001": (
        "EP_COURSE_RESULT_EVALUATION_RECORD",
        False,
    ),
    "WB_LRM_SEC_COURSE_AUTH_MISSING_002": (
        "EP_COURSE_RESULT_EVALUATION_RECORD_COUNT",
        False,
    ),
    "WB_LRM_SEC_MODULE_LIST_NO_AUTH_001": (
        "EP_EVALUATING_RESULT_MODULE_LIST",
        False,
    ),
    "WB_LRM_SEC_PERM_NULL_001": ("EP_COURSE_MANAGEMENT_LIST", False),
    "WB_LRM_SEC_SORT_ALLOWLIST_001": (
        "EP_COURSE_RESULT_EVALUATION_RECORD",
        False,
    ),
    "WB_LRM_SEC_TEST_STATS_NO_AUTH_001": (
        "EP_EVALUATING_TEST_STATISTICS",
        False,
    ),
    "WB_LRM_TCR_TREE_001": ("EP_TRAINING_CENTER_TREE", False),
    "WB_LRM_TST_STATISTICS_001": ("EP_EVALUATING_TEST_STATISTICS", False),
    "WB_LRM_TST_USER_LIST_001": ("EP_EVALUATING_TEST_USER_LIST", False),
    "WB_SUBSCRIBE_REPORT_CPT_HAS_SYS_FUNCTION_001": (
        "EP_SUBSCRIBE_REPORT_CPT_HAS_SYS_FUNCTION",
        True,
    ),
    "WB_SYSTEM_SETTING_VOD_GET_001": ("EP_SYSTEM_SETTING_VOD_GET", True),
    "WB_SYS_MODULE_PERMISSION_ENABLE_AUTHORITY_001": (
        "EP_SYS_MODULE_PERMISSION_ENABLE_AUTHORITY",
        True,
    ),
    "WB_TRAINING_CENTER_TREE_CV_001": ("EP_TRAINING_CENTER_TREE", True),
    "WB_TRAINING_CENTER_TREE_LIST_001": (
        "EP_TRAINING_CENTER_TREE_LIST",
        False,
    ),
    "WB_USER_001": ("EP_USER_PREVIEW", True),
    "WB_USER_002": ("EP_USER_GROUP_RELATION", True),
    "WB_USER_003": ("EP_USER_ROLE_LIST", True),
    "WB_USER_004": ("EP_USER_GET_FORM", True),
    "WB_USER_ACL_001": ("EP_USER_AC_ROLE_FUNCTION_BY_FTN_EXT_ID", True),
    "WB_USER_ACL_002": ("EP_USER_AC_ENTITY_ROLE_BY_ENT_ID", True),
    "WB_USER_ACL_003": ("EP_SERVICE_SYS_PERMISSION_STATUS", True),
    "WB_USER_ACL_004": ("EP_USER_SINGLE_FUNCTION", True),
    "WB_USER_DESTRUCTIVE_DEMO_001": ("EP_USER_UPDATE", True),
    "WB_USER_DESTRUCTIVE_ROLLBACK_001": ("EP_USER_UPDATE", True),
    "WB_USER_DESTRUCTIVE_VERIFY_001": ("EP_USER_GET_FORM", True),
    "WB_USER_DESTRUCTIVE_VERIFY_ROLLBACK_001": ("EP_USER_GET_FORM", True),
    "WB_USER_GROUP_001": ("EP_USER_GROUP_ROOT", True),
    "WB_USER_GROUP_002": ("EP_USER_GROUP_TREE", True),
    "WB_USER_GROUP_003": ("EP_USER_GROUP_DETAIL", True),
    "WB_USER_GROUP_004": ("EP_USER_GROUP_USERS", True),
    "WB_USER_GROUP_005": ("EP_USER_GROUP_SIMPLE_INFO", True),
    "WB_USER_PAGE_001": ("EP_USER_TAG_COMMON_LIST", True),
    "WB_USER_PAGE_002": ("EP_USER_TAG_COMMON_LIST", True),
    "WB_USER_PAGE_003": ("EP_USER_TAG_COMMON_LIST", True),
    "WB_USER_PAGE_004": ("EP_USER_TAG_COMMON_LIST", True),
    "WB_USER_PERMISSION_001": ("EP_USER_MANAGER_PURVIEW", True),
    "WB_USER_PERMISSION_002": ("EP_USER_GROUP_MAINTENANCE", True),
    "WB_USER_REF_001": ("EP_USER_GRADE_TREE", True),
    "WB_USER_REF_002": ("EP_USER_POSITION_TREE", True),
    "WB_USER_REF_003": ("EP_USER_TAG_COMMON_LIST", True),
    "WB_USER_REF_004": ("EP_USER_GROUP_ANCESTORS", True),
    "WB_USER_SEARCH_001": ("EP_USER_TAG_COMMON_LIST", True),
    "WB_USER_SEARCH_002": ("EP_USER_TAG_COMMON_LIST", True),
}


@pytest.fixture(autouse=True)
def forbid_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Network access is forbidden in S0 contract tests")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(requests.sessions.Session, "send", blocked)


def _read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _s0_cases():
    return _read_yaml(S0_CASE_FILE)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def test_s0_yaml_identity_and_registry_census():
    assert _sha256(S0_ENDPOINT_FILE) == EXPECTED_ENDPOINT_HASH
    assert _sha256(S0_CASE_FILE) == EXPECTED_CASE_HASH

    endpoints = []
    for path in sorted(ENDPOINT_DIR.rglob("*.yaml")):
        data = _read_yaml(path)
        if isinstance(data, list):
            endpoints.extend(row for row in data if isinstance(row, dict))

    cases = []
    for path in sorted(CASE_DIR.rglob("*.yaml")):
        data = _read_yaml(path)
        if isinstance(data, list):
            cases.extend(row for row in data if isinstance(row, dict))

    experiments = []
    for path in sorted((PROJECT_ROOT / "data" / "experiments").glob("*.yaml")):
        data = _read_yaml(path)
        if isinstance(data, list):
            experiments.extend(row for row in data if isinstance(row, dict))

    endpoint_ids = [row.get("id") for row in endpoints if row.get("id")]
    endpoint_identities = {
        row["id"]: (
            row.get("method"),
            row.get("path"),
            row.get("host"),
            row.get("auth"),
        )
        for row in endpoints
        if row.get("id")
    }
    signatures = [
        (row.get("method"), row.get("path"))
        for row in endpoints
        if row.get("method") and row.get("path")
    ]
    case_ids = [row.get("id") for row in cases if row.get("id")]
    case_identities = {
        row["id"]: (row.get("endpoint"), row.get("enabled"))
        for row in cases
        if row.get("id")
    }

    # Registry growth must not invalidate independent S0 contract checks.
    # Keep the historical baseline and exact uniqueness, without freezing totals.
    assert len(endpoint_ids) >= 44
    assert len(set(endpoint_ids)) == len(endpoint_ids)
    assert len(set(signatures)) == len(signatures)
    assert len(case_ids) >= 68
    assert len(set(case_ids)) == len(case_ids)
    assert sum(row.get("enabled") is not False for row in cases) >= 36
    assert sum(row.get("enabled") is False for row in cases) >= 32
    assert len(experiments) == 4
    assert BASELINE_ENDPOINT_IDENTITIES.items() <= endpoint_identities.items()
    assert BASELINE_CASE_IDENTITIES.items() <= case_identities.items()

    s0_rows = [row for row in endpoints if row.get("id") in S0_ENDPOINT_PATHS]
    assert len(s0_rows) == 6
    assert {(row["id"], row["method"], row["path"]) for row in s0_rows} == {
        (endpoint_id, method, path)
        for endpoint_id, (method, path) in S0_ENDPOINT_PATHS.items()
    }
    assert all(row["host"] == "Host-be" and row["auth"] == "admin" for row in s0_rows)


def test_s0_disabled_cases_normalize_and_pass_validator():
    registry = EndpointRegistry(ENDPOINT_DIR)
    normalized = []
    for row in _s0_cases():
        normalized.append(CaseNormalizer.normalize_case(row, registry))

    assert len(normalized) == 6
    assert all(row["enabled"] is False for row in normalized)
    assert all("depends_on" not in row for row in normalized)
    assert {row["_endpoint_id"] for row in normalized} == set(S0_ENDPOINT_PATHS)
    CaseValidator.validate_all(normalized)


def test_s0_request_and_assertion_contracts():
    cases = {row["id"]: row for row in _s0_cases()}

    index = cases["WB_CATALOG_INDEX_LIST_001"]
    assert index["params"] == {
        "encTcrId": "",
        "pageNum": 1,
        "pageSize": 10,
        "orderBy": "tnd_id desc",
    }
    assert "json" not in index and "data" not in index and "files" not in index

    ta_search = cases["WB_CATALOG_AEITEM_SEARCH_TA_001"]
    assert "learnerFlag" not in ta_search["params"]
    assert "isLearner" not in ta_search["params"]
    assert ta_search["params"]["itm_code"] == "s0-static-ta-search"
    assert ta_search["params"]["itm_exam_ind"] == ""
    assert ta_search["params"]["enc_tcr_id"] == ""
    assert ta_search["params"]["enc_tnd_id"] == ""

    advanced = cases["WB_CATALOG_ADVANCED_AEITEM_SEARCH_001"]
    assert set(advanced["json"]) == {
        "itm_code",
        "itm_title",
        "itm_title_accurate",
        "itm_type",
        "itm_status_on",
        "itm_status_off",
        "tcrIds",
        "tndIds",
        "page_num",
        "page_size",
        "sort_field",
        "sort_mode",
    }
    assert advanced["json"]["tcrIds"] == []
    assert advanced["json"]["tndIds"] == []
    assert "tcrIdsLong" not in advanced["json"]
    assert "tndIdsLong" not in advanced["json"]
    assert "enc_tcr" not in advanced["json"]
    assert "enc_tnd" not in advanced["json"]

    tree_general = cases["WB_CATALOG_TREE_GENERAL_TA_001"]
    assert "params" not in tree_general
    assert "json" not in tree_general

    tree_list = cases["WB_CATALOG_TREE_LIST_001"]
    assert tree_list["params"] == {"encTcrId": "", "tndStatus": "ALL"}

    training = cases["WB_TRAINING_CENTER_TREE_LIST_001"]
    assert "params" not in training
    assert "json" not in training

    allowed = set(CaseValidator.VALIDATION_RULE_ALLOWED_KEYS)
    for case in cases.values():
        for rule in case.get("validate", []):
            assert rule["type"] in allowed
            if rule["type"] == "json_path_type":
                assert rule.get("expected_type") in {
                    "dict",
                    "list",
                    "str",
                    "int",
                    "float",
                    "bool",
                    "none",
                }


def test_case_loader_excludes_disabled_s0_cases(tmp_path):
    shutil.copyfile(S0_CASE_FILE, tmp_path / S0_CASE_FILE.name)
    loaded = CaseLoader.load_cases(tmp_path, ENDPOINT_DIR)
    assert loaded == []
