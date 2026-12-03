import json
import os
from unittest import mock

import clearskies
from clearskies import columns
from clearskies.contexts import Context
from clearskies.validators import Required, Unique
from tests.test_base import TestBase


class EndpointGroupTest(TestBase):
    def test_overview(self):
        class Company(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.MemoryBackend()

            id = columns.Uuid()
            name = columns.String(
                validators=[
                    Required(),
                    Unique(),
                ]
            )

        class User(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.MemoryBackend()

            id = columns.Uuid()
            name = columns.String(validators=[Required()])
            username = columns.String(
                validators=[
                    Required(),
                    Unique(),
                ]
            )
            age = columns.Integer(validators=[Required()])
            created_at = columns.Created()
            updated_at = columns.Updated()
            company_id = columns.BelongsToId(
                Company,
                readable_parent_columns=["id", "name"],
                validators=[Required()],
            )
            company = columns.BelongsToModel("company_id")

        readable_user_column_names = ["id", "name", "username", "age", "created_at", "updated_at", "company"]
        writeable_user_column_names = ["name", "username", "age", "company_id"]
        users_api = clearskies.EndpointGroup(
            [
                clearskies.endpoints.Update(
                    model_class=User,
                    url="/:id",
                    readable_column_names=readable_user_column_names,
                    writeable_column_names=writeable_user_column_names,
                ),
                clearskies.endpoints.Delete(
                    model_class=User,
                    url="/:id",
                ),
                clearskies.endpoints.Get(
                    model_class=User,
                    url="/:id",
                    readable_column_names=readable_user_column_names,
                ),
                clearskies.endpoints.Create(
                    model_class=User,
                    readable_column_names=readable_user_column_names,
                    writeable_column_names=writeable_user_column_names,
                ),
                clearskies.endpoints.SimpleSearch(
                    model_class=User,
                    readable_column_names=readable_user_column_names,
                    sortable_column_names=readable_user_column_names,
                    searchable_column_names=readable_user_column_names,
                    default_sort_column_name="name",
                ),
            ],
            url="users",
        )

        readable_company_column_names = ["id", "name"]
        writeable_company_column_names = ["name"]
        companies_api = clearskies.EndpointGroup(
            [
                clearskies.endpoints.Update(
                    model_class=Company,
                    url="/:id",
                    readable_column_names=readable_company_column_names,
                    writeable_column_names=writeable_company_column_names,
                ),
                clearskies.endpoints.Delete(
                    model_class=Company,
                    url="/:id",
                ),
                clearskies.endpoints.Get(
                    model_class=Company,
                    url="/:id",
                    readable_column_names=readable_company_column_names,
                ),
                clearskies.endpoints.Create(
                    model_class=Company,
                    readable_column_names=readable_company_column_names,
                    writeable_column_names=writeable_company_column_names,
                ),
                clearskies.endpoints.SimpleSearch(
                    model_class=Company,
                    readable_column_names=readable_company_column_names,
                    sortable_column_names=readable_company_column_names,
                    searchable_column_names=readable_company_column_names,
                    default_sort_column_name="name",
                ),
            ],
            url="companies",
        )

        context = clearskies.contexts.Context(clearskies.EndpointGroup([users_api, companies_api]))

        status, response_data, response_headers = context(
            url="/companies",
            request_method="POST",
            body={"name": "Box Store"},
        )
        assert response_data["data"]["name"] == "Box Store"
        company_id = response_data["data"]["id"]

        status, response_data, response_headers = context(
            url="/users",
            request_method="POST",
            body={"name": "Bob Brown", "username": "bobbrown", "age": 25, "company_id": company_id},
        )
        assert response_data["data"]["name"] == "Bob Brown"

        status, response_data, response_headers = context(
            url="/users",
            request_method="POST",
            body={"name": "Jane Doe", "username": "janedoe", "age": 32, "company_id": company_id},
        )
        assert response_data["data"]["name"] == "Jane Doe"

        status, response_data, response_headers = context(url="users")
        assert [user["username"] for user in response_data["data"]] == ["bobbrown", "janedoe"]
        assert [user["company"]["name"] for user in response_data["data"]] == ["Box Store", "Box Store"]

    def test_cors_preflight_bypasses_authentication(self):
        """OPTIONS preflight must return 200 with CORS headers even when the group has auth."""

        class Item(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.MemoryBackend()
            id = columns.Uuid()
            name = columns.String()

        group = clearskies.EndpointGroup(
            [
                clearskies.endpoints.SimpleSearch(
                    model_class=Item,
                    url="items",
                    readable_column_names=["id", "name"],
                    sortable_column_names=["name"],
                    searchable_column_names=["name"],
                    default_sort_column_name="name",
                    authentication=clearskies.authentication.SecretBearer(environment_key="MY_SECRET"),
                ),
            ],
            security_headers=[clearskies.security_headers.Cors(origin="https://example.com")],
        )
        context = Context(group)

        status, _, response_headers = context(url="/items", request_method="OPTIONS")
        assert status == 200
        assert response_headers.access_control_allow_origin == "https://example.com"

    def test_cors_preflight_on_group_with_auth_returns_404_for_unknown_url(self):
        """OPTIONS to an unknown URL should return 404, not bypass routing."""

        class Item(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.MemoryBackend()
            id = columns.Uuid()
            name = columns.String()

        group = clearskies.EndpointGroup(
            [
                clearskies.endpoints.SimpleSearch(
                    model_class=Item,
                    url="items",
                    readable_column_names=["id", "name"],
                    sortable_column_names=["name"],
                    searchable_column_names=["name"],
                    default_sort_column_name="name",
                    authentication=clearskies.authentication.SecretBearer(environment_key="MY_SECRET"),
                ),
            ],
            security_headers=[clearskies.security_headers.Cors(origin="https://example.com")],
        )
        context = Context(group)

        status, _, _ = context(url="/unknown", request_method="OPTIONS")
        assert status == 404

    def test_non_options_requests_still_require_authentication(self):
        """Normal requests through the group still go through authentication."""
        import os

        class Item(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.MemoryBackend()
            id = columns.Uuid()
            name = columns.String()

        os.environ["MY_SECRET"] = "supersecret"
        try:
            group = clearskies.EndpointGroup(
                [
                    clearskies.endpoints.SimpleSearch(
                        model_class=Item,
                        url="items",
                        readable_column_names=["id", "name"],
                        sortable_column_names=["name"],
                        searchable_column_names=["name"],
                        default_sort_column_name="name",
                        authentication=clearskies.authentication.SecretBearer(environment_key="MY_SECRET"),
                    ),
                ],
            )
            context = Context(group)

            status, _, _ = context(url="/items", request_method="GET")
            assert status == 401
        finally:
            del os.environ["MY_SECRET"]

    def test_nested_route_after_parent_restful_api(self):
        """A parent RestfulApi listed first must not swallow the nested routes of a later endpoint."""

        class Company(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.MemoryBackend()

            id = columns.Integer()
            name = columns.String()

        class Department(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.MemoryBackend()

            id = columns.Integer()
            company_id = columns.Integer()
            name = columns.String()

        def restful_api(model_class, url):
            return clearskies.endpoints.RestfulApi(
                model_class=model_class,
                url=url,
                readable_column_names=["id", "name"],
                writeable_column_names=[],
                sortable_column_names=["id"],
                searchable_column_names=["id"],
                default_sort_column_name="id",
                read_only=True,
            )

        context = Context(
            clearskies.EndpointGroup(
                [
                    restful_api(Company, "companies"),
                    restful_api(Department, "companies/:company_id/departments"),
                ]
            ),
            classes=[Company, Department],
        )

        status, response, _ = context(url="/companies/1/departments")
        assert status == 200
        assert response["data"] == []

        status, _, _ = context(url="/companies")
        assert status == 200

        status, _, _ = context(url="/companies/1/unknown")
        assert status == 404


def named(name, url, **kwargs):
    """Build a Callable that responds with its own name, so tests can see which endpoint handled the request."""
    return clearskies.endpoints.Callable(lambda: name, url=url, **kwargs)


class EndpointGroupRoutingTest(TestBase):
    """Routing must not depend on list order: full matches only, the most specific URL wins, ties go to list order."""

    def route(self, endpoints, url, request_method="GET", **kwargs):
        status, response, headers = Context(clearskies.EndpointGroup(endpoints))(
            url=url, request_method=request_method, **kwargs
        )
        return status, response.get("data") if isinstance(response, dict) else response, headers

    def test_overlapping_group_prefixes_work_in_any_order(self):
        def groups():
            return [
                clearskies.EndpointGroup([named("a-child", "child")], url="parent/:parent_id"),
                clearskies.EndpointGroup([named("b-report", "report")], url="parent/special"),
            ]

        for order in (lambda g: g, lambda g: g[::-1]):
            assert self.route(order(groups()), "/parent/special/child")[:2] == (200, "a-child")
            assert self.route(order(groups()), "/parent/special/report")[:2] == (200, "b-report")
            assert self.route(order(groups()), "/parent/7/child")[:2] == (200, "a-child")
            assert self.route(order(groups()), "/parent/7/report")[0] == 404

    def test_literal_beats_routing_parameter_in_any_order(self):
        def groups():
            return [
                clearskies.EndpointGroup([named("a-report", "report")], url="parent/:parent_id"),
                clearskies.EndpointGroup([named("b-report", "report")], url="parent/special"),
            ]

        for order in (lambda g: g, lambda g: g[::-1]):
            assert self.route(order(groups()), "/parent/special/report")[:2] == (200, "b-report")
            assert self.route(order(groups()), "/parent/7/report")[:2] == (200, "a-report")

    def test_groups_are_ranked_by_their_endpoints_not_their_prefix(self):
        def groups():
            return [
                clearskies.EndpointGroup([named("p-report", "report")], url="parent/:parent_id"),
                clearskies.EndpointGroup([named("q-report", "special/report")], url="parent"),
            ]

        for order in (lambda g: g, lambda g: g[::-1]):
            assert self.route(order(groups()), "/parent/special/report")[:2] == (200, "q-report")
            assert self.route(order(groups()), "/parent/7/report")[:2] == (200, "p-report")

    def test_exact_tie_goes_to_first_listed(self):
        assert self.route([named("first", "items/:id"), named("second", "items/{item_id}")], "/items/5")[1] == "first"
        assert self.route([named("second", "items/{item_id}"), named("first", "items/:id")], "/items/5")[1] == "second"

    def test_endpoints_only_match_the_full_url(self):
        for endpoints in ([named("a", "a"), named("a-b", "a/b")], [named("a-b", "a/b"), named("a", "a")]):
            assert self.route(endpoints, "/a")[1] == "a"
            assert self.route(endpoints, "/a/b")[1] == "a-b"
            assert self.route(endpoints, "/a/b/c")[0] == 404

    def test_request_method_is_part_of_matching(self):
        endpoints = [
            named("create-special", "items/special", request_methods=["POST"]),
            named("get", "items/:id"),
            named("delete", "items/:id", request_methods=["DELETE"]),
        ]
        assert self.route(endpoints, "/items/5")[1] == "get"
        assert self.route(endpoints, "/items/5", request_method="DELETE")[1] == "delete"
        assert self.route(endpoints, "/items/special", request_method="POST")[1] == "create-special"
        # The literal route doesn't accept GET, so the parameter route gets it.
        assert self.route(endpoints, "/items/special")[1] == "get"
        assert self.route(endpoints, "/items/special", request_method="PATCH")[0] == 404

    def test_unknown_url_under_protected_group_requires_authentication(self):
        def endpoints():
            return [
                clearskies.EndpointGroup(
                    [named("companies", "companies")],
                    url="admin",
                    authentication=clearskies.authentication.SecretBearer(environment_key="MY_SECRET"),
                ),
                named("health", "health"),
            ]

        token = {"Authorization": "supersecret"}
        with mock.patch.dict(os.environ, {"MY_SECRET": "supersecret"}):
            assert self.route(endpoints(), "/admin/secret-thing")[0] == 401
            assert self.route(endpoints(), "/admin/companies")[0] == 401
            assert self.route(endpoints(), "/admin/companies", request_headers=token)[:2] == (200, "companies")
            assert self.route(endpoints(), "/admin/secret-thing", request_headers=token)[0] == 404
            assert self.route(endpoints(), "/admin/secret-thing", request_method="OPTIONS")[0] == 404
            assert self.route(endpoints(), "/health")[:2] == (200, "health")
            assert self.route(endpoints(), "/nonsense")[0] == 404

    def test_fallback_goes_to_the_most_specific_group_in_any_order(self):
        def groups():
            return [
                clearskies.EndpointGroup([named("a-child", "child")], url="parent/:parent_id"),
                clearskies.EndpointGroup(
                    [named("b-report", "report")], url="parent/special", authentication=self.bearer()
                ),
            ]

        with mock.patch.dict(os.environ, {"MY_SECRET": "supersecret"}):
            for order in (lambda g: g, lambda g: g[::-1]):
                assert self.route(order(groups()), "/parent/special/unknown")[0] == 401
                assert self.route(order(groups()), "/parent/7/unknown")[0] == 404

    def test_group_without_url_is_still_searched(self):
        for endpoints in (
            lambda: [clearskies.EndpointGroup([named("inner", "inner")]), named("outer", "outer")],
            lambda: [named("outer", "outer"), clearskies.EndpointGroup([named("inner", "inner")])],
        ):
            assert self.route(endpoints(), "/inner")[:2] == (200, "inner")
            assert self.route(endpoints(), "/outer")[:2] == (200, "outer")
            assert self.route(endpoints(), "/unknown")[0] == 404

    def test_preflight_reaches_the_endpoint_that_handles_the_request(self):
        for endpoints in (
            lambda: [named("public", "items/:id"), named("secret", "items/special", authentication=self.bearer())],
            lambda: [named("secret", "items/special", authentication=self.bearer()), named("public", "items/:id")],
        ):
            _, _, headers = self.route(endpoints(), "/items/special", request_method="OPTIONS")
            assert headers.get("access-control-allow-headers") == "Authorization"
            _, _, headers = self.route(endpoints(), "/items/5", request_method="OPTIONS")
            assert headers.get("access-control-allow-headers") is None

    def test_restful_api_with_literal_sibling_in_any_order(self):
        class Item(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.MemoryBackend()

            id = columns.Integer()
            name = columns.String()

        def endpoints():
            return [
                clearskies.endpoints.RestfulApi(
                    model_class=Item,
                    url="items",
                    readable_column_names=["id", "name"],
                    writeable_column_names=[],
                    sortable_column_names=["id"],
                    searchable_column_names=["id"],
                    default_sort_column_name="id",
                    read_only=True,
                ),
                named("summary", "items/summary"),
            ]

        for order in (lambda e: e, lambda e: e[::-1]):
            assert self.route(order(endpoints()), "/items/summary")[:2] == (200, "summary")
            assert self.route(order(endpoints()), "/items")[:2] == (200, [])

    def route_without(self, endpoints, url="", **flags):
        """Route a request whose input turns off url and/or request method support, like the AWS Lambda inputs."""
        input_output = clearskies.input_outputs.Programmatic(url=url)
        for flag, value in flags.items():
            setattr(input_output, flag, value)
        status, response, _ = Context(clearskies.EndpointGroup(endpoints)).execute_application(input_output)
        return status, response.get("data") if isinstance(response, dict) else response

    def test_url_without_request_method_ignores_methods_but_still_ranks(self):
        def endpoints():
            return [
                named("delete", "items/:id", request_methods=["DELETE"]),
                named("get", "items/:id"),
                named("summary", "items/summary", request_methods=["POST"]),
            ]

        assert self.route_without(endpoints(), "/items/5", supports_request_method=False) == (200, "delete")
        assert self.route_without(endpoints(), "/items/summary", supports_request_method=False) == (200, "summary")
        assert self.route_without(endpoints()[::-1], "/items/5", supports_request_method=False) == (200, "get")

    def test_prefix_matching_endpoint_loses_to_a_full_match_in_any_order(self):
        class PrefixCallable(clearskies.endpoints.Callable):
            """Matches by prefix and routes internally, like the akeyless producer's NoInput endpoint."""

            def matches_request(self, input_output, allow_partial=False):
                return super().matches_request(input_output, allow_partial=True)

            def populate_routing_data(self, input_output):
                return None

        for endpoints in (
            lambda: [PrefixCallable(lambda: "prefix", url="vendor"), named("exact", "vendor/sync/create")],
            lambda: [named("exact", "vendor/sync/create"), PrefixCallable(lambda: "prefix", url="vendor")],
        ):
            assert self.route(endpoints(), "/vendor/sync/create")[:2] == (200, "exact")
            assert self.route(endpoints(), "/vendor/sync/rotate")[:2] == (200, "prefix")

    def test_fallback_reaches_a_protected_group_two_levels_down(self):
        def endpoints():
            return [
                clearskies.EndpointGroup(
                    [
                        clearskies.EndpointGroup(
                            [named("daily", "daily")], url="reports", authentication=self.bearer()
                        ),
                        named("dashboard", "dashboard"),
                    ],
                    url="admin",
                ),
            ]

        token = {"Authorization": "supersecret"}
        with mock.patch.dict(os.environ, {"MY_SECRET": "supersecret"}):
            assert self.route(endpoints(), "/admin/reports/unknown")[0] == 401
            assert self.route(endpoints(), "/admin/reports/unknown", request_headers=token)[0] == 404
            assert self.route(endpoints(), "/admin/reports/daily", request_headers=token)[:2] == (200, "daily")
            assert self.route(endpoints(), "/admin/unknown")[0] == 404
            assert self.route(endpoints(), "/admin/dashboard")[:2] == (200, "dashboard")

    def test_tie_between_groups_goes_to_first_listed(self):
        def groups():
            return [
                clearskies.EndpointGroup([named("first", ":id")], url="things"),
                clearskies.EndpointGroup([named("second", ":name")], url="things"),
            ]

        assert self.route(groups(), "/things/5")[1] == "first"
        assert self.route(groups()[::-1], "/things/5")[1] == "second"

    def test_schema_endpoint_wins_over_routing_parameter_in_any_order(self):
        class Item(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.MemoryBackend()

            id = columns.Integer()
            name = columns.String()

        def endpoints():
            return [
                clearskies.endpoints.Get(model_class=Item, url=":id", readable_column_names=["id", "name"]),
                clearskies.endpoints.Schema(url="schema"),
            ]

        for order in (lambda e: e, lambda e: e[::-1]):
            status, response, _ = Context(clearskies.EndpointGroup(order(endpoints())), classes=[Item])(url="/schema")
            assert status == 200
            assert "openapi" in json.loads(response)

    def test_root_url(self):
        for endpoints in (
            lambda: [named("root", ""), named("items", "items")],
            lambda: [named("items", "items"), named("root", "")],
        ):
            assert self.route(endpoints(), "/")[:2] == (200, "root")
            assert self.route(endpoints(), "")[:2] == (200, "root")
            assert self.route(endpoints(), "/items")[:2] == (200, "items")

    def test_without_url_support_the_first_endpoint_wins(self):
        """Queue-style inputs (e.g. SNS/SQS without a url) match every endpoint, so ranking urls must not reorder."""
        for endpoints in (
            lambda: [named("param", "items/:id"), named("literal", "items/summary")],
            lambda: [named("short", "a"), named("long", "a/b")],
        ):
            first = endpoints()[0].to_call()
            assert self.route_without(endpoints(), supports_url=False, supports_request_method=False) == (200, first)

    def test_head_is_routed_like_get(self):
        handled = []

        def endpoints():
            def recorder(name, url, **kwargs):
                return clearskies.endpoints.Callable(lambda: handled.append(name) or name, url=url, **kwargs)

            return [
                recorder("create-special", "items/special", request_methods=["POST"]),
                recorder("get", "items/:id"),
                recorder("summary", "items/summary"),
            ]

        for order in (lambda e: e, lambda e: e[::-1]):
            handled.clear()
            assert self.route(order(endpoints()), "/items/summary", request_method="HEAD")[:2] == (200, "")
            assert self.route(order(endpoints()), "/items/special", request_method="HEAD")[:2] == (200, "")
            assert self.route(order(endpoints()), "/items/special/x", request_method="HEAD")[0] == 404
            assert handled == ["summary", "get"]

    def test_route_in_order_lets_list_order_decide(self):
        def groups(**kwargs):
            return clearskies.EndpointGroup(
                [
                    clearskies.EndpointGroup(
                        [named("a-child", "child"), named("a-report", "report")], url="parent/:parent_id"
                    ),
                    clearskies.EndpointGroup(
                        [named("b-report", "report")], url="parent/special", authentication=self.bearer()
                    ),
                ],
                **kwargs,
            )

        def route(group, url):
            status, response, _ = Context(group)(url=url)
            return status, response.get("data")

        with mock.patch.dict(os.environ, {"MY_SECRET": "supersecret"}):
            # by default the literal wins, and the fallback goes to the most specific (protected) group
            assert route(groups(), "/parent/special/report")[0] == 401
            assert route(groups(), "/parent/special/unknown")[0] == 401
            # in order, the first full match and the first prefix group win instead
            assert route(groups(route_in_order=True), "/parent/special/report") == (200, "a-report")
            assert route(groups(route_in_order=True), "/parent/special/unknown")[0] == 404
            # only full matches count either way, so a route the first group doesn't have still reaches the second
            assert route(groups(route_in_order=True), "/parent/special/child") == (200, "a-child")

    def test_restful_api_passes_route_in_order_on(self):
        class Item(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.MemoryBackend()

            id = columns.Integer()

        def api(**kwargs):
            return clearskies.endpoints.RestfulApi(
                model_class=Item,
                url="items",
                readable_column_names=["id"],
                writeable_column_names=[],
                sortable_column_names=["id"],
                searchable_column_names=["id"],
                default_sort_column_name="id",
                **kwargs,
            )

        assert api().route_in_order is False
        assert api(route_in_order=True).route_in_order is True

    def test_routing_decisions_are_logged_at_debug_level(self):
        logger = "clearskies.endpoint_group.EndpointGroup"

        def endpoints():
            return [
                named("first", "items/:id"),
                named("second", "items/{item_id}"),
                named("summary", "items/summary"),
                clearskies.EndpointGroup([named("companies", "companies")], url="admin", authentication=self.bearer()),
            ]

        with mock.patch.dict(os.environ, {"MY_SECRET": "supersecret"}), self.assertLogs(logger, level="DEBUG") as logs:
            self.route(endpoints(), "/items/summary")
            self.route(endpoints(), "/items/5")
            self.route(endpoints(), "/admin/unknown")
            self.route(endpoints(), "/nonsense")
        assert logs.output == [
            f"DEBUG:{logger}:Routing GET /items/summary to Callable at /items/summary",
            f"DEBUG:{logger}:Routing GET /items/5 to Callable at /items/:id"
            " (tied with Callable at /items/{item_id}; kept list order)",
            f"DEBUG:{logger}:No endpoint matches GET /admin/unknown;"
            " sending it to EndpointGroup at /admin so its authentication runs",
            f"DEBUG:{logger}:No endpoint matches GET /nonsense",
        ]

        with self.assertNoLogs(logger, level="INFO"):
            self.route(endpoints(), "/items/5")

    def bearer(self):
        return clearskies.authentication.SecretBearer(environment_key="MY_SECRET")
