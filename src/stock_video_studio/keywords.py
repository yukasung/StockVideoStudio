"""Immutable keyword source, draft, review and exact approved-pack storage.

This is a trusted local service API. Approval requires explicit caller-supplied
human identity and matching review digest; it does not authenticate a human UI.
Relevance to a final video and project metadata impact reporting are later stages.
"""
from copy import deepcopy
from datetime import datetime, timezone
import re
import unicodedata
from .configuration import (decode_json, digest, encode_json, fields, identifier,
                            require, strings, text, version)
from .catalogs import DIMENSIONS


def word_key(value):
    return ' '.join(unicodedata.normalize('NFC', value).casefold().split())


def validate_terms(terms, *, complete):
    require(isinstance(terms, list) and bool(terms), 'A draft needs candidate terms.')
    ids, words = set(), set()
    for term in terms:
        fields(term, ('id', 'canonical', 'meaning_th', 'use_when', 'avoid_when',
                      'evidence_required', 'synonyms', 'examples'))
        identifier(term['id'])
        require(term['id'] not in ids, 'Duplicate term ID.')
        ids.add(term['id'])
        text(term['canonical'])
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 '\-]*", term['canonical'])
                and term['canonical'] == term['canonical'].strip(), 'Invalid English keyword.')
        require(isinstance(term['meaning_th'], str), 'Meaning must be text.')
        for field in ('use_when', 'avoid_when', 'evidence_required', 'synonyms', 'examples'):
            strings(term[field], nonempty=complete and field in
                    ('use_when', 'avoid_when', 'evidence_required'))
        if complete:
            require(bool(re.search('[\u0e00-\u0e7f]', term['meaning_th'])), 'Thai meaning is required.')
        aliases = [term['canonical'], *term['synonyms']]
        keys = [word_key(item) for item in aliases]
        require(len(keys) == len(set(keys)) and not words.intersection(keys),
                'Duplicate canonical word or synonym; normalize before review.')
        for alias in term['synonyms']:
            require(bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 '\-]*", alias)),
                    'Invalid English synonym.')
        words.update(keys)
    return deepcopy(terms)


class KeywordLibrary:
    def __init__(self, workspace, catalog):
        self.workspace = workspace
        self.catalog = catalog

    def _scope(self, dimension, scope_id):
        require(dimension in DIMENSIONS, 'Unknown keyword dimension.')
        self.catalog.get(dimension, scope_id)

    def preserve_source(self, source_id, raw, *, label, dimension, scope_id):
        identifier(source_id); text(label); self._scope(dimension, scope_id)
        require(isinstance(raw, bytes) and bool(raw), 'Source must contain original bytes.')
        prefix = 'catalog/keywords/sources/' + source_id
        metadata = {'schema_version': 1, 'id': source_id, 'label': label,
                    'dimension': dimension, 'scope_id': scope_id, 'sha256': digest(raw),
                    'submitted_at': datetime.now(timezone.utc).isoformat()}
        # Multi-file failure leaves preserved unselected files; never overwrite/retry.
        with self.workspace._writer():
            require(not self.workspace.path(prefix).exists(), 'Source identity already exists.')
            self.workspace._create(prefix + '/original.txt', raw)
            self.workspace._create(prefix + '/source.json', encode_json(metadata))
        return prefix + '/source.json'

    def source(self, source_id):
        identifier(source_id)
        prefix = 'catalog/keywords/sources/' + source_id
        record = decode_json(self.workspace.read_bytes(prefix + '/source.json'))
        fields(record, ('schema_version', 'id', 'label', 'dimension', 'scope_id', 'sha256', 'submitted_at'))
        require(type(record['schema_version']) is int and record['schema_version'] == 1
                and record['id'] == source_id, 'Source identity mismatch.')
        self._scope(record['dimension'], record['scope_id'])
        text(record['label']); text(record['submitted_at'])
        require(digest(self.workspace.read_bytes(prefix + '/original.txt')) == record['sha256'],
                'Original source hash mismatch.')
        return record

    def create_draft(self, draft_id, *, dimension, scope_id, source_ids, terms, changes_th):
        identifier(draft_id); self._scope(dimension, scope_id)
        strings(source_ids, nonempty=True); text(changes_th)
        for source_id in source_ids:
            self.source(source_id)
        record = {'schema_version': 1, 'id': draft_id, 'revision': 'v001',
                  'dimension': dimension, 'scope_id': scope_id, 'source_ids': source_ids,
                  'terms': validate_terms(terms, complete=False), 'changes_th': changes_th,
                  'status': 'normalized_draft', 'previous': None, 'review': None}
        relative = f'catalog/keywords/drafts/{draft_id}/v001.json'
        self.workspace.create_bytes(relative, encode_json(record))
        return relative

    def _draft(self, relative):
        record = decode_json(self.workspace.read_bytes(relative))
        fields(record, ('schema_version', 'id', 'revision', 'dimension', 'scope_id',
                        'source_ids', 'terms', 'changes_th', 'status', 'previous', 'review'))
        require(type(record['schema_version']) is int and record['schema_version'] == 1,
                'Unsupported draft schema.')
        identifier(record['id']); version(record['revision'])
        require(relative == f"catalog/keywords/drafts/{record['id']}/{record['revision']}.json",
                'Draft identity/path mismatch.')
        self._scope(record['dimension'], record['scope_id'])
        require(record['status'] in ('normalized_draft', 'review_required', 'returned_for_revision'),
                'Invalid draft status.')
        strings(record['source_ids'], nonempty=True)
        for source_id in record['source_ids']:
            self.source(source_id)
        text(record['changes_th'])
        revision_number = int(record['revision'][1:])
        if revision_number == 1:
            require(record['previous'] is None and record['status'] == 'normalized_draft',
                    'Initial draft must be normalized and have no parent.')
        else:
            fields(record['previous'], ('path', 'sha256'))
            parent_path = f"catalog/keywords/drafts/{record['id']}/v{revision_number - 1:03d}.json"
            require(record['previous']['path'] == parent_path and
                    digest(self.workspace.read_bytes(parent_path)) == record['previous']['sha256'],
                    'Draft parent evidence mismatch.')
            parent = self._draft(parent_path)
            require((parent['dimension'], parent['scope_id'], parent['source_ids']) ==
                    (record['dimension'], record['scope_id'], record['source_ids']),
                    'Draft scope/source lineage mismatch.')
            allowed = {'normalized_draft': {'normalized_draft', 'review_required'},
                       'review_required': {'returned_for_revision'},
                       'returned_for_revision': {'normalized_draft'}}
            require(parent.get('status') in allowed and
                    record['status'] in allowed[parent['status']], 'Invalid recorded transition.')
        if record['status'] == 'returned_for_revision':
            fields(record['review'], ('reviewer', 'reason'))
            text(record['review']['reviewer']); text(record['review']['reason'])
        validate_terms(record['terms'], complete=record['status'] == 'review_required')
        return record

    def advance(self, relative, *, status, terms=None, changes_th=None, reviewer=None, reason=None):
        old = self._draft(relative)
        allowed = {'normalized_draft': {'normalized_draft', 'review_required'},
                   'review_required': {'returned_for_revision'},
                   'returned_for_revision': {'normalized_draft'}}
        require(status in allowed[old['status']], 'Invalid keyword review transition.')
        new = deepcopy(old)
        if terms is not None:
            require(status == 'normalized_draft', 'Return the review before editing terms.')
            new['terms'] = terms
        if changes_th is not None:
            text(changes_th); new['changes_th'] = changes_th
        if status == 'returned_for_revision':
            text(reviewer); text(reason)
            new['review'] = {'reviewer': reviewer, 'reason': reason}
        validate_terms(new['terms'], complete=status == 'review_required')
        new['status'] = status
        new['revision'] = f"v{int(old['revision'][1:]) + 1:03d}"
        new['previous'] = {'path': relative, 'sha256': digest(self.workspace.read_bytes(relative))}
        output = f"catalog/keywords/drafts/{old['id']}/{new['revision']}.json"
        self.workspace.create_bytes(output, encode_json(new))
        return output

    def review_digest(self, relative):
        self._draft(relative)
        return digest(self.workspace.read_bytes(relative))

    def approve(self, relative, *, pack_version, selected_ids, reviewer, confirmed_digest):
        version(pack_version); text(reviewer)
        review = self._draft(relative)
        require(review['status'] == 'review_required', 'Draft is not awaiting approval.')
        require(self.review_digest(relative) == confirmed_digest, 'Review changed since confirmation.')
        strings(selected_ids, nonempty=True)
        candidates = {term['id']: term for term in review['terms']}
        require(set(selected_ids) <= candidates.keys(), 'Unknown selected term.')
        pack = {'schema_version': 1, 'dimension': review['dimension'], 'scope_id': review['scope_id'],
                'version': pack_version, 'status': 'approved',
                'terms': [candidates[term_id] for term_id in selected_ids],
                'source_ids': review['source_ids'],
                'approval': {'reviewer': reviewer, 'review_path': relative,
                             'review_sha256': confirmed_digest, 'selected_ids': selected_ids,
                             'confirmed_at': datetime.now(timezone.utc).isoformat()}}
        output = f"catalog/keywords/{pack['dimension']}/{pack['scope_id']}/{pack_version}.json"
        self.workspace.create_bytes(output, encode_json(pack))
        return output

    def approved_pack(self, dimension, scope_id, pack_version):
        self._scope(dimension, scope_id); version(pack_version)
        relative = f'catalog/keywords/{dimension}/{scope_id}/{pack_version}.json'
        pack = decode_json(self.workspace.read_bytes(relative))
        fields(pack, ('schema_version', 'dimension', 'scope_id', 'version', 'status',
                      'terms', 'source_ids', 'approval'))
        require(type(pack['schema_version']) is int and pack['schema_version'] == 1,
                'Unsupported keyword pack schema.')
        require((pack['dimension'], pack['scope_id'], pack['version'], pack['status']) ==
                (dimension, scope_id, pack_version, 'approved'), 'Pack identity or approval mismatch.')
        validate_terms(pack['terms'], complete=True)
        approval = pack['approval']
        fields(approval, ('reviewer', 'review_path', 'review_sha256', 'selected_ids', 'confirmed_at'))
        text(approval['reviewer']); text(approval['confirmed_at'])
        review = self._draft(approval['review_path'])
        require(review['status'] == 'review_required' and
                (review['dimension'], review['scope_id']) == (dimension, scope_id) and
                self.review_digest(approval['review_path']) == approval['review_sha256'],
                'Approved review evidence mismatch.')
        strings(approval['selected_ids'], nonempty=True)
        terms = {term['id']: term for term in review['terms']}
        require(set(approval['selected_ids']) <= terms.keys(), 'Invalid approval selection.')
        require(pack['terms'] == [terms[key] for key in approval['selected_ids']] and
                pack['source_ids'] == review['source_ids'], 'Pack changed after review.')
        return deepcopy(pack)

    def candidates(self, references):
        """Approved candidates only; no assertion of video relevance or export order."""
        result = []
        seen_refs = set()
        for reference in references:
            fields(reference, ('dimension', 'scope_id', 'version'))
            key = tuple(reference[field] for field in ('dimension', 'scope_id', 'version'))
            require(key not in seen_refs, 'Duplicate pack reference.')
            seen_refs.add(key)
            pack = self.approved_pack(*key)
            for term in pack['terms']:
                aliases = {word_key(item) for item in [term['canonical'], *term['synonyms']]}
                matches = [candidate for candidate in result if aliases & set(candidate['aliases'])]
                require(len(matches) <= 1, 'Ambiguous synonym bridge across keyword packs.')
                evidence = {'pack': deepcopy(reference), 'term': deepcopy(term)}
                if matches:
                    matches[0]['aliases'] = sorted(set(matches[0]['aliases']) | aliases)
                    matches[0]['provenance'].append(evidence)
                else:
                    result.append({'canonical': term['canonical'], 'aliases': sorted(aliases),
                                   'provenance': [evidence], 'requires_video_review': True})
        return result
