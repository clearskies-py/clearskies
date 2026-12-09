from __future__ import annotations

from typing import TYPE_CHECKING, Any, Generic, Self, TypeVar, overload

from clearskies.autodoc.schema import Object as AutoDocObject
from clearskies.columns.has_many import HasMany

if TYPE_CHECKING:
    from clearskies import Model
    from clearskies.autodoc.schema import Schema as AutoDocSchema
    from clearskies.model import ModelClassReference


ChildModelT = TypeVar("ChildModelT", bound="Model")


class HasOne(HasMany[ChildModelT], Generic[ChildModelT]):
    """
    This operates exactly like the HasMany relationship, except it assumes there is only ever one child.

    The only real difference between this and HasMany is that the HasMany column type will return a list
    of models, while this returns the first model.
    """

    _descriptor_config_map = None

    def __init__(
        self,
        child_model_class: type[ChildModelT] | type[ModelClassReference[ChildModelT]],
        *args: Any,
        **kwargs: Any,
    ) -> None:
        super().__init__(child_model_class, *args, **kwargs)

    @overload
    def __get__(self, model: None, cls: type[Model]) -> Self:
        pass

    @overload
    def __get__(self, model: Model, cls: type[Model]) -> ChildModelT:
        pass

    def __get__(self, model, cls):  # ty: ignore[lost-keyword-for-regular-parameter]
        if model is None:
            self.model_class = cls
            return self

        if not self._config or "name" not in self._config:
            model.get_columns()

        # A backend (such as an API that nests the child in the record) may have pre-loaded the child as a dict, or as
        # a list with the child first. Use that instead of querying the child model. As in HasMany, pre-loaded data
        # is trusted to be the right child: `where` is not applied to it.
        pre_loaded = model.get_raw_data().get(self.name)
        if isinstance(pre_loaded, list) and all(isinstance(child, dict) for child in pre_loaded):
            pre_loaded = pre_loaded[0] if pre_loaded else {}
        if isinstance(pre_loaded, dict):
            if self.name not in model._transformed_data:
                model._transformed_data[self.name] = self.child_model.model(pre_loaded)
            return model._transformed_data[self.name]

        return super().__get__(model, cls).first()

    def __set__(self, model: Model, value: Model) -> None:  # ty: ignore[incompatible-method-override]
        raise ValueError(
            f"Attempt to set a value to {model.__class__.__name__}.{self.name}: this is not allowed because it is a HasOne column, which is not writeable."
        )

    def to_json(self, model: Model) -> dict[str, Any]:
        child = getattr(model, self.name)
        columns = self.child_columns
        child_id_column_name = self.child_model_class.id_column_name

        # If the child is empty (no data), return None
        if not child:
            return {self.name: None}

        json = columns[child_id_column_name].to_json(child)
        for column_name in self.readable_child_column_names or []:
            json = {
                **json,
                **columns[column_name].to_json(child),
            }
        return {self.name: json}

    def documentation(
        self, name: str | None = None, example: str | None = None, value: str | None = None
    ) -> list[AutoDocSchema]:
        columns = self.child_columns
        child_id_column_name = self.child_model_class.id_column_name
        child_properties: list[AutoDocSchema] = [*columns[child_id_column_name].documentation()]

        for column_name in self.readable_child_column_names or []:
            child_properties.extend(columns[column_name].documentation())

        return [
            AutoDocObject(
                name if name is not None else self.name,
                child_properties,
            )
        ]
