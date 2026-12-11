from __future__ import annotations

import contextvars
import datetime
import importlib
import inspect
import itertools
import logging
import os
import socket as socket_module
import subprocess as subprocess_module
import sys as sys_module
import uuid as uuid_module
from types import ModuleType
from typing import TYPE_CHECKING, Any, Callable, TypeVar

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

import clearskies.input_outputs.input_output
from clearskies.di.additional_config import AdditionalConfig
from clearskies.di.additional_config_auto_import import AdditionalConfigAutoImport
from clearskies.di.additional_mygrations_auto_import import AdditionalMygrationsAutoImport
from clearskies.di.injectable import Injectable
from clearskies.di.module_overrides import ModuleOverrides
from clearskies.environment import Environment
from clearskies.exceptions import MissingDependency
from clearskies.functional import string

if TYPE_CHECKING:
    from clearskies.autodoc.formats.oai3_json import OAI3SchemaResolver
    from clearskies.clients import GraphqlClient
    from clearskies.cursors.from_environment.mysql import Mysql
    from clearskies.secrets import Secrets


T = TypeVar("T")

# Values that belong to the request being handled (input_output, endpoint_groups).  A context shares one Di across
# all requests, so these can't live on the Di or concurrent requests (e.g. threaded WSGI servers) would see each other's.
request_bindings: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar(
    "clearskies_request_bindings", default=None
)


class Di:
    """
    Build a dependency injection object.

    The dependency injection (DI) container is a key part of clearskies, so understanding how to both configure
    them and get dependencies for your classes is important.  Note however that you don't often have
    to interact with the dependency injection container directly.  All of the configuration options for
    the DI container are also available to all the contexts, which is typically how you will build clearskies
    applications.  So, while you can create a DI container and use it directly, typically you'll just follow
    the same basic techniques to configure your context and use that to run your application.

    These are the main ways to configure the DI container:

     1. Import classes - each imported class is assigned an injection name based on the class name.
     2. Import modules - clearskies will iterate over the module and import all the classes and AdditionalConfigAutoImport classes it finds.
     3. Import AdditionalConfig classes - these allow you to programmatically define dependencies.
     4. Specify bindings - this allows you to provide any kind of value with whatever name you want.
     5. Specify class overrides - these allow you to swap out classes directly.
     6. Extending the Di class - this allows you to provide a default set of values.

    When the DI system builds a class or calls a function, those classes and functions can themselves request any value
    configured inside the DI container.  There are three ways to request the desired dependencies:

     1. By type hinting a class on any arguments (excluding python built-ins)
     2. By specifying the name of a registered dependency
     3. By extending the `clearskies.di.AutoFillProps` class and creating class properties from the `clearskies.di.inject_from` module

    Note that when a class is built/function is called by the DI container, keyword arguments are not allowed
    (because the DI container doesn't know whether or not it should provide optional arguments).  In addition,
    the DI container must be able to resolve all positional arguments.  If the class requests an argument
    that the DI system does not recognize, an error will be thrown.  Finally, it's a common pattern in clearskies
    for some portion of the system to accept functions that will be called by the DI container.  When this happens,
    it's possible for clearskies to provide additional values that may be useful when executing the function.
    The areas that accept functions like this also document the additional dependency injection names that are available.

    Given the variety of ways that dependencies can be specified, it's important to understand the order the priority that
    clearskies uses to determine what value to provide in case there is more than one source.  That order is:

     1. Positional arguments with type hints:
        1. The override class if the type-hinted class has a registered override
        2. A value provided by an AdditionalConfig that can provide the type-hinted class
        3. The class itself if the class has been added explicitly via add_classes or implicitly via add_modules
        4. A clearskies built-in for predefined types
     2. All other positional arguments will have values provided based on the argument name and will receive
        1. Things set via `add_binding(name, value)`
        2. Class added via `add_classes` or `add_modules` which are made available according to their Di name
        3. An AdditionalConfig class with a corresponding `provide_[name]` function
        4. A clearskies built-in for predefined names

    Here is the list of predefined values with their names and types:

    | Injection Name       | Injection Type                                          | Value                                                                                     |
    |----------------------|---------------------------------------------------------|-------------------------------------------------------------------------------------------|
    | di                   | -                                                       | The active Di container                                                                   |
    | now                  | -                                                       | The current time in a datetime object, without timezone                                   |
    | utcnow               | -                                                       | The current time in a datetime object, with timezone set to UTC                           |
    | requests             | requests.Session                                        | A requests object configured to allow a small number of retries                           |
    | input_output         | clearskies.input_outputs.InputOutput                    | The clearskies builtin used for receiving and sending data to the client                  |
    | uuid                 | -                                                       | `import uuid` - the uuid module builtin to python                                         |
    | environment          | clearskies.Environment                                  | A clearskies helper that access config info from the environment or a .env file           |
    | sys                  | -                                                       | `import sys` - the sys module builtin to python                                           |
    | oai3_schema_resolver | -                                                       | Used by the autodoc system                                                                |
    | cursor               | -                                                       | A clearskies database cursor, `clearskies.cursors.from_environment.Mysql()` by default    |
    | endpoint_groups      | -                                                       | The list of endpoint groups handling the request                                          |

    Note: for dependencies with an injection name but no injection type, this means that to inject those values you
    must name your argument with the given injection name.  In all of the above cases though you can still add type
    hints if desired.  So, for instance, you can declare an argument of `utcnow: datetime.datetime`.  clearskies
    will ignore the type hint (since `datetime.datetime` isn't a type with a predefined value in clearskies) and
    identify the value based on the name of the argument.

    Note: multiple `AdditionalConfig` classes can be added to the Di container, and so a single injection name or class
    can potentially be provided by multiple AdditionalConfig classes.  AdditionalConfig classes are checked in the
    reverse of the order they were addded in - classes added last are checked first when trying to find values.

    Note: When importing modules, any classes that inherit from `AdditionalConfigAutoImport` are automatically added
    to the list of additional config classes.  These classes are added at the top of the list, so they are lower
    priority than any classes you add via `add_additional_configs` or the `additional_configs` argument of the Di
    constructor.

    Note: Once a value is constructed, it is cached by the Di container and will automatically be provided for future
    references of that same Di name or class.  Arguments injected in a constructor will always receive the cached
    value.  If you want a "fresh" value of a given dependency, you have to attach instances from the
    `clearskies.di.inject` module onto class proprties.  The instances in the `inject` module generally
    give options for cache control.

    Here's an example that brings most of these pieces together.  Once again, note that we're directly using
    the Di contianer to build class/call functions, while normally you configure the Di container via your context
    and then clearskies itself will build your class or call your functions as needed.  Full explanation comes after
    the example.

    ```python
    from clearskies.di import Di, AdditionalConfig


    class SomeClass:
        def __init__(self, my_value: int):
            self.my_value = my_value


    class MyClass:
        def __init__(self, some_specific_value: int, some_class: SomeClass):
            # `some_specific_value` is defined in both `MyProvider` and `MyOtherProvider`
            # `some_class` will be injected from the type hint, and the actual instance is made by our
            # `MyProvider`
            self.final_value = some_specific_value * some_class.my_value


    class VeryNeedy:
        def __init__(self, my_class, some_other_value: str):
            # We're relying on the automatic conversion of class names to snake_case, so clearskies
            # will connect `my_class` to `MyClass`, which we provided directly to the Di container.

            # some_other_value is specified as a binding
            self.my_class = my_class
            self.some_other_value = some_other_value


    class MyOtherProvider(AdditionalConfig):
        def provide_some_specific_value(self):
            # the order of additional configs will cause this function to be invoked
            # (and hence some_specific_value will be `10`) despite the fact that MyProvider
            # also has a `provide_` function with the same name.
            return 10


    class MyProvider(AdditionalConfig):
        def provide_some_specific_value(self):
            # note that the name of our function matches the name of the argument
            # expected by MyClass.__init__.  Again though, we won't get called because
            # the order the AdditionalConfigs are loaded gives `MyOtherProvider` priority.
            return 5

        def can_build_class(self, class_to_check: type) -> bool:
            # this lets the DI container know that if someone wants an instance
            # of SomeClass, we can build it.
            return class_to_check == SomeClass

        def build_class(self, class_to_provide: type, argument_name: str, di, context: str = ""):
            if class_to_provide == SomeClass:
                return SomeClass(5)
            raise ValueError(
                f"I was asked to build a class I didn't expect '{class_to_provide.__name__}'"
            )


    di = Di(
        classes=[MyClass, VeryNeedy, SomeClass],
        additional_configs=[MyProvider(), MyOtherProvider()],
        bindings={
            "some_other_value": "dog",
        },
    )


    def my_function(my_fancy_argument: VeryNeedy):
        print(f"Jane owns {my_fancy_argument.my_class.final_value}:")
        print(f"{my_fancy_argument.some_other_value}s")


    print(di.call_function(my_function))
    # prints 'Jane owns 50 dogs'
    ```

    When `call_function` is executed on `my_function`, the di system checks the calling arguments of `my_function`
    and runs through the priority list above to populate them.  `my_function` has one argument -
    `my_fancy_argument: VeryNeedy`, which it resolves as so:

     1. The type hint (`VeryNeedy`) matches an imported class.  Therefore, clearskies will build an instance of VeryNeedy and
        provide it for `my_fancy_argument`.
     2. clearskies inpsects the constructor for `VeryNeedy` and finds two arguments, `my_class` and `some_other_value: str`,
        which it attempts to build.
        1. `my_class` has no type hint, so clearskies falls back on name-based resolution.  A class called `MyClass` was imported,
           and per standard naming convention, this automatically becomes available via the name `my_class`.  Thus, clearskies
           prepares to build an instance of `MyClass`. `MyClass` has two arguments: `some_specific_value: int` and
           `some_class: SomeClass`
           1. For `some_specific_value`, the Di service falls back on named-based resolution (because it will never try to
              provide values for type-hints of built-in types).  Both `MyOtherProvider` and `MyProvider` have a method called
              `provide_some_specific_value`, so both can be used to provide this value.  Since `MyOtherProvider` was added to
              the Di container last, it takes priority.  Therefore, clearskies calls `MyOtherProvider.provide_some_specific_value`
              to create the value that it will populate into the `some_specific_value` parameter.
           2. For `some_class: SomeClass`, clearskies evaluates the type-hint.  It works through the additional configs and, since
              `MyProvider` returns True when `can_build_class` is called with  `SomeClass`, the Di container will use this
              additional config to create the value for the `some_class` argument.  Therefore, clearskies calls
              `MyProvider.build_class(SomeClass, 'some_class', di)` and the return value is used for the `some_class` argument.
        2. `some_other_value` uses a built-in for a type hint, so clearskies falls back on name-based resolution.  It falls back
           on the registered binding of `"dog"` to the name `"some_other_value"`, so clearskies provides `"dog"`.
    """

    _added_modules: dict[int, bool]
    _additional_configs: list[AdditionalConfig]
    _mygrations_configs: list[AdditionalMygrationsAutoImport]
    _bindings: dict[str, Any]
    _from_bindings: dict[str, bool]
    _building: dict[int, str | None]
    _classes: dict[str | type, dict[str, int | type]]
    _prepared: dict[str | type, Any]
    _class_overrides_by_name: dict[str, type]
    _class_overrides_by_class: dict[type, Any]
    _config_overrides: dict[type, dict[str, Any]]
    _module_class_overrides: list[tuple[str, dict[type, Any]]]
    _module_bindings: list[tuple[str, dict[str, Any]]]
    _module_config_overrides: list[tuple[str, dict[type, dict[str, Any]]]]
    _type_hint_disallow_list: list[type] = [int, float, str, dict, list, datetime.datetime]
    _now: datetime.datetime | None = None
    _utcnow: datetime.datetime | None = None
    _serial_counter = itertools.count()
    _predefined_classes_name_map: dict[type, str] = {
        requests.Session: "requests",
        clearskies.input_outputs.input_output.InputOutput: "input_output",
        Environment: "environment",
    }

    def __init__(
        self,
        classes: type | list[type] | None = None,
        modules: ModuleType | list[ModuleType] | None = None,
        bindings: dict[str, Any] | None = None,
        additional_configs: AdditionalConfig | list[AdditionalConfig] | None = None,
        class_overrides: dict[type, Any] | None = None,
        config_overrides: dict[type, dict[str, Any]] | None = None,
        module_overrides: dict[ModuleType, dict[str, Any]] | None = None,
        overrides: dict[str, type] | None = None,
        now: datetime.datetime | None = None,
        utcnow: datetime.datetime | None = None,
    ) -> None:
        """
        Create a dependency injection container.

        For details on the parameters, see the related methods:

        classes -> di.add_classes()
        modules -> di.add_modules()
        bindings -> di.add_binding()
        additional_configs -> di.add_additional_configs()
        class_overrides -> di.add_class_override()
        config_overrides -> di.add_config_override()
        module_overrides -> di.add_module_override()
        """
        self._added_modules = {}
        self._additional_configs = []
        self._mygrations_configs = []
        self._bindings = {}
        self._from_bindings = {}
        self._building = {}
        self._classes = {}
        self._class_overrides_by_name = {}
        self._class_overrides_by_class = {}
        self._config_overrides = {}
        self._module_class_overrides = []
        self._module_bindings = []
        self._module_config_overrides = []
        self._prepared = {}
        self._serial = next(Di._serial_counter)
        if classes is not None:
            self.add_classes(classes)
        if modules is not None:
            self.add_modules(modules)
        if bindings is not None:
            for key, value in bindings.items():
                self.add_binding(key, value)
        if additional_configs is not None:
            self.add_additional_configs(additional_configs)
        if class_overrides:
            for class_key, class_value in class_overrides.items():
                self.add_class_override(class_key, class_value)
        if config_overrides:
            for class_key, config_values in config_overrides.items():
                self.add_config_override(class_key, config_values)
        if module_overrides:
            for module, overrides_dict in module_overrides.items():
                self.add_module_override(module, overrides_dict)
        if overrides:
            for key, value in overrides.items():
                self.add_override(key, value)
        if now:
            self.set_now(now)
        if utcnow:
            self.set_utcnow(utcnow)

    def add_classes(self, classes: type | list[type]) -> None:
        """
        Record any class that should be made available for injection.

        All classes that come in here become available via their injection name, which is calculated
        by converting the class name from TitleCase to snake_case.  e.g. the following class:

        ```python
        class MyClass:
            pass
        ```

        gets an injection name of `my_class`.  Also, clearskies will only resolve and reject based on type hints
        if those classes are first added via `add_classes`.  See the following example:

        ```python
        from clearskies.di import Di

        class MyClass:
            name = "Simple Demo"

        di = Di(classes=[MyClass])
        # equivalent: di.add_classes(MyClass), di.add_classes([MyClass])

        def my_function(my_class):
            print(my_class.name)

        def my_function_with_type_hinting(the_name_no_longer_matters: MyClass):
            print(my-class.name)

        # both print 'Simple Demo'
        di.call_function(my_function)
        di.call_function(my_function_with_type_hinting)
        ```
        """
        if not isinstance(classes, list):
            classes = [classes]
        for add_class in classes:
            name = string.camel_case_to_snake_case(add_class.__name__)
            self._classes[name] = {"id": id(add_class), "class": add_class}
            self._classes[add_class] = {"id": id(add_class), "class": add_class}

            # if this is a model class then also add a plural version of its name
            # to the DI configuration
            if hasattr(add_class, "id_column_name"):
                self._classes[string.make_plural(name)] = {"id": id(add_class), "class": add_class}

    def add_modules(
        self, modules: ModuleType | list[ModuleType], root: str | None = None, is_root: bool = True
    ) -> None:
        """
        Add a module to the dependency injection container.

        clearskies will iterate through the module, adding all imported classes into the dependency injection container.

        So, consider the following file structure inside a module:

        ```
        my_module/
            __init__.py
            my_sub_module/
                __init__.py
                my_class.py
        ```

        Assuming that the submodule and class are imported at each level (e.g. my_module/__init__.py imports my_sub_module,
        and my_sub_module/__init__.py imports my_class.py) then you can:

        ```python
        from clearksies.di import Di
        import my_module

        di = Di()
        di.add_modules(
            [my_module]
        )  # also equivalent: di.add_modules(my_module), or Di(modules=[my_module])


        def my_function(my_class):
            pass


        di.call_function(my_function)
        ```

        `my_function` will be called and `my_class` will automatically be populated with an instance of
        `my_module.sub_module.my_class.MyClass`.

        Note that MyClass will be able to declare its own dependencies per normal dependency injection rules.
        See the main docblock in the clearskies.di.Di class for more details about how all the pieces work together.
        """
        if not isinstance(modules, list):
            modules = [modules]

        for module in modules:
            # skip internal python modules
            if not hasattr(module, "__file__") or not module.__file__:
                continue
            module_id = id(module)
            if is_root:
                root = os.path.dirname(module.__file__)
            root_len = len(root) if root else 0
            if module_id in self._added_modules:
                continue
            self._added_modules[module_id] = True

            for name, item in module.__dict__.items():
                if inspect.isclass(item):
                    try:
                        class_root = os.path.dirname(inspect.getfile(item))
                    except TypeError:
                        # built-ins will end up here
                        continue
                    if class_root[:root_len] != root:
                        continue
                    if issubclass(item, Injectable):
                        # Injectable subclasses (e.g. clearskies.di.inject.*) are DI-wiring
                        # descriptors: they only do anything useful via the descriptor protocol
                        # (__get__), when used as a class attribute (`foo = SomeInjectable()`) on
                        # an InjectableProperties class. They are not domain/application classes
                        # meant to be built standalone and resolved by name. Auto-registering them
                        # here would let a bare `build_class()` call construct a useless, un-wired
                        # instance (never invoking __get__) under a name derived from the class's
                        # own name - silently shadowing any `provide_<name>` (AdditionalConfig)
                        # method or explicit binding that was meant to provide that name, and
                        # forcing every Injectable subclass's name to avoid colliding with any
                        # such name across the entire scanned module tree.
                        continue
                    if issubclass(item, ModuleOverrides) and item is not ModuleOverrides:
                        init_args = inspect.getfullargspec(item)
                        nargs = len(init_args.args) if init_args.args else 0
                        nkwargs = len(init_args.defaults) if init_args.defaults else 0
                        if nargs - 1 - nkwargs > 0:
                            raise ValueError(
                                "Error auto-importing module overrides "
                                + item.__name__
                                + ": auto imported module overrides can only have keyword arguments."
                            )
                        module_overrides = item()
                        self._module_class_overrides.append((root or "", module_overrides.get_class_overrides()))
                        self._module_bindings.append((root or "", module_overrides.get_bindings()))
                        self._module_config_overrides.append((root or "", module_overrides.get_config_overrides()))
                        self.add_additional_configs([module_overrides])
                        continue
                    if issubclass(item, AdditionalConfigAutoImport):
                        init_args = inspect.getfullargspec(item)
                        nargs = len(init_args.args) if init_args.args else 0
                        nkwargs = len(init_args.defaults) if init_args.defaults else 0
                        if nargs - 1 - nkwargs > 0:
                            raise ValueError(
                                "Error auto-importing additional config "
                                + item.__name__
                                + ": auto imported configs can only have keyword arguments."
                            )
                        self.add_additional_configs([item()])
                        continue
                    if issubclass(item, AdditionalMygrationsAutoImport) and item is not AdditionalMygrationsAutoImport:
                        init_args = inspect.getfullargspec(item)
                        nargs = len(init_args.args) if init_args.args else 0
                        nkwargs = len(init_args.defaults) if init_args.defaults else 0
                        if nargs - 1 - nkwargs > 0:
                            raise ValueError(
                                "Error auto-importing mygrations config "
                                + item.__name__
                                + ": auto imported mygrations configs can only have keyword arguments."
                            )
                        self._mygrations_configs.append(item())
                        continue
                    self.add_classes([item])
                if inspect.ismodule(item):
                    if not hasattr(item, "__file__") or not item.__file__:
                        continue
                    child_root = os.path.dirname(item.__file__)
                    if child_root[:root_len] != root:
                        continue
                    if module.__name__ == "clearskies":
                        break
                    self.add_modules([item], root=root, is_root=False)

    def add_additional_configs(self, additional_configs: AdditionalConfig | list[AdditionalConfig]) -> None:
        """
        Add an additional config instance to the dependency injection container.

        Additional config class provide an additional way to provide dependencies into the dependency
        injection system.  For more details about how to use them, see both base classes:

         1. clearskies.di.additional_config.AdditionalConfig
         2. clearskies.di.additional_config_auto_import.AdditionalConfigAutoImport

        To use this method:

        ```python
        import clearskies.di


        class MyConfig(clearskies.di.AdditionalConfig):
            def provide_some_value(self):
                return 2

            def provide_another_value(self, some_value):
                return some_value * 2


        di = clearskies.di.Di()
        di.add_additional_configs([MyConfig()])
        # equivalents:
        # di.add_additional_configs(MyConfig())
        # di = clearskies.di.Di(additional_configs=[MyConfig()])


        def my_function(another_value):
            print(another_value)  # prints 4


        di.call_function(my_function)
        ```
        """
        if isinstance(additional_configs, list):
            self._additional_configs.extend(additional_configs)
        else:
            self._additional_configs.append(additional_configs)

    def add_binding(self, key: str, value: Any) -> None:
        """
        Provide a specific value for name-based injection.

        This method attaches a value to a specific dependency injection name.

        ```python
        import clearskies.di

        di = clearskies.di.Di()
        di.add_binding("my_name", 12345)
        # equivalent:
        # di = clearskies.di.Di(bindings={"my_name": 12345})


        def my_function(my_name):
            print(my_name)  # prints 12345


        di.call_function(my_function)
        ```
        """
        # Check if any class currently being built has this key as its context
        for class_id, context in self._building.items():
            if context == key:
                raise KeyError(f"Attempt to set binding for '{key}' while '{key}' was already being built")

        # classes are placed in self._bindings, but any other prepared value goes straight into self._prepared
        self._from_bindings[key] = True
        if inspect.isclass(value):
            self._bindings[key] = value
            if key in self._prepared:
                del self._prepared[key]
        else:
            self._prepared[key] = value

    def add_class_override(self, class_to_override: type, replacement: Any) -> None:
        """
        Override a class for type-based injection.

        This function allows you to replace/mock class provided when relying on type hinting for injection.
        This is most often (but not exclusively) used for mocking out classes during texting.  Note that
        this only overrides that specific class - not classes that extend it.

        Example:
        ```python
        from clearskies.import Di

        class TypeHintedClass:
            my_value = 5

        class ReplacementClass:
            my_value = 10

        di = Di()
        di.add_classes(TypeHintedClass)
        di.add_class_override(TypeHintedClass, ReplacementClass)
        # also di = Di(class_overrides={TypeHintedClass: ReplacementClass})

        def my_function(some_value: TypeHintedClass):
            print(some_value.my_value) # prints 10

        di.call_function(my_function)
        ```
        """
        if not inspect.isclass(class_to_override):
            raise ValueError(
                "Invalid value passed to add_class_override for 'class_to_override' parameter: it was not a class."
            )

        self._class_overrides_by_class[class_to_override] = replacement

    def has_class_override(self, class_to_check: type) -> bool:
        return class_to_check in self._class_overrides_by_class

    def _context_to_class(self, context: str | type | None = None) -> type | None:
        if context is None:
            return None
        if inspect.isclass(context):
            return context

        context_class_entry = self._classes.get(context)
        if not context_class_entry:
            context_class_entry = self._classes.get(string.camel_case_to_snake_case(context))
        context_class = context_class_entry["class"] if context_class_entry else None
        return context_class if inspect.isclass(context_class) else None

    def get_class_override(self, class_to_check: type, context: str | type | None = None) -> Any | None:
        if class_to_check in self._class_overrides_by_class:
            return self._class_overrides_by_class[class_to_check]

        context_class = self._context_to_class(context)
        if not inspect.isclass(context_class):
            return None

        try:
            context_class_root = os.path.dirname(inspect.getfile(context_class))
        except TypeError:
            return None

        for module_root, class_overrides in self._module_class_overrides:
            if context_class_root[: len(module_root)] != module_root:
                continue
            if class_to_check not in class_overrides:
                continue
            return class_overrides[class_to_check]

        return None

    def get_override_by_class(self, object_to_override: Any, context: str | type | None = None) -> Any:
        class_to_check = object_to_override if inspect.isclass(object_to_override) else object_to_override.__class__
        override = self.get_class_override(class_to_check, context=context)
        if override is None:
            return object_to_override

        if inspect.isclass(override):
            build_context = context.__name__ if inspect.isclass(context) else context
            return self.build_class(override, context=build_context)
        self.inject_properties(override.__class__)
        return override

    def add_config_override(self, class_to_override: type, config_values: dict[str, Any]) -> None:
        """
        Override specific config values on instances of a class when used as an injectable property.

        This is useful when a module ships a pre-configured backend (or any ``Configurable`` class)
        and you need to patch one or two config values (e.g. ``base_url``) for a specific environment
        without replacing the entire class.

        Resolution priority (highest first):

        1. Global class overrides (``add_class_override``)
        2. Global config overrides (this method)
        3. Per-module context overrides (``add_module_override`` / ``module_overrides=``)
        4. Module-scoped class overrides (``ModuleOverrides.class_overrides``)
        5. Module-scoped config overrides (``ModuleOverrides.config_overrides``)
        6. Instance as-is

        Example:
        ```python
        di = Di(
            modules=[my_module],
            config_overrides={ApiBackend: {"base_url": "https://test.example.com/v1"}},
        )
        ```

        Or:

        ```python
        di = Di(modules=[my_module])
        di.add_config_override(ApiBackend, {"base_url": "https://test.example.com/v1"})
        ```
        """
        if not inspect.isclass(class_to_override):
            raise ValueError(
                "Invalid value passed to add_config_override for 'class_to_override' parameter: it was not a class."
            )
        self._config_overrides[class_to_override] = config_values

    def add_module_override(self, module: ModuleType, overrides: dict[str, Any]) -> None:
        """
        Override specific class, config, or binding values for a single module from outside.

        This is the key extensibility point for including third-party or shared modules in a project
        and adjusting their dependency graph without modifying the module itself.  Overrides registered
        here take precedence over the module's own ``ModuleOverrides`` declarations but are still
        subordinate to global ``class_overrides``, ``config_overrides``, and ``bindings``.

        Resolution priority (highest first):

        1. Global class overrides (``add_class_override``)
        2. Global config overrides (``add_config_override``)
        3. Global bindings (``add_binding``)
        4. Per-module overrides from context (this method)
        5. Module's own ``ModuleOverrides`` declarations
        6. Instance as-is

        ``overrides`` is a dict with any combination of these keys:

        - ``class_overrides`` — replaces injectable class attributes scoped to this module
        - ``config_overrides`` — patches config values on ``Configurable`` instances scoped to this module
        - ``bindings`` — provides named DI dependencies scoped to this module

        Example:
        ```python
        import my_module
        from clearskies.di import Di

        di = Di(
            modules=[my_module],
            module_overrides={
                my_module: {
                    "class_overrides": {ApiBackend: MemoryBackend()},
                    "config_overrides": {ApiBackend: {"base_url": "https://test.example.com"}},
                    "bindings": {"api_key": "test-key"},
                }
            },
        )
        ```
        """
        if not hasattr(module, "__file__") or not module.__file__:
            raise ValueError(f"Cannot add module override for '{module}': module has no __file__ attribute.")
        root = os.path.dirname(module.__file__)

        valid_keys = {"class_overrides", "config_overrides", "bindings"}
        unknown_keys = set(overrides.keys()) - valid_keys
        if unknown_keys:
            raise ValueError(
                f"Unknown key(s) in module_overrides for '{module.__name__}': "
                + ", ".join(f"'{k}'" for k in sorted(unknown_keys))
                + f". Allowed keys: {', '.join(sorted(valid_keys))}."
            )

        # Prepend so these beat the module's own ModuleOverrides (which are appended during add_modules)
        if "class_overrides" in overrides:
            self._module_class_overrides.insert(0, (root, overrides["class_overrides"]))
        if "config_overrides" in overrides:
            self._module_config_overrides.insert(0, (root, overrides["config_overrides"]))
        if "bindings" in overrides:
            self._module_bindings.insert(0, (root, overrides["bindings"]))

    def get_config_override(self, class_to_check: type, context: str | type | None = None) -> dict[str, Any] | None:
        """
        Return any config overrides registered for the given class, considering scope.

        Global config overrides take precedence over module-scoped ones.
        """
        if class_to_check in self._config_overrides:
            return self._config_overrides[class_to_check]

        context_class = self._context_to_class(context)
        if not inspect.isclass(context_class):
            return None

        try:
            context_class_root = os.path.dirname(inspect.getfile(context_class))
        except TypeError:
            return None

        for module_root, config_overrides in self._module_config_overrides:
            if context_class_root[: len(module_root)] != module_root:
                continue
            if class_to_check not in config_overrides:
                continue
            return config_overrides[class_to_check]

        return None

    def apply_config_overrides(self, instance: Any, config_values: dict[str, Any]) -> Any:
        """
        Return a copy of the instance with the given config values patched.

        Only applies to ``Configurable`` instances.  Non-configurable objects are
        returned unchanged.
        """
        import copy

        from clearskies.configurable import Configurable

        if not isinstance(instance, Configurable):
            return instance

        patched = copy.copy(instance)
        patched._config = {**(instance._config or {})}
        for name, value in config_values.items():
            patched._config[name] = value
        patched.finalize_and_validate_configuration()
        return patched

    def add_override(self, name: str, replacement_class: type) -> None:
        """Override a specific injection name by specifying a class that should be injected in its place."""
        if not inspect.isclass(replacement_class):
            raise ValueError(
                "Invalid value passed to add_override for 'replacement_class' parameter: a class should be passed but I got a "
                + str(type(replacement_class))
            )

        self._class_overrides_by_name[name] = replacement_class

    def set_now(self, now: datetime.datetime) -> None:
        """Set the current time which will be passed along to any dependency arguments named `now`."""
        if now.tzinfo is not None:
            raise ValueError(
                "set_now() was passed a datetime object with timezone information - it should only be given timezone-naive datetime objects.  Maybe you meant to use di.set_utcnow()"
            )
        self._now = now

    def set_utcnow(self, utcnow: datetime.datetime) -> None:
        """Set the current time which will be passed along to any dependency arguments named `utcnow`."""
        if not utcnow.tzinfo:
            raise ValueError(
                "set_utcnow() was passed a datetime object without timezone information - it should only be given timezone-aware datetime objects.  Maybe you meant to use di.set_now()"
            )
        self._utcnow = utcnow

    def build(self, thing: Any, context: str | None = None, cache: bool = False) -> Any:
        """
        Have the dependency injection container build a value for you.

        This will accept either a dependency injection name or a class.
        """
        if inspect.isclass(thing):
            return self.build_class(thing, context=context, cache=cache)
        elif type(thing) == str:
            return self.build_from_name(thing, context=context, cache=cache)
        elif callable(thing):
            raise ValueError("build received a callable: you probably want to use di.call_function()")

        # if we got here then our thing is already and object of some sort and doesn't need anything further
        return thing

    def build_from_name(self, name: str, context: str | None = None, cache: bool = False) -> Any:
        """
        Build a dependency based on its name.

        Order of priority:
          1. Things set via `add_binding(name, value)`
          2. Class added via `add_classes` or `add_modules` which are made available according to their Di name
          3. An AdditionalConfig class with a corresponding `provide_[name]` function
          4. The Di class itself if it has a matching `provide_[name]` function (aka the builtins)
        """
        request_values = request_bindings.get()
        if request_values is not None and name in request_values:
            return request_values[name]

        if name in self._prepared and (cache or name in self._from_bindings):
            self.inject_properties(self._prepared[name].__class__)
            return self._prepared[name]

        if name in self._bindings:
            built_value = self.build(self._bindings[name], context=context)
            if cache:
                self._prepared[name] = built_value
            return built_value

        # module-scoped bindings apply only for classes originating from that module root
        if context:
            context_class = self._context_to_class(context)
            if inspect.isclass(context_class):
                try:
                    context_class_root = os.path.dirname(inspect.getfile(context_class))
                except TypeError:
                    context_class_root = ""
                for module_root, bindings in self._module_bindings:
                    if context_class_root[: len(module_root)] != module_root:
                        continue
                    if name not in bindings:
                        continue
                    binding_value = bindings[name]
                    if inspect.isclass(binding_value):
                        built_value = self.build_class(binding_value, context=context)
                    else:
                        built_value = binding_value
                    if cache:
                        self._prepared[name] = built_value
                    return built_value

        if name in self._class_overrides_by_name or name in self._classes:
            if name in self._class_overrides_by_name:
                class_to_build = self._class_overrides_by_name[name]
            else:
                class_entry = self._classes[name]["class"]
                if not isinstance(class_entry, type):
                    raise TypeError(f"Expected a class for '{name}', got {type(class_entry)}")
                class_to_build = class_entry
            built_value = self.build_class(class_to_build, context=context)
            if cache:
                self._prepared[name] = built_value
            return built_value

        # additional configs are meant to override ones that come before, with most recent ones
        # taking precedence.  Therefore, start at the end (e.g. FILO instead of FIFO, except nothing actually leaves)
        for index in range(len(self._additional_configs) - 1, -1, -1):
            additional_config = self._additional_configs[index]
            if not additional_config.can_build(name):
                continue
            built_value = additional_config.build(name, self, context if context else "")
            self.inject_properties(built_value.__class__)
            if cache and additional_config.can_cache(name, self, context if context else ""):
                self._prepared[name] = built_value
            return built_value

        if hasattr(self, f"provide_{name}"):
            built_value = self.call_function(getattr(self, f"provide_{name}"))
            self.inject_properties(built_value.__class__)
            if cache and self.can_cache(name, context if context else ""):
                self._prepared[name] = built_value
            return built_value

        # why twice?  When a "concrete" value is bound directly to a DI name, it is just
        # put directly in the cache.  Therefore, if cache=False, we won't find it (which is a bug).
        # Therefore, if we get to the very bottom, haven't found anything, but it is in the
        # cache: well, it's time to use the cache.
        if name in self._prepared:
            return self._prepared[name]

        context_note = f" for {context}" if context else ""
        raise MissingDependency(
            f"I was asked to build {name}{context_note} but there is no added class, configured binding, "
            + f"or a corresponding 'provide_{name}' method for this name."
        )

    def build_argument(self, argument_name: str, type_hint: type | None, context: str = "", cache: bool = True) -> Any:
        """
        Build an argument given the name and type hint.

        Runs through the resolution order described in the docblock at the top of the Di class to build an argument given
        its name and type-hint.
        """
        built_value = self.build_class_from_type_hint(argument_name, type_hint, context=context, cache=True)
        if built_value is not None:
            return built_value
        return self.build_from_name(argument_name, context=context, cache=True)

    def build_class(self, class_to_build: type, context: str | None = None, cache: bool = True) -> Any:
        """
        Build a class.

        The class constructor cannot accept any kwargs.   See self._disallow_kwargs for more details
        """
        if class_to_build in self._prepared and cache:
            return self._prepared[class_to_build]
        my_class_name = class_to_build.__name__

        init_args = inspect.getfullargspec(class_to_build)

        # Check for *args or **kwargs in the signature - we don't support these
        if init_args.varargs is not None:
            raise ValueError(f"Cannot build class '{class_to_build.__name__}' because it has *args in its constructor")
        if init_args.varkw is not None:
            raise ValueError(
                f"Cannot build class '{class_to_build.__name__}' because it has **kwargs in its constructor"
            )

        # Separate out required positional arguments from optional keyword arguments.
        # We ignore the first argument since that is `self`.  We will build all required positional arguments
        # via DI, but we won't try to provide optional keyword arguments (arguments with defaults) unless their
        # default value is a class that needs to be built by DI.  In that case we'll build the class and pass
        # it as a keyword argument.  Otherwise we let the argument use its default value.
        all_args = init_args.args[1:]
        if init_args.defaults:
            # Only put required positional arguments into build_arguments
            build_arguments = all_args[: -len(init_args.defaults)]
        else:
            # No defaults means all arguments are required positional arguments
            build_arguments = all_args
        if not build_arguments:
            self.inject_properties(class_to_build)
            built_value = class_to_build()
            if cache:
                self._prepared[class_to_build] = built_value
            return built_value

        # self._building will help us keep track of what we're already building, and what we are building it for.
        # This is partly to give better error messages, but mainly to detect cyclical dependency trees.
        # We use id(class_to_build) because this uniquely identifies a class (while the name won't, since two
        # different classes can have the same name but be in different modules).  Therefore, before we start
        # building a class, see if its id is in self._building, raise an error if so, or continue if not.
        class_id = id(class_to_build)
        if class_id in self._building:
            original_context_label = (
                f"'{self._building[class_id]}'" if self._building[class_id] is not None else "itself"
            )
            raise ValueError(
                f"Circular dependencies detected while building '{my_class_name}' because '"
                + f"{my_class_name} is a dependency of both '{context}' and {original_context_label}"
            )

        self._building[class_id] = context
        # Turn on caching when building the automatic dependencies that get injected into a class constructor
        args = [
            self.build_argument(
                build_argument, init_args.annotations.get(build_argument, None), context=my_class_name, cache=True
            )
            for build_argument in build_arguments
        ]

        # Check if any optional keyword argument defaults are classes that need to be built by DI.
        # This handles cases like `def __init__(self, logger=Logger):` where Logger is a class that
        # itself has dependencies that need to be injected. We build the class and pass it as a keyword
        # argument. For all other defaults (None, strings, numbers, etc.) we just let them use their
        # default value.
        kwargs = {}
        if init_args.defaults:
            kwarg_names = all_args[-len(init_args.defaults) :]
            for idx, kwarg_name in enumerate(kwarg_names):
                default_value = init_args.defaults[idx]
                if inspect.isclass(default_value):
                    kwargs[kwarg_name] = self.build_class(default_value, context=my_class_name, cache=True)

        del self._building[class_id]

        self.inject_properties(class_to_build)
        built_value = class_to_build(*args, **kwargs)
        if cache:
            self._prepared[class_to_build] = built_value
        return built_value

    def build_class_from_type_hint(
        self, argument_name: str, class_to_build: type | None, context: str = "", cache: bool = True
    ) -> Any | None:
        """
        Build an argument from a type hint.

        Note that in many cases we can't actually build the thing.  It may be a type hint of a built-in or some other value
        that we're not configured to deal with.  In that case, just return None and the calling method will deal with it.

        This follows the resolution order defined in the docblock of the Di class.
        """
        # these first checks just verify that it is something that we can actually build
        if not class_to_build:
            return None
        if not callable(class_to_build):
            return None

        request_values = request_bindings.get()
        request_name = self._predefined_classes_name_map.get(class_to_build)
        if request_values is not None and request_name in request_values:
            return request_values[request_name]

        # check our class overrides
        replacement = self.get_class_override(class_to_build, context=context)
        if replacement is not None:
            if not inspect.isclass(replacement):
                return replacement
            return self.build_class(replacement, context=context, cache=cache)

        # generally we can't build abstract classes, so if the class is abstract then we should pass.
        # However, this is not the case if it has an override - then the developer has given us specific guidance
        if inspect.isabstract(class_to_build):
            return None

        # next check our additional config classes
        built_value = None
        can_cache = False
        for index in range(len(self._additional_configs) - 1, -1, -1):
            additional_config = self._additional_configs[index]
            if not additional_config.can_build_class(class_to_build):
                continue

            built_value = additional_config.build_class(class_to_build, argument_name, self, context=context)
            can_cache = additional_config.can_cache_class(class_to_build, self, context)
            break

        # a small handful of predefined classes
        if class_to_build in self._predefined_classes_name_map:
            dependency_name = self._predefined_classes_name_map[class_to_build]
            built_value = self.call_function(getattr(self, f"provide_{dependency_name}"))
            can_cache = self.can_cache(dependency_name, context if context else "")

        # finally, if we found something, cache and/or return it
        if built_value is not None:
            if cache and can_cache:
                self._prepared[class_to_build] = built_value
            return built_value

        # last but not least we build the class itself as long as it has been imported into the Di system
        if class_to_build in self._classes:
            return self.build_class(class_to_build, context=context, cache=cache)

        return None

    def build_standard_lib(self, name: str, context: str | None = None, cache: bool = False) -> Any | None:
        """
        Build a standard library type.

        This method exists to allow for future expansion of the DI system to handle standard library
        types. It supports both module names (e.g., "os", "sys") and dotted attribute access
        (e.g., "os.environ", "os.path").
        """
        try:
            instance = self.build_from_name(name, context, cache)
            if instance is not None:
                return instance
            raise MissingDependency
        except MissingDependency:
            pass
        try:
            # Handle dotted names like "os.environ" by importing the base module
            # and then getting the attribute. First, try importing the full dotted
            # path as a module (e.g. "json.tool", "jwcrypto.jws").
            if "." in name:
                try:
                    library = importlib.import_module(name)
                    self.add_binding(name, library)
                    return library
                except ImportError:
                    # Not an importable submodule; continue with attribute traversal.
                    pass

                parts = name.split(".")
                module_name = parts[0]
                library = importlib.import_module(module_name)

                # Navigate through the attribute chain
                result: Any = library
                for attr in parts[1:]:
                    result = getattr(result, attr)

                self.add_binding(name, result)
                return result
            else:
                library = importlib.import_module(name)
                self.add_binding(name, library)
                return library
        except (ImportError, AttributeError):
            context_note = f" for {context}" if context else ""
            raise MissingDependency(
                f"I was asked to build {name}{context_note} but there is no dependency available, configured binding, "
                + f"or a corresponding 'provide_{name}' method for this name."
            )
        return None

    def call_function(self, callable_to_execute: Callable[..., T], **kwargs: Any) -> T:
        """
        Call a function, building any positional arguments and providing them.

        Any kwargs passed to call_function will populate the equivalent dependencies.

        ```python
        from clearskies.di import Di

        di = Di(bindings={"some_name": "hello"})


        def my_function(some_name, some_other_name):
            print(f"{some_name} {some_other_value}")  # prints 'hello world'


        di.call_function(my_function, some_other_value="world")
        ```
        """
        args_data = inspect.getfullargspec(callable_to_execute)

        # we need to decide if we've been passed a bound method, because then we need to ignore the
        # first argument (aka `self`).  The simplest way to do this is to check for the `__self__` attr,
        # but this will be fooled by methods with decorators.  There doesn't seem to be a good solution to this
        # that works in all cases: https://stackoverflow.com/a/50074581/1921979
        call_arguments = args_data.args
        if hasattr(callable_to_execute, "__self__"):
            call_arguments = call_arguments[1:]

        # separate out args and kwargs.  kwargs for the function are only allowed to come out of the kwargs
        # we were passed.  If the function has a kwarg that we don't have, then ignore it.
        # args come out of dependencies or the kwargs passed to us.  If an arg is missing, then throw an error.
        nargs = len(call_arguments)
        nkwargs = len(args_data.defaults) if args_data.defaults else 0
        arg_names = call_arguments[: nargs - nkwargs]
        kwarg_names = call_arguments[nargs - nkwargs :]

        callable_context = getattr(callable_to_execute, "__name__", str(callable_to_execute))
        callable_args = [
            (
                kwargs[arg]
                if arg in kwargs
                else self.build_argument(
                    arg,
                    args_data.annotations.get(arg, None),
                    context=callable_context,
                    cache=True,
                )
            )
            for arg in arg_names
        ]
        callable_kwargs: dict[str, Any] = {}
        for kwarg_name in kwarg_names:
            if kwarg_name not in kwargs:
                continue
            callable_kwargs[kwarg_name] = kwargs[kwarg_name]

        return callable_to_execute(*callable_args, **callable_kwargs)

    def _disallow_kwargs(self, action: str) -> None:
        """
        Raise an exception.

        This is used to raise an exception and stop building a class if its constructor accepts kwargs. To be clear,
        we actually can support kwargs - it just doesn't make much sense.  The issue is that keywords are
        optional, so a dependency injection framework doesn't know what to do with them.  Ignore them?  Provide them?
        The behavior is unclear, and therefore, bug prone.

        If you need to create a class that accepts kwargs in its constructor you can do  that though - just override
        this method in your DI class and don't raise an exception.  If you do that, everything will still work but
        nothing will be provided for your kwargs.

        Another option would be to do a self.build_from_name on the kwargs names, but only provide the kwarg
        if the name is something that the DI container can actually provide (and otherwise just let it fall back
        on the default).  However, I'm not convinced that will be a helpful use case, so I'm not implementing
        it right now.
        """
        raise ValueError(f"Cannot {action} because it has keyword arguments.")

    def can_cache(self, name: str, context: str) -> bool:
        """Control whether or not to cache a value built by the DI container."""
        if name == "now" or name == "utcnow":
            return False
        return True

    def inject_properties(self, cls: type) -> None:
        from clearskies.di import InjectableProperties

        if issubclass(cls, InjectableProperties):
            cls.injectable_properties(self)
            return

        if not hasattr(cls, "__injectable_properties_sanity_check"):
            return

        for attribute_name in dir(cls):
            attribute = getattr(cls, attribute_name)
            if hasattr(attribute, "initiated_guard") and hasattr(attribute, "set_di"):
                raise ValueError(
                    f"Class '{cls.__name__}' has an injectable property attached, but does not include clearskies.di.injectable_properties.InjectableProperties in it's parent classes.  You must include this as a parent class."
                )
        setattr(cls, "__injectable_properties_sanity_check", True)
        return

    def provide_di(self) -> Di:
        return self

    def provide_requests(self) -> requests.Session:
        retry_strategy = Retry(
            total=3,
            status_forcelist=[429, 500, 502, 503, 504],
            backoff_factor=1,
            allowed_methods=["GET", "POST", "DELETE", "OPTIONS", "PATCH"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session = requests.Session()
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    def provide_sys(self) -> ModuleType:
        return sys_module

    def provide_environment(self) -> Environment:
        self.inject_properties(Environment)
        return Environment(os.getcwd() + "/.env")

    def provide_graphql_client(self) -> GraphqlClient:
        from clearskies.clients import GraphqlClient

        return GraphqlClient()

    def provide_cursor(self) -> Mysql:
        from clearskies.cursors.from_environment import Mysql

        return Mysql()

    def provide_now(self) -> datetime.datetime:
        return datetime.datetime.now() if self._now is None else self._now

    def provide_utcnow(self) -> datetime.datetime:
        return datetime.datetime.now(datetime.timezone.utc) if self._utcnow is None else self._utcnow

    def provide_input_output(self) -> None:
        raise AttributeError(
            "The dependency injector requested an InputOutput but none has been configured.  Alternatively, if you directly called `di.build('input_output')` then try again with `di.build('input_output', cache=True)`"
        )

    def provide_oai3_schema_resolver(self) -> OAI3SchemaResolver:
        from clearskies import autodoc

        return autodoc.formats.oai3_json.OAI3SchemaResolver()

    def provide_uuid(self) -> ModuleType:
        return uuid_module

    def provide_secrets(self) -> Secrets:
        import clearskies.secrets

        return clearskies.secrets.Secrets()

    def provide_memory_backend_default_data(self) -> list[Any]:
        return []

    def provide_global_table_prefix(self) -> str:
        return ""

    def provide_akeyless_sdk(self) -> Any:
        import akeyless

        return akeyless

    def provide_endpoint_groups(self) -> list[Any]:
        return []

    def provide_logger(self) -> logging.Logger:
        return logging.getLogger()

    def provide_socket(self) -> ModuleType:
        return socket_module

    def provide_subprocess(self) -> ModuleType:
        return subprocess_module

    def get_mygrations_sql_paths(self, allowed_class_names: list[str] | None = None) -> list[str]:
        """
        Return auto-imported SQL migration paths, deduplicated, preserving insertion order.

        Paths are collected from all AdditionalMygrationsAutoImport subclasses that were
        discovered during add_modules().  Each subclass resolves its own relative paths
        against its own file location before returning them.

        If `allowed_class_names` is provided and non-empty, only configs whose class name
        appears in that list will contribute paths.  If it is None or empty, all configs
        are included.
        """
        allowed: set[str] | None = set(allowed_class_names) if allowed_class_names else None
        seen: set[str] = set()
        result: list[str] = []
        for mygrations_config in self._mygrations_configs:
            if allowed is not None and mygrations_config.__class__.__name__ not in allowed:
                continue
            for path in mygrations_config.sql_paths():
                if path not in seen:
                    seen.add(path)
                    result.append(path)
        return result
