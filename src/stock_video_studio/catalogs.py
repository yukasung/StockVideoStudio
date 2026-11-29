"""Independent catalog dimensions and immutable reusable-library contracts."""
from copy import deepcopy
from .configuration import (ContractError, decode_json, fields, identifier,
                            require, strings, text, version)

DIMENSIONS = ('categories', 'subcategories', 'styles', 'techniques', 'motions')


class Catalog:
    def __init__(self, value):
        fields(value, ('schema_version', 'version', 'dimensions'))
        require(type(value['schema_version']) is int and value['schema_version'] == 1,
                'Unsupported catalog schema.')
        version(value['version'])
        fields(value['dimensions'], DIMENSIONS)
        self._value = deepcopy(value)
        self._entries = {}
        for dimension, entries in self._value['dimensions'].items():
            require(isinstance(entries, list), 'Catalog dimension must be a list.')
            self._entries[dimension] = {}
            for entry in entries:
                fields(entry, ('id', 'label', 'status'), ('parent_id',))
                identifier(entry['id'])
                text(entry['label'])
                require(entry['status'] in ('draft', 'approved', 'retired'), 'Invalid catalog status.')
                require(entry['id'] not in self._entries[dimension], 'Duplicate catalog ID.')
                require(('parent_id' in entry) == (dimension == 'subcategories'),
                        'Only subcategories require parent_id.')
                self._entries[dimension][entry['id']] = entry
        for entry in self._entries['subcategories'].values():
            self.get('categories', entry['parent_id'])

    @classmethod
    def load(cls, workspace, relative='catalog/catalog-v001.json'):
        return cls(decode_json(workspace.read_bytes(relative)))

    def get(self, dimension, entry_id, *, approved=False):
        require(dimension in DIMENSIONS, 'Unknown catalog dimension.')
        identifier(entry_id)
        require(entry_id in self._entries[dimension], 'Unknown catalog reference.')
        entry = self._entries[dimension][entry_id]
        require(not approved or entry['status'] == 'approved', 'Catalog entry is not approved.')
        return deepcopy(entry)

    def entries(self, dimension):
        require(dimension in DIMENSIONS, 'Unknown catalog dimension.')
        return [self.get(dimension,entry_id) for entry_id in sorted(self._entries[dimension])]


def validate_library(value, catalog):
    """Definition only: compatibility does not certify an installed .blend/asset."""
    fields(value, ('schema_version', 'kind', 'id', 'version', 'status', 'engines',
                   'techniques', 'dependencies', 'parameters', 'provenance', 'tests'),
           ('artifact',))
    require(type(value['schema_version']) is int and value['schema_version'] == 1,
            'Unsupported library schema.')
    require(value['kind'] in ('template', 'style', 'asset'), 'Invalid library kind.')
    identifier(value['id']); version(value['version'])
    require(value['status'] in ('draft', 'review_required', 'approved', 'retired'),
            'Invalid library status.')
    strings(value['engines'], nonempty=True)
    require(set(value['engines']) <= {'eevee', 'cycles'}, 'Unknown render engine.')
    strings(value['techniques'])
    for technique in value['techniques']:
        catalog.get('techniques', technique)
    require(isinstance(value['parameters'], dict), 'Parameters must be an object.')
    for key, parameter in value['parameters'].items():
        identifier(key)
        fields(parameter, ('type', 'description'))
        require(parameter['type'] in ('number', 'integer', 'boolean', 'string'), 'Invalid parameter type.')
        text(parameter['description'])
    require(isinstance(value['dependencies'], list), 'Dependencies must be a list.')
    seen = set()
    for dependency in value['dependencies']:
        fields(dependency, ('kind', 'id', 'version'))
        require(dependency['kind'] in ('template', 'style', 'asset'), 'Invalid dependency kind.')
        identifier(dependency['id']); version(dependency['version'])
        key = tuple(dependency[k] for k in ('kind', 'id', 'version'))
        require(key not in seen and key != (value['kind'], value['id'], value['version']),
                'Duplicate or self dependency.')
        seen.add(key)
    require(isinstance(value['tests'], list), 'Tests must be a list.')
    for test in value['tests']:
        text(test)
    text(value['provenance'])
    if 'artifact' in value:
        fields(value['artifact'], ('path', 'sha256'))
        text(value['artifact']['path']); _hash(value['artifact']['sha256'])
        from .workspace import _parts
        _parts(value['artifact']['path'])
    if value['status'] == 'approved':
        require(bool(value['tests']) and 'artifact' in value, 'Approved library needs artifact/test evidence.')
    return deepcopy(value)


def _hash(value):
    import re
    require(isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value), 'Invalid SHA-256.')


def compatible(libraries, catalog, *, engine, techniques):
    """Resolve supplied exact definitions, checking missing/conflicting dependencies."""
    require(engine in ('eevee', 'cycles'), 'Unknown engine.')
    strings(techniques)
    for item in techniques:
        catalog.get('techniques', item)
    definitions = [validate_library(item, catalog) for item in libraries]
    keys = [(d['kind'], d['id'], d['version']) for d in definitions]
    require(len(keys) == len(set(keys)), 'Duplicate library definition.')
    require(len({(k[0], k[1]) for k in keys}) == len(keys), 'Conflicting dependency versions.')
    for definition in definitions:
        require(definition['status'] == 'approved', 'Library is not approved.')
        require(engine in definition['engines'], 'Incompatible engine.')
        require(set(techniques) <= set(definition['techniques']), 'Incompatible technique selection.')
        for dependency in definition['dependencies']:
            require(tuple(dependency[k] for k in ('kind', 'id', 'version')) in keys,
                    'Unresolved exact dependency.')
    graph = {key: [tuple(dep[k] for k in ('kind', 'id', 'version'))
                   for dep in definition['dependencies']]
             for key, definition in zip(keys, definitions)}
    visiting, visited = set(), set()
    def visit(key):
        require(key not in visiting, 'Cyclic library dependencies.')
        if key in visited:
            return
        visiting.add(key)
        for dependency in graph[key]:
            visit(dependency)
        visiting.remove(key)
        visited.add(key)
    for key in keys:
        visit(key)
    return True


def load_keyword_seed(workspace, catalog, relative='catalog/keywords/seed-v001.json'):
    """Unapproved vocabulary for review only; never consumed by candidates()."""
    value = decode_json(workspace.read_bytes(relative))
    fields(value, ('schema_version', 'version', 'status', 'source', 'categories', 'motions'))
    require(type(value['schema_version']) is int and value['schema_version'] == 1,
            'Unsupported seed schema.')
    version(value['version'])
    require(value['status'] == 'draft', 'Seeds are never approved Master packs.')
    text(value['source'])
    for dimension in ('categories', 'motions'):
        require(isinstance(value[dimension], dict), 'Invalid seed dimension.')
        for scope, words in value[dimension].items():
            catalog.get(dimension, scope)
            strings(words, nonempty=True)
    return deepcopy(value)
