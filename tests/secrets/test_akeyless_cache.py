import unittest
from unittest.mock import MagicMock

from clearskies.di import Di
from clearskies.secrets.akeyless import Akeyless
from clearskies.secrets.cache_storage import SecretCache
from clearskies.secrets.exceptions import PermissionsError


class FakeApiException(Exception):
    def __init__(self, status):
        super().__init__(f"status {status}")
        self.status = status


class MockSecretCache(SecretCache):
    """Mock implementation of SecretCache for testing."""

    def __init__(self):
        super().__init__()
        self._cache: dict[str, str] = {}
        self.get_calls: list[str] = []
        self.set_calls: list[tuple[str, str, int | None]] = []
        self.delete_calls: list[str] = []
        self.clear_calls: int = 0

    def get(self, path: str) -> str | None:
        self.get_calls.append(path)
        return self._cache.get(path)

    def set(self, path: str, value: str, ttl: int | None = None) -> None:
        self.set_calls.append((path, value, ttl))
        self._cache[path] = value

    def delete(self, path: str) -> None:
        self.delete_calls.append(path)
        if path in self._cache:
            del self._cache[path]

    def clear(self) -> None:
        self.clear_calls += 1
        self._cache.clear()


class AkeylessCacheStorageTest(unittest.TestCase):
    def setUp(self):
        self.mock_api = MagicMock()
        self.mock_akeyless_module = MagicMock()
        self.mock_akeyless_module.Configuration.return_value = MagicMock()
        self.mock_akeyless_module.ApiClient.return_value = MagicMock()
        self.mock_akeyless_module.V2Api.return_value = self.mock_api

        # Mock describe_permissions to grant every permission
        self.mock_api.describe_permissions.return_value = MagicMock(
            client_permissions=["read", "list", "create", "update", "delete"]
        )

        # Mock auth to return a token
        self.mock_api.auth.return_value = MagicMock(token="test-token")

        # Create DI container with mocked akeyless module
        self.di = Di(bindings={"akeyless_sdk": self.mock_akeyless_module})

    def _create_akeyless(self, cache_storage=None):
        """Create an Akeyless instance with mocked dependencies using DI."""
        # Create the Akeyless instance through DI
        akeyless = Akeyless(
            access_id="p-test123",
            access_type="aws_iam",
            cache_storage=cache_storage,
        )
        # Initialize injectable properties with DI
        akeyless.injectable_properties(self.di)
        akeyless._api = self.mock_api
        # Pre-set a token to avoid authentication calls
        akeyless._token = "test-token"
        import time

        # Set token expiry as Unix timestamp (current time + 1 hour)
        akeyless._token_expiry = time.time() + 3600
        return akeyless

    def test_get_without_cache(self):
        """Test that get works without cache_storage configured."""
        akeyless = self._create_akeyless()

        # Mock the API response
        self.mock_api.get_secret_value.return_value = {"/path/to/secret": "secret-value"}

        result = akeyless.get("/path/to/secret")

        self.assertEqual(result, "secret-value")
        self.mock_api.get_secret_value.assert_called_once()

    def test_get_with_cache_miss(self):
        """Test that get fetches from API on cache miss and stores in cache."""
        cache = MockSecretCache()
        akeyless = self._create_akeyless(cache_storage=cache)

        # Mock the API response
        self.mock_api.get_secret_value.return_value = {"/path/to/secret": "secret-value"}

        result = akeyless.get("/path/to/secret")

        # Should have checked cache
        self.assertEqual(cache.get_calls, ["/path/to/secret"])
        # Should have fetched from API
        self.mock_api.get_secret_value.assert_called_once()
        # Should have stored in cache
        self.assertEqual(cache.set_calls, [("/path/to/secret", "secret-value", None)])
        # Should return the value
        self.assertEqual(result, "secret-value")

    def test_get_with_cache_hit(self):
        """Test that get returns cached value without calling API."""
        cache = MockSecretCache()
        cache._cache["/path/to/secret"] = "cached-value"
        akeyless = self._create_akeyless(cache_storage=cache)

        result = akeyless.get("/path/to/secret")

        # Should have checked cache
        self.assertEqual(cache.get_calls, ["/path/to/secret"])
        # Should NOT have fetched from API
        self.mock_api.get_secret_value.assert_not_called()
        # Should NOT have stored in cache (already there)
        self.assertEqual(cache.set_calls, [])
        # Should return the cached value
        self.assertEqual(result, "cached-value")

    def test_get_with_refresh_bypasses_cache(self):
        """Test that get with refresh=True bypasses cache and fetches from API."""
        cache = MockSecretCache()
        cache._cache["/path/to/secret"] = "cached-value"
        akeyless = self._create_akeyless(cache_storage=cache)

        # Mock the API response
        self.mock_api.get_secret_value.return_value = {"/path/to/secret": "fresh-value"}

        result = akeyless.get("/path/to/secret", refresh=True)

        # Should NOT have checked cache (refresh=True)
        self.assertEqual(cache.get_calls, [])
        # Should have fetched from API
        self.mock_api.get_secret_value.assert_called_once()
        # Should have stored new value in cache
        self.assertEqual(cache.set_calls, [("/path/to/secret", "fresh-value", None)])
        # Should return the fresh value
        self.assertEqual(result, "fresh-value")
        # Cache should now have the fresh value
        self.assertEqual(cache._cache["/path/to/secret"], "fresh-value")

    def test_update_updates_cache(self):
        """Test that update also updates the cache."""
        cache = MockSecretCache()
        akeyless = self._create_akeyless(cache_storage=cache)

        akeyless.update("/path/to/secret", "new-value")

        # Should have updated the API
        self.mock_api.update_secret_val.assert_called_once()
        # Should have updated the cache
        self.assertEqual(cache.set_calls, [("/path/to/secret", "new-value", None)])
        self.assertEqual(cache._cache["/path/to/secret"], "new-value")

    def test_upsert_updates_cache(self):
        """Test that upsert also updates the cache."""
        cache = MockSecretCache()
        akeyless = self._create_akeyless(cache_storage=cache)

        akeyless.upsert("/path/to/secret", "upserted-value")

        # Should have updated the cache
        # Note: upsert calls update which also sets cache, so we may have 2 set calls
        self.assertIn(("/path/to/secret", "upserted-value", None), cache.set_calls)
        self.assertEqual(cache._cache["/path/to/secret"], "upserted-value")

    def test_create_and_update_check_permissions_by_default(self):
        self.mock_api.describe_permissions.return_value = MagicMock(client_permissions=["read"])
        akeyless = self._create_akeyless()

        with self.assertRaisesRegex(PermissionsError, "permission to create"):
            akeyless.create("/path/to/secret", "value")
        with self.assertRaisesRegex(PermissionsError, "permission to update"):
            akeyless.update("/path/to/secret", "value")
        self.mock_api.create_secret.assert_not_called()
        self.mock_api.update_secret_val.assert_not_called()

    def test_create_and_update_skip_permission_check(self):
        self.mock_api.describe_permissions.return_value = MagicMock(client_permissions=[])
        cache = MockSecretCache()
        akeyless = self._create_akeyless(cache_storage=cache)

        self.assertTrue(akeyless.create("/path/to/new", "created", check_permissions=False))
        akeyless.update("/path/to/existing", "updated", check_permissions=False)

        self.mock_api.describe_permissions.assert_not_called()
        self.mock_api.create_secret.assert_called_once()
        self.mock_api.update_secret_val.assert_called_once()
        self.assertEqual(cache._cache["/path/to/new"], "created")
        self.assertEqual(cache._cache["/path/to/existing"], "updated")

    def test_upsert_without_create_or_update_permission(self):
        self.mock_api.describe_permissions.return_value = MagicMock(client_permissions=["read", "list"])
        akeyless = self._create_akeyless()

        with self.assertRaisesRegex(PermissionsError, "create or update"):
            akeyless.upsert("/path/to/secret", "value")
        self.mock_api.update_secret_val.assert_not_called()
        self.mock_api.create_secret.assert_not_called()

    def test_upsert_with_only_create_permission_creates(self):
        self.mock_api.describe_permissions.return_value = MagicMock(client_permissions=["create"])
        akeyless = self._create_akeyless()

        akeyless.upsert("/path/to/secret", "value")
        self.mock_api.update_secret_val.assert_not_called()
        self.mock_api.create_secret.assert_called_once()
        self.mock_api.describe_permissions.assert_called_once()

    def test_upsert_with_only_update_permission_raises_update_error(self):
        self.mock_api.describe_permissions.return_value = MagicMock(client_permissions=["update"])
        self.mock_api.update_secret_val.side_effect = FakeApiException(404)
        akeyless = self._create_akeyless()

        with self.assertRaises(FakeApiException):
            akeyless.upsert("/path/to/secret", "value")
        self.mock_api.create_secret.assert_not_called()

    def test_upsert_falls_back_to_create_when_secret_not_found(self):
        self.mock_api.update_secret_val.side_effect = FakeApiException(404)
        akeyless = self._create_akeyless()

        akeyless.upsert("/path/to/secret", "value")
        self.mock_api.create_secret.assert_called_once()
        self.mock_api.describe_permissions.assert_called_once()

    def test_upsert_does_not_create_on_other_update_errors(self):
        self.mock_api.update_secret_val.side_effect = FakeApiException(500)
        akeyless = self._create_akeyless()

        with self.assertRaises(FakeApiException):
            akeyless.upsert("/path/to/secret", "value")
        self.mock_api.create_secret.assert_not_called()

    def test_get_dynamic_secret_caches_as_json(self):
        """Test that dynamic secrets with dict values are cached as JSON, not str(dict)."""
        import json

        cache = MockSecretCache()
        akeyless = self._create_akeyless(cache_storage=cache)

        # Mock the API response to return a dict (typical for dynamic secrets)
        mock_response = {
            "payload": '{"id": "123", "access_token": "abc123", "org_id": "456"}',
        }
        self.mock_api.get_dynamic_secret_value.return_value = mock_response

        result = akeyless.get_dynamic_secret("/path/to/dynamic")

        # Should have stored in cache
        self.assertEqual(len(cache.set_calls), 1)
        cached_path, cached_value, cached_ttl = cache.set_calls[0]

        # Verify it's proper JSON (not Python str() format with single quotes)
        self.assertEqual(cached_path, "/path/to/dynamic")
        # Should be valid JSON
        parsed = json.loads(cached_value)
        self.assertEqual(parsed["payload"], '{"id": "123", "access_token": "abc123", "org_id": "456"}')
        # Should use double quotes, not single quotes
        self.assertIn('"payload"', cached_value)
        self.assertNotIn("'payload'", cached_value)

    def test_get_rotated_secret_caches_as_json(self):
        """Test that rotated secrets with dict values are cached as JSON, not str(dict)."""
        import json

        cache = MockSecretCache()
        akeyless = self._create_akeyless(cache_storage=cache)

        # Mock the API response to return a dict (typical for rotated secrets)
        mock_response = {
            "value": {
                "username": "db_user",
                "password": "secret123",
            }
        }
        self.mock_api.get_rotated_secret_value.return_value = mock_response

        result = akeyless.get_rotated_secret("/path/to/rotated")

        # Should have stored in cache
        self.assertEqual(len(cache.set_calls), 1)
        cached_path, cached_value, cached_ttl = cache.set_calls[0]

        # Verify it's proper JSON (not Python str() format with single quotes)
        self.assertEqual(cached_path, "/path/to/rotated")
        # Should be valid JSON
        parsed = json.loads(cached_value)
        self.assertEqual(parsed["username"], "db_user")
        self.assertEqual(parsed["password"], "secret123")
        # Should use double quotes, not single quotes
        self.assertIn('"username"', cached_value)
        self.assertNotIn("'username'", cached_value)

    def test_dynamic_secret_cache_hit_returns_dict(self):
        """Test that cached dynamic secrets are properly deserialized when retrieved from cache."""
        import json

        cache = MockSecretCache()
        akeyless = self._create_akeyless(cache_storage=cache)

        # Pre-populate cache with JSON (as our fix now stores it)
        cached_data = {"payload": "test-data"}
        cache._cache["/path/to/dynamic"] = json.dumps(cached_data)

        result = akeyless.get_dynamic_secret("/path/to/dynamic")

        # Should have returned the cached value (as a string from cache.get())
        self.assertEqual(cache.get_calls, ["/path/to/dynamic"])
        # Should NOT have called the API
        self.mock_api.get_dynamic_secret_value.assert_not_called()
        # Result should be the JSON string from cache
        self.assertEqual(result, json.dumps(cached_data))

    def test_json_paths_share_the_cached_secret(self):
        """Test that different json_paths of one secret are read from one cache entry holding the whole secret."""
        cache = MockSecretCache()
        akeyless = self._create_akeyless(cache_storage=cache)
        raw = '{"username": "example-user", "password": "REPLACE_ME"}'
        self.mock_api.get_secret_value.return_value = {"/db": raw}

        self.assertEqual("REPLACE_ME", akeyless.get("/db", kind="static_secret", json_path="password"))
        self.assertEqual("example-user", akeyless.get("/db", kind="static_secret", json_path="username"))
        self.assertEqual(raw, akeyless.get("/db", kind="static_secret"))
        self.assertEqual(1, self.mock_api.get_secret_value.call_count)
        self.assertEqual({"/db": raw}, cache._cache)

    def test_update_and_delete_reach_json_path_reads(self):
        """Test that a json_path read sees the value written by update() and nothing after delete()."""
        cache = MockSecretCache()
        akeyless = self._create_akeyless(cache_storage=cache)
        self.mock_api.get_secret_value.return_value = {"/db": '{"password": "old"}'}
        self.assertEqual("old", akeyless.get("/db", kind="static_secret", json_path="password"))

        akeyless.update("/db", '{"password": "new"}')
        self.assertEqual("new", akeyless.get("/db", kind="static_secret", json_path="password"))

        self.mock_api.delete_item.return_value = MagicMock(item_name="/db")
        akeyless.delete("/db")
        self.assertEqual({}, cache._cache)

    def test_get_dynamic_secret_returns_json_not_python_repr(self):
        """Test that get() returns dict values of dynamic secrets as JSON."""
        import json

        akeyless = self._create_akeyless()
        self.mock_api.get_dynamic_secret_value.return_value = {"user": "example-user"}

        result = akeyless.get("/path/to/dynamic", kind="dynamic_secret")

        self.assertEqual({"user": "example-user"}, json.loads(result))


class SecretCacheConfigTest(unittest.TestCase):
    def test_cache_storage_accepts_secret_cache_instance(self):
        """Test that cache_storage config accepts SecretCache instances."""
        cache = MockSecretCache()

        # This should not raise
        akeyless = Akeyless.__new__(Akeyless)
        akeyless._config = {}
        akeyless.cache_storage = cache

        self.assertEqual(akeyless.cache_storage, cache)

    def test_cache_storage_rejects_invalid_type(self):
        """Test that cache_storage config rejects non-SecretCache values."""
        from clearskies.configs.secret_cache import SecretCache as SecretCacheConfig

        config = SecretCacheConfig()

        class MockInstance:
            _config = {}

            def _set_config(self, descriptor, value):
                self._config[descriptor] = value

            def _descriptor_to_name(self, descriptor):
                return "cache_storage"

        instance = MockInstance()

        # Should raise TypeError for invalid type
        with self.assertRaises(TypeError):
            config.__set__(instance, "not-a-cache")


if __name__ == "__main__":
    unittest.main()
