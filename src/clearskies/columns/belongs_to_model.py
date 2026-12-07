from __future__ import annotations

from collections import OrderedDict
from typing import TYPE_CHECKING, Any, Generic, Self, TypeVar, overload

from clearskies import configs, decorators
from clearskies.autodoc.schema import Object as AutoDocObject
from clearskies.column import Column
from clearskies.columns.belongs_to_id import BelongsToId
from clearskies.functional import validations

if TYPE_CHECKING:
    from clearskies import Model
    from clearskies.autodoc.schema import Schema as AutoDocSchema
    from clearskies.schema import Schema

ParentModel = TypeVar("ParentModel", bound="Model")


class BelongsToModel(Column, Generic[ParentModel]):
    """Return the model object for a belongs to relationship."""

    """ The name of the belongs to column we are connected to. """
    belongs_to_column_name = configs.ModelColumn(required=True)

    is_temporary = configs.boolean.Boolean(default=True)
    _descriptor_config_map = None

    @decorators.parameters_to_properties
    def __init__(
        self,
        belongs_to_column_name: str,
    ):
        pass

    def finalize_configuration(self, model_class: type[Schema], name: str) -> None:
        """Finalize and check the configuration."""
        getattr(self.__class__, "belongs_to_column_name").set_model_class(model_class)
        self.model_class = model_class
        self.name = name
        self.finalize_and_validate_configuration()

        # finally, let the belongs to column know about us and make sure it's the right thing.
        belongs_to_column = getattr(model_class, self.belongs_to_column_name)
        if not isinstance(belongs_to_column, BelongsToId):
            raise ValueError(
                f"Error with configuration for {model_class.__name__}.{name}, which is a BelongsToModel.  It needs to point to a belongs to column, and it was told to use {model_class.__name__}.{self.belongs_to_column_name}, but this is not a BelongsToId column."
            )
        belongs_to_column.model_column_name = name

    @overload
    def __get__(self, model: None, cls: type[Model]) -> Self:
        pass

    @overload
    def __get__(self, model: Model, cls: type[Model]) -> ParentModel:
        pass

    def __get__(self, model, cls):  # ty: ignore[lost-keyword-for-regular-parameter]
        if model is None:
            self.model_class = cls
            return self

        # this makes sure we're initialized
        if not self._config or "name" not in self._config:
            model.get_columns()

        # Check cache first
        if self.name in model._transformed_data:
            return model._transformed_data[self.name]

        belongs_to_column = getattr(model.__class__, self.belongs_to_column_name)
        parent_id = getattr(model, self.belongs_to_column_name)
        parent_class = belongs_to_column.parent_model_class
        parent_model = self.di.build(parent_class, cache=False)
        if not parent_id:
            empty_parent = parent_model.empty()
            model._transformed_data[self.name] = empty_parent
            return empty_parent

        parent_id_column_name = parent_model.id_column_name
        join_alias = belongs_to_column.join_table_alias()
        raw_data = model.get_raw_data()

        # Check if backend provided pre-loaded data as raw dict in _data
        if self.name in raw_data and isinstance(raw_data[self.name], dict):
            parent_instance = parent_model.model(raw_data[self.name])
            model._transformed_data[self.name] = parent_instance
            return parent_instance

        # sometimes the model is loaded via the N+1 functionality, in which case the data will already exist
        # in model.data but hiding under a different name.
        if raw_data.get(f"{join_alias}_{parent_id_column_name}"):
            parent_data = {parent_id_column_name: raw_data[f"{join_alias}_{parent_id_column_name}"]}
            for column_name in belongs_to_column.readable_parent_columns:
                select_alias = f"{join_alias}_{column_name}"
                parent_data[column_name] = raw_data[select_alias] if select_alias in raw_data else None
            parent_instance = parent_model.model(parent_data)
            model._transformed_data[self.name] = parent_instance
            return parent_instance

        parent_instance = parent_model.find(f"{parent_id_column_name}={parent_id}")
        model._transformed_data[self.name] = parent_instance
        return parent_instance

    def __set__(self, model: Model, value: Model) -> None:  # ty: ignore[lost-keyword-for-regular-parameter]
        # this makes sure we're initialized
        if not self._config or "name" not in self._config:
            model.get_columns()

        setattr(model, self.belongs_to_column_name, getattr(value, value.id_column_name))

    def pre_save(self, data: dict[str, Any], model: Model) -> dict[str, Any]:
        # if we have a model coming in then we want to extract the id.  Either way, the model id needs to go to the
        # belongs_to_id column, which is the only one that is actually saved.
        if self.name in data:
            value = data[self.name]
            data[self.belongs_to_column_name] = (
                getattr(value, value.id_column_name) if validations.is_model(value) else value
            )
        return super().pre_save(data, model)

    def add_join(self, model: Model) -> Model:
        return getattr(model.__class__, self.belongs_to_column_name).add_join(model)

    def n_plus_one_add_joins(self, model: Model, column_names: list[str] = []) -> Model:
        return getattr(model.__class__, self.belongs_to_column_name).n_plus_one_add_joins(model, column_names)

    def join_table_alias(self) -> str:
        return getattr(self.model_class, self.belongs_to_column_name).join_table_alias()

    def add_search(self, model: Model, value: str, operator: str = "", relationship_reference: str = "") -> Model:
        return getattr(self.model_class, self.belongs_to_column_name).add_search(
            model, value, operator, relationship_reference=relationship_reference
        )

    def to_json(self, model: Model) -> dict[str, Any]:
        """Convert the column into a json-friendly representation."""
        belongs_to_column = getattr(model.__class__, self.belongs_to_column_name)
        if not belongs_to_column.readable_parent_columns:
            raise ValueError(
                f"Configuration error for {model.__class__.__name__}: I can't convert to JSON unless you set readable_parent_columns on my parent attribute, {model.__class__.__name__}.{self.belongs_to_column_name}."
            )

        # otherwise return an object with the readable parent columns
        columns = belongs_to_column.parent_columns
        parent = getattr(model, self.name)
        json: dict[str, Any] = OrderedDict()
        for column_name in belongs_to_column.readable_parent_columns:
            json = {**json, **columns[column_name].to_json(parent)}
        return {
            self.name: json,
        }

    def documentation(
        self, name: str | None = None, example: str | None = None, value: str | None = None
    ) -> list[AutoDocSchema]:
        belongs_to_column = getattr(self.model_class, self.belongs_to_column_name)
        columns = belongs_to_column.parent_columns
        parent_properties: list[AutoDocSchema] = []
        for column_name in belongs_to_column.readable_parent_columns or []:
            column_docs = columns[column_name].documentation()
            if isinstance(column_docs, list):
                parent_properties.extend(column_docs)
            else:
                parent_properties.append(column_docs)

        return [
            AutoDocObject(
                name if name is not None else self.name,
                parent_properties,
                value=value,
            )
        ]
