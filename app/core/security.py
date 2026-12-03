"""Cryptographic, password hashing, JWT authentication, and token revocation utilities."""

import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import threading
import time
from typing import Any, Dict, Optional
import uuid

from cryptography.hazmat.primitives import padding as sym_padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import jwt


class TokenRevocationStore:
    """Thread-safe in-memory TTL blocklist for revoked JWT IDs (`jti`).

    Provides O(1) lookup with opportunistic expiration pruning so logged-out
    access tokens cannot be replayed prior to natural expiry. Can be replaced
    by a Redis-backed implementation in multi-worker production deployments.
    """

    def __init__(self, *, max_entries: int = 50_000) -> None:
        self._lock = threading.Lock()
        self._revoked: Dict[str, float] = {}
        self._max_entries = max_entries

    def _prune_locked(self, now: float) -> None:
        expired = [jti for jti, exp_ts in self._revoked.items() if exp_ts <= now]
        for jti in expired:
            del self._revoked[jti]

    def revoke(self, jti: str, *, expires_at: float) -> None:
        """Record a token `jti` as revoked until `expires_at` (epoch seconds)."""
        if not jti:
            return
        now = time.time()
        if expires_at <= now:
            return
        with self._lock:
            self._prune_locked(now)
            if len(self._revoked) >= self._max_entries:
                oldest_key = min(self._revoked, key=self._revoked.get)
                del self._revoked[oldest_key]
            self._revoked[jti] = expires_at

    def is_revoked(self, jti: str) -> bool:
        """Return True if the given `jti` is currently revoked."""
        if not jti:
            return False
        now = time.time()
        with self._lock:
            exp_ts = self._revoked.get(jti)
            if exp_ts is None:
                return False
            if exp_ts <= now:
                del self._revoked[jti]
                return False
            return True


class SecurityService:
    """Provides authenticated PII encryption, salted password hashing, and JWTs.

    Security design:
        * PII (e.g., Resident Registration Numbers) uses AES-256-GCM with a fresh
          96-bit CSPRNG nonce per encryption, paired with a keyed HMAC-SHA256 blind
          index prefix (`v2:<hmac_hex>:<b64_nonce_ct>`) so exact-match lookups work
          without leaking plaintext or reusing static IVs.
        * Passwords use PBKDF2-HMAC-SHA256 with a 128-bit random salt and 600,000
          iterations (OWASP recommendation) verified in constant time.
        * Legacy pre-migration fallbacks (zero-IV AES-CBC or plaintext seed rows)
          are controlled by `allow_legacy_crypto` and strictly disabled in production.
        * Access tokens embed a unique `jti` claim supporting immediate server-side
          revocation upon logout.
    """

    PII_VERSION_PREFIX = "v2"
    PASSWORD_SCHEME = "pbkdf2_sha256"
    PBKDF2_ITERATIONS = 600_000
    NONCE_LENGTH = 12

    def __init__(
        self,
        *,
        secret_key: str,
        encryption_key: str,
        legacy_aes_key: str = "keykey",
        jwt_algorithm: str = "HS256",
        jwt_expire_minutes: int = 60,
        allow_legacy_crypto: bool = True,
        revocation_store: Optional[TokenRevocationStore] = None,
    ) -> None:
        """Initialize derived cryptographic keys for encryption, indexing, and JWTs."""
        self._secret_key = secret_key
        self._jwt_algorithm = jwt_algorithm
        self._jwt_expire_minutes = jwt_expire_minutes
        self._allow_legacy_crypto = allow_legacy_crypto
        self._revocation_store = revocation_store or TokenRevocationStore()

        # Separate domain-bound 256-bit subkeys for encryption vs blind indexing
        self._enc_key = hashlib.sha256(f"enc:{encryption_key}".encode("utf-8")).digest()
        self._index_key = hashlib.sha256(f"idx:{encryption_key}".encode("utf-8")).digest()
        self._legacy_key = hashlib.sha256(legacy_aes_key.encode("utf-8")).digest()
        self._aesgcm = AESGCM(self._enc_key)

    @property
    def allow_legacy_crypto(self) -> bool:
        """Return whether legacy plaintext / AES-CBC verification fallback is enabled."""
        return self._allow_legacy_crypto

    def compute_pii_blind_index(self, plaintext: str) -> str:
        """Compute deterministic keyed HMAC-SHA256 blind index for PII lookup."""
        return hmac.new(
            self._index_key,
            plaintext.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def encrypt_pii(self, plaintext: str) -> str:
        """Encrypt PII using AES-256-GCM with random nonce and blind index prefix."""
        if plaintext.startswith(f"{self.PII_VERSION_PREFIX}:"):
            return plaintext

        blind_index = self.compute_pii_blind_index(plaintext)
        nonce = os.urandom(self.NONCE_LENGTH)
        ciphertext = self._aesgcm.encrypt(
            nonce,
            plaintext.encode("utf-8"),
            blind_index.encode("utf-8"),
        )
        token = base64.b64encode(nonce + ciphertext).decode("ascii")
        return f"{self.PII_VERSION_PREFIX}:{blind_index}:{token}"

    def decrypt_pii(self, stored_value: str) -> Optional[str]:
        """Decrypt a `v2` AES-256-GCM PII envelope back to plaintext."""
        if not stored_value or not stored_value.startswith(f"{self.PII_VERSION_PREFIX}:"):
            return None

        parts = stored_value.split(":", 2)
        if len(parts) != 3:
            return None

        _, blind_index, encoded_payload = parts
        try:
            raw = base64.b64decode(encoded_payload.encode("ascii"))
            if len(raw) <= self.NONCE_LENGTH:
                return None
            nonce, ciphertext = raw[: self.NONCE_LENGTH], raw[self.NONCE_LENGTH :]
            plaintext_bytes = self._aesgcm.decrypt(
                nonce,
                ciphertext,
                blind_index.encode("utf-8"),
            )
            return plaintext_bytes.decode("utf-8")
        except Exception:
            return None

    def encrypt_legacy_aes_cbc(self, plaintext: str) -> str:
        """Reproduce legacy zero-IV AES-CBC output exclusively for migration matching."""
        padder = sym_padding.PKCS7(128).padder()
        padded = padder.update(plaintext.encode("utf-8")) + padder.finalize()
        cipher = Cipher(algorithms.AES(self._legacy_key), modes.CBC(b"\x00" * 16))
        encryptor = cipher.encryptor()
        encrypted = encryptor.update(padded) + encryptor.finalize()
        return base64.b64encode(encrypted).decode("ascii")

    def verify_pii(self, plaintext: str, stored_value: str) -> tuple[bool, bool]:
        """Verify plaintext PII against stored value (v2; optional legacy fallback in dev/test)."""
        if not stored_value:
            return False, False

        if stored_value.startswith(f"{self.PII_VERSION_PREFIX}:"):
            parts = stored_value.split(":", 2)
            if len(parts) != 3:
                return False, False
            expected_index = self.compute_pii_blind_index(plaintext)
            if not hmac.compare_digest(parts[1], expected_index):
                return False, False
            decrypted = self.decrypt_pii(stored_value)
            if decrypted is None:
                return False, False
            return hmac.compare_digest(decrypted, plaintext), False

        if not self._allow_legacy_crypto:
            return False, False

        # Backward compatibility for legacy Flask AES-CBC rows (disabled in production)
        legacy_cipher = self.encrypt_legacy_aes_cbc(plaintext)
        if hmac.compare_digest(stored_value, legacy_cipher):
            return True, True

        # Backward compatibility for plaintext init.sql seed rows (disabled in production)
        if hmac.compare_digest(stored_value, plaintext):
            return True, True

        return False, False

    def hash_password(self, raw_password: str) -> str:
        """Hash a password using PBKDF2-HMAC-SHA256 with a random 128-bit salt."""
        if raw_password.startswith(f"{self.PASSWORD_SCHEME}$"):
            return raw_password

        salt = os.urandom(16)
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            raw_password.encode("utf-8"),
            salt,
            self.PBKDF2_ITERATIONS,
        )
        return f"{self.PASSWORD_SCHEME}${self.PBKDF2_ITERATIONS}${salt.hex()}${derived.hex()}"

    def verify_password(self, raw_password: str, stored_password: str) -> tuple[bool, bool]:
        """Verify a raw password against a PBKDF2 hash (optional legacy fallback in dev/test)."""
        if not stored_password:
            return False, False

        if stored_password.startswith(f"{self.PASSWORD_SCHEME}$"):
            parts = stored_password.split("$")
            if len(parts) != 4:
                return False, False
            _, iterations_str, salt_hex, expected_hex = parts
            try:
                iterations = int(iterations_str)
                salt = bytes.fromhex(salt_hex)
            except ValueError:
                return False, False
            if iterations < 1 or iterations > 5_000_000:
                return False, False

            computed = hashlib.pbkdf2_hmac(
                "sha256",
                raw_password.encode("utf-8"),
                salt,
                iterations,
            ).hex()
            is_valid = hmac.compare_digest(computed, expected_hex)
            needs_rehash = is_valid and iterations < self.PBKDF2_ITERATIONS
            return is_valid, needs_rehash

        if not self._allow_legacy_crypto:
            return False, False

        # Backward compatibility for plaintext init.sql seed accounts (disabled in production)
        if hmac.compare_digest(raw_password, stored_password):
            return True, True

        return False, False

    def create_access_token(
        self,
        *,
        subject: str,
        role: str,
        name: str = "",
    ) -> str:
        """Create a signed JWT access token embedding `sub`, `role`, `name`, and unique `jti`."""
        now = datetime.now(timezone.utc)
        payload = {
            "sub": subject,
            "role": role,
            "name": name,
            "jti": str(uuid.uuid4()),
            "iat": now,
            "exp": now + timedelta(minutes=self._jwt_expire_minutes),
        }
        return jwt.encode(payload, self._secret_key, algorithm=self._jwt_algorithm)

    def decode_access_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify, check revocation blocklist, and decode a JWT access token."""
        if not token:
            return None
        try:
            claims = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._jwt_algorithm],
                options={"require": ["sub", "role", "exp", "jti"]},
            )
        except jwt.PyJWTError:
            return None

        jti = str(claims.get("jti") or "")
        if not jti or self._revocation_store.is_revoked(jti):
            return None
        return claims

    def revoke_access_token(self, token: Optional[str]) -> bool:
        """Revoke a valid (non-expired) JWT token by adding its `jti` to the blocklist."""
        if not token:
            return False
        try:
            claims = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._jwt_algorithm],
                options={"require": ["jti", "exp"]},
            )
        except jwt.PyJWTError:
            return False

        jti = str(claims.get("jti") or "")
        exp = float(claims.get("exp") or 0)
        if not jti or exp <= 0:
            return False
        self._revocation_store.revoke(jti, expires_at=exp)
        return True

    @staticmethod
    def mask_sensitive(value: Optional[str], *, visible_prefix: int = 2) -> str:
        """Mask sensitive strings (RRN, password hashes) for safe display in Admin UI."""
        if not value:
            return ""
        if value.startswith("v2:"):
            return "ENC(AES-256-GCM) ********"
        if value.startswith("pbkdf2_sha256$"):
            return "HASH(PBKDF2-SHA256) ********"
        if len(value) <= visible_prefix:
            return "*" * len(value)
        return f"{value[:visible_prefix]}{'*' * min(8, len(value) - visible_prefix)}"
