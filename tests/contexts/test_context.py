import unittest

import clearskies
from clearskies import configs, decorators


class GreetingContext(clearskies.contexts.Context):
    greeting = configs.String(default="Hello")

    @decorators.parameters_to_properties
    def __init__(self, application, bindings={}, greeting="Hello"):
        self.finalize_and_validate_configuration()
        self.di.add_binding("greeting", self.greeting)


class ContextTest(unittest.TestCase):
    def test_subclass_adds_config_without_forwarding(self):
        context = GreetingContext(
            lambda greeting, name: f"{greeting} {name}!",
            bindings={"name": "Bob"},
            greeting="Hi",
        )
        status_code, response, headers = context()
        assert response == "Hi Bob!"

    def test_application_is_required(self):
        with self.assertRaises(ValueError):
            clearskies.contexts.Context(None)  # ty: ignore[invalid-argument-type]

    def test_di_is_built_once(self):
        context = clearskies.contexts.Context(lambda: "ok")
        assert context.di is context.di
