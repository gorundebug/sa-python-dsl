"""Compare independent supplier offers and demonstrate ordered negotiation."""
from sa_dsl import CppCoro, CppUserver, Function, Golang, Project, Python, Rust, ServiceModule, TypeScript
from sa_dsl.runtime_contracts import CONTRACT_VERSION

TARGETS = {
    'go': lambda: Golang(version='1.26.4'),
    'python': Python,
    'typescript': TypeScript,
    'rust': Rust,
    'cpp-userver': CppUserver,
    'cpp-coro': CppCoro,
}


def build_project(target='go'):
    project = Project('Supplier Quotes', module_version=CONTRACT_VERSION, repo_path='example.com/supplierquotes')
    price = project.int_type('Price', use_alias=True, description='Price in whole cents. Zero means no acceptable quote.')
    service = project.service('Quote Worker', language=TARGETS[target](), module=ServiceModule('example.com/supplierquotes/quoteworker'))

    def supplier(name, function, description):
        pipeline = service.pipeline(name)
        entry = pipeline.substream(name, value_type=price)
        offer = pipeline.map(name + ' Offer', source=entry, value_type=price,
                             function=Function(function, description=description))
        offer >> entry
        return entry

    primary = supplier('Primary', 'PrimaryOffer', 'Return the requested reference price plus two cents.')
    secondary = supplier('Secondary', 'SecondaryOffer', 'Return the requested reference price minus one cent.')

    def comparison(name, function, mode, description, stop_early=False, negotiate=False):
        pipeline = service.pipeline(name)
        entry = pipeline.substream(name, value_type=price)
        group = pipeline.call_group(name + ' Offers', source=entry, value_type=price,
                                    function=Function(function, description=description),
                                    call_mode=mode, timeout=1000, stop_early=stop_early)
        group.calls(primary, secondary)
        if negotiate:
            group.requests(secondary)
        group >> entry

    comparison('Compare Prices', 'ComparePrices', 'Parallel',
               'Return the lowest positive successful offer. Return zero if no supplier returns an acceptable offer.')
    comparison('Negotiate Prices', 'NegotiatePrices', 'Sequential',
               'Request the second offer using the first successful offer as its reference, otherwise use the original reference. Return the lowest positive successful offer, or zero when neither is acceptable.',
               negotiate=True)
    comparison('Find Acceptable Price', 'FindAcceptablePrice', 'Parallel',
               'End the group early after any positive successful offer at or below the requested price. Return the lowest positive successful offer available when the group ends, or zero when none is acceptable.',
               stop_early=True)
    # A caller that supplies a non-empty collection can consume each individual
    # quote reference. The caller ends its result collector after the last item.
    references = project.array_type('PriceReferences', value_type=price,
                                    description='Non-empty batch of reference prices in cents.')
    batch = service.pipeline('Expand Quote References')
    batch_entry = batch.substream('Expand Quote References', value_type=references)
    batch.flat_map_iterable('Individual Reference Price', source=batch_entry, value_type=price) >> batch_entry
    return project


project = build_project()
