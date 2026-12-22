from pydantic import BaseModel
from pydantic.json_schema import GenerateJsonSchema


def create_generate_json_schema_with_externals(defs_to_remove, refs_to_rename):
    """
    Creates a custom json schema generator, which excludes specific definitions and allows the altering of refs
    to them.

    Adapted from: https://github.com/pydantic/pydantic/discussions/4168#discussioncomment-9547600
    Author: FunkMonkey (https://github.com/FunkMonkey)
    """
    # Wilder Worlds behavior:
    # Generate a schema with selected definitions supplied by external files.
    # 
    # LifeGen's earlier implementation credited FunkMonkey
    # (https://github.com/FunkMonkey) for this discussion:
    # https://github.com/pydantic/pydantic/discussions/4168#discussioncomment-9547600
    # Wilder Worlds now processes the completed schema using the public generator.

    # Skipping the creation of the definitions we want to remove.
    # Since generate_inner is called recursively for the whole tree, this will also
    # skip the processing of all child properties and thus other definitions.
    external_defs = frozenset(defs_to_remove)
    external_refs = dict(refs_to_rename)

    def update_references(value):
        if isinstance(value, dict):
            # Remap the refs, so they can point to external files.
            return {key: update_references(item) for key, item in value.items()}
        if isinstance(value, list):
            return [update_references(item) for item in value]
        if isinstance(value, str):
            return external_refs.get(value, value)
        return value

    class ExternalSchemaGenerator(GenerateJsonSchema):
        def generate(self, schema, mode='validation'):
            document = super().generate(schema, mode=mode)
            if '$defs' in document:
                document['$defs'] = {
                    name: definition for name, definition in document['$defs'].items()
                    if name not in external_defs
                }
            return update_references(document)

    return ExternalSchemaGenerator


def get_defs_from_pydantic_model(model: type[BaseModel]):
    """
    Generate only the $def items for all common schema types.
    Returns a dict with just the definitions, no properties.
    """
    return {'$defs': model.model_json_schema().get('$defs', {})}

# Original LifeGen notes for source that has since changed.
# Since generate_inner returns {}, it will still create stub definitions with a title.
# We'll just remove them here.
