from jsonschema import validate, ValidationError

SCHEMA = {
    "type": "object",
    "properties": {
        "snapshot": {"type": "object"},
        "core_details": {"type": "object"}
    }
}

def validate_listing(obj):
    try:
        validate(instance=obj, schema=SCHEMA)
        return True, None
    except ValidationError as e:
        return False, str(e)
