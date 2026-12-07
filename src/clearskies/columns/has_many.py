from __future__ import annotations

from typing import TYPE_CHECKING, Any, Generic, Self, TypeVar, cast, overload

from clearskies import configs, decorators, typing
from clearskies.autodoc.schema import Array as AutoDocArray
from clearskies.autodoc.schema import Object as AutoDocObject
from clearskies.column import Column
from clearskies.di.inject import InputOutput
from clearskies.functional import string, validations

if TYPE_CHECKING:
    from clearskies import Column, Model, typing
    from clearskies.autodoc.schema import Schema as AutoDocSchema
    from clearskies.model import ModelClassReference

ChildModel = TypeVar("ChildModel", bound="Model")


class HasMany(Column, Generic[ChildModel]):
    """
    A column to manage a "has many" relationship.

    In order to manage a has-many relationship, the child model needs a column that stores the
    id of the parent record it belongs to.  Also remember that the reverse of a has-many relationship
    is a belongs-to relationship: the parent has many children, the child belongs to a parent.

    There's an automatic standard where the name of the column in thie child table that stores the
    parent id is made by converting the parent model class name into snake case and then appending
    `_id`.  For instance, if the parent model is called the `DooHicky` class, the child model is
    expected to have a column named `doo_hicky_id`.  If you use a different column name for the
    id in your child model, then just update the `foreign_column_name` property on the `HasMany`
    column accordingly.

    See the BelongsToId class for additional background and directions on avoiding circular dependency trees.

    ## Example: Reading Children

    ```python
    import clearskies


    class Product(clearskies.Model):
        id_column_name = "id"
        backend = clearskies.backends.MemoryBackend()

        id = clearskies.columns.Uuid()
        name = clearskies.columns.String()
        category_id = clearskies.columns.String()


    class Category(clearskies.Model):
        id_column_name = "id"
        backend = clearskies.backends.MemoryBackend()

        id = clearskies.columns.Uuid()
        name = clearskies.columns.String()
        products = clearskies.columns.HasMany(Product)


    def test_has_many(products: Product, categories: Category):
        toys = categories.create({"name": "Toys"})
        auto = categories.create({"name": "Auto"})

        # create some toys
        ball = products.create({"name": "Ball", "category_id": toys.id})
        fidget_spinner = products.create({"name": "Fidget Spinner", "category_id": toys.id})
        crayon = products.create({"name": "Crayon", "category_id": toys.id})

        # the HasMany column is an interable of matching records
        toy_names = [product.name for product in toys.products]

        # it specifically returns a models object so you can do more filtering/transformations
        return toys.products.sort_by("name", "asc")


    cli = clearskies.contexts.Cli(
        clearskies.endpoints.Callable(
            test_has_many,
            model_class=Product,
            readable_column_names=["id", "name"],
        ),
        classes=[Category, Product],
    )

    if __name__ == "__main__":
        cli()
    ```

    And if you execute this it will return:

    ```json
    {
        "status": "success",
        "error": "",
        "data": [
            {"id": "edc68e8d-7fc8-45ce-98f0-9c6f883e4e7f", "name": "Ball"},
            {"id": "b51a0de5-c784-4e0c-880c-56e5bf731dfd", "name": "Crayon"},
            {"id": "06cec3af-d042-4d6b-a99c-b4a0072f188d", "name": "Fidget Spinner"},
        ],
        "pagination": {},
        "input_errors": {},
    }
    ```

    ## Writing Children

    The HasMany class allows you to set children directly as a list of dictionaries containing the
    child data.  All children included in that list will be attached to the parent.  Any children that
    are already attached to the parent but are not included in the list will be deleted.  To update a
    record that is already attached to the parent, include it's id in the child data.  If no id is
    included, a new child record will be created.  Here's an example:

    ```python
    import clearskies

    class Product(clearskies.Model):
        id_column_name = "id"
        backend = clearskies.backends.MemoryBackend()

        id = clearskies.columns.Uuid()
        name = clearskies.columns.String()
        category_id = clearskies.columns.String()

    class Category(clearskies.Model):
        id_column_name = "id"
        backend = clearskies.backends.MemoryBackend()

        id = clearskies.columns.Uuid()
        name = clearskies.columns.String()
        products = clearskies.columns.HasMany(Product)

    def has_many_writeable(products: Product, categories: Category):
        category = categories.create({
            "name": "test",
            "products": [
                {"name": "car"},
                {"name": "truck"},
            ]
        })

        result = {
            "after_first_save": [
                {"id": product.id, "name": product.name} for product in category.products
            ]
        }

        car = products.find("name=car")
        category.save({
            "products": [
                {"id": car.id, "name": "cool car"},
                {"name": "suv"},
            ]
        })

        result["after_second_save"] = [
            {"id": product.id, "name": product.name} for product in category.products
        ]

        return result


    cli = clearskies.contexts.Cli(
        clearskies.endpoints.Callable(
            has_many_writeable,
        ),
        classes=[Product, Category]
    )
    cli()
    ```

    Which, if you execute it, will return:

    ```json
    {
        "status": "success",
        "error": "",
        "data": {
            "after_first_save": [
                {
                    "id": "0fc960b0-2c20-4153-a427-640bd2075895",
                    "name": "car"
                },
                {
                    "id": "a3f30225-6f66-42b0-b448-75f7495a36f6",
                    "name": "truck"
                }
            ],
            "after_second_save": [
                {
                    "id": "0fc960b0-2c20-4153-a427-640bd2075895",
                    "name": "cool car"
                },
                {
                    "id": "f2fc1efa-0339-4edb-8c6a-7c36d68c3eb0",
                    "name": "suv"
                }
            ]
        },
        "pagination": {},
        "input_errors": {}
    }
    ```
    """

    is_searchable = configs.Boolean(default=False)
    _descriptor_config_map = None

    """ The model class for the child table we keep our "many" records in. """
    child_model_class = configs.ModelClass(required=True)

    """
    The name of the column in the child table that connects it back to the parent.

    By default this is populated by converting the model class name from TitleCase to snake_case and appending _id.
    So, if the model class is called `ProductCategory`, this becomes `product_category_id`.  This MUST correspond to
    the actual name of a column in the child table.  This is used so that the parent can find its child records.

    Example:

    ```python
    import clearskies

    class Product(clearskies.Model):
        id_column_name = "id"
        backend = clearskies.backends.MemoryBackend()

        id = clearskies.columns.Uuid()
        name = clearskies.columns.String()
        my_parent_category_id = clearskies.columns.String()

    class Category(clearskies.Model):
        id_column_name = "id"
        backend = clearskies.backends.MemoryBackend()

        id = clearskies.columns.Uuid()
        name = clearskies.columns.String()
        products = clearskies.columns.HasMany(Product, foreign_column_name="my_parent_category_id")

    def test_has_many(products: Product, categories: Category):
        toys = categories.create({"name": "Toys"})

        fidget_spinner = products.create({"name": "Fidget Spinner", "my_parent_category_id": toys.id})
        crayon = products.create({"name": "Crayon", "my_parent_category_id": toys.id})
        ball = products.create({"name": "Ball", "my_parent_category_id": toys.id})

        return toys.products.sort_by("name", "asc")

    cli = clearskies.contexts.Cli(
        clearskies.endpoints.Callable(
            test_has_many,
            model_class=Product,
            readable_column_names=["id", "name"],
        ),
        classes=[Category, Product],
    )

    if __name__ == "__main__":
        cli()
    ```

    Compare to the first example for the HasMany class.  In that case, the column in the product model which
    contained the category id was `category_id`, and the `products` column didn't have to specify the
    `foreign_column_name` (since the column name followed the naming rule).  As a result, `category.products`
    was able to find all children of a given category.  In this example, the name of the column in the product
    model that contains the category id was changed to `my_parent_category_id`.  Since this no longer matches
    the naming convention, we had to specify `foreign_column_name="my_parent_category_id"` in `Category.products`,
    in order for the `HasMany` column to find the children.  Therefore, when invoked it returns the same thing:

    ```json
    {
        "status": "success",
        "error": "",
        "data": [
            {
                "id": "3cdd06e0-b226-4a4a-962d-e8c5acc759ac",
                "name": "Ball"
            },
            {
                "id": "debc7968-976a-49cd-902c-d359a8abd032",
                "name": "Crayon"
            },
            {
                "id": "0afcd314-cdfc-4a27-ac6e-061b74ee5bf9",
                "name": "Fidget Spinner"
            }
        ],
        "pagination": {},
        "input_errors": {}
    }
    ```
    """
    foreign_column_name = configs.ModelToIdColumn()

    """
    Columns from the child table that should be included when converting this column to JSON.

    You can tell an endpoint to include a `HasMany` column in the response.  If you do this, the columns
    from the child class that are included in the JSON response are determined by `readable_child_column_names`.
    Example:

    ```python
    import clearskies

    class Product(clearskies.Model):
        id_column_name = "id"
        backend = clearskies.backends.MemoryBackend()

        id = clearskies.columns.Uuid()
        name = clearskies.columns.String()
        category_id = clearskies.columns.String()

    class Category(clearskies.Model):
        id_column_name = "id"
        backend = clearskies.backends.MemoryBackend()

        id = clearskies.columns.Uuid()
        name = clearskies.columns.String()
        products = clearskies.columns.HasMany(Product, readable_child_column_names=["id", "name"])

    def test_has_many(products: Product, categories: Category):
        toys = categories.create({"name": "Toys"})

        fidget_spinner = products.create({"name": "Fidget Spinner", "category_id": toys.id})
        ball = products.create({"name": "Ball", "category_id": toys.id})
        crayon = products.create({"name": "Crayon", "category_id": toys.id})

        return toys

    cli = clearskies.contexts.Cli(
        clearskies.endpoints.Callable(
            test_has_many,
            model_class=Category,
            readable_column_names=["id", "name", "products"],
        ),
        classes=[Category, Product],
    )

    if __name__ == "__main__":
        cli()
    ```

    In this example we're no longer returning a list of products directly.  Instead, we're returning a query
    on the categories nodel and asking the endpoint to also unpack their products.  We set `readable_child_column_names`
    to `["id", "name"]` for `Category.products`, so when the endpoint unpacks the products, it includes those columns:

    ```json
    {
        "status": "success",
        "error": "",
        "data": [
            {
                "id": "c8a71c81-fa0e-427d-a166-159f3c9de72b",
                "name": "Office Supplies",
                "products": [
                    {
                        "id": "6d24ffa2-6e1b-4ce9-87ff-daf2ba237c92",
                        "name": "Stapler"
                    },
                    {
                        "id": "3a42cd7d-6804-465e-9fb1-055fafa7fc62",
                        "name": "Chair"
                    }
                ]
            },
            {
                "id": "5a790950-858b-411a-bf5c-1338a28e73d0",
                "name": "Toys",
                "products": [
                    {
                        "id": "d4022224-cc22-49c2-8da9-7a8f9fa7e976",
                        "name": "Fidget Spinner"
                    },
                    {
                        "id": "415fa48e-984a-4703-b6e6-f88f741403c8",
                        "name": "Ball"
                    },
                    {
                        "id": "58328363-5180-441c-b1a8-1b92e12a8f08",
                        "name": "Crayon"
                    }
                ]
            }
        ],
        "pagination": {},
        "input_errors": {}
    }

    ```

    """
    readable_child_column_names = configs.ReadableModelColumns("child_model_class")

    """
    The list of columns in the child class that can be included when saving child models through the parent
    """
    writeable_child_column_names = configs.WriteableModelColumns("child_model_class")

    """
    Whether or not to allow children records to be reassigned during a bulk save.

    This is False by default for protection against bugs.  When this is False, and you include already-existent
    child models while updating a parent, then clearskies will validate that those child models already belong
    to the parent in question.  If one doesn't, then an error will be raised.  This helps protect against bugs
    that would change the parent of child records.  To change the parent of a child model, either set this to
    True or modify the child directly.
    """
    allow_child_reassignment = configs.Boolean(default=False)

    """
    Additional conditions to add to searches on the child table.

    There are two ways to specify conditions for `where`.  You can provide a static search condition
    which can come in the form of a string with an sql-like where clause (e.g. `age>5`) or a
    `clearskies.query.Condition` object, which is typically built using the appropriate method on the
    model columns (e.g. `User.age.greater_than(5)`.  Finally, you can provide a callable which will
    be invoked when the query on the child model is being built.  Your callable will be passed the
    child model, as well as the parent model, and should then add additional conditions as needed
    and return the modified qurey on the child model.

    ### Example: Providing Conditions

    The below example shows adding conditions with both an sql-like string and a condition object.
    Note that `where` can be either a list or a single condition.

    ```python
    import clearskies

    class Order(clearskies.Model):
        id_column_name = "id"
        backend = clearskies.backends.MemoryBackend()

        id = clearskies.columns.Uuid()
        total = clearskies.columns.Float()
        status = clearskies.columns.Select(["Open", "In Progress", "Closed"])
        user_id = clearskies.columns.String()

    class User(clearskies.Model):
        id_column_name = "id"
        backend = clearskies.backends.MemoryBackend()

        id = clearskies.columns.Uuid()
        name = clearskies.columns.String()
        orders = clearskies.columns.HasMany(Order, readable_child_column_names=["id", "status"])
        large_open_orders = clearskies.columns.HasMany(
            Order,
            readable_child_column_names=["id", "status"],
            where=[Order.status.equals("Open"), "total>100"],
        )

    def test_has_many(users: User, orders: Order):
        user = users.create({"name": "Bob"})

        order_1 = orders.create({"status": "Open", "total": 25.50, "user_id": user.id})
        order_2 = orders.create({"status": "Closed", "total": 35.50, "user_id": user.id})
        order_3 = orders.create({"status": "Open", "total": 125, "user_id": user.id})
        order_4 = orders.create({"status": "In Progress", "total": 25.50, "user_id": user.id})

        return user.large_open_orders

    cli = clearskies.contexts.Cli(
        clearskies.endpoints.Callable(
            test_has_many,
            model_class=Order,
            readable_column_names=["id", "total", "status"],
            return_records=True,
        ),
        classes=[Order, User],
    )

    if __name__ == "__main__":
        cli()
    ```

    If you invoked this you would get:

    ```json
    {
        "status": "success",
        "error": "",
        "data": [
            {
                "id": "6ad99935-ac9a-40ef-a1b2-f34538cc6529",
                "total": 125.0,
                "status": "Open"
            }
        ],
        "pagination": {},
        "input_errors": {}
    }
    ```

    ### Example: Providing Callables

    The below example shows how to provide a callable to the where.  In this example we show the use
    of a lambda function, but of course it could be a more standard function or any other callable.
    The final conditions are identitical to the example above, so the end result is the same.

    ```python
    class User(clearskies.Model):
        # removing unchanged part for brevity
        large_open_orders = clearskies.columns.HasMany(
            Order,
            readable_child_column_names=["id", "status"],
            where=lambda model: model.where("status=Open").where("total>100"),
        )
    ```

    Note that your callable should always accept an argument named `model`.  This will be an instance
    of your child model class and holds the query being built to find child models.  Before your callable
    is invoked, the HasMany column will already have added the necessary condition to filter child records
    down to the ones related to the parent in question.  Therefore, your callable just needs to add
    in any extra conditions you might want.  You can also accept an argument named `parent` which will
    be populated by the model instance for the specific parent that clearskies is working with.  This
    can be helpful if you need to filter on more than one column from the parent model.  Finally, you
    can request any additional args or kwargs defined in the dependency injection system, including
    any named values provided by the context.
    """
    where = configs.Conditions()

    input_output = InputOutput()

    @decorators.parameters_to_properties
    def __init__(
        self,
        child_model_class: type[ChildModel] | type[ModelClassReference[ChildModel]],
        foreign_column_name: str | None = None,
        readable_child_column_names: list[str] = [],
        writeable_child_column_names: list[str] = [],
        where: typing.condition | list[typing.condition] = [],
        is_readable: bool = True,
        allow_child_reassignment: bool = False,
        is_writeable: bool = True,
        on_change_pre_save: typing.action | list[typing.action] = [],
        on_change_post_save: typing.action | list[typing.action] = [],
        on_change_save_finished: typing.action | list[typing.action] = [],
    ):
        pass

    def finalize_configuration(self, model_class, name) -> None:
        """
        Finalize and check the configuration.

        This is an external trigger called by the model class when the model class is ready.
        The reason it exists here instead of in the constructor is because some columns are tightly
        connected to the model class, and can't validate configuration until they know what the model is.
        Therefore, we need the model involved, and the only way for a property to know what class it is
        in is if the parent class checks in (which is what happens here).
        """
        # this is where we auto-calculate the expected name of our id column in the child model.
        # we can't do it until now because it comes from the model class we are connected to, and
        # we only just get it.
        foreign_column_name_config = cast(configs.ModelToIdColumn, self._get_config_object("foreign_column_name"))
        foreign_column_name_config.set_model_class(self.child_model_class)
        has_value = False
        try:
            has_value = bool(self.foreign_column_name)
        except KeyError:
            pass

        if not has_value:
            self.foreign_column_name = string.camel_case_to_snake_case(model_class.__name__) + "_id"

        super().finalize_configuration(model_class, name)

    @property
    def child_columns(self) -> dict[str, Column]:
        return self.child_model_class.get_columns()

    @property
    def child_model(self) -> Model:
        return self.di.build(self.child_model_class, cache=True)

    @overload
    def __get__(self, instance: None, cls: type[Model]) -> Self:
        pass

    @overload
    def __get__(self, instance: Model, cls: type[Model]) -> ChildModel:
        pass

    def __get__(self, instance, cls):
        if instance is None:
            self.model_class = cls
            return self

        # Initialize if needed
        if not self._config or "name" not in self._config:
            instance.get_columns()

        # Check cache first
        if self.name in instance._transformed_data:
            return instance._transformed_data[self.name]

        # Check if backend provided pre-loaded data as raw dicts in _data
        raw_data = instance.get_raw_data()

        if self.name in raw_data and isinstance(raw_data[self.name], list):
            # Backend provided pre-loaded data (could be empty list or list of dicts)
            # Even an empty list means the data was pre-loaded (just happens to be empty)
            pre_loaded_list = raw_data[self.name]

            # Verify all items are dicts (skip check for empty list)
            if not pre_loaded_list or all(isinstance(item, dict) for item in pre_loaded_list):
                # Create a query-enabled Model with pre-loaded data
                # Attach the pre-loaded records to the query so the backend can find them
                children = [self.child_model.model(child_data) for child_data in pre_loaded_list]
                instance._transformed_data[self.name] = children
                return children

        # Build the query
        foreign_column_name = self.foreign_column_name
        model_id = getattr(instance, instance.id_column_name)
        children = self.child_model.where(f"{foreign_column_name}={model_id}")

        # Apply where conditions
        if self.where:
            for index, where in enumerate(self.where):
                if callable(where):
                    children = self.di.call_function(
                        where, model=children, parent=instance, **self.input_output.get_context_for_callables()
                    )
                    if not validations.is_model(children):
                        raise ValueError(
                            f"Configuration error for column '{self.name}' in model '{self.model_class.__name__}': when 'where' is a callable, it must return a models class, but when the callable in where entry #{index + 1} was called, it did not return the models class"
                        )
                else:
                    children = children.where(where)

        # Cache and return
        instance._transformed_data[self.name] = children
        return children

    def __set__(self, instance, value: list[dict[str, Any]]) -> None:
        # this makes sure we're initialized
        if not self._config or "name" not in self._config:
            instance.get_columns()

        instance._next_data[self.name] = value

    def input_error_for_value(self, value: list[dict[str, Any]], operator=None):  # ty: ignore[incompatible-method-override]
        if not isinstance(value, list):
            return f"must be a list of dictionaries, but a '{value.__class__.__name__}' was found instead of a list"

        child_columns = self.child_columns
        child_model = self.child_model
        for index, item in enumerate(value):
            if not isinstance(item, dict):
                return f"must be a list of dictionaries, but item #{index + 1} was a '{item.__class__.__name__}' instead of a dictionary"
            for column_name in self.writeable_child_column_names:
                input_errors = child_columns[column_name].input_errors(child_model, item)
                if input_errors:
                    error = ". ".join([f"input {key}: {value}" for (key, value) in input_errors.items()])
                    return f"error for child item #{index + 1}. {error}."

        return ""

    def to_backend(self, data):
        # we can't persist our child data to the database directly, so remove anything here
        # and take care of things in post_save
        if self.name in data:
            del data[self.name]
        return data

    def post_save(self, data: dict[str, Any], model: Model, id: int | str) -> None:
        # if our incoming data is not in the data array or is None, then nothing has been set and we do not want
        # to make any changes
        if self.name not in data or data[self.name] is None:
            return

        child_id_column = self.child_columns[self.child_model_class.id_column_name]

        # figure out what ids need to be created or deleted from the pivot table.
        if not model:
            old_ids = set()
        else:
            old_ids = set(
                [
                    getattr(child, self.child_model_class.id_column_name)
                    for child in self.__get__(model, model.__class__)
                ]
            )
        new_ids = set()

        # before we do updates, double check our data and thrown an exception if something is off
        loaded_children = {}
        for index, entry in enumerate(data[self.name]):
            # we're mostly concerned about updates, in which case the child id is in the data
            child_id_raw = entry.get(self.child_model_class.id_column_name, None)
            if not child_id_raw:
                continue
            # Normalise to the typed value so comparisons against loaded model ids are reliable.
            child_id = child_id_column.force_value_from_input(child_id_raw)

            # we shouldn't find child ids if our current model doesn't exist yet, because we can't have children yet
            if not model and not self.allow_child_reassignment:
                raise ValueError(
                    f"Save error for {self.model_class.__name__}.{self.name}: child models were passed in that already exist, but I'm creating a new model so I shouldn't be passed in child models.  Doing so would change their owner and this is not allowed because allow_child_reassignment=False."
                )

            # verify that the entry exists and that it belongs to us
            child = self.child_model.find(f"{self.child_model_class.id_column_name}={child_id}")
            if not child:
                raise ValueError(
                    f"Save error for {self.model_class.__name__}.{self.name}: HasMany was passed in '{self.child_model_class.__name__}' with {self.child_model_class.id_column_name}={child_id}, but this entry does not exist.  That's very confusing.  I don't know what to do!"
                )
            loaded_children[child_id] = child

            if model:
                parent_id = getattr(model, model.id_column_name)
                child_parent_id = getattr(child, self.foreign_column_name)
                if not self.allow_child_reassignment and model and child_parent_id != parent_id:
                    raise ValueError(
                        f"Save error for {self.model_class.__name__}.{self.name}: I'm attempting to update record '{parent_id}' to add child '{child_id}'.  However, this child is owned by record '{child_parent_id}'.  Doing so would change their owner and this is not allowed because allow_child_reassignment=False."
                    )

        for entry in data[self.name]:
            # we need to figure out if this is a new record or an old one.
            # the way we tell the difference is by looking for our child columns id in the dict
            child_id_raw = entry.get(self.child_model_class.id_column_name, None)

            # inserting a new record is easiest, so let's do that first.
            final_child_data = {self.foreign_column_name: id, **entry}
            if not child_id_raw:
                new_child = self.child_model.create(final_child_data)
                new_ids.add(getattr(new_child, self.child_model_class.id_column_name))
            else:
                child_id = child_id_column.force_value_from_input(child_id_raw)
                loaded_children[child_id].save(final_child_data)
                new_ids.add(child_id)

        # finally, delete any that have been removed
        for deleted_child_id in old_ids - new_ids:
            old_child = self.child_model.find(f"{self.child_model_class.id_column_name}={deleted_child_id}")
            if not old_child:
                continue

            old_child.delete()

    def to_json(self, model: Model) -> dict[str, Any]:
        children = []
        columns = self.child_columns
        child_id_column_name = self.child_model_class.id_column_name
        for child in getattr(model, self.name):
            json: dict[str, Any] = {**columns[child_id_column_name].to_json(child)}
            for column_name in self.readable_child_column_names or []:
                json = {
                    **json,
                    **columns[column_name].to_json(child),
                }
            children.append(json)
        return {self.name: children}

    def documentation(
        self, name: str | None = None, example: str | None = None, value: str | None = None
    ) -> list[AutoDocSchema]:
        columns = self.child_columns
        child_id_column_name = self.child_model_class.id_column_name
        child_properties: list[AutoDocSchema] = [*columns[child_id_column_name].documentation()]

        for column_name in self.readable_child_column_names or []:
            child_properties.extend(columns[column_name].documentation())

        child_object = AutoDocObject(
            string.title_case_to_nice(self.child_model_class.__name__),
            child_properties,
        )
        return [AutoDocArray(name if name is not None else self.name, child_object, value=value)]
