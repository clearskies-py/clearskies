import json

import clearskies
from clearskies.contexts import Context
from tests.test_base import TestBase


class CallableTest(TestBase):
    def test_overview(self):
        class User(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.MemoryBackend()
            id = clearskies.columns.Uuid()
            first_name = clearskies.columns.String()
            last_name = clearskies.columns.String()
            age = clearskies.columns.Integer()

        def my_users_callable(users: User):
            bob = users.create({"first_name": "Bob", "last_name": "Brown", "age": 10})
            jane = users.create({"first_name": "Jane", "last_name": "Brown", "age": 10})
            alice = users.create({"first_name": "Alice", "last_name": "Green", "age": 10})

            return jane

        context = Context(
            clearskies.endpoints.Callable(
                my_users_callable,
                model_class=User,
                readable_column_names=["id", "first_name", "last_name"],
            ),
            classes=[User],
        )

        status_code, response, response_headers = context()
        users = context.di.build("users")
        jane = users.find("first_name=Jane")
        assert status_code == 200
        assert response["data"] == {
            "id": jane.id,
            "first_name": "Jane",
            "last_name": "Brown",
        }

    def test_input_schema(self):
        class ExpectedInput(clearskies.Schema):
            first_name = clearskies.columns.String(validators=[clearskies.validators.Required()])
            last_name = clearskies.columns.String()
            age = clearskies.columns.Integer(validators=[clearskies.validators.MinimumValue(0)])

        context = Context(
            clearskies.endpoints.Callable(
                lambda request_data: request_data,
                request_methods=["POST"],
                input_schema=ExpectedInput,
            )
        )

        status_code, response, response_headers = context(
            body={"first_name": "Jane", "last_name": "Doe", "age": 1}, request_method="POST"
        )
        assert status_code == 200
        assert response["data"] == {"first_name": "Jane", "last_name": "Doe", "age": 1}

        status_code, response, response_headers = context(
            body={"last_name": 10, "age": -1, "check": "cool"}, request_method="POST"
        )
        assert status_code == 200
        assert response["input_errors"] == {
            "age": "'age' must be at least 0.",
            "first_name": "'first_name' is required.",
            "last_name": "value should be a string",
            "check": "Input column check is not an allowed input column.",
        }

    def test_input_schema(self):
        class ColumnWithInjectable(clearskies.Column):
            environment = clearskies.di.inject.Environment()

            def input_error_for_value(self, value, operator=None):
                return "" if self.environment.get("test") == "value" else "oops"

        class ExpectedInput(clearskies.Schema):
            test_injectable = ColumnWithInjectable()

        context = Context(
            clearskies.endpoints.Callable(
                lambda request_data: request_data,
                request_methods=["POST"],
                input_schema=ExpectedInput,
            ),
            bindings={
                "environment": {"test": "value"},
            },
        )

        status_code, response, response_headers = context(body={"test_injectable": True}, request_method="POST")
        assert status_code == 200
        assert response["input_errors"] == {}

    def test_standard_response(self):
        context = Context(
            clearskies.endpoints.Callable(
                lambda: {"hello": "world"},
                return_standard_response=True,
            )
        )

        status_code, response, response_headers = context()
        assert response["data"] == {"hello": "world"}

        context = Context(
            clearskies.endpoints.Callable(
                lambda: {"hello": "world"},
                return_standard_response=False,
            )
        )

        status_code, response, response_headers = context()
        assert response == {"hello": "world"}

    def test_default_status_code(self):
        context = Context(clearskies.endpoints.Callable(lambda: {"hello": "world"}))

        status_code, response, response_headers = context()
        assert status_code == 200
        assert response["status"] == "success"
        assert response["data"] == {"hello": "world"}

    def test_static_status_code(self):
        context = Context(clearskies.endpoints.Callable(lambda: {"hello": "world"}, status_code=201))

        status_code, response, response_headers = context()
        assert status_code == 201
        assert response["data"] == {"hello": "world"}

        context = Context(
            clearskies.endpoints.Callable(lambda: {"hello": "world"}, status_code=202, return_standard_response=False)
        )

        status_code, response, response_headers = context()
        assert status_code == 202
        assert response == {"hello": "world"}

    def test_callable_response(self):
        context = Context(
            clearskies.endpoints.Callable(
                lambda: clearskies.endpoints.CallableResponse(
                    {"hello": "world"}, status_code=201, headers={"location": "/hello/1"}
                ),
                status_code=202,
            )
        )

        status_code, response, response_headers = context()
        assert status_code == 201
        assert response["status"] == "success"
        assert response["data"] == {"hello": "world"}
        assert response_headers["location"] == "/hello/1"

        context = Context(
            clearskies.endpoints.Callable(
                lambda: clearskies.endpoints.CallableResponse("created", status_code=201),
                return_standard_response=False,
            )
        )

        status_code, response, response_headers = context()
        assert status_code == 201
        assert response == "created"

    def test_callable_response_with_model(self):
        class User(clearskies.Model):
            id_column_name = "id"
            backend = clearskies.backends.MemoryBackend()
            id = clearskies.columns.Uuid()
            first_name = clearskies.columns.String()
            age = clearskies.columns.Integer()

        def create_user(users: User):
            return clearskies.endpoints.CallableResponse(
                users.create({"first_name": "Alice", "age": 10}), status_code=201
            )

        context = Context(
            clearskies.endpoints.Callable(
                create_user,
                model_class=User,
                readable_column_names=["id", "first_name"],
            ),
            classes=[User],
        )

        status_code, response, response_headers = context()
        alice = context.di.build("users").find("first_name=Alice")
        assert status_code == 201
        assert response["data"] == {"id": alice.id, "first_name": "Alice"}

    def test_status_code_documentation(self):
        class Output(clearskies.Schema):
            hello = clearskies.columns.String()

        default = clearskies.endpoints.Callable(lambda: {}, output_schema=Output)
        custom = clearskies.endpoints.Callable(lambda: {}, output_schema=Output, status_code=201)

        assert default.documentation()[0].responses[0].status == 200
        assert custom.documentation()[0].responses[0].status == 201

    def test_schema_documents_callable_without_model_or_output_schema(self):
        context = Context(
            clearskies.EndpointGroup(
                [
                    clearskies.endpoints.Schema(url="schema"),
                    clearskies.endpoints.Callable(lambda: "pong", url="ping"),
                ]
            )
        )

        status_code, response, _ = context(url="/schema")
        assert status_code == 200
        assert "get" in json.loads(response)["paths"]["/ping"]

    def test_input_errors_status_code(self):
        class ExpectedInput(clearskies.Schema):
            name = clearskies.columns.String(validators=[clearskies.validators.Required()])

        def build_context(**kwargs):
            return Context(
                clearskies.endpoints.Callable(
                    lambda request_data: request_data,
                    request_methods=["POST"],
                    input_schema=ExpectedInput,
                    **kwargs,
                )
            )

        status_code, response, response_headers = build_context()(body={"name": ""}, request_method="POST")
        assert status_code == 200
        assert response["status"] == "input_errors"
        assert response["input_errors"] == {"name": "'name' is required."}

        for configured_status_code in [400, 422]:
            context = build_context(input_errors_status_code=configured_status_code)
            status_code, response, response_headers = context(body={"name": ""}, request_method="POST")
            assert status_code == configured_status_code
            assert response["status"] == "input_errors"
            assert response["input_errors"] == {"name": "'name' is required."}

    def test_input_errors_status_code_with_custom_status_code(self):
        class ExpectedInput(clearskies.Schema):
            name = clearskies.columns.String(validators=[clearskies.validators.Required()])

        context = clearskies.contexts.Context(
            clearskies.endpoints.Callable(
                lambda request_data: {"ok": True},
                input_schema=ExpectedInput,
                request_methods=["POST"],
                status_code=201,
                input_errors_status_code=422,
            ),
        )
        status_code, response_data, response_headers = context(request_method="POST", body={"name": "alice"})
        assert status_code == 201
        status_code, response_data, response_headers = context(request_method="POST", body={"name": ""})
        assert status_code == 422
        assert response_data["status"] == "input_errors"

    def test_input_errors_status_code_documentation(self):
        endpoint = clearskies.endpoints.Callable(lambda: {})
        assert endpoint.documentation_input_error_response().status == 200

        endpoint = clearskies.endpoints.Callable(lambda: {}, input_errors_status_code=422)
        assert endpoint.documentation_input_error_response().status == 422

    def test_input_errors_status_code_validation(self):
        with self.assertRaises(ValueError):
            clearskies.endpoints.Callable(lambda: {}, input_errors_status_code=99)
        with self.assertRaises(ValueError):
            clearskies.endpoints.Callable(lambda: {}, input_errors_status_code=600)
        with self.assertRaises(TypeError):
            clearskies.endpoints.Callable(lambda: {}, input_errors_status_code="422")
