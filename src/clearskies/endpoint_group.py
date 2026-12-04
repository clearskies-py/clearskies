from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Callable, Self

from clearskies import configs, configurable, decorators, di, end, loggable
from clearskies.authentication import Authentication, Authorization, Public
from clearskies.endpoint import Endpoint
from clearskies.functional import routing
from clearskies.input_outputs import InputOutput

if TYPE_CHECKING:
    from clearskies import SecurityHeader


def describe(endpoint: Endpoint | EndpointGroup) -> str:
    """Name an endpoint for log messages, e.g. `Get at /users/:id`."""
    return f"{endpoint.__class__.__name__} at /{endpoint.url.strip('/')}"


class EndpointGroup(
    end.End,
    configurable.Configurable,
    di.InjectableProperties,
    loggable.Loggable,
):
    """
    An endpoint group brings endpoints together: it basically handles routing.

    The endpoint group accepts a list of endpoints/endpoint groups and routes requests to them.  You can set a URL for
    the endpoint group, and this becomes a URL prefix for all of the endpoints under it.  The order of the endpoints
    usually doesn't matter: a request goes to the endpoint whose URL fully matches it.  If more than one endpoint
    matches, the most specific URL wins: at the first path segment where the URLs differ, a literal (`special`) beats
    a routing parameter (`:id`), and exact ties go to the endpoint listed first.  If no endpoint matches, the first
    nested endpoint group whose URL prefix matches gets the request, so that its authentication still runs before
    the 404.  Set `route_in_order=True` to let list order decide instead of specificity.  Here's an example of how
    you can use them to build a fully functional API that manages both users and companies.  Each individual
    endpoint is defined for the purpose of the example, but note that in practice you could accomplish this same
    thing with much less code by using the RestfulApi endpoint:

    ```python
    import clearskies
    from clearskies.validators import Required, Unique
    from clearskies import columns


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


    readable_user_column_names = [
        "id",
        "name",
        "username",
        "age",
        "created_at",
        "updated_at",
        "company",
    ]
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

    wsgi = clearskies.contexts.WsgiRef(clearskies.EndpointGroup([users_api, companies_api]))
    wsgi()
    ```

    Usage then works exactly as expected:

    ```bash
    $ curl 'http://localhost:8080/companies' -d '{"name": "Box Store"}' | jq
    {
        "status": "success",
        "error": "",
        "data": {
            "id": "f073ee4d-318d-4e0b-a796-f450c40aa771",
            "name": "Box Store"
        },
        "pagination": {},
        "input_errors": {}
    }

    curl 'http://localhost:8080/users' -d '{"name": "Bob Brown", "username": "bobbrown", "age": 25, "company_id": "f073ee4d-318d-4e0b-a796-f450c40aa771"}'
    curl 'http://localhost:8080/users' -d '{"name": "Jane Doe", "username": "janedoe", "age": 32, "company_id": "f073ee4d-318d-4e0b-a796-f450c40aa771"}'

    $ curl 'http://localhost:8080/users' | jq
    {
        "status": "success",
        "error": "",
        "data": [
            {
                "id": "68cbb9e9-689a-4ae0-af77-d60e4cb344f1",
                "name": "Bob Brown",
                "username": "bobbrown",
                "age": 25,
                "created_at": "2025-06-08T10:40:37+00:00",
                "updated_at": "2025-06-08T10:40:37+00:00",
                "company": {
                    "id": "f073ee4d-318d-4e0b-a796-f450c40aa771",
                    "name": "Box Store"
                }
            },
            {
                "id": "e69c4ebf-38b1-40d2-b523-5d58f5befc7b",
                "name": "Jane Doe",
                "username": "janedoe",
                "age": 32,
                "created_at": "2025-06-08T10:41:04+00:00",
                "updated_at": "2025-06-08T10:41:04+00:00",
                "company": {
                    "id": "f073ee4d-318d-4e0b-a796-f450c40aa771",
                    "name": "Box Store"
                }
            }
        ],
        "pagination": {
            "number_results": 2,
            "limit": 50,
            "next_page": {}
        },
        "input_errors": {}
    }

    ```
    """

    """
    The dependency injection container
    """
    di = di.inject.Di()

    """
    The base URL for the endpoint group.

    This URL is added as a prefix to all endpoints attached to the group.  This includes any named URL parameters:
    """
    url = configs.String(default="")

    """
    The list of endpoints connected to this endpoint group
    """
    endpoints = configs.EndpointList()

    internal_casing = configs.Select(["snake_case", "camelCase", "TitleCase"], default="snake_case")
    external_casing = configs.Select(["snake_case", "camelCase", "TitleCase"], default="snake_case")
    response_headers = configs.StringListOrCallable(default=[])
    authentication = configs.Authentication(default=Public())
    authorization = configs.Authorization(default=Authorization())
    security_headers = configs.SecurityHeaders(default=[])
    input_errors_status_code = configs.Integer(default=200, min=100, max=599)

    """
    Route by list order instead of by specificity.

    By default, when several endpoints match a request the most specific URL wins (a literal path segment beats a
    routing parameter).  Set this to True to give the request to the first matching endpoint in the order you
    listed them instead.  Only the endpoints that fully match the request are considered either way, and unknown
    URLs under a nested endpoint group still go to that group so its authentication runs.  This applies to the
    endpoints directly in this group: a nested endpoint group routes its own endpoints by its own setting.
    """
    route_in_order = configs.Boolean(default=False)

    cors_header: SecurityHeader | None = None
    has_cors: bool = False
    endpoints_initialized = False

    @decorators.parameters_to_properties
    def __init__(
        self,
        endpoints: Sequence[Endpoint | Self],
        url: str = "",
        response_headers: list[str | Callable[..., list[str]]] = [],
        security_headers: list[SecurityHeader] = [],
        internal_casing: str = "snake_case",
        external_casing: str = "snake_case",
        authentication: Authentication = Public(),
        authorization: Authorization = Authorization(),
        input_errors_status_code: int = 200,
        route_in_order: bool = False,
    ):
        self.finalize_and_validate_configuration()
        for security_header in self.security_headers:
            if not security_header.is_cors:
                continue
            self.cors_header = security_header
            self.has_cors = True
            break

        if not endpoints:
            raise ValueError(
                "An endpoint group must receive a list of endpoints/endpoint groups, but my list of endpoints is empty."
            )
        if not isinstance(endpoints, list):
            raise ValueError(
                f"An endpoint group must receive a list of endpoints/endpoint groups, but instead of a list I found an object of type '{endpoints.__class__.__name__}'"
            )
        for index, endpoint in enumerate(endpoints):
            if not isinstance(endpoint, Endpoint) and not isinstance(endpoint, self.__class__):
                raise ValueError(
                    f"An endpoint group must receive a list of endpoints/endpoint groups, but item #{index + 1} was neither an endpoint nor an endpoint group, but an object of type '{endpoints.__class__.__name__}'"
                )
            if self.url.strip("/"):
                endpoint.add_url_prefix(self.url)

    def add_url_prefix(self, prefix: str) -> None:
        self.url = (prefix.rstrip("/") + "/" + self.url.lstrip("/")).lstrip("/")
        for endpoint in self.endpoints:
            endpoint.add_url_prefix(prefix)

    def matches_url_prefix(self, input_output: InputOutput) -> bool:
        """Whether the start of the incoming URL matches the URL of this endpoint group."""
        expected_url = self.url.strip("/")
        if not expected_url:
            return True
        matches, _ = routing.match_route(expected_url, input_output.get_full_path(), allow_partial=True)
        return matches

    def matches_request(self, input_output: InputOutput, allow_partial=True) -> bool:
        """
        Whether one of our endpoints fully matches the request (URL and request method).

        Routing itself uses `select_endpoint`, which may still send an unmatched request to this group (see there).
        """
        if not self.matches_url_prefix(input_output):
            return False
        # Matching our url prefix isn't enough: a sibling endpoint may own a nested route under it (e.g.
        # `/users/:user_id/posts` next to `/users`), so we only claim the request if one of our endpoints does.
        return any(endpoint.matches_request(input_output) for endpoint in self.endpoints)

    def select_endpoint(self, input_output: InputOutput) -> Endpoint | EndpointGroup | None:
        """
        Pick the endpoint (or endpoint group) that should handle the request.

        Among the endpoints that fully match the request, the most specific URL wins (see `routing.specificity`), and
        ties go to the one listed first.  If nothing fully matches, the most specific endpoint group whose URL prefix
        matches gets the request, so that its authentication still runs and unknown URLs under it don't reveal
        themselves with a 404 to unauthenticated clients.  With `route_in_order`, list order decides instead of
        specificity, in both steps.
        """
        # without url support every endpoint matches, so keep list order instead of ranking urls nobody sent
        ranked = input_output.supports_url and not self.route_in_order
        selected = fallback = None
        selected_rank: tuple[int, ...] = ()
        fallback_rank: tuple[int, ...] = ()
        tied_with: list[Endpoint | EndpointGroup] = []
        for endpoint in self.endpoints:
            if isinstance(endpoint, EndpointGroup):
                # none of a group's endpoints can match if its prefix doesn't, so skip checking them
                if not endpoint.matches_url_prefix(input_output):
                    continue
                # a group without a url of its own claims no prefix, so it never becomes the fallback
                rank = routing.specificity(endpoint.url) if ranked else ()
                if endpoint.url.strip("/") and (fallback is None or rank > fallback_rank):
                    fallback, fallback_rank = endpoint, rank
                leaves = endpoint.all_endpoints()
            else:
                leaves = [endpoint]
            ranks = [
                routing.specificity(leaf.url) if ranked else () for leaf in leaves if leaf.matches_request(input_output)
            ]
            if not ranks:
                continue
            if selected is None or max(ranks) > selected_rank:
                selected, selected_rank, tied_with = endpoint, max(ranks), []
            elif max(ranks) == selected_rank:
                tied_with.append(endpoint)

        if self.logger.isEnabledFor(logging.DEBUG):
            request = f"/{input_output.get_full_path().strip('/')}"
            if input_output.supports_request_method:
                request = f"{input_output.request_method} {request}"
            if selected is not None:
                tie = (
                    f" (tied with {', '.join(map(describe, tied_with))}; kept list order)"
                    if ranked and tied_with
                    else ""
                )
                self.logger.debug("Routing %s to %s%s", request, describe(selected), tie)
            elif fallback is not None:
                self.logger.debug(
                    "No endpoint matches %s; sending it to %s so its authentication runs", request, describe(fallback)
                )
            else:
                self.logger.debug("No endpoint matches %s", request)
        return selected if selected is not None else fallback

    def populate_routing_data(self, input_output: InputOutput) -> Any:
        # Handle CORS preflight here, before End.__call__ runs authentication.
        # Individual Endpoint subclasses already short-circuit OPTIONS in their own
        # populate_routing_data (before auth), but EndpointGroup.__call__ inherits
        # the base End.__call__ which checks auth first and only then delegates to
        # handle().  A browser preflight carries no Authorization header, so any
        # non-Public authentication on the group would return 401 and block CORS.
        if input_output.supports_request_method and input_output.request_method.upper() == "OPTIONS":
            if not self.endpoints_initialized:
                self.endpoints_initialized = True
                for endpoint in self.endpoints:
                    endpoint.injectable_properties(self.di)
            endpoint = self.select_endpoint(input_output)
            if endpoint is None:
                return self.error(input_output, "Not Found", 404)
            self.add_response_headers(input_output)
            return endpoint(input_output)
        # only endpoints (not the endpoint group) can handle this because the endpoint group doesn't have the full url
        return None

    def handle(self, input_output):
        if not self.endpoints_initialized:
            self.endpoints_initialized = True
            for endpoint in self.endpoints:
                endpoint.injectable_properties(self.di)

        endpoint = self.select_endpoint(input_output)
        if endpoint is None:
            return self.error(input_output, "Not Found", 404)

        self.add_response_headers(input_output)

        # "register" ourself with the DI system
        current_endpoint_groups = self.di.build_from_name("endpoint_groups", cache=True)
        current_endpoint_groups.append(self)
        self.di.add_binding("endpoint_groups", current_endpoint_groups)

        return endpoint(input_output)

    def error(self, input_output: InputOutput, message: str, status_code: int) -> Any:
        """Return a client-side error (e.g. 400)."""
        return self.respond_json(input_output, {"status": "client_error", "error": message}, status_code)

    def all_endpoints(self) -> list[Endpoint]:
        """Return the full (recursive) list of all endpoints associated with this endpoint group."""
        all_endpoints: list[Endpoint] = []
        for endpoint in self.endpoints:
            if isinstance(endpoint, EndpointGroup):
                all_endpoints = [*all_endpoints, *endpoint.all_endpoints()]
            else:
                all_endpoints.append(endpoint)

        return all_endpoints
