from __future__ import annotations

import ctypes
import ctypes.util
import hashlib
import hmac
import os
import sys
from pathlib import Path

from . import crypto

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
except Exception:
    AESGCM = ChaCha20Poly1305 = None


class VaultError(RuntimeError):
    pass


def _load_libcrypto():
    names = [ctypes.util.find_library("crypto")]
    if sys.platform == "win32":
        dlls = Path(sys.base_prefix) / "DLLs"
        names = [str(p) for p in dlls.glob("libcrypto-*.dll")] + names
    names += ["libcrypto.so.3", "libcrypto.so"]
    for name in filter(None, names):
        if sys.platform == "darwin" and name == "/usr/lib/libcrypto.dylib":
            continue
        try:
            lib = ctypes.CDLL(name)
            p, i, b = ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p
            lib.EVP_CIPHER_CTX_new.restype = p
            lib.EVP_aes_256_gcm.restype = p
            lib.EVP_CIPHER_CTX_free.argtypes = [p]
            lib.EVP_CipherInit_ex.argtypes = [p, p, p, b, b, i]
            lib.EVP_CIPHER_CTX_ctrl.argtypes = [p, i, i, p]
            lib.EVP_CipherUpdate.argtypes = [p, p, ctypes.POINTER(i), b, i]
            lib.EVP_CipherFinal_ex.argtypes = [p, p, ctypes.POINTER(i)]
            return lib
        except (OSError, AttributeError):
            continue
    return None


_LIB = None if AESGCM else _load_libcrypto()


def _openssl_gcm(key: bytes, nonce: bytes, data: bytes, aad: bytes, encrypt: bool) -> bytes:
    if _LIB is None:
        raise VaultError("AES-256-GCM is unavailable: install OpenSSL (libcrypto) or 'cryptography'")
    tag = b""
    if not encrypt:
        if len(data) < 16:
            raise VaultError("ciphertext too short")
        data, tag = data[:-16], data[-16:]
    ctx = _LIB.EVP_CIPHER_CTX_new()
    if not ctx:
        raise VaultError("OpenSSL context failed")

    def check(result):
        if result != 1:
            raise VaultError("authentication or cipher failure")

    try:
        n = ctypes.c_int(0)
        out = ctypes.create_string_buffer(len(data) + 32)
        check(_LIB.EVP_CipherInit_ex(ctx, _LIB.EVP_aes_256_gcm(), None, key, nonce, int(encrypt)))
        if aad:
            check(_LIB.EVP_CipherUpdate(ctx, None, ctypes.byref(n), aad, len(aad)))
        check(_LIB.EVP_CipherUpdate(ctx, out, ctypes.byref(n), data, len(data)))
        size = n.value
        if not encrypt:
            check(_LIB.EVP_CIPHER_CTX_ctrl(ctx, 0x11, 16, ctypes.create_string_buffer(tag, 16)))  # SET_TAG
        check(_LIB.EVP_CipherFinal_ex(ctx, ctypes.byref(out, size), ctypes.byref(n)))
        result = out.raw[: size + n.value]
        if encrypt:
            t = ctypes.create_string_buffer(16)
            check(_LIB.EVP_CIPHER_CTX_ctrl(ctx, 0x10, 16, t))  # GET_TAG
            result += t.raw
        return result
    finally:
        _LIB.EVP_CIPHER_CTX_free(ctx)


def gcm_seal(key: bytes, data: bytes, aad: bytes) -> bytes:
    nonce = os.urandom(12)
    if AESGCM:
        return nonce + AESGCM(key).encrypt(nonce, data, aad)
    return nonce + _openssl_gcm(key, nonce, data, aad, True)


def gcm_open(key: bytes, blob: bytes, aad: bytes) -> bytes:
    nonce, body = blob[:12], blob[12:]
    try:
        if AESGCM:
            return AESGCM(key).decrypt(nonce, body, aad)
        return _openssl_gcm(key, nonce, body, aad, False)
    except VaultError:
        raise
    except Exception:
        raise VaultError("authentication failed")


class Vault:
    def __init__(self, key_file: Path, may_create: bool):
        if not key_file.exists():
            if not may_create:
                raise VaultError(f"Master key missing: {key_file}. Restore it; a new key cannot read old data.")
            key_file.parent.mkdir(parents=True, exist_ok=True)
            try:
                fd = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
            except FileExistsError:
                pass
            else:
                with os.fdopen(fd, "wb") as f:
                    f.write(os.urandom(32))
                    f.flush()
                    os.fsync(f.fileno())
        master = key_file.read_bytes()
        if len(master) != 32:
            raise VaultError("Master key file is damaged")
        sub = lambda label: hmac.new(master, label, hashlib.sha256).digest()
        self._data, self._inner, self._outer, self._mac = (sub(x) for x in (b"data", b"inner", b"outer", b"mac"))
        gcm_seal(self._data, b"probe", b"")

    def seal(self, data: bytes, context: str) -> bytes:
        return b"A1" + gcm_seal(self._data, data, context.encode())

    def seal_secret(self, data: bytes, context: str) -> bytes:
        aad = context.encode()
        inner = gcm_seal(self._inner, data, aad)
        if ChaCha20Poly1305:
            nonce = os.urandom(12)
            return b"S1" + nonce + ChaCha20Poly1305(self._outer).encrypt(nonce, inner, aad)
        return b"S1" + crypto.aead_seal(self._outer, inner, aad)

    def open(self, blob: bytes, context: str) -> bytes:
        aad, kind, body = context.encode(), blob[:2], blob[2:]
        if kind == b"A1":
            return gcm_open(self._data, body, aad)
        if kind == b"S1":
            try:
                if ChaCha20Poly1305:
                    inner = ChaCha20Poly1305(self._outer).decrypt(body[:12], body[12:], aad)
                else:
                    inner = crypto.aead_open(self._outer, body, aad)
            except Exception:
                raise VaultError("authentication failed")
            return gcm_open(self._inner, inner, aad)
        raise VaultError("unknown ciphertext format")

    def mac(self, data: bytes) -> str:
        return hmac.new(self._mac, data, hashlib.sha256).hexdigest()
