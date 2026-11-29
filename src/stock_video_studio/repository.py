"""SQLite foundation repository and recoverable artifact/manifest bookkeeping.

No workflow scheduler, stage authorization engine, renderer or implicit DB creation.
Approval evidence is caller-supplied human evidence, not authentication/validation.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
import os
import sqlite3
import stat
from uuid import uuid4

from .configuration import decode_json, digest, encode_json, fields, identifier, require, text
from .catalogs import Catalog, _hash
from .projects import ProjectSnapshot, uid
from .impact import compare_snapshots


SCHEMA = (
    'CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, checksum TEXT NOT NULL, applied_at TEXT NOT NULL)',
    'CREATE TABLE requests(id TEXT PRIMARY KEY, label TEXT NOT NULL, created_at TEXT NOT NULL)',
    '''CREATE TABLE approvals(id TEXT PRIMARY KEY, request_id TEXT NOT NULL REFERENCES requests(id),
       gate TEXT NOT NULL CHECK(gate IN ('reference','plan')), actor TEXT NOT NULL,
       bindings BLOB NOT NULL, created_at TEXT NOT NULL)''',
    '''CREATE TABLE projects(id TEXT PRIMARY KEY, request_id TEXT NOT NULL UNIQUE REFERENCES requests(id),
       relative_dir TEXT NOT NULL UNIQUE, current_revision TEXT REFERENCES revisions(id),
       reference_approval TEXT NOT NULL REFERENCES approvals(id), plan_approval TEXT NOT NULL REFERENCES approvals(id))''',
    '''CREATE TABLE revisions(id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
       number INTEGER NOT NULL, parent_id TEXT REFERENCES revisions(id), snapshot BLOB NOT NULL,
       sha256 TEXT NOT NULL, UNIQUE(project_id,number))''',
    '''CREATE TABLE shots(revision_id TEXT NOT NULL REFERENCES revisions(id), id TEXT NOT NULL,
       PRIMARY KEY(revision_id,id))''',
    '''CREATE TABLE presentations(revision_id TEXT NOT NULL, id TEXT NOT NULL, shot_id TEXT NOT NULL,
       PRIMARY KEY(revision_id,id), FOREIGN KEY(revision_id,shot_id) REFERENCES shots(revision_id,id))''',
    '''CREATE TABLE outputs(revision_id TEXT NOT NULL, id TEXT NOT NULL, presentation_id TEXT NOT NULL,
       PRIMARY KEY(revision_id,id), FOREIGN KEY(revision_id,presentation_id) REFERENCES presentations(revision_id,id))''',
    '''CREATE TABLE artifact_intents(id TEXT PRIMARY KEY, revision_id TEXT NOT NULL REFERENCES revisions(id),
       kind TEXT NOT NULL, path TEXT NOT NULL UNIQUE, expected_sha256 TEXT NOT NULL, expected_bytes INTEGER NOT NULL,
       stage_key TEXT NOT NULL, scope_kind TEXT NOT NULL, scope_id TEXT NOT NULL, role TEXT NOT NULL,
       created_at TEXT NOT NULL)''',
    '''CREATE TABLE artifacts(id TEXT PRIMARY KEY REFERENCES artifact_intents(id),
       path TEXT NOT NULL UNIQUE, sha256 TEXT NOT NULL, bytes INTEGER NOT NULL, registered_at TEXT NOT NULL)''',
    '''CREATE TABLE selections(revision_id TEXT NOT NULL REFERENCES revisions(id), scope_kind TEXT NOT NULL,
       scope_id TEXT NOT NULL, role TEXT NOT NULL, artifact_id TEXT NOT NULL REFERENCES artifacts(id),
       PRIMARY KEY(revision_id,scope_kind,scope_id,role))''',
    '''CREATE TABLE events(id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT NOT NULL REFERENCES projects(id),
       type TEXT NOT NULL, payload BLOB NOT NULL, created_at TEXT NOT NULL)''',
    '''CREATE TABLE manifest_publications(id INTEGER PRIMARY KEY AUTOINCREMENT,
       project_id TEXT NOT NULL REFERENCES projects(id), event_sequence INTEGER NOT NULL,
       sha256 TEXT NOT NULL, created_at TEXT NOT NULL)''',
    'CREATE INDEX events_project ON events(project_id,id)',
    'CREATE INDEX intents_revision ON artifact_intents(revision_id)',
)
# Audit/payload tables are immutable even if callers accidentally issue raw updates.
IMMUTABLE = ('requests', 'approvals', 'revisions', 'shots', 'presentations', 'outputs',
             'artifact_intents', 'artifacts', 'events', 'manifest_publications', 'schema_migrations')
SCHEMA += tuple(f"CREATE TRIGGER immutable_{table}_{action.lower()} BEFORE {action} ON {table} "
                "BEGIN SELECT RAISE(ABORT, 'immutable record'); END"
                for table in IMMUTABLE for action in ('UPDATE', 'DELETE'))
SCHEMA_HASH = digest(encode_json(list(SCHEMA)))


def now():
    return datetime.now(timezone.utc).isoformat()


class Repository:
    def __init__(self, workspace, relative='runtime/studio.sqlite3', *, create=False, catalog=None, read_only=False):
        require(not (create and read_only), 'Cannot create a read-only database.')
        self.workspace = workspace
        self.relative = relative
        self.catalog = catalog if catalog is not None else Catalog.load(workspace)
        path = self.database_path(workspace,relative)
        if create:
            workspace.create_bytes(relative, b'')  # exclusive reservation, never truncate
        require(path.is_file(), 'Database missing; explicit create=True is required.')
        mode = 'ro' if read_only else 'rw'
        self.db = sqlite3.connect(path.as_uri() + '?mode=' + mode, uri=True, isolation_level=None, timeout=2)
        self.db.row_factory = sqlite3.Row
        try:
            self.db.execute('PRAGMA foreign_keys=ON')
            self.db.execute('PRAGMA busy_timeout=2000')
            if create:
                with self.transaction():
                    for statement in SCHEMA:
                        self.db.execute(statement)
                    self.db.execute('INSERT INTO schema_migrations VALUES(1,?,?)', (SCHEMA_HASH, now()))
                    self.db.execute('PRAGMA user_version=1')
            self._validate_schema()
        except Exception:
            self.db.close()
            raise

    @staticmethod
    def database_path(workspace,relative):
        require(isinstance(relative,str) and relative.startswith('runtime/') and relative.endswith('.sqlite3'),
                'Database must be a workspace runtime/*.sqlite3 path.')
        path=workspace.path(relative)
        for suffix in ('-journal','-wal','-shm'):
            workspace.path(relative+suffix)
        return path

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *unused):
        self.close()

    def _validate_schema(self):
        schema_version = self.db.execute('PRAGMA user_version').fetchone()[0]
        require(schema_version in (1, 2, 3), 'Unsupported database schema; no automatic migration.')
        expected = [(1, SCHEMA_HASH)]
        if schema_version >= 2:
            from .workflow_schema import WORKFLOW_HASH
            expected.append((2, WORKFLOW_HASH))
        if schema_version == 3:
            from .intake_schema import INTAKE_HASH
            expected.append((3, INTAKE_HASH))
        rows = self.db.execute('SELECT version,checksum FROM schema_migrations ORDER BY version').fetchall()
        require([(r[0], r[1]) for r in rows] == expected, 'Migration checksum/history mismatch.')
        require(self.db.execute('PRAGMA foreign_key_check').fetchall() == [], 'Database foreign-key failure.')

    @contextmanager
    def transaction(self):
        require(not self.db.in_transaction, 'Nested repository transactions are unsupported.')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def _event(self, project_id, kind, payload):
        return self.db.execute('INSERT INTO events(project_id,type,payload,created_at) VALUES(?,?,?,?)',
                               (project_id, kind, encode_json(payload), now())).lastrowid

    def create_request(self, label):
        text(label)
        request_id = str(uuid4())
        with self.transaction():
            self.db.execute('INSERT INTO requests VALUES(?,?,?)', (request_id, label, now()))
        return request_id

    def _verify_bindings(self, bindings, keys):
        fields(bindings, keys)
        for binding in bindings.values():
            fields(binding, ('path', 'sha256'))
            _hash(binding['sha256'])
            actual, _ = self.file_fingerprint(binding['path'])
            require(actual == binding['sha256'], 'Evidence file mismatch.')

    def record_approval(self, request_id, *, gate, actor, bindings):
        uid(request_id); text(actor)
        require(gate in ('reference', 'plan'), 'Only foundation reference/plan evidence is stored here.')
        self._verify_bindings(bindings, ('concept', 'reference') if gate == 'reference'
                              else ('concept', 'reference', 'plan'))
        approval_id = str(uuid4())
        with self.transaction():
            self.db.execute('INSERT INTO approvals VALUES(?,?,?,?,?,?)',
                            (approval_id, request_id, gate, actor, encode_json(bindings), now()))
        return approval_id

    def _creation_evidence(self, request_id, reference_approval, plan_approval):
        records = []
        for approval_id, gate in ((reference_approval, 'reference'), (plan_approval, 'plan')):
            uid(approval_id)
            row = self.db.execute('SELECT * FROM approvals WHERE id=?', (approval_id,)).fetchone()
            require(row is not None and row['request_id'] == request_id and row['gate'] == gate,
                    'Project creation needs matching reference and plan confirmations.')
            bindings = decode_json(row['bindings'])
            self._verify_bindings(bindings, ('concept', 'reference') if gate == 'reference'
                                  else ('concept', 'reference', 'plan'))
            records.append(bindings)
        if self.db.execute('PRAGMA user_version').fetchone()[0] == 3:
            from .intake import Intake
            verified = Intake(self).production_bindings(request_id)
            require(all(records[0][key] == verified[key] for key in ('concept','reference')),
                    'Project evidence differs from selected verified intake.')
        require(all(records[0][key] == records[1][key] for key in ('concept', 'reference')),
                'Reference and plan confirmations bind different inputs.')

    def _insert_revision(self, snapshot):
        raw = encode_json(snapshot.to_dict())
        r = snapshot.revision
        self.db.execute('INSERT INTO revisions VALUES(?,?,?,?,?,?)',
                        (r.id, r.project_id, r.number, r.parent_id, raw, digest(raw)))
        for shot in snapshot.shots:
            self.db.execute('INSERT INTO shots VALUES(?,?)', (r.id, shot.id))
        for p in snapshot.presentations:
            self.db.execute('INSERT INTO presentations VALUES(?,?,?)', (r.id, p.id, p.shot_id))
        for o in snapshot.outputs:
            self.db.execute('INSERT INTO outputs VALUES(?,?,?)', (r.id, o.id, o.presentation_id))

    def register_project(self, snapshot, *, request_id, reference_approval, plan_approval):
        require(isinstance(snapshot, ProjectSnapshot), 'Validated snapshot required.')
        uid(request_id)
        snapshot.validate_catalog(self.catalog)
        require(snapshot.revision.number == 1, 'First registered revision must be number 1.')
        with self.transaction():
            self._creation_evidence(request_id, reference_approval, plan_approval)
            p = snapshot.project
            if p.source_project_id is not None:
                row = self.db.execute('SELECT project_id FROM revisions WHERE id=?',
                                      (p.source_revision_id,)).fetchone()
                require(row is not None and row[0] == p.source_project_id, 'Unknown/mismatched variant source.')
            self.db.execute('INSERT INTO projects VALUES(?,?,?,?,?,?)',
                            (p.id, request_id, p.relative_dir, None, reference_approval, plan_approval))
            self._insert_revision(snapshot)
            self.db.execute('UPDATE projects SET current_revision=? WHERE id=?', (snapshot.revision.id, p.id))
            self._event(p.id, 'project_registered', {'revision_id': snapshot.revision.id})
        # No directory/manifest is allocated before evidence or DB commit succeeds.

    def snapshot(self, project_id, revision_id=None):
        uid(project_id)
        if revision_id is None:
            row = self.db.execute('SELECT current_revision FROM projects WHERE id=?', (project_id,)).fetchone()
            require(row is not None, 'Unknown project.')
            revision_id = row[0]
        uid(revision_id)
        row = self.db.execute('SELECT snapshot,sha256 FROM revisions WHERE id=? AND project_id=?',
                              (revision_id, project_id)).fetchone()
        require(row is not None, 'Unknown revision/project binding.')
        require(digest(row['snapshot']) == row['sha256'], 'Stored snapshot hash mismatch.')
        return ProjectSnapshot.from_dict(decode_json(row['snapshot']))

    def add_revision(self, snapshot):
        require(self.db.execute('PRAGMA user_version').fetchone()[0] == 1,
                'Use Workflow.apply_revision after workflow installation.')
        require(isinstance(snapshot, ProjectSnapshot), 'Validated snapshot required.')
        snapshot.validate_catalog(self.catalog)
        with self.transaction():
            previous = self.snapshot(snapshot.project.id)
            compare_snapshots(previous, snapshot)  # lineage checks only; do not execute invalidations
            self._insert_revision(snapshot)
            self.db.execute('UPDATE projects SET current_revision=? WHERE id=?',
                            (snapshot.revision.id, snapshot.project.id))
            self._event(snapshot.project.id, 'revision_registered', {'revision_id': snapshot.revision.id})

    def file_fingerprint(self, relative):
        """Stream hashes without loading full rendered videos into memory."""
        import hashlib
        path = self.workspace.path(relative)
        require(stat.S_ISREG(path.lstat().st_mode), 'Expected a regular artifact/evidence file.')
        flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0)
        hasher = hashlib.sha256(); size = 0
        with os.fdopen(os.open(path, flags), 'rb') as source:
            require(stat.S_ISREG(os.fstat(source.fileno()).st_mode), 'Not a regular file.')
            for block in iter(lambda: source.read(1024 * 1024), b''):
                hasher.update(block); size += len(block)
        return hasher.hexdigest(), size

    def _intent(self, intent_id):
        uid(intent_id)
        row = self.db.execute('SELECT * FROM artifact_intents WHERE id=?', (intent_id,)).fetchone()
        require(row is not None, 'Unknown artifact intent.')
        return row

    def begin_artifact(self, project_id, *, revision_id, kind, relative, expected_sha256,
                       expected_bytes, stage_key, scope_kind, scope_id, role):
        identifier(kind); identifier(role); _hash(expected_sha256); _hash(stage_key); uid(scope_id)
        require(type(expected_bytes) is int and expected_bytes >= 0, 'Invalid artifact size.')
        snapshot = self.snapshot(project_id, revision_id)
        require(scope_kind in ('revision', 'shot', 'presentation', 'output'), 'Unknown artifact scope.')
        scopes = {'revision': {snapshot.revision.id}, 'shot': {s.id for s in snapshot.shots},
                  'presentation': {p.id for p in snapshot.presentations}, 'output': {o.id for o in snapshot.outputs}}
        require(scope_id in scopes[scope_kind], 'Artifact scope is outside the revision.')
        text(relative)
        prefix = snapshot.project.relative_dir + '/'
        require(relative.startswith(prefix) and relative != prefix + 'project.json',
                'Artifact must belong to this project and cannot be its managed manifest.')
        path = self.workspace._destination(relative)
        require(not os.path.lexists(path), 'Artifact destination is occupied; never adopt unknown bytes.')
        intent_id = str(uuid4())
        with self.transaction():
            self.db.execute('INSERT INTO artifact_intents VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                            (intent_id, revision_id, kind, relative, expected_sha256, expected_bytes,
                             stage_key, scope_kind, scope_id, role, now()))
            self._event(project_id, 'artifact_intent', {'intent_id': intent_id})
        return intent_id

    def write_artifact(self, intent_id, data):
        intent = self._intent(intent_id)
        require(isinstance(data, bytes) and digest(data) == intent['expected_sha256']
                and len(data) == intent['expected_bytes'], 'Artifact bytes do not match recorded intent.')
        self.workspace.create_bytes(intent['path'], data)
        return self.finalize_artifact(intent_id)

    def finalize_artifact(self, intent_id):
        """Explicitly reconcile a known intent after a file-before-DB interruption."""
        with self.transaction():
            intent = self._intent(intent_id)
            sha, size = self.file_fingerprint(intent['path'])
            require((sha, size) == (intent['expected_sha256'], intent['expected_bytes']),
                    'Artifact is partial, changed or mismatched; preserve and report.')
            existing = self.db.execute('SELECT * FROM artifacts WHERE id=?', (intent_id,)).fetchone()
            if existing:
                require((existing['sha256'], existing['bytes']) == (sha, size), 'Registered artifact mismatch.')
                return intent_id
            self.db.execute('INSERT INTO artifacts VALUES(?,?,?,?,?)',
                            (intent_id, intent['path'], sha, size, now()))
            self.db.execute('''INSERT INTO selections VALUES(?,?,?,?,?) ON CONFLICT(revision_id,scope_kind,scope_id,role)
                            DO UPDATE SET artifact_id=excluded.artifact_id''',
                            (intent['revision_id'], intent['scope_kind'], intent['scope_id'], intent['role'], intent_id))
            project_id = self.db.execute('SELECT project_id FROM revisions WHERE id=?',
                                         (intent['revision_id'],)).fetchone()[0]
            self._event(project_id, 'artifact_registered', {'artifact_id': intent_id})
        return intent_id

    def artifact_status(self, intent_id):
        intent = self._intent(intent_id)
        registered = self.db.execute('SELECT 1 FROM artifacts WHERE id=?', (intent_id,)).fetchone() is not None
        try:
            actual = self.file_fingerprint(intent['path'])
        except FileNotFoundError:
            return 'registered_missing' if registered else 'missing'
        if actual != (intent['expected_sha256'], intent['expected_bytes']):
            return 'registered_changed' if registered else 'mismatched'
        return 'registered_verified' if registered else 'ready_to_reconcile'

    def manifest(self, project_id):
        """Consistent read snapshot of committed rows; never infer media validation."""
        uid(project_id)
        require(not self.db.in_transaction, 'Manifest requires an independent consistent read.')
        self.db.execute('BEGIN')
        try:
            snapshot = self.snapshot(project_id)
            project = self.db.execute('SELECT * FROM projects WHERE id=?', (project_id,)).fetchone()
            sequence = self.db.execute('SELECT COALESCE(MAX(id),0) FROM events WHERE project_id=?',
                                       (project_id,)).fetchone()[0]
            rows = self.db.execute('''SELECT a.*,i.revision_id,i.kind,i.stage_key FROM artifacts a
                          JOIN artifact_intents i ON a.id=i.id JOIN revisions r ON r.id=i.revision_id
                          WHERE r.project_id=? ORDER BY a.id''', (project_id,)).fetchall()
            selections = self.db.execute('SELECT * FROM selections WHERE revision_id=? ORDER BY scope_kind,scope_id,role',
                                         (snapshot.revision.id,)).fetchall()
            result = {'schema_version': 1, 'project_id': project_id, 'request_id': project['request_id'],
                      'status': 'foundation_registered', 'event_sequence': sequence,
                      'snapshot': snapshot.to_dict(), 'creation_reference_approval_id': project['reference_approval'],
                      'creation_plan_approval_id': project['plan_approval'],
                      'artifacts': [{**dict(row), 'file_status': self.artifact_status(row['id'])} for row in rows], 'selections': [dict(row) for row in selections],
                      'production_validation': 'not_performed'}
            if self.db.execute('PRAGMA user_version').fetchone()[0] >= 2:
                jobs=self.db.execute('''SELECT id,origin_revision,effective_revision,stage,scope_kind,scope_id,
                                    input_key,status,cancel_requested,wait_reason,attempt,lease_until
                                    FROM workflow_jobs WHERE project_id=? ORDER BY created_at,id''',
                                    (project_id,)).fetchall()
                result['workflow_jobs']=[dict(row) for row in jobs]
                result['workflow_note']='Job checks/confirmations are not certification of a production render.'
            self.db.commit()
        except BaseException:
            self.db.rollback(); raise
        return result

    def publish_manifest(self, project_id, *, expected_existing_sha256=None):
        value = self.manifest(project_id)
        snapshot = ProjectSnapshot.from_dict(value['snapshot'])
        relative = snapshot.project.relative_dir + '/project.json'
        raw = encode_json(value); wanted = digest(raw)
        path = self.workspace.path(relative)
        if os.path.lexists(path):
            current = digest(self.workspace.read_bytes(relative))
            if current != wanted:
                previous = self.db.execute('SELECT sha256 FROM manifest_publications WHERE project_id=? ORDER BY id DESC LIMIT 1',
                                           (project_id,)).fetchone()
                expected = expected_existing_sha256 if expected_existing_sha256 is not None else (previous[0] if previous else None)
                require(current == expected, 'Unknown/edited manifest; explicit reviewed hash required to preserve/replace.')
                self.workspace.update_projection(relative, raw, expected_sha256=current)
        else:
            self.workspace.create_bytes(relative, raw)
        with self.transaction():
            self.db.execute('INSERT INTO manifest_publications(project_id,event_sequence,sha256,created_at) VALUES(?,?,?,?)',
                            (project_id, value['event_sequence'], wanted, now()))
        return relative

    def manifest_status(self, project_id):
        value = self.manifest(project_id)
        relative = ProjectSnapshot.from_dict(value['snapshot']).project.relative_dir + '/project.json'
        try:
            actual = digest(self.workspace.read_bytes(relative))
        except FileNotFoundError:
            return 'missing'
        if actual == digest(encode_json(value)):
            return 'current'
        receipt = self.db.execute('SELECT sha256 FROM manifest_publications WHERE project_id=? ORDER BY id DESC LIMIT 1',
                                  (project_id,)).fetchone()
        return 'stale' if receipt and actual == receipt[0] else 'unrecognized'

    def summary(self, project_id=None):
        value={'database':self.relative,'initialized':True,
               'schema_version':self.db.execute('PRAGMA user_version').fetchone()[0],
               'production_ready':False}
        if project_id is not None:
            uid(project_id)
            value['snapshot']=self.snapshot(project_id).to_dict()
            value['manifest_status']=self.manifest_status(project_id)
        else:
            value['project_count']=self.db.execute('SELECT COUNT(*) FROM projects').fetchone()[0]
            value['request_count']=self.db.execute('SELECT COUNT(*) FROM requests').fetchone()[0]
        return value

    def history(self, project_id=None, *, limit=20):
        require(type(limit) is int and 1<=limit<=100,'History limit must be between 1 and 100.')
        if project_id is not None:
            uid(project_id)
            require(self.db.execute('SELECT 1 FROM projects WHERE id=?',(project_id,)).fetchone() is not None,
                    'Unknown project.')
        rows=self.db.execute("""SELECT id,project_id,type,created_at FROM events
                                WHERE (? IS NULL OR project_id=?) ORDER BY id DESC LIMIT ?""",
                                (project_id,project_id,limit)).fetchall()
        # Audit payloads can contain worker claim capabilities or caller-supplied text.
        return [dict(row) for row in rows]

    def integrity_check(self):
        require(self.db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok', 'SQLite integrity failure.')
        require(not self.db.execute('PRAGMA foreign_key_check').fetchall(), 'SQLite foreign-key failure.')
        return True
