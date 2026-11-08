"""Allure / 日志敏感信息脱敏工具。

R4 增强：全面覆盖业务数据脱敏，保护所有持久化边界。
"""

import copy
import re
from typing import Any, Set


class SensitiveDataRedactor:
    """脱敏认证字段和用户 PII，并保护业务数据不被持久化。

    设计原则：
    - 运行时保持完整真实数据
    - 仅在持久化边界进行脱敏
    - 默认不保留业务值
    - 支持嵌套结构和数组
    """

    REDACTED = "<REDACTED>"
    BUSINESS_VALUE_REDACTED = "<BUSINESS_VALUE>"

    # 认证相关敏感字段
    SENSITIVE_AUTH_KEYS = {
        "cookie",
        "set_cookie",
        "authorization",
        "password",
        "userpassword",
        "usr_pwd",
        "pwd",
        "token",
        "access_token",
        "refresh_token",
        "client_secret",
        "api_key",
        "apikey",
        "secret",
        "admin_cookie",
        "session_id",
        "sessionid",
    }

    # 用户 PII 字段
    SENSITIVE_PII_KEYS = {
        "usr_ste_usr_id",
        "usr_display_bil",
        "usr_nickname",
        "usr_bday",
        "usr_email",
        "usr_tel_1",
        "usr_fax_1",
        "usr_extra_2",
        "usr_id",
        "usr_ent_id",
        "usr_name",
        "user_name",
        "username",
        "creator",
        "owner",
        "create_user",
        "update_user",
    }

    # 业务标识符字段 - 加密ID和业务ID
    BUSINESS_ID_KEYS = {
        "enc_tcr_id",
        "enc_tnd_id",
        "enc_itm_id",
        "enc_res_id",
        "enc_usr_id",
        "enc_etc_id",
        "enc_crr_id",
        "enc_usg_id",
        "enc_que_id",
        "enc_obj_id",
        "enc_parent_id",
        "tcr_id",
        "tnd_id",
        "itm_id",
        "res_id",
        "usr_id",
        "etc_id",
        "crr_id",
        "usg_id",
        "que_id",
        "obj_id",
        "parent_id",
        "tnd_code",
        "itm_code",
        "res_code",
        "etc_code",
        "usg_code",
    }

    # 业务名称和描述字段
    BUSINESS_NAME_KEYS = {
        "tnd_title",
        "tnd_desc",
        "tcr_title",
        "tcr_desc",
        "itm_title",
        "itm_desc",
        "res_title",
        "res_desc",
        "etc_title",
        "etc_desc",
        "usg_title",
        "usg_desc",
        "que_title",
        "que_desc",
        "title",
        "desc",
        "description",
        "name",
        "label",
    }

    # 组织架构字段 - 这些字段包含嵌套业务数据，需要递归处理而不是简单替换
    ORGANIZATION_STRUCTURAL_KEYS = {
        "children",
        "ancestors",
        "parent",
        "path",
    }

    # 组织元数据字段 - 这些是组织名称，应该被脱敏
    ORGANIZATION_METADATA_KEYS = {
        "group_name",
        "org_name",
        "department",
        "enterprise",
    }

    @classmethod
    def _is_auth_sensitive_key(cls, key) -> bool:
        normalized = str(key).strip().lower().replace("-", "_")

        if normalized in cls.SENSITIVE_AUTH_KEYS:
            return True

        if "cookie" in normalized:
            return True

        if normalized.endswith("_token"):
            return True

        if normalized.endswith("_password"):
            return True

        return False

    @classmethod
    def _is_pii_sensitive_key(cls, key) -> bool:
        normalized = str(key).strip().lower().replace("-", "_")
        return normalized in cls.SENSITIVE_PII_KEYS

    @classmethod
    def _is_business_id_key(cls, key) -> bool:
        normalized = str(key).strip().lower().replace("-", "_")

        if normalized in cls.BUSINESS_ID_KEYS:
            return True

        if normalized.startswith("enc_") and normalized.endswith("_id"):
            return True

        if normalized.endswith("_id") and not normalized.startswith("session"):
            return True

        return False

    @classmethod
    def _is_business_name_key(cls, key) -> bool:
        normalized = str(key).strip().lower().replace("-", "_")

        if normalized in cls.BUSINESS_NAME_KEYS:
            return True

        if normalized.endswith("_title") or normalized.endswith("_desc"):
            return True

        return False

    @classmethod
    def _is_organization_structural_key(cls, key) -> bool:
        """检查是否为组织架构结构字段。

        这些字段包含嵌套的业务数据，需要递归处理其内容，而不是直接替换整个值。
        """
        normalized = str(key).strip().lower().replace("-", "_")
        return normalized in cls.ORGANIZATION_STRUCTURAL_KEYS

    @classmethod
    def _is_organization_metadata_key(cls, key) -> bool:
        """检查是否为组织元数据字段。

        这些是组织的名称、部门等，应该被脱敏。
        """
        normalized = str(key).strip().lower().replace("-", "_")
        return normalized in cls.ORGANIZATION_METADATA_KEYS

    @classmethod
    def _is_any_sensitive_key(cls, key) -> bool:
        return (
            cls._is_auth_sensitive_key(key)
            or cls._is_pii_sensitive_key(key)
            or cls._is_business_id_key(key)
            or cls._is_business_name_key(key)
            or cls._is_organization_metadata_key(key)
        )

    @classmethod
    def redact(cls, value):
        """递归脱敏所有敏感字段。

        对于组织架构结构字段（children, ancestors等），保留结构但脱敏内容。
        对于业务ID和名称字段，使用BUSINESS_VALUE_REDACTED标记。
        对于认证和PII字段，使用REDACTED标记。
        """
        if isinstance(value, dict):
            result = {}
            for key, item in value.items():
                # 特殊处理 restore_payload
                if str(key).strip().lower() == "restore_payload" and isinstance(item, dict):
                    payload = item.get("payload")
                    result[key] = {
                        "target": cls.redact(item.get("target")),
                        "field_count": len(payload) if isinstance(payload, dict) else 0,
                        "keys": sorted(payload) if isinstance(payload, dict) else [],
                    }
                # 组织架构结构字段：保留结构，递归脱敏内容
                elif cls._is_organization_structural_key(key):
                    result[key] = cls.redact(item)
                # 认证敏感字段
                elif cls._is_auth_sensitive_key(key):
                    result[key] = cls.REDACTED
                # 用户PII字段
                elif cls._is_pii_sensitive_key(key):
                    result[key] = cls.REDACTED
                # 业务ID字段
                elif cls._is_business_id_key(key):
                    result[key] = cls.BUSINESS_VALUE_REDACTED
                # 业务名称字段
                elif cls._is_business_name_key(key):
                    result[key] = cls.BUSINESS_VALUE_REDACTED
                # 组织元数据字段
                elif cls._is_organization_metadata_key(key):
                    result[key] = cls.BUSINESS_VALUE_REDACTED
                # 递归处理嵌套结构
                else:
                    result[key] = cls.redact(item)
            return result

        if isinstance(value, list):
            return [cls.redact(item) for item in value]

        if isinstance(value, tuple):
            return tuple(cls.redact(item) for item in value)

        # 字符串值：检查是否包含URL或业务标识符模式
        if isinstance(value, str):
            return cls._redact_string_value(value)

        return copy.deepcopy(value)

    @classmethod
    def _redact_string_value(cls, value: str) -> str:
        """脱敏字符串中的敏感信息。"""
        if not isinstance(value, str):
            return value

        # 1. Redact URL parameters
        def redact_url_params(match):
            param_name = match.group(1)
            if cls._is_any_sensitive_key(param_name):
                return f"{param_name}={cls.BUSINESS_VALUE_REDACTED}"
            return match.group(0)

        value = re.sub(
            r'([a-zA-Z_][a-zA-Z0-9_]*)=([^&\s]+)',
            redact_url_params,
            value
        )

        # 2. Redact common sensitive patterns in plain text
        # Pattern: keyword followed by space and value (e.g., "Bearer token_value")
        sensitive_prefixes = [
            'bearer', 'token', 'cookie', 'session', 'authorization',
            'password', 'secret', 'key', 'credential'
        ]
        for prefix in sensitive_prefixes:
            pattern = rf'({prefix}\s+)(\S+)'
            value = re.sub(pattern, rf'\1{cls.BUSINESS_VALUE_REDACTED}', value, flags=re.IGNORECASE)

        # 3. Redact canary/test markers and diagnostic patterns
        canary_pattern = r'([A-Z_]+CANARY[A-Z_]*)'
        value = re.sub(canary_pattern, cls.BUSINESS_VALUE_REDACTED, value)

        # Also redact diagnostic/test patterns
        diagnostic_patterns = [
            r'[A-Z_]+DIAGNOSTIC[A-Z_]*',  # DIAGNOSTIC_*, *_DIAGNOSTIC
            r'[A-Z_]*SECRET[A-Z_]*',      # *_SECRET_*, SECRET_*
            r'[A-Z_]*TOKEN[A-Z_]*',       # *_TOKEN_*, TOKEN_*
            r'[A-Z_]*SESSION[A-Z_]*',     # *_SESSION_*, SESSION_*
            r'[A-Z_]*PASSWORD[A-Z_]*',    # *_PASSWORD_*, PASSWORD_*
        ]
        for pattern in diagnostic_patterns:
            value = re.sub(pattern, cls.BUSINESS_VALUE_REDACTED, value)

        # 4. Redact any word that looks like a sensitive value pattern
        # (long alphanumeric strings that might be tokens/IDs)
        long_token_pattern = r'\b([A-Za-z0-9]{32,})\b'
        value = re.sub(long_token_pattern, cls.BUSINESS_VALUE_REDACTED, value)


        # 5. Redact dictionary-like string patterns with sensitive keys
        # Match patterns like {'key': 'value'} or {"key": "value"}
        def redact_dict_value(match):
            quote1 = match.group(1)
            key = match.group(2)
            quote3 = match.group(3)
            val = match.group(4)
            
            if cls._is_any_sensitive_key(key):
                return f"{quote1}{key}{quote1}: {quote3}{cls.BUSINESS_VALUE_REDACTED}{quote3}"
            return match.group(0)
        
        # Match Python dict style: {'key': 'value'} or {"key": "value"}
        value = re.sub(
            r"(['\"])([a-zA-Z_][a-zA-Z0-9_]*)\1\s*:\s*(['\"])([^'\"]*)\3",
            redact_dict_value,
            value
        )

        return value

    @classmethod
    def redact_for_display(cls, value, preserve_structure: bool = True):
        """为显示目的脱敏，保留结构但不保留业务值。"""
        if not preserve_structure:
            if isinstance(value, dict):
                return f"<dict with {len(value)} keys>"
            elif isinstance(value, list):
                return f"<list with {len(value)} items>"
            elif isinstance(value, str):
                return f"<string length {len(value)}>"
            else:
                return f"<{type(value).__name__}>"

        return cls.redact(value)

    @classmethod
    def sanitize_assertion_message(cls, message: str, response_data: Any = None) -> str:
        """清理Assertion失败消息中的敏感信息。
        
        先应用通用字符串脱敏规则，再处理特定的response=模式。
        """
        # First, apply general string redaction to catch business data
        message = cls._redact_string_value(message)
        
        # Then handle response= pattern specifically
        if response_data is not None and "response=" in message:
            if isinstance(response_data, dict):
                type_info = f"<dict with {len(response_data)} keys>"
            elif isinstance(response_data, list):
                type_info = f"<list with {len(response_data)} items>"
            else:
                type_info = f"<{type(response_data).__name__}>"
            message = re.sub(
                r'response=\{.*?\}',
                f'response={type_info}',
                message,
                flags=re.DOTALL
            )
            message = re.sub(
                r'response=\[.*?\]',
                f'response={type_info}',
                message,
                flags=re.DOTALL
            )
            message = re.sub(
                r'response=".*?"',
                f'response={type_info}',
                message,
                flags=re.DOTALL
            )

        return message
