import unittest
from unittest.mock import MagicMock

import clearskies
from clearskies.backends import ApiBackend
from clearskies.backends.adapters import ResponseAdapter
from clearskies.contexts import Context
from clearskies.query import Query
from clearskies.query.condition import ParsedCondition


class ApiBackendTest(unittest.TestCase):
    def test_response_adapter_from_binding(self):
        class HalAdapter(ResponseAdapter):
            def extract_records(self, response_data):
                return response_data.get("_embedded", {}).get("items")

            def extract_record(self, response_data):
                return response_data.get("_embedded", {}).get("item")

        class User(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.ApiBackend(base_url="https://api.example.com")

            id = clearskies.columns.Integer()
            login = clearskies.columns.String()

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.headers = {}
        response.json = MagicMock(
            return_value={
                "_embedded": {
                    "items": [
                        {"id": "1", "login": "alice"},
                    ]
                }
            }
        )
        requests.request = MagicMock(return_value=response)

        context = Context(
            clearskies.endpoints.List(
                model_class=User,
                readable_column_names=["id", "login"],
                sortable_column_names=["id"],
                default_sort_column_name=None,
                default_limit=10,
            ),
            classes=[User],
            bindings={"requests": requests, "response_adapter": HalAdapter()},
        )

        status_code, payload, _ = context()
        assert status_code == 200
        assert payload["data"] == [{"id": 1, "login": "alice"}]

    def test_explicit_response_adapter_beats_binding(self):
        class ExplicitAdapter(ResponseAdapter):
            def extract_records(self, response_data):
                return response_data.get("explicit", {}).get("items")

            def extract_record(self, response_data):
                return response_data.get("explicit", {}).get("item")

        class BoundAdapter(ResponseAdapter):
            def extract_records(self, response_data):
                return response_data.get("bound", {}).get("items")

            def extract_record(self, response_data):
                return response_data.get("bound", {}).get("item")

        class User(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.ApiBackend(
                base_url="https://api.example.com",
                response_adapter=ExplicitAdapter(),
            )

            id = clearskies.columns.Integer()
            login = clearskies.columns.String()

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.headers = {}
        response.json = MagicMock(
            return_value={
                "explicit": {
                    "items": [
                        {"id": "2", "login": "bob"},
                    ]
                },
                "bound": {
                    "items": [
                        {"id": "3", "login": "charlie"},
                    ]
                },
            }
        )
        requests.request = MagicMock(return_value=response)

        context = Context(
            clearskies.endpoints.List(
                model_class=User,
                readable_column_names=["id", "login"],
                sortable_column_names=["id"],
                default_sort_column_name=None,
                default_limit=10,
            ),
            classes=[User],
            bindings={"requests": requests, "response_adapter": BoundAdapter()},
        )

        status_code, payload, _ = context()
        assert status_code == 200
        assert payload["data"] == [{"id": 2, "login": "bob"}]

    def test_response_adapter_must_extract_records_when_configured(self):
        class EmptyAdapter(ResponseAdapter):
            def extract_records(self, response_data):
                return None

            def extract_record(self, response_data):
                return None

        class User(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.ApiBackend(
                base_url="https://api.example.com",
                response_adapter=EmptyAdapter(),
            )

            id = clearskies.columns.Integer()
            login = clearskies.columns.String()

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.headers = {}
        response.json = MagicMock(
            return_value={
                "wrapped": {
                    "items": [
                        {"id": "1", "login": "alice"},
                    ]
                }
            }
        )
        requests.request = MagicMock(return_value=response)

        context = Context(
            clearskies.endpoints.List(
                model_class=User,
                readable_column_names=["id", "login"],
                sortable_column_names=["id"],
                default_sort_column_name=None,
                default_limit=10,
            ),
            classes=[User],
            bindings={"requests": requests},
        )

        with self.assertRaises(ValueError) as error:
            context()
        assert "response adapter was configured" in str(error.exception)

    def test_response_adapter_must_extract_record_when_configured(self):
        class EmptyAdapter(ResponseAdapter):
            def extract_records(self, response_data):
                return None

            def extract_record(self, response_data):
                return None

        backend = clearskies.backends.ApiBackend(
            base_url="https://api.example.com",
            response_adapter=EmptyAdapter(),
        )
        columns: dict[str, clearskies.Column] = {
            "id": clearskies.columns.Integer(),
            "login": clearskies.columns.String(),
        }

        with self.assertRaises(ValueError) as error:
            backend.map_record_response(
                response_data={"wrapped": {"item": {"id": "1", "login": "alice"}}},
                columns=columns,
                operation="create",
            )
        assert "response adapter was configured" in str(error.exception)

    def test_overview(self):
        class GithubPublicBackend(clearskies.backends.ApiBackend):
            def __init__(
                self,
                pagination_parameter_name: str = "since",
            ):
                self.base_url = "https://api.github.com"
                self.limit_parameter_name = "per_page"
                self.pagination_parameter_name = pagination_parameter_name
                self.finalize_and_validate_configuration()

        class UserRepo(clearskies.Model):
            id_column_name = "full_name"
            backend = GithubPublicBackend(pagination_parameter_name="page")

            @classmethod
            def destination_name(cls) -> str:
                return "users/:login/repos"

            id = clearskies.columns.Integer()
            full_name = clearskies.columns.String()
            type = clearskies.columns.Select(["all", "owner", "member"])
            url = clearskies.columns.String()
            html_url = clearskies.columns.String()
            created_at = clearskies.columns.Datetime()
            updated_at = clearskies.columns.Datetime()
            login = clearskies.columns.String(is_searchable=True, is_readable=False)
            updated = clearskies.columns.Datetime(is_searchable=False, is_readable=False, is_writeable=False)
            created = clearskies.columns.Datetime(is_searchable=False, is_readable=False, is_writeable=False)

        class User(clearskies.Model):
            id_column_name = "login"
            backend = GithubPublicBackend()

            id = clearskies.columns.Integer()
            login = clearskies.columns.String()
            gravatar_id = clearskies.columns.String()
            avatar_url = clearskies.columns.String()
            html_url = clearskies.columns.String()
            repos_url = clearskies.columns.String()

            repos = clearskies.columns.HasMany(
                UserRepo, foreign_column_name="login", readable_child_column_names=["id", "full_name", "html_url"]
            )

        def fetch_user(users: User, user_repos: UserRepo):
            # If we execute this models query:
            some_repos = (
                user_repos.where("login=cmancone")
                .sort_by("created", "desc")
                .where("type=owner")
                .pagination(page=2)
                .limit(5)
            )
            # the API backend will fetch this url:
            # https://api.github.com/users/cmancone/repos?type=owner&sort=created&direction=desc&per_page=5&page=2
            # and we can use the results like always
            repo_names = [repo.full_name for repo in some_repos]

            # For the below case, the backend will fetch this url:
            # https://api.github.com/users/cmancone
            # in addition, the readable column names on the callable endpoint includes "repos", which references our has_many
            # column.  This means that when converting the user model to JSON, it will also grab a page of repositories for that user.
            # To do that, it will fetch this URL:
            # https://api.github.com/users/cmancone/repos
            return users.find("login=cmancone")

        requests = MagicMock()
        requests.request = MagicMock()
        response_1 = MagicMock()
        response_1.json = MagicMock(return_value=[])
        response_1.ok = True
        response_1.status_code = 200
        response_2 = MagicMock()
        response_2.json = MagicMock(
            return_value={
                "id": "1",
                "login": "cmancone",
                "full_name": "Conor Mancone",
                "html_url": "https://clearskies.info",
            }
        )
        response_2.ok = True
        response_2.status_code = 200
        response_3 = MagicMock()
        response_3.json = MagicMock(
            return_value=[
                {"id": "2", "full_name": "repo_1", "html_url": "https://repo.com"},
                {"id": "3", "full_name": "repo_2", "html_url": "https://another.com"},
            ]
        )
        requests.request.side_effect = [response_1, response_2, response_3]
        context = Context(
            clearskies.endpoints.Callable(
                fetch_user,
                model_class=User,
                readable_column_names=["id", "login", "html_url", "repos"],
            ),
            classes=[User, UserRepo],
            bindings={"requests": requests},
        )
        status_code, response, response_headers = context()
        assert status_code == 200
        assert response["data"] == {
            "id": 1,
            "login": "cmancone",
            "html_url": "https://clearskies.info",
            "repos": [
                {"id": 2, "full_name": "repo_1", "html_url": "https://repo.com"},
                {"id": 3, "full_name": "repo_2", "html_url": "https://another.com"},
            ],
        }

    def test_overview_list(self):
        class User(clearskies.Model):
            id_column_name = "login"
            backend = clearskies.backends.ApiBackend(
                pagination_parameter_name="since",
                base_url="https://api.github.com",
                limit_parameter_name="per_page",
            )

            id = clearskies.columns.Integer()
            login = clearskies.columns.String()
            gravatar_id = clearskies.columns.String()
            avatar_url = clearskies.columns.String()
            html_url = clearskies.columns.String()
            repos_url = clearskies.columns.String()

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.headers = {
            "link": (
                ' <https://api.github.com/users?per_page=5&since=5>; rel="next", <https://api.github.com/users{?since}>; rel="first"'
            )
        }
        response.json = MagicMock(
            return_value=[
                {"id": "4", "login": "eijerei", "html_url": "https://github.com/eijerei"},
                {"id": "5", "login": "qwerty", "html_url": "https://github.com/qwerty"},
            ]
        )
        requests.request = MagicMock(return_value=response)

        context = Context(
            clearskies.endpoints.List(
                model_class=User,
                readable_column_names=["id", "login", "html_url"],
                sortable_column_names=["id"],
                default_sort_column_name=None,
                default_limit=10,
            ),
            classes=[User],
            bindings={"requests": requests},
        )

        status_code, response, response_headers = context()
        assert status_code == 200
        assert response["data"] == [
            {"id": 4, "login": "eijerei", "html_url": "https://github.com/eijerei"},
            {"id": 5, "login": "qwerty", "html_url": "https://github.com/qwerty"},
        ]
        assert response["pagination"] == {
            "limit": 10,
            "next_page": {
                "since": "5",
            },
            "number_results": None,
        }

    def test_conditions_to_request_parameters_boolean(self):
        """Boolean condition values are passed through as-is; _urlencode handles serialisation."""

        class Item(clearskies.Model):
            id_column_name = "id"
            backend = ApiBackend(base_url="https://api.example.com")
            id = clearskies.columns.String()
            deleted = clearskies.columns.Boolean()

        backend = Item.backend
        query_false = Query(Item, conditions=[ParsedCondition("deleted", "=", [False])])
        _, url_params, _ = backend.conditions_to_request_parameters(query_false, [])
        assert url_params["deleted"] is False

        query_true = Query(Item, conditions=[ParsedCondition("deleted", "=", [True])])
        _, url_params, _ = backend.conditions_to_request_parameters(query_true, [])
        assert url_params["deleted"] is True

    def test_urlencode_serialises_booleans_as_lowercase(self):
        """_urlencode must produce 'true'/'false', not 'True'/'False'.

        urllib.parse.urlencode({"x": True}) → "x=True" (capital T).
        Strict API validators (e.g. Joi.boolean()) only accept lowercase "true"/"false".
        """

        class Item(clearskies.Model):
            id_column_name = "id"
            backend = ApiBackend(base_url="https://api.example.com")
            id = clearskies.columns.String()
            deleted = clearskies.columns.Boolean()

        backend = Item.backend
        assert backend._urlencode({"deleted": True}) == "deleted=true"
        assert backend._urlencode({"deleted": False}) == "deleted=false"
        # non-booleans pass through unchanged
        assert backend._urlencode({"page": 2}) == "page=2"
        assert backend._urlencode({"name": "alice"}) == "name=alice"

    def test_casing(self):
        class User(clearskies.Model):
            id_column_name = "login"
            backend = clearskies.backends.ApiBackend(
                base_url="https://api.github.com",
                limit_parameter_name="per_page",
                pagination_parameter_name="since",
                model_casing="TitleCase",
                api_casing="snake_case",
            )

            Id = clearskies.columns.Integer()
            Login = clearskies.columns.String()
            GravatarId = clearskies.columns.String()
            AvatarUrl = clearskies.columns.String()
            HtmlUrl = clearskies.columns.String()
            ReposUrl = clearskies.columns.String()

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.headers = {
            "link": (
                ' <https://api.github.com/users?per_page=5&since=5>; rel="next", <https://api.github.com/users{?since}>; rel="first"'
            )
        }
        response.json = MagicMock(
            return_value=[
                {
                    "id": "4",
                    "login": "eijerei",
                    "avatar_url": "https://avatar.com",
                    "html_url": "https://github.com/eijerei",
                    "repos_url": "https://repos.com",
                },
            ]
        )
        requests.request = MagicMock(return_value=response)

        context = Context(
            clearskies.endpoints.List(
                model_class=User,
                readable_column_names=["Login", "AvatarUrl", "HtmlUrl", "ReposUrl"],
                sortable_column_names=["Id"],
                default_sort_column_name=None,
                default_limit=2,
                internal_casing="TitleCase",
                external_casing="TitleCase",
            ),
            classes=[User],
            bindings={"requests": requests},
        )

        status_code, response, response_headers = context()
        assert status_code == 200
        assert response["Status"] == "Success"
        assert response["Data"] == [
            {
                "Login": "eijerei",
                "AvatarUrl": "https://avatar.com",
                "HtmlUrl": "https://github.com/eijerei",
                "ReposUrl": "https://repos.com",
            },
        ]

    def test_nested_map(self):
        class User(clearskies.Model):
            id_column_name = "login"
            backend = clearskies.backends.ApiBackend(
                base_url="https://api.github.com",
                limit_parameter_name="per_page",
                pagination_parameter_name="since",
                api_to_model_map={"profile.url": "profile_url"},
            )

            id = clearskies.columns.Integer()
            login = clearskies.columns.String()
            profile_url = clearskies.columns.String()

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.headers = {
            "link": (
                ' <https://api.github.com/users?per_page=5&since=5>; rel="next", <https://api.github.com/users{?since}>; rel="first"'
            )
        }
        response.json = MagicMock(
            return_value=[
                {
                    "id": "4",
                    "login": "eijerei",
                    "avatar_url": "https://avatar.com",
                    "profile": {
                        "url": "https://github.com/eijerei",
                    },
                    "repos_url": "https://repos.com",
                },
            ]
        )
        requests.request = MagicMock(return_value=response)

        context = Context(
            clearskies.endpoints.List(
                model_class=User,
                readable_column_names=["login", "profile_url"],
                sortable_column_names=["id"],
                default_sort_column_name=None,
                default_limit=2,
            ),
            classes=[User],
            bindings={"requests": requests},
        )

        status_code, response, response_headers = context()
        assert status_code == 200
        assert response["status"] == "success"
        assert response["data"] == [
            {"login": "eijerei", "profile_url": "https://github.com/eijerei"},
        ]

    def test_len_uses_total_count_from_header_after_iteration(self):
        """Test that len() works on a model after iteration when x-total-count header is present."""

        class User(clearskies.Model):
            id_column_name = "login"
            backend = clearskies.backends.ApiBackend(
                pagination_parameter_name="since",
                base_url="https://api.github.com",
                limit_parameter_name="per_page",
            )

            id = clearskies.columns.Integer()
            login = clearskies.columns.String()
            html_url = clearskies.columns.String()

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.headers = {
            "link": (
                ' <https://api.github.com/users?per_page=5&since=5>; rel="next", <https://api.github.com/users{?since}>; rel="first"'
            ),
            "x-total-count": "100",
        }
        response.json = MagicMock(
            return_value=[
                {"id": "4", "login": "eijerei", "html_url": "https://github.com/eijerei"},
                {"id": "5", "login": "qwerty", "html_url": "https://github.com/qwerty"},
            ]
        )
        requests.request = MagicMock(return_value=response)

        def test_len(users: User):
            query = users.limit(10)
            # Iterate to trigger the API call and populate _next_page_data
            results = list(query)
            # Now len() should use the total_count from the header
            count = len(query)
            return {"count": count, "results_returned": len(results)}

        context = Context(
            clearskies.endpoints.Callable(test_len),
            classes=[User],
            bindings={"requests": requests},
        )

        (status_code, response, response_headers) = context()
        assert status_code == 200
        assert response["data"]["count"] == 100
        assert response["data"]["results_returned"] == 2

    def test_pagination_with_x_total_count_header(self):
        class User(clearskies.Model):
            id_column_name = "login"
            backend = clearskies.backends.ApiBackend(
                pagination_parameter_name="since",
                base_url="https://api.github.com",
                limit_parameter_name="per_page",
            )

            id = clearskies.columns.Integer()
            login = clearskies.columns.String()
            html_url = clearskies.columns.String()

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.headers = {
            "link": (
                ' <https://api.github.com/users?per_page=5&since=5>; rel="next", <https://api.github.com/users{?since}>; rel="first"'
            ),
            "x-total-count": "100",
        }
        response.json = MagicMock(
            return_value=[
                {"id": "4", "login": "eijerei", "html_url": "https://github.com/eijerei"},
                {"id": "5", "login": "qwerty", "html_url": "https://github.com/qwerty"},
            ]
        )
        requests.request = MagicMock(return_value=response)

        context = Context(
            clearskies.endpoints.List(
                model_class=User,
                readable_column_names=["id", "login", "html_url"],
                sortable_column_names=["id"],
                default_sort_column_name=None,
                default_limit=10,
            ),
            classes=[User],
            bindings={"requests": requests},
        )

        (status_code, response, response_headers) = context()
        assert status_code == 200
        # total_count is metadata stored in RecordsQueryResult, not in next_page_data
        # The endpoint should expose it separately if needed, not in next_page
        assert response["pagination"] == {
            "limit": 10,
            "next_page": {
                "since": "5",
            },
            "number_results": None,
        }

    def test_pagination_with_x_total_header_fallback(self):
        class User(clearskies.Model):
            id_column_name = "login"
            backend = clearskies.backends.ApiBackend(
                pagination_parameter_name="since",
                base_url="https://api.github.com",
                limit_parameter_name="per_page",
            )

            id = clearskies.columns.Integer()
            login = clearskies.columns.String()
            html_url = clearskies.columns.String()

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.headers = {
            "link": (
                ' <https://api.github.com/users?per_page=5&since=5>; rel="next", <https://api.github.com/users{?since}>; rel="first"'
            ),
            "x-total": "50",
        }
        response.json = MagicMock(
            return_value=[
                {"id": "4", "login": "eijerei", "html_url": "https://github.com/eijerei"},
            ]
        )
        requests.request = MagicMock(return_value=response)

        context = Context(
            clearskies.endpoints.List(
                model_class=User,
                readable_column_names=["id", "login", "html_url"],
                sortable_column_names=["id"],
                default_sort_column_name=None,
                default_limit=10,
            ),
            classes=[User],
            bindings={"requests": requests},
        )

        (status_code, response, response_headers) = context()
        assert status_code == 200
        # total_count is metadata stored in RecordsQueryResult, not in next_page_data
        assert response["pagination"] == {
            "limit": 10,
            "next_page": {
                "since": "5",
            },
            "number_results": None,
        }

    def test_pagination_with_x_total_pages_header(self):
        class User(clearskies.Model):
            id_column_name = "login"
            backend = clearskies.backends.ApiBackend(
                pagination_parameter_name="since",
                base_url="https://api.github.com",
                limit_parameter_name="per_page",
            )

            id = clearskies.columns.Integer()
            login = clearskies.columns.String()
            html_url = clearskies.columns.String()

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.headers = {
            "link": (
                ' <https://api.github.com/users?per_page=5&since=5>; rel="next", <https://api.github.com/users{?since}>; rel="first"'
            ),
            "x-total-pages": "10",
        }
        response.json = MagicMock(
            return_value=[
                {"id": "4", "login": "eijerei", "html_url": "https://github.com/eijerei"},
            ]
        )
        requests.request = MagicMock(return_value=response)

        context = Context(
            clearskies.endpoints.List(
                model_class=User,
                readable_column_names=["id", "login", "html_url"],
                sortable_column_names=["id"],
                default_sort_column_name=None,
                default_limit=10,
            ),
            classes=[User],
            bindings={"requests": requests},
        )

        (status_code, response, response_headers) = context()
        assert status_code == 200
        # total_pages is metadata stored in RecordsQueryResult, not in next_page_data
        assert response["pagination"] == {
            "limit": 10,
            "next_page": {
                "since": "5",
            },
            "number_results": None,
        }

    def test_pagination_with_all_total_headers(self):
        class User(clearskies.Model):
            id_column_name = "login"
            backend = clearskies.backends.ApiBackend(
                pagination_parameter_name="since",
                base_url="https://api.github.com",
                limit_parameter_name="per_page",
            )

            id = clearskies.columns.Integer()
            login = clearskies.columns.String()
            html_url = clearskies.columns.String()

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.headers = {
            "link": (
                ' <https://api.github.com/users?per_page=5&since=5>; rel="next", <https://api.github.com/users{?since}>; rel="first"'
            ),
            "x-total-count": "100",
            "x-total-pages": "10",
        }
        response.json = MagicMock(
            return_value=[
                {"id": "4", "login": "eijerei", "html_url": "https://github.com/eijerei"},
            ]
        )
        requests.request = MagicMock(return_value=response)

        context = Context(
            clearskies.endpoints.List(
                model_class=User,
                readable_column_names=["id", "login", "html_url"],
                sortable_column_names=["id"],
                default_sort_column_name=None,
                default_limit=10,
            ),
            classes=[User],
            bindings={"requests": requests},
        )

        (status_code, response, response_headers) = context()
        assert status_code == 200
        # total_count and total_pages are metadata stored in RecordsQueryResult, not in next_page_data
        assert response["pagination"] == {
            "limit": 10,
            "next_page": {
                "since": "5",
            },
            "number_results": None,
        }

    def test_pagination_x_total_count_takes_precedence_over_x_total(self):
        """Test that x-total-count header takes precedence over x-total for total_count in RecordsQueryResult."""

        class User(clearskies.Model):
            id_column_name = "login"
            backend = clearskies.backends.ApiBackend(
                pagination_parameter_name="since",
                base_url="https://api.github.com",
                limit_parameter_name="per_page",
            )

            id = clearskies.columns.Integer()
            login = clearskies.columns.String()
            html_url = clearskies.columns.String()

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.headers = {
            "link": (
                ' <https://api.github.com/users?per_page=5&since=5>; rel="next", <https://api.github.com/users{?since}>; rel="first"'
            ),
            "x-total-count": "100",
            "x-total": "50",
        }
        response.json = MagicMock(
            return_value=[
                {"id": "4", "login": "eijerei", "html_url": "https://github.com/eijerei"},
            ]
        )
        requests.request = MagicMock(return_value=response)

        # Test that the count is correctly extracted and cached in the model
        def test_count(users: User):
            query = users.limit(10)
            results = list(query)
            # After iteration, len() should use the cached total_count from x-total-count header
            count = len(query)
            return {"count": count, "results_returned": len(results)}

        context = Context(
            clearskies.endpoints.Callable(test_count),
            classes=[User],
            bindings={"requests": requests},
        )

        (status_code, response, response_headers) = context()
        assert status_code == 200
        # x-total-count (100) should take precedence over x-total (50)
        assert response["data"]["count"] == 100

        class User(clearskies.Model):
            id_column_name = "login"
            backend = clearskies.backends.ApiBackend(
                base_url="https://api.github.com",
                limit_parameter_name="per_page",
                pagination_parameter_name="since",
                api_to_model_map={"html_url": "profile_url"},
            )

            id = clearskies.columns.Integer()
            login = clearskies.columns.String()
            profile_url = clearskies.columns.String()

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.headers = {
            "link": (
                ' <https://api.github.com/users?per_page=5&since=5>; rel="next", <https://api.github.com/users{?since}>; rel="first"'
            )
        }
        response.json = MagicMock(
            return_value=[
                {
                    "id": "4",
                    "login": "eijerei",
                    "avatar_url": "https://avatar.com",
                    "html_url": "https://github.com/eijerei",
                    "repos_url": "https://repos.com",
                },
            ]
        )
        requests.request = MagicMock(return_value=response)

        context = Context(
            clearskies.endpoints.List(
                model_class=User,
                readable_column_names=["login", "profile_url"],
                sortable_column_names=["id"],
                default_sort_column_name=None,
                default_limit=2,
            ),
            classes=[User],
            bindings={"requests": requests},
        )

        status_code, response, response_headers = context()
        assert status_code == 200
        assert response["status"] == "success"
        assert response["data"] == [
            {"login": "eijerei", "profile_url": "https://github.com/eijerei"},
        ]

    def test_update_with_routing_parameter_from_stored_record(self):
        class Project(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.ApiBackend(base_url="https://api.example.com")

            @classmethod
            def destination_name(cls) -> str:
                return "orgs/{org_id}/projects"

            id = clearskies.columns.String()
            org_id = clearskies.columns.String()
            name = clearskies.columns.String()

        def rename(projects: Project):
            project = projects.model({"id": "p-1", "org_id": "o-1"})
            project.save({"name": "x"})
            return project.name

        requests = MagicMock()
        response = MagicMock()
        response.ok = True
        response.content = b""
        requests.request = MagicMock(return_value=response)

        context = Context(
            clearskies.endpoints.Callable(rename),
            classes=[Project],
            bindings={"requests": requests},
        )

        status_code, response, response_headers = context()
        assert status_code == 200
        assert response["data"] == "x"
        requests.request.assert_called_once_with(
            "PATCH", "https://api.example.com/orgs/o-1/projects/p-1", headers={}, json={"name": "x"}, auth=None
        )
