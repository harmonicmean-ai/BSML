"""Conversion built-in functions for ColdFusion compatibility (Phase 3).

Handles type conversions, encoding, hashing, encryption, and UUID generation.
"""

import base64
import hashlib
import uuid
from typing import Any

from bsml.builtins import register_builtin
from bsml.runtime.type_coercion import cf_to_string


# ---------------------------------------------------------------------------
# String / number conversion
# ---------------------------------------------------------------------------


def _cf_to_string(value: Any) -> str:
    """CF ToString(value) - explicit conversion to string."""
    return cf_to_string(value)


def _cf_val(value: Any) -> int | float:
    """CF Val(value) - delegates to numeric_funcs._cf_val via the registry.

    This is registered as a convenience alias; the canonical implementation
    lives in numeric_funcs.
    """
    # Import locally to avoid circular dependency at module level
    from bsml.builtins.numeric_funcs import _cf_val as _numeric_val
    return _numeric_val(value)


# ---------------------------------------------------------------------------
# Base64 encoding / decoding
# ---------------------------------------------------------------------------


def _cf_to_base64(value: Any, encoding: Any = "utf-8") -> str:
    """CF ToBase64(value[, encoding]) - convert a string or binary value to Base64."""
    enc: str = cf_to_string(encoding)
    if isinstance(value, (bytes, bytearray)):
        return base64.b64encode(value).decode("ascii")
    s: str = cf_to_string(value)
    return base64.b64encode(s.encode(enc)).decode("ascii")


def _cf_to_binary(value: Any) -> bytes:
    """CF ToBinary(value) - convert a Base64 string to binary data."""
    s: str = cf_to_string(value)
    return base64.b64decode(s)


def _cf_binary_decode(value: Any, encoding: Any) -> bytes:
    """CF BinaryDecode(string, encoding) - decode a string to binary using specified encoding.

    encoding: hex, base64, uu
    """
    s: str = cf_to_string(value)
    enc: str = cf_to_string(encoding).upper()
    if enc == "HEX":
        return bytes.fromhex(s)
    elif enc == "BASE64":
        return base64.b64decode(s)
    elif enc == "UU":
        import binascii
        return binascii.a2b_uu(s)
    else:
        raise ValueError(f"BinaryDecode(): unsupported encoding '{enc}'")


def _cf_binary_encode(value: Any, encoding: Any) -> str:
    """CF BinaryEncode(binary, encoding) - encode binary data to a string.

    encoding: hex, base64, uu
    """
    if not isinstance(value, (bytes, bytearray)):
        raise TypeError(f"BinaryEncode(): expected binary data, got {type(value).__name__}")
    enc: str = cf_to_string(encoding).upper()
    if enc == "HEX":
        return value.hex().upper()
    elif enc == "BASE64":
        return base64.b64encode(value).decode("ascii")
    elif enc == "UU":
        import binascii
        return binascii.b2a_uu(value).decode("ascii")
    else:
        raise ValueError(f"BinaryEncode(): unsupported encoding '{enc}'")


# ---------------------------------------------------------------------------
# Charset encoding / decoding
# ---------------------------------------------------------------------------


def _cf_charset_decode(value: Any, encoding: Any) -> bytes:
    """CF CharsetDecode(string, encoding) - decode a string to binary using the specified charset."""
    s: str = cf_to_string(value)
    enc: str = cf_to_string(encoding)
    return s.encode(enc)


def _cf_charset_encode(value: Any, encoding: Any) -> str:
    """CF CharsetEncode(binary, encoding) - encode binary data to a string using the specified charset."""
    if not isinstance(value, (bytes, bytearray)):
        raise TypeError(f"CharsetEncode(): expected binary data, got {type(value).__name__}")
    enc: str = cf_to_string(encoding)
    return value.decode(enc)


# ---------------------------------------------------------------------------
# URL encoding (delegates to string_funcs implementations)
# ---------------------------------------------------------------------------


def _cf_url_decode(value: Any) -> str:
    """CF URLDecode(string) - delegates to string_funcs implementation."""
    from bsml.builtins.string_funcs import _cf_url_decode as _string_url_decode
    return _string_url_decode(value)


def _cf_url_encoded_format(value: Any) -> str:
    """CF URLEncodedFormat(string) - delegates to string_funcs implementation."""
    from bsml.builtins.string_funcs import _cf_url_encoded_format as _string_url_encode
    return _string_url_encode(value)


# ---------------------------------------------------------------------------
# Hashing
# ---------------------------------------------------------------------------


def _cf_hash(value: Any, algorithm: Any = "MD5", encoding: Any = "utf-8") -> str:
    """CF Hash(string[, algorithm][, encoding]) - compute a hash of the string.

    Supported algorithms: MD5, SHA, SHA-256, SHA-384, SHA-512.
    Returns uppercase hex string.
    """
    s: str = cf_to_string(value)
    enc: str = cf_to_string(encoding)
    algo: str = cf_to_string(algorithm).upper().replace("-", "")

    algo_map: dict[str, str] = {
        "MD5": "md5",
        "SHA": "sha1",
        "SHA1": "sha1",
        "SHA256": "sha256",
        "SHA384": "sha384",
        "SHA512": "sha512",
    }
    hash_name: str | None = algo_map.get(algo)
    if hash_name is None:
        raise ValueError(f"Hash(): unsupported algorithm '{algorithm}'")

    h = hashlib.new(hash_name)
    h.update(s.encode(enc))
    return h.hexdigest().upper()


# ---------------------------------------------------------------------------
# Encryption / Decryption (simplified placeholder)
# ---------------------------------------------------------------------------


def _cf_encrypt(string: Any, key: Any, algorithm: Any = "CFMX_COMPAT", encoding: Any = "UU") -> str:
    """CF Encrypt(string, key[, algorithm][, encoding]) - simplified XOR-based encryption.

    This is a simplified implementation for CFMX_COMPAT mode.
    Production systems should use proper encryption libraries.
    """
    s: str = cf_to_string(string)
    k: str = cf_to_string(key)
    if not k:
        raise ValueError("Encrypt(): key must not be empty")
    result_bytes: list[int] = []
    for i, ch in enumerate(s):
        key_char: int = ord(k[i % len(k)])
        result_bytes.append(ord(ch) ^ key_char)
    encrypted: bytes = bytes(result_bytes)
    return base64.b64encode(encrypted).decode("ascii")


def _cf_decrypt(string: Any, key: Any, algorithm: Any = "CFMX_COMPAT", encoding: Any = "UU") -> str:
    """CF Decrypt(string, key[, algorithm][, encoding]) - simplified XOR-based decryption.

    Reverses the simplified Encrypt() above.
    """
    s: str = cf_to_string(string)
    k: str = cf_to_string(key)
    if not k:
        raise ValueError("Decrypt(): key must not be empty")
    encrypted: bytes = base64.b64decode(s)
    result_chars: list[str] = []
    for i, byte_val in enumerate(encrypted):
        key_char: int = ord(k[i % len(k)])
        result_chars.append(chr(byte_val ^ key_char))
    return "".join(result_chars)


# ---------------------------------------------------------------------------
# UUID
# ---------------------------------------------------------------------------


def _cf_create_uuid() -> str:
    """CF CreateUUID() - generate a UUID in CF format (8-4-4-16 hex digits, uppercase)."""
    u: str = uuid.uuid4().hex.upper()
    # CF UUID format: 8-4-4-16 (not standard 8-4-4-4-12)
    return f"{u[0:8]}-{u[8:12]}-{u[12:16]}-{u[16:32]}"


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register() -> None:
    """Register all conversion built-in functions."""
    register_builtin("TOSTRING", _cf_to_string)
    register_builtin("TOBASE64", _cf_to_base64)
    register_builtin("TOBINARY", _cf_to_binary)
    register_builtin("BINARYDECODE", _cf_binary_decode)
    register_builtin("BINARYENCODE", _cf_binary_encode)
    register_builtin("CHARSETDECODE", _cf_charset_decode)
    register_builtin("CHARSETENCODE", _cf_charset_encode)
    register_builtin("URLDECODE", _cf_url_decode)
    register_builtin("URLENCODEDFORMAT", _cf_url_encoded_format)
    register_builtin("HASH", _cf_hash)
    register_builtin("ENCRYPT", _cf_encrypt)
    register_builtin("DECRYPT", _cf_decrypt)
    register_builtin("CREATEUUID", _cf_create_uuid)
