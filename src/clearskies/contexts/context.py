from __future__ import annotations

import datetime
import threading
from types import ModuleType
from typing import TYPE_CHECKING, Any, Callable

from clearskies import configs, decorators, exceptions
from clearskies.configurable import Configurable
from clearskies.di import Di, InjectableProperties
from clearskies.di.additional_config import AdditionalConfig
from clearskies.di.di import request_bindings
from clearskies.input_outputs import InputOutput, Programmatic

if TYPE_CHECKING:
    from clearskies.endpoint import Endpoint
    from clearskies.endpoint_group import EndpointGroup


class Context(Configurable):
    """
    Context: a flexible way to connect applications to hosting strategies.

    Like other configurable classes, the constructor only stores and validates its arguments.  The dependency
    injection container is built the first time something needs it, so a subclass can add its own settings
    by declaring them as configs and decorating its `__init__` with `parameters_to_properties`, without
    forwarding every argument to this constructor.
    """

    _di: Di | None = None
    _di_lock = threading.Lock()

    """
    The application to execute.

    This can be a callable, an endpoint, or an endpoint group.  If passed a callable, the callable can request any
    standard or defined dependencies and should return the desired response.  It can also raise any exception from
    exceptions.
    """
    application = configs.Any(required=True)

    classes = configs.Any(default=[])
    modules = configs.Any(default=[])
    bindings = configs.Any(default={})
    additional_configs = configs.Any(default=[])
    class_overrides = configs.Any(default={})
    overrides = configs.Any(default={})
    now = configs.Any(default=None)
    utcnow = configs.Any(default=None)

    """
    Switch to routing based on the request body rather than a URL

    With this flag set to true, clearskies will no longer look for a URL in an actual URL (not all contexts support that anyway)
    and will instead look to the request data for routing information.  This is typically combined with the `request_data_route_key`
    to specify a key in the request data that should be used for the URL.  You can also pass the URL in when you call the context,
    in most cases.
    """
    route_from_request_data = configs.Boolean(default=False)

    """
    Specify the key in the request data that should be used as the URL when processing the request

    If you set `route_from_request_data` to True, but don't set a request data route key, then you have to provide the URL
    when you invoke the context.
    """
    request_data_route_key = configs.String(default="")

    @decorators.parameters_to_properties
    def __init__(
        self,
        application: Callable | Endpoint | EndpointGroup,
        classes: type | list[type] = [],
        modules: ModuleType | list[ModuleType] = [],
        bindings: dict[str, Any] = {},
        additional_configs: AdditionalConfig | list[AdditionalConfig] = [],
        class_overrides: dict[type, Any] = {},
        overrides: dict[str, type] = {},
        now: datetime.datetime | None = None,
        utcnow: datetime.datetime | None = None,
        route_from_request_data: bool = False,
        request_data_route_key: str = "",
    ):
        self.finalize_and_validate_configuration()

    @property
    def di(self) -> Di:
        if self._di is None:
            with self._di_lock:
                if self._di is None:
                    self._di = Di(
                        classes=self.classes,
                        modules=self.modules,
                        bindings=self.bindings,
                        additional_configs=self.additional_configs,
                        class_overrides=self.class_overrides,
                        overrides=self.overrides,
                        now=self.now,
                        utcnow=self.utcnow,
                    )
        return self._di

    def execute_application(self, input_output: InputOutput):
        if self.route_from_request_data:
            input_output.override_route_from_request_data(self.request_data_route_key)
        self.di.add_binding("input_output", input_output)
        self.di.add_class_override(InputOutput, input_output)

        token = request_bindings.set({"input_output": input_output, "endpoint_groups": []})
        try:
            return self._execute_application(input_output)
        finally:
            request_bindings.reset(token)

    def _execute_application(self, input_output: InputOutput):
        if isinstance(self.application, InjectableProperties):
            self.application.injectable_properties(self.di)
            return self.application(input_output)
        elif callable(self.application):
            try:
                return input_output.respond(
                    self.di.call_function(self.application, **input_output.get_context_for_callables())
                )
            except exceptions.ClientError as e:
                return input_output.respond(str(e), 400)
            except exceptions.Authentication as e:
                return input_output.respond(str(e), 401)
            except exceptions.Authorization as e:
                return input_output.respond(str(e), 403)
            except exceptions.NotFound as e:
                return input_output.respond(str(e), 404)
            except exceptions.MovedPermanently as e:
                input_output.response_headers.add("location", e.location)
                return input_output.respond(e.location, 301)
            except exceptions.MovedTemporarily as e:
                input_output.response_headers.add("location", e.location)
                return input_output.respond(e.location, 307)

    def __call__(
        self,
        url: str = "",
        request_method: str = "GET",
        body: str | dict[str, Any] | list[Any] = "",
        query_parameters: dict[str, str] | None = None,
        request_headers: dict[str, str] | None = None,
    ) -> Any:
        return self.execute_application(
            Programmatic(
                url=url,
                request_method=request_method,
                body=body,
                query_parameters=query_parameters if query_parameters is not None else {},
                request_headers=request_headers if request_headers is not None else {},
            )
        )

    def build(self, thing: Any, cache: bool = False) -> Any:
        return self.di.build(thing, cache=cache)
