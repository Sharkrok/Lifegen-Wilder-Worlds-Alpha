from typing import List, Dict, Any

from pydantic import BaseModel
from pydantic.json_schema import (
    GenerateJsonSchema,
    JsonSchemaValue,
    JsonSchemaMode,
    _DefinitionsRemapping,
    JsonRef,
)
from pydantic_core import CoreSchema


def create_generate_json_schema_with_externals(
    defs_to_remove: List[str], refs_to_rename: Dict[str, str]
) -> type[GenerateJsonSchema]:


    class GenerateJsonSchemaWithExternals(GenerateJsonSchema):
        def generate_inner(self, schema: Any) -> JsonSchemaValue:


            if "model_name" in schema and schema["model_name"] in defs_to_remove:
                return {}

            return super(GenerateJsonSchemaWithExternals, self).generate_inner(schema)

        def generate(
            self, schema: CoreSchema, mode: JsonSchemaMode = "validation"
        ) -> JsonSchemaValue:
            result = super(GenerateJsonSchemaWithExternals, self).generate(schema, mode)


            if "$defs" in result:
                defs = result["$defs"]
                for def_to_remove in defs_to_remove:
                    if def_to_remove in defs:
                        del defs[def_to_remove]

            return result

        def _build_definitions_remapping(self) -> _DefinitionsRemapping:
            remapping = super(
                GenerateJsonSchemaWithExternals, self
            )._build_definitions_remapping()
            json_remapping = remapping.json_remapping


            for key, ref in json_remapping.items():
                if ref in refs_to_rename:
                    json_remapping[key] = JsonRef(refs_to_rename[ref])

            return remapping

    return GenerateJsonSchemaWithExternals


def get_defs_from_pydantic_model(model: BaseModel) -> List[JsonSchemaValue]:


    full_schema = model.model_json_schema()
    return {"$defs": full_schema.get("$defs", {})}
