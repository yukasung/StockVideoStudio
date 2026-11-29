"""Explicit version-2 workflow migration; no automatic upgrades on open."""
from .configuration import digest, encode_json

WORKFLOW_SCHEMA = (
    '''CREATE TABLE workflow_jobs(id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
       origin_revision TEXT NOT NULL REFERENCES revisions(id), effective_revision TEXT NOT NULL REFERENCES revisions(id),
       stage TEXT NOT NULL, scope_kind TEXT NOT NULL, scope_id TEXT NOT NULL, input_key TEXT NOT NULL,
       specification BLOB NOT NULL, status TEXT NOT NULL, wait_reason TEXT, cancel_requested INTEGER NOT NULL DEFAULT 0,
       worker TEXT, claim_token TEXT, process_identity TEXT, lease_until REAL, attempt INTEGER NOT NULL DEFAULT 0,
       created_at TEXT NOT NULL, UNIQUE(project_id,stage,scope_kind,scope_id,input_key))''',
    '''CREATE UNIQUE INDEX workflow_single_worker ON workflow_jobs((1)) WHERE status='running' ''',
    '''CREATE TABLE workflow_dependencies(job_id TEXT NOT NULL REFERENCES workflow_jobs(id),
       prerequisite_id TEXT NOT NULL REFERENCES workflow_jobs(id), PRIMARY KEY(job_id,prerequisite_id))''',
    '''CREATE TABLE workflow_decisions(id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL REFERENCES workflow_jobs(id),
       gate TEXT NOT NULL, binding TEXT NOT NULL, actor TEXT NOT NULL, decision TEXT NOT NULL,
       reason TEXT NOT NULL, created_at TEXT NOT NULL)''',
    '''CREATE TABLE workflow_checks(id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL REFERENCES workflow_jobs(id),
       input_key TEXT NOT NULL, claim_token TEXT NOT NULL, technical_pass INTEGER NOT NULL, visual TEXT NOT NULL,
       report_artifact TEXT NOT NULL REFERENCES artifacts(id), outputs BLOB NOT NULL, created_at TEXT NOT NULL)''',
    '''CREATE TABLE workflow_results(job_id TEXT PRIMARY KEY REFERENCES workflow_jobs(id),
       outputs BLOB NOT NULL, check_id INTEGER NOT NULL REFERENCES workflow_checks(id))''',
    '''CREATE TABLE workflow_impacts(id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT NOT NULL REFERENCES projects(id),
       before_revision TEXT NOT NULL REFERENCES revisions(id), after_revision TEXT NOT NULL REFERENCES revisions(id),
       report BLOB NOT NULL, scopes_verified INTEGER NOT NULL, created_at TEXT NOT NULL)''',
    '''CREATE TABLE workflow_gate_epochs(job_id TEXT NOT NULL REFERENCES workflow_jobs(id),
       gate TEXT NOT NULL, epoch INTEGER NOT NULL, PRIMARY KEY(job_id,gate))''',
    '''CREATE TABLE workflow_frames(id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL REFERENCES workflow_jobs(id),
       input_key TEXT NOT NULL, frame_index INTEGER NOT NULL, artifact_id TEXT NOT NULL REFERENCES artifacts(id),
       report_artifact TEXT NOT NULL REFERENCES artifacts(id), created_at TEXT NOT NULL)''',
)
IMMUTABLE_WORKFLOW = ('workflow_dependencies', 'workflow_decisions', 'workflow_checks',
                      'workflow_impacts', 'workflow_frames')
WORKFLOW_SCHEMA += tuple(f"CREATE TRIGGER immutable_{table}_{action.lower()} BEFORE {action} ON {table} "
                         "BEGIN SELECT RAISE(ABORT, 'immutable workflow record'); END"
                         for table in IMMUTABLE_WORKFLOW for action in ('UPDATE', 'DELETE'))
WORKFLOW_HASH = digest(encode_json(list(WORKFLOW_SCHEMA)))
