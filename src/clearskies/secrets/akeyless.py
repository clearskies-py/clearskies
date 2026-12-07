from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from clearskies import configs, secrets
from clearskies.decorators import parameters_to_properties
from clearskies.di import inject
from clearskies.functional.json import get_nested_attribute
from clearskies.secrets.cache_storage.secret_cache import SecretCache
from clearskies.secrets.exceptions import PermissionsError

if TYPE_CHECKING:
    from akeyless import ListItemsOutput, V2Api


class Akeyless(secrets.Secrets):
    """
    Backend for managing secrets using the Akeyless Vault.

    This class provides integration with Akeyless vault services, allowing you to store, retrieve,
    and manage secrets. It supports different types of secrets (static, dynamic, rotated) and
    includes authentication mechanisms for AWS IAM, SAML, and JWT.

    ### Token Validation and Caching

    Authentication tokens are automatically cached and validated to minimize API calls:
    - All auth methods (AWS IAM, JWT, SAML) return a `(token, expiry)` tuple
    - **JWT/AWS IAM**: Token expiry is extracted from the nested `creds.expiry` field in the auth response,
      with a fallback to `auth_token_ttl` when `creds` is not populated
    - **SAML**: Reads credentials file first; only forces re-authentication (via `list-items`) when token is expired
    - Tokens are automatically refreshed when expired or within the configured token_refresh_buffer (default: 5 minutes)

    ### Cache Storage

    The `cache_storage` parameter (inherited from `Secrets`) accepts an instance of a subclass of
    [`SecretCache`](src/clearskies/secrets/cache_storage/secret_cache.py:1).
    This enables caching secrets in external stores like AWS Parameter Store, AWS Secrets Manager,
    Redis, etc.

    #### Example: Using Cache Storage

    ```python
    from clearskies.secrets.cache_storage import SecretCache
    import clearskies


    class MyCache(SecretCache):
        def get(self, path: str) -> str | None:
            # Retrieve from your cache
            return None

        def set(self, path: str, value: str, ttl: int | None = None) -> None:
            # Store in your cache
            pass

        def delete(self, path: str) -> None:
            # Remove from your cache
            pass

        def clear(self) -> None:
            # Clear all cached secrets
            pass


    secrets = clearskies.secrets.Akeyless(
        access_id="p-abc123",
        access_type="aws_iam",
        cache_storage=MyCache(),
    )
    # First call fetches from Akeyless and caches
    secret_value = secrets.get("/path/to/secret")
    # Subsequent calls return from cache
    secret_value = secrets.get("/path/to/secret")
    # Force refresh from Akeyless
    secret_value = secrets.get("/path/to/secret", refresh=True)
    ```
    """

    """
    HTTP client for making API requests
    """
    requests = inject.Requests()

    """
    Environment configuration for retrieving environment variables
    """
    environment = inject.Environment()

    """
    The current time provider for testability
    """
    now = inject.Now()

    """
    The subprocess module injected by the dependency injection system for testability
    """
    subprocess = inject.ByStandardLib("subprocess")

    """
    The Akeyless SDK module injected by the dependency injection system
    """
    akeyless = inject.ByName("akeyless_sdk")

    """
    The access ID for the Akeyless service

    This must match the pattern p-[0-9a-zA-Z]+ (e.g., "p-abc123")
    """
    access_id = configs.String(required=True, regexp=r"^p-[\d\w]+$")

    """
    The authentication method to use

    Must be one of "aws_iam", "saml", or "jwt"
    """
    access_type = configs.Select(["aws_iam", "saml", "jwt"], required=True)

    """
    The Akeyless API host to connect to

    Defaults to "https://api.akeyless.io"
    """
    api_host = configs.String(default="https://api.akeyless.io")

    """
    The environment variable key that contains the JWT when using JWT authentication

    This is required when access_type is "jwt"
    """
    jwt_env_key = configs.String(required=False)

    """
    The SAML profile name when using SAML authentication

    Must match the pattern [0-9a-zA-Z-]+ if provided
    """
    profile = configs.String(regexp=r"^[\d\w-]+$", default="default")

    """
    Whether to automatically guess the secret type

    When enabled, the system will check the secret type (static, dynamic, rotated)
    and call the appropriate method to retrieve it.
    """
    auto_guess_type = configs.Boolean(default=False)

    """
    Default TTL (in seconds) for auth tokens when expiry is not provided by the auth response

    Defaults to 60 minutes (3600 seconds) to match Akeyless's 1-hour token lifetime
    """
    auth_token_ttl = configs.Integer(default=3600, min=300, max=3600 * 12)

    """
    Time buffer (in seconds) before token expiry to trigger re-authentication

    When a token will expire within this time window, it will be considered expired and
    re-authentication will be triggered. Defaults to 5 minutes (300 seconds).
    """
    token_refresh_buffer = configs.Integer(default=300, min=0, max=3600)

    """
    When the current token expires (Unix timestamp in seconds)
    """
    _token_expiry: float

    """
    The current authentication token
    """
    _token: str

    """
    The configured V2Api client
    """
    _api: V2Api

    @parameters_to_properties
    def __init__(
        self,
        access_id: str,
        access_type: str,
        jwt_env_key: str | None = None,
        api_host: str | None = None,
        profile: str | None = None,
        auto_guess_type: bool = False,
        auth_token_ttl: int = 3600,
        token_refresh_buffer: int = 300,
        cache_storage: SecretCache | None = None,
    ):
        """
        Initialize the Akeyless backend with the specified configuration.

        The access_id must be provided and follow the format p-[0-9a-zA-Z]+. The access_type must be
        one of "aws_iam", "saml", or "jwt". If using JWT authentication, jwt_env_key must be provided.
        The auth_token_ttl specifies the default TTL (in seconds) for auth tokens when expiry is not
        provided by the auth response (defaults to 60 minutes). The token_refresh_buffer specifies
        how many seconds before expiry to trigger re-authentication (defaults to 5 minutes).
        """
        self.finalize_and_validate_configuration()

    def configure(self) -> None:
        """
        Perform additional configuration validation.

        Ensures that when using JWT authentication, the jwt_env_key is provided. Raises ValueError
        if access_type is "jwt" and jwt_env_key is not provided.
        """
        if self.access_type == "jwt" and not self.jwt_env_key:
            raise ValueError("When using the JWT access type for Akeyless you must provide jwt_env_key")

    @property
    def api(self) -> V2Api:
        """
        Get the configured V2Api client.

        Creates a new API client if one doesn't exist yet, using the configured api_host.
        """
        if not hasattr(self, "_api"):
            configuration = self.akeyless.Configuration(host=self.api_host)
            self._api = self.akeyless.V2Api(self.akeyless.ApiClient(configuration))
        return self._api

    def create(self, path: str, value: Any, check_permissions: bool = True) -> bool:
        """
        Create a new secret at the given path.

        Checks permissions before creating the secret and raises PermissionsError if the user doesn't
        have create permission for the path. Pass check_permissions=False to skip that check when the
        caller has already verified permissions. The value is converted to a string before storage.
        """
        if check_permissions and not "create" in self.describe_permissions(path):
            raise PermissionsError(f"You do not have permission to create the secret '{path}'")

        self.api.create_secret(self.akeyless.CreateSecret(name=path, value=str(value), token=self._get_token()))

        # Update cache with new value
        if self.cache:
            self.cache.set(path, str(value))

        return True

    def get(
        self,
        path: str,
        silent_if_not_found: bool = False,
        refresh: bool = False,
        json_path: str | None = None,
        kind: str | None = None,
        args: dict[str, Any] | None = None,
    ) -> str:
        """
        Get the secret at the given path.

        When cache_storage is configured and refresh is False, this method first checks the cache
        for the secret. If found, it returns the cached value. If not found or refresh is True,
        it fetches from Akeyless and stores in the cache.

        The kind parameter allows you to explicitly specify the secret type (static_secret, dynamic_secret,
        or rotated_secret). When provided, this skips the describe_secret() call and directly retrieves
        the secret as that type. If kind is not provided and auto_guess_type is enabled, calls describe_secret
        to determine the type. Otherwise defaults to static_secret.

        If silent_if_not_found is True, returns an empty string when the secret is not found.
        If json_path is provided, treats the secret as JSON and returns the specified attribute.

        Example with explicit kind to avoid auto-detection:
        ```python
        secret_value = secrets.get(
            "/path/to/dynamic_secret",
            kind="dynamic_secret",  # Skip describe_secret call
            json_path="credentials.password",
        )
        ```
        """
        # Check cache first if not forcing refresh
        if not refresh and self.cache:
            cached_value = self.cache.get(self._cache_key(path, json_path))
            if cached_value is not None:
                return cached_value

        # Determine the secret kind: explicit param → auto-detect → default to static_secret
        if not kind and self.auto_guess_type:
            # Auto-detect via describe_secret
            try:
                secret = self.describe_secret(path)
                kind = secret.item_type.lower()  # Use full name: "dynamic_secret", etc.
            except Exception as e:
                if getattr(e, "status", None) == 404:
                    if silent_if_not_found:
                        return ""
                    raise KeyError(f"Secret '{path}' not found")
                raise ValueError(
                    f"describe-secret call failed for path {path}: perhaps a permissions issue? Akeyless says {e}"
                )

        # Default to static_secret if still not determined
        if not kind:
            kind = "static_secret"

        # Dispatch to the appropriate getter based on the determined kind
        match kind.lower():
            case "dynamic_secret":
                return self._to_str(self.get_dynamic_secret(path, json_path=json_path, args=args, refresh=True))
            case "rotated_secret":
                return self._to_str(self.get_rotated_secret(path, json_path=json_path, args=args, refresh=True))
            case "static_secret":
                return self.get_static_secret(
                    path, json_path=json_path, silent_if_not_found=silent_if_not_found, refresh=True
                )
            case _:
                raise ValueError(f"Unsupported secret kind: '{kind}'")

    def get_static_secret(
        self,
        path: str,
        silent_if_not_found: bool = False,
        refresh: bool = False,
        json_path: str | None = None,
    ) -> str:
        """
        Get a static secret from the given path.

        When cache_storage is configured and refresh is False, this method first checks the cache
        for the secret. If found, it returns the cached value. If not found or refresh is True,
        it fetches from Akeyless and stores in the cache.

        Checks permissions before retrieving the secret and raises PermissionsError if the user doesn't
        have read permission. If silent_if_not_found is True, returns an empty string when the secret
        is not found. If json_path is provided, treats the secret as JSON and returns the specified attribute.
        """
        # Check cache first if not forcing refresh
        if not refresh and self.cache:
            cached_value = self.cache.get(self._cache_key(path, json_path))
            if cached_value is not None:
                return cached_value

        if not "read" in self.describe_permissions(path):
            raise PermissionsError(f"You do not have permission the secret '{path}'")

        try:
            res: dict[str, object] = self.api.get_secret_value(
                self.akeyless.GetSecretValue(names=[path], token=self._get_token(), json=True if json_path else False)
            )
        except Exception as e:
            if getattr(e, "status", None) == 404:
                if silent_if_not_found:
                    return ""
                raise KeyError(f"Secret '{path}' not found")
            raise e

        if json_path:
            value = get_nested_attribute(res[path], json_path)  # ty: ignore[invalid-argument-type]
        else:
            value = str(res[path])

        # Store in cache if configured and we got a value
        if value and self.cache:
            self.cache.set(self._cache_key(path, json_path), value)

        return value

    def get_dynamic_secret(
        self,
        path: str,
        json_path: str | None = None,
        args: dict[str, Any] | None = None,
        refresh: bool = False,
    ) -> Any:
        """
        Get a dynamic secret from the given path.

        When cache_storage is configured and refresh is False, this method first checks the cache
        for the secret. If found, it returns the cached value. If not found or refresh is True,
        it fetches from Akeyless and stores in the cache.

        Dynamic secrets are generated on-demand, such as database credentials. Checks permissions
        before retrieving the secret and raises PermissionsError if the user doesn't have read
        permission. If json_path is provided, treats the result as JSON and returns the specified attribute.
        """
        # Check cache first if not forcing refresh
        if not refresh and self.cache:
            cached_value = self.cache.get(self._cache_key(path, json_path))
            if cached_value is not None:
                return cached_value

        if not "read" in self.describe_permissions(path):
            raise PermissionsError(f"You do not have permission the secret '{path}'")

        kwargs: dict[str, Any] = {
            "name": path,
            "token": self._get_token(),
        }
        if args:
            kwargs["args"] = args
        res: dict[str, Any] = self.api.get_dynamic_secret_value(self.akeyless.GetDynamicSecretValue(**kwargs))

        if json_path:
            value = get_nested_attribute(res, json_path)
        else:
            value = res

        # Store in cache if configured and we got a value
        if value and self.cache:
            cache_value = value if isinstance(value, str) else json.dumps(value)
            self.cache.set(self._cache_key(path, json_path), cache_value)

        return value

    def get_rotated_secret(
        self,
        path: str,
        json_path: str | None = None,
        args: dict[str, Any] | None = None,
        refresh: bool = False,
    ) -> Any:
        """
        Get a rotated secret from the given path.

        When cache_storage is configured and refresh is False, this method first checks the cache
        for the secret. If found, it returns the cached value. If not found or refresh is True,
        it fetches from Akeyless and stores in the cache.

        Rotated secrets are automatically replaced on a schedule. Checks permissions before
        retrieving the secret and raises PermissionsError if the user doesn't have read
        permission. If json_path is provided, treats the result as JSON and returns the
        specified attribute.
        """
        # Check cache first if not forcing refresh
        if not refresh and self.cache:
            cached_value = self.cache.get(self._cache_key(path, json_path))
            if cached_value is not None:
                return cached_value

        if not "read" in self.describe_permissions(path):
            raise PermissionsError(f"You do not have permission the secret '{path}'")

        kwargs: dict[str, Any] = {
            "names": path,
            "token": self._get_token(),
            "json": True if json_path else False,
        }
        if args:
            kwargs["args"] = args

        res: dict[str, str] = self._api.get_rotated_secret_value(self.akeyless.GetRotatedSecretValue(**kwargs))["value"]

        if json_path:
            value = get_nested_attribute(res, json_path)
        else:
            value = res

        # Store in cache if configured and we got a value
        if value and self.cache:
            cache_value = value if isinstance(value, str) else json.dumps(value)
            self.cache.set(self._cache_key(path, json_path), cache_value)

        return value

    def describe_secret(self, path: str) -> Any:
        """
        Get metadata about a secret.

        Checks permissions before retrieving metadata and raises PermissionsError if the user
        doesn't have read permission for the path.
        """
        if not "read" in self.describe_permissions(path):
            raise PermissionsError(f"You do not have permission the secret '{path}'")

        return self.api.describe_item(self.akeyless.DescribeItem(name=path, token=self._get_token()))

    def list_secrets(self, path: str) -> list[Any]:
        """
        List all secrets at the given path.

        Checks permissions before listing secrets and raises PermissionsError if the user doesn't
        have list permission for the path. Returns an empty list if no secrets are found.
        """
        if not "list" in self.describe_permissions(path):
            raise PermissionsError(f"You do not have permission the secrets in '{path}'")

        res: ListItemsOutput = self.api.list_items(
            self.akeyless.ListItems(
                path=path,
                token=self._get_token(),
            )
        )
        if not res.items:
            return []

        return [item.item_name for item in res.items]

    def update(self, path: str, value: Any, check_permissions: bool = True) -> None:
        """
        Update an existing secret.

        Checks permissions before updating the secret and raises PermissionsError if the user
        doesn't have update permission for the path. Pass check_permissions=False to skip that check
        when the caller has already verified permissions. The value is converted to a string before storage.
        Also updates the cache if cache_storage is configured.
        """
        if check_permissions and not "update" in self.describe_permissions(path):
            raise PermissionsError(f"You do not have permission to update the secret '{path}'")

        self.api.update_secret_val(self.akeyless.UpdateSecretVal(name=path, value=str(value), token=self._get_token()))

        # Update cache with new value
        if self.cache:
            self.cache.set(path, str(value))

    def upsert(self, path: str, value: Any) -> None:
        """
        Create or update a secret.

        This method attempts to update an existing secret, and if it does not exist (404), it creates
        a new one. Raises PermissionsError if the user has neither update nor create permission
        for the path. If only one of the two is granted, only that operation is attempted, so its
        own error is raised. The value is converted to a string before storage.
        Also updates the cache if cache_storage is configured.
        """
        permissions = self.describe_permissions(path)
        can_update = "update" in permissions
        can_create = "create" in permissions
        if not can_update and not can_create:
            raise PermissionsError(f"You do not have permission to create or update the secret '{path}'")

        if can_update:
            try:
                self.update(path, value, check_permissions=False)
                return
            except Exception as e:
                if not can_create or getattr(e, "status", None) != 404:
                    raise

        self.create(path, value, check_permissions=False)

    def list_sub_folders(self, path: str) -> list[str]:
        """
        Return the list of secrets/sub folders in the given folder.

        Checks permissions before listing subfolders and raises PermissionsError if the user doesn't
        have list permission for the path. Returns the relative subfolder names without the parent path.
        """
        if not "list" in self.describe_permissions(path):
            raise PermissionsError(f"You do not have permission to list sub folders in '{path}'")

        items = self.api.list_items(self.akeyless.ListItems(path=path, token=self._get_token()))

        # akeyless will return the absolute path and end in a slash but we only want the folder name
        path_string_len = len(path)
        return [sub_folder[path_string_len:-1] for sub_folder in items.folders]

    def get_ssh_certificate(self, cert_issuer: str, cert_username: str, path_to_public_file: str) -> Any:
        """
        Get an SSH certificate from Akeyless.

        Reads the public key from the specified file path and requests a certificate for the given
        username and issuer from Akeyless.
        """
        with open(path_to_public_file, "r") as fp:
            public_key = fp.read()

        res = self.api.get_ssh_certificate(
            self.akeyless.GetSSHCertificate(
                cert_username=cert_username,
                cert_issuer_name=cert_issuer,
                public_key_data=public_key,
                token=self._get_token(),
            )
        )

        return res.data

    def delete(self, path: str) -> bool:
        """
        Delete a secret at the given path.

        Checks permissions before deleting and raises PermissionsError if the user doesn't
        have delete permission for the path. Also removes the secret from cache if cache_storage
        is configured.
        """
        if not "delete" in self.describe_permissions(path):
            raise PermissionsError(f"You do not have permission to delete the secret '{path}'")

        delete = self.api.delete_item(self.akeyless.DeleteItem(name=path, token=self._get_token()))

        # Remove from cache
        if self.cache:
            self.cache.delete(path)

        return delete.item_name == path

    def _cache_key(self, path: str, json_path: str | None) -> str:
        # different json_paths of one secret are different values, so they need their own cache entry
        return f"{path}#{json_path}" if json_path else path

    def _to_str(self, value: Any) -> str:
        return json.dumps(value) if isinstance(value, (dict, list)) else str(value)

    def _get_token(self) -> str:
        """
        Get an authentication token for Akeyless API calls.

        Returns a cached token if available and not expired (within the configured token_refresh_buffer),
        otherwise obtains a new one using the configured authentication method. Token expiry is retrieved
        from the auth response to ensure accurate validation.
        """
        # Check if we have a valid cached token
        if hasattr(self, "_token_expiry") and hasattr(self, "_token"):
            current_timestamp = self.now.timestamp()
            # Add a buffer to avoid using tokens that are about to expire
            if current_timestamp < (self._token_expiry - self.token_refresh_buffer):
                self.logger.debug(f"Using cached token (expires at {self._token_expiry})")
                return self._token
            else:
                self.logger.debug(
                    f"Cached token expired or expiring soon (expiry: {self._token_expiry}, current: {current_timestamp})"
                )

        auth_method_name = f"auth_{self.access_type}"
        if not hasattr(self, auth_method_name):
            raise ValueError(f"Requested Akeyless authentication with unsupported auth method: '{self.access_type}'")

        # Call auth method which returns (token, expiry)
        self._token, self._token_expiry = getattr(self, auth_method_name)()

        return self._token

    def auth_aws_iam(self) -> tuple[str, float]:
        """
        Authenticate using AWS IAM.

        Uses the akeyless_cloud_id package to generate a cloud ID and authenticates with Akeyless
        using the configured access_id. Returns a tuple of (token, expiry_timestamp).
        """
        from akeyless_cloud_id import CloudId

        res = self.api.auth(
            self.akeyless.Auth(access_id=self.access_id, access_type="aws_iam", cloud_id=CloudId().generate())
        )
        expiry = self._extract_expiry(res)
        return (res.token, expiry)

    def auth_saml(self) -> tuple[str, float]:
        """
        Authenticate using SAML.

        Reads the credentials file first to check for a valid cached token. If the token is still valid,
        returns it immediately. If the token is expired or the credentials file doesn't exist, deletes
        the file to force fresh authentication and runs `akeyless list-items` to trigger SAML login.
        Falls back to the REST API static-creds-auth endpoint if the file only contains raw credentials.
        Returns a tuple of (token, expiry_timestamp).
        """
        import os
        from pathlib import Path

        home = str(Path.home())
        creds_path = f"{home}/.akeyless/.tmp_creds/{self.profile}-{self.access_id}"

        # Try reading existing credentials file first
        try:
            with open(creds_path, "r") as creds_file:
                credentials = creds_file.read()
                credentials_json = json.loads(credentials)

            # Check if we have a valid token with expiry
            if "token" in credentials_json and "expiry" in credentials_json:
                current_timestamp = self.now.timestamp()
                if current_timestamp < (credentials_json["expiry"] - self.token_refresh_buffer):
                    self.logger.debug(f"Using cached SAML token (expires at {credentials_json['expiry']})")
                    return (credentials_json["token"], credentials_json["expiry"])
                else:
                    self.logger.debug("Cached SAML token expired or expiring soon")

        except (FileNotFoundError, json.JSONDecodeError) as e:
            self.logger.debug(f"Could not read credentials from {creds_path}: {e}")

        # Token is expired/invalid/missing — delete the file so the CLI fetches fresh credentials
        try:
            os.remove(creds_path)
            self.logger.debug("Deleted existing SAML credentials file to force re-authentication")
        except FileNotFoundError:
            pass

        # Run list-items to trigger SAML authentication (creates fresh credentials file)
        self.subprocess.run(
            ["akeyless", "list-items", "--profile", self.profile, "--path", "/not/a/real/path"],
            capture_output=True,
        )

        # Read the fresh credentials file created by list-items
        with open(creds_path, "r") as creds_file:
            credentials = creds_file.read()
            credentials_json = json.loads(credentials)

        # Extract expiry from credentials file, falling back to configured TTL
        expiry = credentials_json.get("expiry", self.now.timestamp() + self.auth_token_ttl)

        if "token" in credentials_json:
            return (credentials_json["token"], expiry)

        # Credentials file contains raw credentials instead of a token — convert via REST API
        response = self.requests.post(
            "https://rest.akeyless.io/",
            data={
                "cmd": "static-creds-auth",
                "access-id": self.access_id,
                "creds": credentials.strip(),
            },
        )
        response_json = response.json()
        token = response_json.get("token", "")
        expiry = response_json.get("expiry", self.now.timestamp() + self.auth_token_ttl)
        return (token, expiry)

    def auth_jwt(self) -> tuple[str, float]:
        """
        Authenticate using JWT.

        Retrieves the JWT from the environment variable specified by jwt_env_key and authenticates
        with Akeyless. Raises ValueError if jwt_env_key is not specified.
        Returns a tuple of (token, expiry_timestamp).
        """
        if not self.jwt_env_key:
            raise ValueError(
                "To use AKeyless JWT Auth, "
                "you must specify the name of the ENV key to load the JWT from when configuring AKeyless"
            )
        res = self.api.auth(
            self.akeyless.Auth(access_id=self.access_id, access_type="jwt", jwt=self.environment.get(self.jwt_env_key))
        )
        expiry = self._extract_expiry(res)
        return (res.token, expiry)

    def _extract_expiry(self, auth_response: Any) -> float:
        """
        Extract token expiry from an Akeyless auth response.

        The Akeyless SDK's AuthOutput object does not have a top-level expiry attribute.
        The expiry is nested inside auth_response.creds.expiry (a Unix timestamp integer)
        when the creds object is populated. Falls back to auth_token_ttl when not available.
        """
        if auth_response.creds is not None:
            expiry = getattr(auth_response.creds, "expiry", None)
            if expiry is not None:
                return float(expiry)
        return self.now.timestamp() + self.auth_token_ttl

    def describe_permissions(self, path: str, type: str = "item") -> list[str]:
        """
        List permissions for a path.

        Returns a list of permission strings (e.g., "read", "list", "create", "update", "delete") that the current
        authentication token has for the specified path.
        """
        return self.api.describe_permissions(
            self.akeyless.DescribePermissions(token=self._get_token(), path=path, type=type)
        ).client_permissions


class AkeylessSaml(Akeyless):
    """Convenience class for SAML authentication with Akeyless."""

    @parameters_to_properties
    def __init__(self, access_id: str, api_host: str | None = None, profile: str | None = None):
        """
        Initialize with SAML authentication.

        Sets access_type to "saml"; unset parameters keep the parent's config defaults.
        """
        self.access_type = "saml"
        self.finalize_and_validate_configuration()


class AkeylessJwt(Akeyless):
    """Convenience class for JWT authentication with Akeyless."""

    @parameters_to_properties
    def __init__(
        self,
        access_id: str,
        jwt_env_key: str | None = None,
        api_host: str | None = None,
        profile: str | None = None,
    ):
        """
        Initialize with JWT authentication.

        Sets access_type to "jwt"; unset parameters keep the parent's config defaults.
        """
        self.access_type = "jwt"
        self.finalize_and_validate_configuration()


class AkeylessAwsIam(Akeyless):
    """Convenience class for AWS IAM authentication with Akeyless."""

    @parameters_to_properties
    def __init__(self, access_id: str, api_host: str | None = None):
        """
        Initialize with AWS IAM authentication.

        Sets access_type to "aws_iam"; unset parameters keep the parent's config defaults.
        """
        self.access_type = "aws_iam"
        self.finalize_and_validate_configuration()
