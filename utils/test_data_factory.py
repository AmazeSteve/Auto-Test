"""运行期测试数据提供器。

职责边界：
1. 稳定测试夹具值，例如目标测试用户名，从环境变量读取。
2. 临时变更值，例如 destructive Case 的显示名称，按运行生成唯一值。
3. 不负责模板解析，也不读取/修改 Effect 状态。
"""
from datetime import  datetime
import os
import  re
import secrets

class TestDataFactory:
    """生成或提供 YAML 可引用的测试数据"""
    DEFAULT_TEST_USERNAME = "ee-Rey-15" #暂时硬编码
    DEFAULT_TEST_PREFIX = "api-test"

    @classmethod
    def supported_keys(cls)-> set[str]:
        return {
            "test_username",
            "unique_display_name",
            "catalog_target_title",
            "lesson_course_enc_itm_id",
            "lesson_target_title",
            "course_target_title",
            "course_tcr_target_title",
            "test_module_target_title",
            "assignment_module_target_title",
        }

    @classmethod
    def resolve(cls, key: str):
        providers = {
            "test_username": cls.test_username,
            "unique_display_name": cls.unique_display_name,
           "catalog_target_title": cls.catalog_target_title,
            "lesson_course_enc_itm_id": cls.lesson_course_enc_itm_id,
            "lesson_target_title": cls.lesson_target_title,
            "course_target_title": cls.course_target_title,
            "course_tcr_target_title": cls.course_tcr_target_title,
            "test_module_target_title": cls.test_module_target_title,
            "assignment_module_target_title": cls.assignment_module_target_title,
        }
        provider = providers.get(key)
        if provider is None:
            supported = ", ".join(sorted(providers))
            raise ValueError(
                f"不支持的测试数据键: {key}，可用值: {supported}"
            )
        return provider()
    @classmethod
    def test_username(cls) -> str:
        """稳定测试用户标识，可通过 TEST_USERNAME 覆盖。"""
        value = os.getenv("TEST_USERNAME", cls.DEFAULT_TEST_USERNAME).strip()
        if not value:
            raise ValueError("TEST_USERNAME 不能为空")
        return value

    @classmethod
    def course_target_title(cls) -> str:
        """Target Course title for Course Management validation."""
        value = os.getenv("COURSE_TARGET_TITLE", "").strip()
        if not value:
            raise ValueError("COURSE_TARGET_TITLE environment variable not set - required for Course Management validation")
        return value

    @classmethod
    def course_tcr_target_title(cls) -> str:
        """Target Training Center title for Course Management validation."""
        value = os.getenv("COURSE_TCR_TARGET_TITLE", "").strip()
        if not value:
            raise ValueError("COURSE_TCR_TARGET_TITLE environment variable not set - required for Course Management validation")
        return value

    @classmethod
    def test_module_target_title(cls) -> str:
        """Target TST module title for Course Learning Result validation."""
        value = os.getenv("TEST_MODULE_TARGET_TITLE", "").strip()
        if not value:
            raise ValueError("TEST_MODULE_TARGET_TITLE environment variable not set - required for TST validation")
        return value

    @classmethod
    def assignment_module_target_title(cls) -> str:
        """Target ASS module title for Course Learning Result validation."""
        value = os.getenv("ASSIGNMENT_MODULE_TARGET_TITLE", "").strip()
        if not value:
            raise ValueError("ASSIGNMENT_MODULE_TARGET_TITLE environment variable not set - required for ASS validation")
        return value

    @classmethod
    def catalog_target_title(cls) -> str:
        """Target catalog title for Course Catalog Search validation.
        Can be overridden via CATALOG_TARGET_TITLE environment variable.
        Must match exactly one active catalog in the test environment.
        """
        value = os.getenv("CATALOG_TARGET_TITLE", "").strip()
        if not value:
            raise ValueError("CATALOG_TARGET_TITLE environment variable not set - required for Course Catalog Search validation")
        return value

    @classmethod
    def unique_display_name(cls) -> str:
        """生成本次 pytest 进程内用于状态变更验证的唯一显示名称。"""
        raw_prefix = os.getenv("TEST_PREFIX", cls.DEFAULT_TEST_PREFIX).strip()
        prefix = cls._sanitize_prefix(raw_prefix or cls.DEFAULT_TEST_PREFIX)

        timestamp = datetime.now().strftime("%m%d%H%M%S")
        suffix = secrets.token_hex(2)

        # 保持值短小，降低碰到业务字段长度限制的概率。
        return f"{prefix}-disp-{timestamp}-{suffix}"
    @classmethod
    def lesson_course_enc_itm_id(cls) -> str:
        """Target Course encrypted ID for Lesson List validation.
        Can be overridden via LESSON_COURSE_ENC_ITM_ID environment variable.
        Must match an existing Course that contains target Lesson.
        """
        value = os.getenv("LESSON_COURSE_ENC_ITM_ID", "").strip()
        if not value:
            raise ValueError("LESSON_COURSE_ENC_ITM_ID environment variable not set - required for Course Lesson validation")
        return value

    @classmethod
    def lesson_target_title(cls) -> str:
        """Target Lesson title for Course Lesson List/Detail validation.
        Can be overridden via LESSON_TARGET_TITLE environment variable.
        Must match exactly one Lesson in the target Course.
        """
        value = os.getenv("LESSON_TARGET_TITLE", "").strip()
        if not value:
            raise ValueError("LESSON_TARGET_TITLE environment variable not set - required for Course Lesson validation")
        return value


    @staticmethod
    def _sanitize_prefix(value: str) -> str:
        value = re.sub(r"\s+", "-", value.strip())
        value = re.sub(r"[^0-9A-Za-z_.-]", "", value)
        value = value.strip("-._")
        return value[:24] or "api-test"
