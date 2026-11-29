"""Explicit schema-3 concept/reference intake; immutable payloads and audit."""
from .configuration import digest, encode_json

INTAKE_SCHEMA=(
    '''CREATE TABLE intake_files(path TEXT PRIMARY KEY, sha256 TEXT NOT NULL, bytes INTEGER NOT NULL)''',
    '''CREATE TABLE concepts(id TEXT PRIMARY KEY, request_id TEXT NOT NULL REFERENCES requests(id),
       revision INTEGER NOT NULL, signature TEXT NOT NULL UNIQUE, text_key TEXT NOT NULL UNIQUE,
       payload BLOB NOT NULL, path TEXT NOT NULL REFERENCES intake_files(path), report BLOB NOT NULL,
       report_path TEXT NOT NULL REFERENCES intake_files(path), source_id TEXT REFERENCES concepts(id),
       created_at TEXT NOT NULL, UNIQUE(request_id,revision))''',
    '''CREATE TABLE concept_decisions(id TEXT PRIMARY KEY, concept_id TEXT NOT NULL REFERENCES concepts(id),
       decision TEXT NOT NULL, actor TEXT NOT NULL, reason TEXT NOT NULL, binding TEXT NOT NULL, created_at TEXT NOT NULL)''',
    '''CREATE TABLE reference_prompts(id TEXT PRIMARY KEY, concept_id TEXT NOT NULL REFERENCES concepts(id),
       path TEXT NOT NULL REFERENCES intake_files(path), provider BLOB NOT NULL, created_at TEXT NOT NULL)''',
    '''CREATE TABLE reference_candidates(id TEXT PRIMARY KEY, concept_id TEXT NOT NULL REFERENCES concepts(id),
       prompt_id TEXT NOT NULL REFERENCES reference_prompts(id), path TEXT NOT NULL REFERENCES intake_files(path),
       properties BLOB NOT NULL, provenance BLOB NOT NULL, lineage BLOB NOT NULL, created_at TEXT NOT NULL)''',
    '''CREATE TABLE reference_analyses(id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL REFERENCES reference_candidates(id),
       path TEXT NOT NULL REFERENCES intake_files(path), payload BLOB NOT NULL, created_at TEXT NOT NULL)''',
    '''CREATE TABLE reference_reviews(id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL REFERENCES reference_candidates(id),
       analysis_id TEXT REFERENCES reference_analyses(id), decision TEXT NOT NULL, actor TEXT NOT NULL,
       reason TEXT NOT NULL, binding TEXT NOT NULL, created_at TEXT NOT NULL)''',
    '''CREATE TABLE reference_selections(concept_id TEXT PRIMARY KEY REFERENCES concepts(id),
       candidate_id TEXT NOT NULL REFERENCES reference_candidates(id), review_id TEXT NOT NULL REFERENCES reference_reviews(id))''',
    '''CREATE TABLE intake_events(id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT NOT NULL REFERENCES requests(id),
       type TEXT NOT NULL, payload BLOB NOT NULL, created_at TEXT NOT NULL)''',
    'CREATE INDEX concepts_request ON concepts(request_id,revision)',
    'CREATE INDEX candidates_concept ON reference_candidates(concept_id)',
)
IMMUTABLE=('intake_files','concepts','concept_decisions','reference_prompts','reference_candidates',
           'reference_analyses','reference_reviews','intake_events')
INTAKE_SCHEMA+=tuple(f"CREATE TRIGGER immutable_{table}_{action.lower()} BEFORE {action} ON {table} "
                     "BEGIN SELECT RAISE(ABORT, 'immutable record'); END"
                     for table in IMMUTABLE for action in ('UPDATE','DELETE'))
INTAKE_HASH=digest(encode_json(list(INTAKE_SCHEMA)))
