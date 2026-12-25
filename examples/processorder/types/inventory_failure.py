from sa_dsl import TypeDefinitionFormat

from processorder.project.processorder import project

inventory_failure = project.struct_type(
    'InventoryFailure',
    definition_format=TypeDefinitionFormat.NATIVE,
    public_type=False,
    description='Inventory shortage data passed to GetInventoryItemError. Preserves the original order item and available quantity without throwing an exception.',
)
