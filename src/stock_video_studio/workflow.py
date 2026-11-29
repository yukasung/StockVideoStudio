"""Transactional single-worker gates and jobs, with no production executors.

Public actions are trusted local service calls, not user authentication. Checks,
process probes and verified scene scopes must be supplied by competent adapters.
"""
from dataclasses import asdict
import math
import sqlite3
import time
from uuid import uuid4

from .configuration import decode_json, digest, encode_json, fields, identifier, require, text
from .projects import ProjectSnapshot, uid
from .impact import compare_snapshots
from .repository import now
from .workflow_schema import WORKFLOW_SCHEMA, WORKFLOW_HASH

# No upload/submit actions exist. Samples are bounded estimation, not final renders.
STAGES = {
    'scene': ('revision', (), ('reference', 'plan'), ('concept', 'reference', 'plan'), ('scene',)),
    'new-script': ('revision', (), ('plan', 'new-script'), ('plan', 'proposal'), ('script',)),
    'preview': ('presentation', ('scene',), (), ('scene',), ('preview',)),
    'sample': ('presentation', ('preview',), (), ('scene', 'preview'), ('estimate',)),
    'render': ('presentation', ('preview', 'sample'), ('preview', 'budget'), ('scene', 'preview', 'estimate'), ('video',)),
    'convert': ('output', ('render',), (), ('video',), ('video',)),
    'metadata': ('presentation', ('render',), (), ('video',), ('metadata',)),
    'prepare': ('output', ('metadata', 'render'), ('metadata',), ('video', 'metadata'), ('package',)),
}


def _safe_mapping(value):
    require(isinstance(value, dict), 'Parameters/versions must be objects.')
    forbidden = {'password', 'secret', 'api_key', 'token', 'credentials', 'access_token'}
    def inspect(item):
        if isinstance(item, dict):
            for key, child in item.items():
                require(isinstance(key, str) and key.casefold() not in forbidden,
                        'Credentials are not job parameters.')
                inspect(child)
        elif isinstance(item, list):
            for child in item: inspect(child)
        else:
            require(item is None or type(item) in (str, bool, int, float), 'Unsupported parameter value.')
            if isinstance(item, float): require(math.isfinite(item), 'Nonfinite job parameter.')
    inspect(value)
    return decode_json(encode_json(value))


class Workflow:
    def __init__(self, repository, *, clock=time.time):
        self.repo = repository
        self.db = repository.db
        self.clock = clock
        require(self.db.execute('PRAGMA user_version').fetchone()[0] in (2, 3),
                'Explicit workflow installation/migration is required.')
        repository._validate_schema()

    @staticmethod
    def install(repository, *, quiesced):
        """Explicit maintenance operation: consistent v1 backup, then atomic v2 DDL.

        Caller must stop other writers; no migration runs merely by opening a DB.
        """
        require(quiesced is True and not repository.db.in_transaction, 'Stop all writers before migration.')
        repository._validate_schema()
        require(repository.db.execute('PRAGMA user_version').fetchone()[0] == 1,
                'Workflow already installed or unsupported migration source.')
        relative = 'runtime/migrations/before-workflow-' + uuid4().hex + '.sqlite3'
        repository.workspace.create_bytes(relative, b'')
        backup = sqlite3.connect(repository.workspace.path(relative))
        try:
            repository.db.backup(backup)
            require(backup.execute('PRAGMA integrity_check').fetchone()[0] == 'ok', 'Migration backup failed.')
            require(not backup.execute('PRAGMA foreign_key_check').fetchall(), 'Backup foreign-key failure.')
            require(backup.execute('PRAGMA user_version').fetchone()[0] == 1, 'Backup schema mismatch.')
        finally:
            backup.close()
        with repository.transaction():
            for statement in WORKFLOW_SCHEMA: repository.db.execute(statement)
            repository.db.execute('INSERT INTO schema_migrations VALUES(2,?,?)', (WORKFLOW_HASH, now()))
            repository.db.execute('PRAGMA user_version=2')
        repository._validate_schema()
        return relative

    def job(self, job_id):
        uid(job_id)
        row = self.db.execute('SELECT * FROM workflow_jobs WHERE id=?', (job_id,)).fetchone()
        require(row is not None, 'Unknown job.')
        return dict(row)

    def _snapshot(self, job):
        snapshot = self.repo.snapshot(job['project_id'])
        require(snapshot.revision.id == job['effective_revision'], 'Job needs revision impact reconciliation.')
        return snapshot

    def _scope_signature(self, snapshot, stage, scope_id):
        scope_kind = STAGES[stage][0]
        if scope_kind == 'revision':
            require(scope_id == snapshot.revision.id, 'Unknown revision scope.')
            return {'shared': snapshot.revision.shared_sha256, 'scene': snapshot.revision.scene_sha256,
                    'styles': snapshot.project.style_ids, 'techniques': snapshot.project.technique_ids,
                    'motions': snapshot.project.motion_ids}
        presentations = {p.id: p for p in snapshot.presentations}
        output = None
        if scope_kind == 'output':
            output = next((o for o in snapshot.outputs if o.id == scope_id), None)
            require(output is not None, 'Unknown output scope.')
            scope_id = output.presentation_id
        require(scope_id in presentations, 'Unknown presentation scope.')
        p = presentations[scope_id]
        shot = next(s for s in snapshot.shots if s.id == p.shot_id)
        result = {'shared': snapshot.revision.shared_sha256, 'styles': snapshot.project.style_ids,
                  'techniques': snapshot.project.technique_ids, 'motions': snapshot.project.motion_ids,
                  'shot': {k: v for k, v in asdict(shot).items() if k != 'revision_id'},
                  'presentation': {k: v for k, v in asdict(p).items() if k != 'metadata_sha256'}}
        if stage in ('metadata', 'prepare'):
            result['metadata'] = (snapshot.revision.metadata_sha256, p.metadata_sha256,
                                  snapshot.project.category_id, snapshot.project.subcategory_id,
                                  sorted(x.id for x in snapshot.presentations))
        if output is not None: result['output'] = asdict(output)
        return result

    def _key(self, snapshot, stage, scope_id, spec):
        return digest(encode_json({'project_id': snapshot.project.id, 'stage': stage,
                     'scope_kind': STAGES[stage][0], 'scope_id': scope_id,
                     'scope': self._scope_signature(snapshot, stage, scope_id), 'specification': spec}))

    def _verify_inputs(self, job, *, historical=False):
        if self.db.execute('PRAGMA user_version').fetchone()[0] == 3 and job['stage']=='scene':
            from .intake import Intake
            request=self.db.execute('SELECT request_id FROM projects WHERE id=?',(job['project_id'],)).fetchone()[0]
            verified=Intake(self.repo).production_bindings(request)
            supplied=decode_json(job['specification'])['inputs']
            require(all(supplied[key]==verified[key] for key in ('concept','reference')),
                    'Scene inputs differ from verified intake.')
        spec = decode_json(job['specification'])
        snapshot = (self.repo.snapshot(job['project_id'],job['effective_revision'])
                    if historical else self._snapshot(job))
        require(self._key(snapshot, job['stage'], job['scope_id'], spec) == job['input_key'],
                'Job input signature changed.')
        self.repo._verify_bindings(spec['inputs'], tuple(spec['inputs']))
        return spec

    def _dependency_scope(self, snapshot, stage, scope_id, dep):
        if dep['scope_kind'] == 'revision':
            return dep['effective_revision'] == snapshot.revision.id
        presentation_id = scope_id
        if STAGES[stage][0] == 'output':
            presentation_id = next(o.presentation_id for o in snapshot.outputs if o.id == scope_id)
        if stage=='metadata' and dep['stage']=='convert' and dep['scope_kind']=='output':
            return any(o.id==dep['scope_id'] and o.presentation_id==presentation_id for o in snapshot.outputs)
        if dep['scope_kind'] == 'presentation': return dep['scope_id'] == presentation_id
        return dep['scope_id'] == scope_id

    def enqueue(self, project_id, *, stage, scope_id, inputs, parameters=None, versions=None, dependencies=()):
        require(stage in STAGES, 'Unsupported stage; no upload or submit operations.')
        uid(scope_id)
        parameters = _safe_mapping(parameters if parameters is not None else {})
        if 'requires_new_script' in parameters:
            require(type(parameters['requires_new_script']) is bool, 'Invalid script requirement flag.')
        versions = _safe_mapping(versions if versions is not None else {})
        require(bool(versions), 'Record relevant tool/library/check versions.')
        fields(inputs, STAGES[stage][3])
        self.repo._verify_bindings(inputs, STAGES[stage][3])
        require(isinstance(dependencies, (tuple, list)) and len(dependencies) == len(set(dependencies)),
                'Invalid prerequisite list.')
        with self.repo.transaction():
            snapshot = self.repo.snapshot(project_id)
            deps = [self.job(key) for key in dependencies]
            require(all(dep['project_id'] == project_id and self._dependency_scope(snapshot, stage, scope_id, dep)
                        for dep in deps), 'Prerequisite belongs to another project/scope.')
            require(set(STAGES[stage][1]) <= {dep['stage'] for dep in deps}, 'Missing required pipeline prerequisites.')
            if stage=='prepare':
                output=next(o for o in snapshot.outputs if o.id==scope_id)
                presentation=next(p for p in snapshot.presentations if p.id==output.presentation_id)
                if (output.width,output.height)!=(presentation.render_width,presentation.render_height):
                    require(any(dep['stage']=='convert' and dep['scope_id']==scope_id for dep in deps),
                            'Derived resolution needs its own completed conversion prerequisite.')
            if stage=='scene' and parameters.get('requires_new_script'):
                require(any(dep['stage']=='new-script' for dep in deps),'New script needs its authorized prerequisite job.')
            spec = {'inputs': inputs, 'parameters': parameters, 'versions': versions,
                    'dependencies': sorted(dependencies)}
            key = self._key(snapshot, stage, scope_id, spec)
            existing = self.db.execute('''SELECT id FROM workflow_jobs WHERE project_id=? AND stage=?
                        AND scope_kind=? AND scope_id=? AND input_key=?''',
                        (project_id, stage, STAGES[stage][0], scope_id, key)).fetchone()
            if existing: return existing[0]
            job_id = str(uuid4())
            self.db.execute('''INSERT INTO workflow_jobs(id,project_id,origin_revision,effective_revision,
                            stage,scope_kind,scope_id,input_key,specification,status,created_at)
                            VALUES(?,?,?,?,?,?,?,?,?,'queued',?)''',
                            (job_id, project_id, snapshot.revision.id, snapshot.revision.id,
                             stage, STAGES[stage][0], scope_id, key, encode_json(spec), now()))
            for dep in dependencies:
                self.db.execute('INSERT INTO workflow_dependencies VALUES(?,?)', (job_id, dep))
            self.repo._event(project_id, 'job_enqueued', {'job_id': job_id, 'input_key': key})
        return job_id

    def _latest_check(self, job_id):
        job=self.job(job_id)
        if job['status']=='running':
            return self.db.execute('SELECT * FROM workflow_checks WHERE job_id=? AND claim_token=? ORDER BY id DESC LIMIT 1',
                                   (job_id,job['claim_token'])).fetchone()
        return self.db.execute('SELECT * FROM workflow_checks WHERE job_id=? ORDER BY id DESC LIMIT 1', (job_id,)).fetchone()

    def _binding(self, job, gate, *, historical=False):
        self._verify_inputs(job,historical=historical)
        epoch=self.db.execute('SELECT epoch FROM workflow_gate_epochs WHERE job_id=? AND gate=?', (job['id'],gate)).fetchone()
        result = {'input_key': job['input_key'], 'gate': gate, 'epoch': epoch[0] if epoch else 0}
        if gate=='budget':
            snapshot=(self.repo.snapshot(job['project_id'],job['effective_revision'])
                      if historical else self._snapshot(job))
            result['delivery_profiles']=[asdict(o) for o in snapshot.outputs
                                         if o.presentation_id==job['scope_id']]
        if gate in ('preview','metadata'):
            snapshot=(self.repo.snapshot(job['project_id'],job['effective_revision'])
                      if historical else self._snapshot(job))
            scope_id=job['scope_id']
            if job['scope_kind']=='output':
                scope_id=next(o.presentation_id for o in snapshot.outputs if o.id==scope_id)
            spec=decode_json(job['specification'])
            if gate=='preview':
                result={'gate':gate,'project_id':job['project_id'],
                        'scope':self._scope_signature(snapshot,'preview',scope_id),
                        'inputs':{k:spec['inputs'][k] for k in ('scene','preview')},
                        'versions':spec['versions'],'parameters':spec['parameters']}
            else:
                result={'gate':gate,'project_id':job['project_id'],
                        'scope':self._scope_signature(snapshot,'metadata',scope_id),
                        'metadata':spec['inputs']['metadata']}
        if gate=='preview':
            for dependency in spec['dependencies']:
                preview=self.job(dependency)
                if preview['stage']=='preview' and decode_json(preview['specification'])['parameters'].get('preview_contract')=='phase-4-reviewed-preview-v001':
                    from .previews import Previews
                    result['preview_human_review']=Previews(self.repo).approved(preview['id'])['review']
        if gate == 'artistic-exception':
            check = self._latest_check(job['id'])
            require(check is not None and check['technical_pass'] == 1, 'Technical failures cannot be waived.')
            result['check_id'] = check['id']
            result['report_artifact'] = check['report_artifact']
        return digest(encode_json(result))

    def decide(self, job_id, *, gate, actor, decision, reason, confirmed_binding):
        text(actor); text(reason)
        require(decision in ('approved', 'rejected'), 'Invalid human decision.')
        with self.repo.transaction():
            job = self.job(job_id)
            require(job['status'] not in ('invalidated', 'cancelled'), 'Job is not reviewable.')
            require(gate in (*STAGES[job['stage']][2], 'artistic-exception'), 'Gate does not apply to this job.')
            binding = self._binding(job, gate)
            require(binding == confirmed_binding, 'Review binding changed since confirmation.')
            self.db.execute('''INSERT INTO workflow_decisions(job_id,gate,binding,actor,decision,reason,created_at)
                            VALUES(?,?,?,?,?,?,?)''', (job_id, gate, binding, actor, decision, reason, now()))
            self.repo._event(job['project_id'], 'job_decision', {'job_id': job_id, 'gate': gate, 'decision': decision})

    def review_binding(self, job_id, gate):
        job = self.job(job_id)
        require(gate in (*STAGES[job['stage']][2], 'artistic-exception'), 'Unknown job gate.')
        return self._binding(job, gate)

    def _approved(self, job, gate, *, historical=False):
        binding = self._binding(job, gate,historical=historical)
        if gate in ('preview','metadata'):
            row=self.db.execute("""SELECT d.decision,d.binding FROM workflow_decisions d
                            JOIN workflow_jobs j ON j.id=d.job_id WHERE j.project_id=? AND d.gate=? AND d.binding=?
                            ORDER BY d.id DESC LIMIT 1""",(job['project_id'],gate,binding)).fetchone()
        else:
            row = self.db.execute("""SELECT decision,binding FROM workflow_decisions
                            WHERE job_id=? AND gate=? ORDER BY id DESC LIMIT 1""", (job['id'], gate)).fetchone()
        return bool(row and row['binding'] == binding and row['decision'] == 'approved')

    def _artifact(self, artifact_id, job):
        row = self.db.execute('''SELECT i.*,a.sha256,a.bytes FROM artifacts a JOIN artifact_intents i ON i.id=a.id
                                WHERE a.id=?''', (artifact_id,)).fetchone()
        require(row is not None and row['revision_id'] in (job['origin_revision'], job['effective_revision'])
                and row['scope_kind'] == job['scope_kind'] and row['scope_id'] == job['scope_id']
                and row['stage_key'] == job['input_key'], 'Artifact is not bound to this job/scope/key.')
        require(self.repo.artifact_status(artifact_id) == 'registered_verified', 'Artifact missing or changed.')
        return row

    def _outputs(self, job, outputs):
        fields(outputs, STAGES[job['stage']][4])
        for artifact_id in outputs.values():
            uid(artifact_id); self._artifact(artifact_id, job)

    def _result_valid(self, job, *, historical=False):
        allowed=('succeeded','invalidated') if historical else ('succeeded',)
        require(job['status'] in allowed, 'Prerequisite has not succeeded.')
        self._verify_inputs(job,historical=historical)
        result = self.db.execute('SELECT * FROM workflow_results WHERE job_id=?', (job['id'],)).fetchone()
        require(result is not None, 'Completed job lacks results.')
        outputs = decode_json(result['outputs'])
        self._outputs(job, outputs)
        check = self.db.execute('SELECT * FROM workflow_checks WHERE id=?', (result['check_id'],)).fetchone()
        require(check is not None and check['technical_pass'] == 1 and check['input_key'] == job['input_key']
                and decode_json(check['outputs']) == outputs, 'Completion evidence mismatch.')
        self._artifact(check['report_artifact'], job)
        require(check['visual'] == 'pass' or (self._technical_scene_complete(job,check) or self._technical_sample_complete(job,check)) or self._approved(job, 'artistic-exception',historical=historical), 'Visual review unresolved.')
        for gate in STAGES[job['stage']][2]:
            if gate != 'budget':
                require(self._approved(job, gate,historical=historical), 'Required decision no longer approved.')
        if job['stage']=='preview' and decode_json(job['specification'])['parameters'].get('preview_contract')=='phase-4-reviewed-preview-v001':
            from .previews import Previews
            Previews(self.repo).approved(job['id'])
        if job['stage'] in ('render','convert') and decode_json(job['specification'])['parameters'].get('delivery_contract')=='phase-5-delivery-v001':
            from .renders import Renders
            Renders(self.repo).approved(job['id'])
        if job['stage']=='metadata' and decode_json(job['specification'])['parameters'].get('metadata_contract')=='phase-6-metadata-v001':
            from .metadata import Metadata
            Metadata(self.repo).approved(job['id'])
        return outputs

    def _technical_sample_complete(self,job,check):
        if job['stage']!='sample' or check['visual']!='review_required':return False
        spec=decode_json(job['specification'])
        if spec['parameters'].get('delivery_contract')!='phase-5-delivery-v001':return False
        report=self._artifact(check['report_artifact'],job)
        value=decode_json(self.repo.workspace.read_bytes(report['path']))
        fields(value,('kind','contract','input_key','estimate','visual'))
        outputs=decode_json(check['outputs']);estimate=self._artifact(outputs['estimate'],job)
        require(value['kind']=='delivery-sample-technical' and value['contract']=='phase-5-delivery-v001'
                and value['input_key']==job['input_key'] and value['visual']=='review_required'
                and value['estimate']['artifact_id']==outputs['estimate'] and value['estimate']['sha256']==estimate['expected_sha256'],
                'Sample check differs from technical estimate.')
        estimate_value=decode_json(self.repo.workspace.read_bytes(estimate['path']))
        from .blender import verify
        for sample in estimate_value['samples']:
            member=sample['frame'];self._artifact(member['artifact_id'],job)
            verify(self.repo.workspace,{k:member[k] for k in ('path','sha256','bytes')})
        return True

    def _technical_scene_complete(self,job,check):
        if job['stage']!='scene' or check['visual']!='review_required':return False
        spec=decode_json(job['specification'])
        if spec['parameters'].get('assembly_contract')!='phase-3-technical-v001':return False
        artifact=self._artifact(check['report_artifact'],job)
        report=decode_json(self.repo.workspace.read_bytes(artifact['path']))
        fields(report,('schema_version','kind','proof','plan','visual','scope'))
        require(report['kind']=='scene-assembly-technical' and report['visual']=='review_required',
                'Missing explicit technical-only scene check scope.')
        require(all(report['plan'][key]==spec['inputs']['plan'][key] for key in ('path','sha256')),
                'Assembly check differs from approved plan.')
        outputs=decode_json(check['outputs']);scene=self._artifact(outputs['scene'],job)
        require(report['proof']['scene']['sha256']==scene['expected_sha256'] and
                report['proof']['scene']['bytes']==scene['expected_bytes'],'Assembly scene/check mismatch.')
        return True

    def _ready(self, job):
        spec = self._verify_inputs(job)
        results = {}
        for dep_id in spec['dependencies']:
            dep = self.job(dep_id)
            require(dep['project_id'] == job['project_id'], 'Cross-project prerequisite.')
            historical=(job['origin_revision']!=job['effective_revision'] and
                        dep['effective_revision']!=job['effective_revision'])
            dep_spec=decode_json(dep['specification'])
            if job['stage'] in ('sample','render') and dep['stage']=='preview':
                require(spec['inputs']['scene']==dep_spec['inputs']['scene'],
                        'Sample/render scene differs from approved preview inputs.')
            if job['stage']=='render' and dep['stage']=='sample':
                require(all(spec['inputs'][key]==dep_spec['inputs'][key] for key in ('scene','preview')),
                        'Render inputs differ from sampled estimate.')
            for label, artifact in self._result_valid(dep,historical=historical).items():
                item = self.repo._intent(artifact)
                results.setdefault(label, []).append({'path': item['path'], 'sha256': item['expected_sha256']})
        # Bind generated inputs to actual prerequisite outputs, not just status flags.
        derived = {'preview': ('scene',), 'sample': ('preview',), 'render': ('preview', 'estimate'),
                   'convert': ('video',), 'metadata': ('video',), 'prepare': ('video', 'metadata')}
        for label in derived.get(job['stage'], ()):
            require(spec['inputs'][label] in results.get(label, []), 'Input differs from prerequisite results.')
        for gate in STAGES[job['stage']][2]: require(self._approved(job, gate), 'Required human decision missing/rejected.')

    def claim(self, worker, *, process_identity, lease_seconds=60, job_id=None):
        text(worker); text(process_identity)
        if job_id is not None:uid(job_id)
        require(type(lease_seconds) in (int, float) and 0 < lease_seconds <= 3600, 'Invalid lease duration.')
        with self.repo.transaction():
            if self.db.execute("SELECT 1 FROM workflow_jobs WHERE status='running'").fetchone(): return None
            rows = self.db.execute("SELECT id FROM workflow_jobs WHERE status IN ('queued','waiting_input') ORDER BY created_at,id").fetchall()
            for row in rows:
                if job_id is not None and row[0]!=job_id:continue
                job = self.job(row[0])
                try: self._ready(job)
                except (ValueError, OSError) as error:
                    reason=str(error)
                    if job['status'] != 'waiting_input' or job['wait_reason']!=reason:
                        self.db.execute("UPDATE workflow_jobs SET status='waiting_input',wait_reason=? WHERE id=?", (reason,job['id']))
                        self.repo._event(job['project_id'], 'job_waiting_input', {'job_id': job['id'],'reason':reason})
                    continue
                token = str(uuid4())
                self.db.execute('''UPDATE workflow_jobs SET status='running',worker=?,claim_token=?,
                                process_identity=?,lease_until=?,attempt=attempt+1,cancel_requested=0,wait_reason=NULL WHERE id=?''',
                                (worker, token, process_identity, self.clock()+lease_seconds, job['id']))
                self.repo._event(job['project_id'], 'job_claimed', {'job_id': job['id'], 'claim_token': token, 'worker': worker, 'process_identity': process_identity})
                return self.job(job['id'])
        return None

    def _owned(self, job_id, token):
        uid(token)
        job = self.job(job_id)
        require(job['status'] == 'running' and job['claim_token'] == token, 'Claim is stale or not running.')
        return job

    def heartbeat(self, job_id, token, *, lease_seconds=60):
        require(type(lease_seconds) in (int, float) and 0 < lease_seconds <= 3600, 'Invalid lease duration.')
        with self.repo.transaction():
            self._owned(job_id, token)
            self.db.execute('UPDATE workflow_jobs SET lease_until=? WHERE id=?', (self.clock()+lease_seconds, job_id))

    def cancel(self, job_id, *, actor, reason):
        text(actor); text(reason)
        with self.repo.transaction():
            job = self.job(job_id)
            require(job['status'] in ('queued','waiting_input','running','interrupted','failed'), 'Job cannot be cancelled.')
            status = 'running' if job['status'] == 'running' else 'cancelled'
            self.db.execute('UPDATE workflow_jobs SET status=?,cancel_requested=1 WHERE id=?', (status, job_id))
            self.repo._event(job['project_id'], 'job_cancel_requested', {'job_id':job_id,'actor':actor,'reason':reason})

    def _stop(self, job, status, reason):
        self.db.execute('''UPDATE workflow_jobs SET status=?,worker=NULL,claim_token=NULL,
                        process_identity=NULL,lease_until=NULL,wait_reason=? WHERE id=?''', (status, reason, job['id']))
        self.repo._event(job['project_id'], 'job_'+status, {'job_id':job['id'],'reason':reason})

    def acknowledge_cancel(self, job_id, token):
        with self.repo.transaction():
            job=self._owned(job_id,token)
            require(job['cancel_requested']==1, 'No cancellation request.')
            self._stop(job,'cancelled','worker acknowledged process stop')

    def fail(self, job_id, token, *, reason):
        text(reason)
        with self.repo.transaction():
            job=self._owned(job_id,token)
            self._stop(job,'cancelled' if job['cancel_requested'] else 'failed',reason)

    def recover_expired(self, job_id, *, probe):
        """Probe receives persisted process identity. Unknown/alive never requeues."""
        with self.repo.transaction():
            job=self.job(job_id)
            require(job['status']=='running' and self.clock()>job['lease_until'], 'Lease is not expired/running.')
            state=probe(job['process_identity'])
            require(state in ('alive','dead','unknown'), 'Invalid process-probe result.')
            if state=='dead': self._stop(job,'cancelled' if job['cancel_requested'] else 'interrupted','process confirmed stopped')
            return self.job(job_id)['status']

    def resume(self, job_id, *, actor):
        text(actor)
        with self.repo.transaction():
            job=self.job(job_id)
            if job['status']=='succeeded':
                self._verify_inputs(job)
                try:
                    self._result_valid(job)
                    return 'reused'
                except (ValueError,OSError):
                    self.db.execute("UPDATE workflow_jobs SET status='queued',cancel_requested=0,wait_reason=NULL WHERE id=?",(job_id,))
                    self.repo._event(job['project_id'],'job_cache_rebuild_requested',{'job_id':job_id,'actor':actor})
                    return 'queued'
            require(job['status'] in ('cancelled','interrupted','failed','waiting_input'), 'Job is not resumable.')
            self._verify_inputs(job)
            self.db.execute("UPDATE workflow_jobs SET status='queued',cancel_requested=0,wait_reason=NULL WHERE id=?", (job_id,))
            self.repo._event(job['project_id'],'job_resumed',{'job_id':job_id,'actor':actor})
        return 'queued'

    def record_checks(self, job_id, token, *, technical_pass, visual, report_artifact, outputs):
        require(type(technical_pass) is bool and visual in ('pass','fail','review_required'), 'Invalid check result.')
        with self.repo.transaction():
            job=self._owned(job_id,token)
            require(not job['cancel_requested'], 'Cancellation must be acknowledged before further completion.')
            self._ready(job)
            self._outputs(job,outputs)
            report=self._artifact(report_artifact,job)
            require(report['kind']=='validation-report', 'Checks require a validation-report artifact.')
            result=self.db.execute('''INSERT INTO workflow_checks(job_id,input_key,claim_token,technical_pass,visual,
                                report_artifact,outputs,created_at) VALUES(?,?,?,?,?,?,?,?)''',
                                (job_id,job['input_key'],token,int(technical_pass),visual,report_artifact,encode_json(outputs),now()))
            return result.lastrowid

    def finish(self, job_id, token):
        with self.repo.transaction():
            job=self._owned(job_id,token)
            require(not job['cancel_requested'], 'Cancellation requested; cannot report success.')
            self._ready(job)
            check=self._latest_check(job_id)
            require(check is not None and check['technical_pass']==1 and check['input_key']==job['input_key'],
                    'Technical checks must pass; exceptions cannot bypass them.')
            self._artifact(check['report_artifact'],job)
            outputs=decode_json(check['outputs']);self._outputs(job,outputs)
            require(check['visual']=='pass' or (self._technical_scene_complete(job,check) or self._technical_sample_complete(job,check)) or self._approved(job,'artistic-exception'), 'Human visual review required.')
            if job['stage']=='preview' and decode_json(job['specification'])['parameters'].get('preview_contract')=='phase-4-reviewed-preview-v001':
                from .previews import Previews
                Previews(self.repo).approved(job_id)
            if job['stage'] in ('render','convert') and decode_json(job['specification'])['parameters'].get('delivery_contract')=='phase-5-delivery-v001':
                from .renders import Renders
                Renders(self.repo).approved(job_id)
            if job['stage']=='metadata' and decode_json(job['specification'])['parameters'].get('metadata_contract')=='phase-6-metadata-v001':
                from .metadata import Metadata
                Metadata(self.repo).approved(job_id)
            self.db.execute('''INSERT INTO workflow_results VALUES(?,?,?) ON CONFLICT(job_id)
                            DO UPDATE SET outputs=excluded.outputs,check_id=excluded.check_id''',
                            (job_id,encode_json(outputs),check['id']))
            self._stop(job,'succeeded','validated registered output evidence')

    def record_frame(self, job_id, token, *, frame_index, artifact_id, report_artifact):
        with self.repo.transaction():
            job=self._owned(job_id,token)
            require(job['stage']=='render' and not job['cancel_requested'], 'Frame inventory requires active render claim.')
            self._ready(job)
            snapshot=self._snapshot(job)
            p=next(p for p in snapshot.presentations if p.id==job['scope_id'])
            shot=next(s for s in snapshot.shots if s.id==p.shot_id)
            require(type(frame_index) is int and 1<=frame_index<=shot.frame_count, 'Frame index out of range.')
            self._artifact(artifact_id,job)
            report=self._artifact(report_artifact,job)
            require(report['kind']=='validation-report', 'Frame needs validation evidence.')
            self.db.execute('''INSERT INTO workflow_frames(job_id,input_key,frame_index,artifact_id,report_artifact,created_at)
                            VALUES(?,?,?,?,?,?)''', (job_id,job['input_key'],frame_index,artifact_id,report_artifact,now()))

    def reusable_frames(self, job_id):
        job=self.job(job_id)
        require(job['stage']=='render' and job['status']!='invalidated', 'Not a reusable render job.')
        self._verify_inputs(job)
        result={}
        for row in self.db.execute('SELECT * FROM workflow_frames WHERE job_id=? ORDER BY id DESC',(job_id,)).fetchall():
            if row['input_key']!=job['input_key'] or row['frame_index'] in result: continue
            try:
                self._artifact(row['artifact_id'],job);self._artifact(row['report_artifact'],job)
            except (ValueError,OSError): continue
            result[row['frame_index']]=row['artifact_id']
        return result

    def apply_revision(self, after, *, scopes_verified=False):
        require(isinstance(after,ProjectSnapshot),'Validated snapshot required.')
        after.validate_catalog(self.repo.catalog)
        with self.repo.transaction():
            before=self.repo.snapshot(after.project.id)
            require(not self.db.execute("SELECT 1 FROM workflow_jobs WHERE status='running'").fetchone(),
                    'Stop/acknowledge all workers before changing revisions.')
            report=compare_snapshots(before,after,scopes_verified=scopes_verified)
            self.repo._insert_revision(after)
            self.db.execute('UPDATE projects SET current_revision=? WHERE id=?',(after.revision.id,after.project.id))
            rows=self.db.execute('SELECT id FROM workflow_jobs WHERE project_id=?',(after.project.id,)).fetchall()
            for row in rows:
                job=self.job(row[0])
                if job['status']=='invalidated': continue
                scope=job['scope_id'];stage=job['stage']
                affected=(job['scope_kind']=='revision' or
                          (stage in ('preview','sample','render') and scope in report.frame_presentations) or
                          (stage=='convert' and scope in report.encode_outputs) or
                          (stage=='metadata' and scope in report.metadata_presentations) or
                          (stage=='prepare' and scope in report.package_outputs))
                if affected:
                    self._stop(job,'invalidated','revision impact requires new job/confirmation')
                else:
                    self.db.execute('UPDATE workflow_jobs SET effective_revision=? WHERE id=?',(after.revision.id,job['id']))
                    if stage=='render' and scope in report.render_budget_approvals:
                        self.db.execute('''INSERT INTO workflow_gate_epochs VALUES(?, 'budget', 1)
                                        ON CONFLICT(job_id,gate) DO UPDATE SET epoch=epoch+1''',(job['id'],))
            self.db.execute('''INSERT INTO workflow_impacts(project_id,before_revision,after_revision,report,scopes_verified,created_at)
                            VALUES(?,?,?,?,?,?)''',(after.project.id,before.revision.id,after.revision.id,encode_json(asdict(report)),int(scopes_verified),now()))
            self.repo._event(after.project.id,'revision_impact_applied',{'revision_id':after.revision.id})
        return report
