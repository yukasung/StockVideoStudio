"""Pre-project concepts, reproducible prompt handoff and reviewed references.

Trusted local human decisions, not authentication or automatic creative generation.
"""
from functools import wraps
import os
from pathlib import Path
import re
import sqlite3
import stat
import unicodedata
from uuid import uuid4

from .configuration import ContractError, decode_json, digest, encode_json, fields, require, strings, text
from .intake_schema import INTAKE_SCHEMA, INTAKE_HASH
from .projects import uid
from .reference_image import MAX_BYTES, inspect_png
from .repository import now

VISUAL=('subject','composition','palette','motion','geometry','materials','lighting')
ANALYSIS_TEXT=('camera','composition','geometry_budget','materials_lights','animated_elements',
               'motion_path','periodic_strategy','expected_deviations','originality','concept_relation')
ANALYSIS_FLAGS=('standalone','no_unwanted_text','no_logos_watermarks','concept_match','eevee_feasible','rights_resolved')


def normalized(value):
    return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',value).casefold()))


def provider_contract(value):
    fields(value,('kind','name','version','available'))
    require(value['kind'] in ('none','manual','interactive','api','comfyui'),'Unknown provider kind.')
    text(value['name']);text(value['version']);require(type(value['available']) is bool,'Invalid provider availability.')
    # No endpoints, credentials or arbitrary callbacks; execution remains explicit handoff.
    return {**value,'count':1,'execution':'handoff' if value['available'] and value['kind'] in ('manual','interactive') else 'waiting_input'}


def validate_concept(value,catalog):
    fields(value,('schema_version','summary','seed','category_id','subcategory_id','style_ids','technique_ids',
                  'motion_ids','visual','clip_kind','loop_strategy','route','novelty_rationale','ai_assisted'))
    require(type(value['schema_version']) is int and value['schema_version']==1,'Unsupported concept contract.')
    require(type(value['ai_assisted']) is bool,'Record concept AI assistance explicitly.')
    require(type(value['seed']) is int and 0<=value['seed']<2**63,'Invalid reproducible seed.')
    for key in ('summary','loop_strategy','novelty_rationale'):text(value[key])
    category=catalog.get('categories',value['category_id']);require(category['status']!='retired','Retired category.')
    if value['subcategory_id'] is not None:
        sub=catalog.get('subcategories',value['subcategory_id'])
        require(sub['parent_id']==category['id'] and sub['status']!='retired','Invalid subcategory.')
    for key,dimension in (('style_ids','styles'),('technique_ids','techniques'),('motion_ids','motions')):
        strings(value[key],nonempty=key=='motion_ids')
        for item in value[key]:require(catalog.get(dimension,item)['status']!='retired','Retired descriptor.')
    fields(value['visual'],VISUAL)
    for item in value['visual'].values():text(item);require(bool(normalized(item)),'Empty visual descriptor.')
    require(bool(normalized(value['summary'])),'Empty concept summary.')
    require(value['clip_kind'] in ('loop','start-end') and value['route'] in ('template','procedural','new-script'),
            'Invalid clip/production route.')
    return decode_json(encode_json(value))


def read_snapshot(method):
    @wraps(method)
    def wrapped(self,*args,**kwargs):
        if self.db.in_transaction:return method(self,*args,**kwargs)
        self.db.execute('BEGIN')  # deferred read view, works on mode=ro connections
        try:
            result=method(self,*args,**kwargs);self.db.commit();return result
        except BaseException:
            self.db.rollback();raise
    return wrapped


class Intake:
    def __init__(self,repo):
        self.repo=repo;self.db=repo.db;self.ws=repo.workspace
        require(self.db.execute('PRAGMA user_version').fetchone()[0]==3,'Explicit intake schema migration required.')
        repo._validate_schema()

    @staticmethod
    def install(repo,*,quiesced):
        from .backup import BackupService
        require(quiesced is True and not repo.db.in_transaction,'Stop all writers before intake migration.')
        repo._validate_schema()
        require(repo.db.execute('PRAGMA user_version').fetchone()[0]==2,'Intake migration requires schema 2.')
        backup=BackupService(repo.workspace).create(quiesced=True,database=repo.relative)
        with repo.workspace._writer(),repo.transaction():
            require(not repo.db.execute("SELECT 1 FROM workflow_jobs WHERE status='running'").fetchone(),
                    'Workers must stop before intake migration.')
            for statement in INTAKE_SCHEMA:repo.db.execute(statement)
            repo.db.execute('INSERT INTO schema_migrations VALUES(3,?,?)',(INTAKE_HASH,now()))
            repo.db.execute('PRAGMA user_version=3')
        repo._validate_schema();return backup

    def _event(self,request,kind,payload):
        self.db.execute('INSERT INTO intake_events(request_id,type,payload,created_at) VALUES(?,?,?,?)',
                        (request,kind,encode_json(payload),now()))

    def _file(self,request,folder,name,raw):
        path=f'runtime/intake/{request}/{folder}/{name}'
        self.ws._create(path,raw)  # caller holds writer lock; bytes survive DB rollback
        self.db.execute('INSERT INTO intake_files VALUES(?,?,?)',(path,digest(raw),len(raw)))
        return path

    def _verify_file(self,path):
        row=self.db.execute('SELECT sha256,bytes FROM intake_files WHERE path=?',(path,)).fetchone()
        require(row is not None and self.repo.file_fingerprint(path)==(row[0],row[1]),'Intake evidence missing/changed.')
        return {'path':path,'sha256':row[0]}

    def _concept(self,concept_id,*,current=True):
        uid(concept_id)
        row=self.db.execute('SELECT * FROM concepts WHERE id=?',(concept_id,)).fetchone()
        require(row is not None,'Unknown concept.')
        if current:
            latest=self.db.execute('SELECT id FROM concepts WHERE request_id=? ORDER BY revision DESC LIMIT 1',(row['request_id'],)).fetchone()
            require(latest[0]==concept_id,'Concept has been superseded.')
        self._verify_file(row['path']);self._verify_file(row['report_path'])
        require(self.ws.read_bytes(row['path'])==row['payload'] and self.ws.read_bytes(row['report_path'])==row['report'],
                'Concept database/file mismatch.')
        return dict(row)

    @read_snapshot
    def concept_binding(self,concept_id):
        row=self._concept(concept_id)
        return digest(encode_json({'concept':self._verify_file(row['path']),'similarity':self._verify_file(row['report_path'])}))

    def propose(self,request_id,value,*,source_concept_id=None,changes=(),major_composition=False):
        uid(request_id);value=validate_concept(value,self.repo.catalog)
        require(type(major_composition) is bool,'Invalid composition-change flag.')
        strings(list(changes))
        if source_concept_id:
            source=self._concept(source_concept_id)
            self.production_bindings(source['request_id'])
            require(source['request_id']!=request_id and bool(changes),'Variant requires separate request and change list.')
        else:require(not changes and not major_composition,'Lineage flags require a source.')
        descriptor={k:normalized(value['visual'][k]) for k in VISUAL}
        signature=digest(encode_json(descriptor));text_key=digest(normalized(value['summary']).encode())
        payload={**value,'source_concept_id':source_concept_id,'changes':list(changes),'major_composition':major_composition,
                 'catalog_sha256':digest(encode_json(self.repo.catalog._value)),
                 'catalog_snapshot':self.repo.catalog._value}
        concept_id=str(uuid4());raw=encode_json(payload)
        with self.ws._writer(),self.repo.transaction():
            require(self.db.execute('SELECT 1 FROM requests WHERE id=?',(request_id,)).fetchone(),'Unknown request.')
            require(not self.db.execute('SELECT 1 FROM projects WHERE request_id=?',(request_id,)).fetchone(),
                    'Use project revision workflow after project registration.')
            require(not self.db.execute('SELECT 1 FROM concepts WHERE signature=? OR text_key=?',(signature,text_key)).fetchone(),
                    'Exact concept reservation already exists; create a materially different proposal.')
            candidates=[]
            for prior in self.db.execute('SELECT id,payload FROM concepts'):
                previous=decode_json(prior['payload'])['visual'];scores={}
                for key in ('composition','palette','motion'):
                    a=set(normalized(value['visual'][key]).split());b=set(normalized(previous[key]).split())
                    scores[key]=len(a&b)/len(a|b)
                score=round(.45*scores['composition']+.25*scores['palette']+.30*scores['motion'],6)
                if score>=.65:candidates.append({'concept_id':prior['id'],'score':score,'components':scores})
            report={'method':'structured-v1','threshold':.65,'candidates':candidates,
                    'decision':'review_required' if candidates or source_concept_id else 'no_likely_match',
                    'limits':'Descriptor overlap only; no image similarity, external search or legal originality proof.'}
            revision=self.db.execute('SELECT COALESCE(MAX(revision),0)+1 FROM concepts WHERE request_id=?',(request_id,)).fetchone()[0]
            path=self._file(request_id,'concepts',concept_id+'.json',raw)
            report_path=self._file(request_id,'similarity',concept_id+'.json',encode_json(report))
            self.db.execute('INSERT INTO concepts VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                (concept_id,request_id,revision,signature,text_key,raw,path,encode_json(report),report_path,source_concept_id,now()))
            self._event(request_id,'concept_proposed',{'concept_id':concept_id,'revision':revision})
        return concept_id

    def decide_concept(self,concept_id,*,actor,decision,reason,confirmed_binding):
        text(actor);text(reason);require(decision in ('proceed','rejected'),'Invalid novelty decision.')
        with self.ws._writer(),self.repo.transaction():
            row=self._concept(concept_id);require(confirmed_binding==self.concept_binding(concept_id),'Stale concept review.')
            self.db.execute('INSERT INTO concept_decisions VALUES(?,?,?,?,?,?,?)',
                (str(uuid4()),concept_id,decision,actor,reason,confirmed_binding,now()))
            self._event(row['request_id'],'concept_reviewed',{'concept_id':concept_id,'decision':decision})

    def _novelty_ready(self,concept_id):
        row=self._concept(concept_id);decision=self.db.execute(
            'SELECT * FROM concept_decisions WHERE concept_id=? ORDER BY rowid DESC LIMIT 1',(concept_id,)).fetchone()
        if decision:
            require(decision['decision']=='proceed' and decision['binding']==self.concept_binding(concept_id),'Concept review rejected/stale.')
        else:require(decode_json(row['report'])['decision']=='no_likely_match','Review similarity/variant changes first.')
        return row

    def save_prompt(self,concept_id,*,provider=None):
        provider=provider_contract(provider or {'kind':'none','name':'unconfigured','version':'none','available':False})
        with self.ws._writer(),self.repo.transaction():
            row=self._novelty_ready(concept_id);value=decode_json(row['payload']);prompt_id=str(uuid4())
            recipe=self.ws.read_bytes('prompts/reference-eevee-v001.txt')
            try:recipe_text=recipe.decode('utf-8')
            except UnicodeError:raise ContractError('Malformed UTF-8 prompt recipe.') from None
            require(recipe_text.count('{{CONCEPT_JSON}}')==1,'Invalid prompt recipe placeholder.')
            recipe_path=self._file(row['request_id'],'recipes',prompt_id+'.txt',recipe)
            provider={**provider,'recipe':self._verify_file(recipe_path),'recipe_version':'v001'}
            prompt=recipe_text.replace('{{CONCEPT_JSON}}',encode_json(value).decode())
            path=self._file(row['request_id'],'prompts',prompt_id+'.txt',prompt.encode())
            self.db.execute('INSERT INTO reference_prompts VALUES(?,?,?,?,?)',(prompt_id,concept_id,path,encode_json(provider),now()))
            self._event(row['request_id'],'reference_requested',{'prompt_id':prompt_id,'execution':provider['execution']})
        return prompt_id

    def _prompt(self,prompt_id):
        uid(prompt_id);row=self.db.execute('SELECT * FROM reference_prompts WHERE id=?',(prompt_id,)).fetchone()
        require(row is not None,'Unknown prompt.');self._novelty_ready(row['concept_id']);self._verify_file(row['path'])
        provider=decode_json(row['provider'])
        self._verify_file(provider['recipe']['path'])
        require(self._verify_file(provider['recipe']['path'])==provider['recipe'],'Prompt recipe changed.')
        return dict(row)

    def import_reference(self,prompt_id,source,provenance,*,allow_external=False):
        fields(provenance,('source_kind','creator','source_locator','rights_status','rights_evidence','ai_generated','provider','model','generation_id'))
        require(provenance['source_kind'] in ('manual','interactive','api','comfyui'),'Invalid source kind.')
        for key in ('creator','source_locator','rights_evidence','provider','model','generation_id'):text(provenance[key])
        require(provenance['rights_status'] in ('unresolved','confirmed') and type(provenance['ai_generated']) is bool,'Invalid rights/AI evidence.')
        require(type(allow_external) is bool,'Invalid external-source authorization.')
        source=Path(source)
        if not source.is_absolute():source=self.ws.path(source.as_posix())
        else:
            # External originals are read-only, including every ancestor link check.
            for parent in (source,*source.parents):
                if os.path.lexists(parent):
                    info=parent.lstat()
                    require(not stat.S_ISLNK(info.st_mode) and not getattr(info,'st_file_attributes',0)&0x400,'Linked source forbidden.')
            if source.is_relative_to(self.ws.root):source=self.ws.path(source.relative_to(self.ws.root).as_posix())
            else:require(allow_external,'Explicit external-source read authorization required.')
        require(stat.S_ISREG(source.lstat().st_mode) and source.stat().st_size<=MAX_BYTES,'Invalid/oversized reference source.')
        flags=os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_BINARY',0)
        with os.fdopen(os.open(source,flags),'rb') as incoming:
            require(stat.S_ISREG(os.fstat(incoming.fileno()).st_mode),'Reference source must be regular.')
            raw=incoming.read(MAX_BYTES+1)
        require(len(raw)<=MAX_BYTES,'Reference source too large.')
        try:properties=inspect_png(raw)
        except ContractError as error:properties={'technical_valid':False,'error':str(error)}
        with self.ws._writer(),self.repo.transaction():
            prompt=self._prompt(prompt_id);concept=self._concept(prompt['concept_id']);value=decode_json(concept['payload'])
            # Identical pixels can be reused only for a minor variant of a verified source.
            lineage={'source_concept_id':value['source_concept_id'],'changes':value['changes'],
                     'major_composition':value['major_composition']}
            if properties['technical_valid']:
                duplicates=[]
                for prior in self.db.execute('SELECT concept_id,properties FROM reference_candidates WHERE concept_id<>?',(concept['id'],)):
                    if decode_json(prior['properties']).get('pixel_sha256')==properties['pixel_sha256']:duplicates.append(prior['concept_id'])
                if duplicates:
                    allowed=value['source_concept_id'] in duplicates and not value['major_composition']
                    if allowed:
                        src=self._concept(value['source_concept_id'],current=False)
                        bound=self.production_bindings(src['request_id'])['reference']
                        allowed=digest(raw)==bound['sha256'] or inspect_png(self.ws.read_bytes(bound['path']))['pixel_sha256']==properties['pixel_sha256']
                    if not allowed:properties={'technical_valid':False,'error':'Reference pixels already reserved by another concept.'}
            candidate=str(uuid4());suffix='.png' if raw.startswith(b'\x89PNG\r\n\x1a\n') else '.bin'
            path=self._file(concept['request_id'],'references',candidate+suffix,raw)
            self._file(concept['request_id'],'reference-records',candidate+'.json',
                       encode_json({'properties':properties,'provenance':provenance,'lineage':lineage}))
            self.db.execute('INSERT INTO reference_candidates VALUES(?,?,?,?,?,?,?,?)',
                (candidate,concept['id'],prompt_id,path,encode_json(properties),encode_json(provenance),encode_json(lineage),now()))
            self._event(concept['request_id'],'reference_imported',{'candidate_id':candidate,'technical_valid':properties['technical_valid']})
        return candidate

    def _candidate(self,candidate_id):
        uid(candidate_id);row=self.db.execute('SELECT * FROM reference_candidates WHERE id=?',(candidate_id,)).fetchone()
        require(row is not None,'Unknown reference.');self._novelty_ready(row['concept_id']);self._prompt(row['prompt_id']);self._verify_file(row['path'])
        concept=self._concept(row['concept_id'])
        record=f"runtime/intake/{concept['request_id']}/reference-records/{candidate_id}.json"
        self._verify_file(record)
        require(self.ws.read_bytes(record)==encode_json({key:decode_json(row[key]) for key in ('properties','provenance','lineage')}),
                'Reference provenance/validation database mismatch.')
        return dict(row)

    def analyze(self,candidate_id,value):
        fields(value,ANALYSIS_TEXT+ANALYSIS_FLAGS)
        for key in ANALYSIS_TEXT:text(value[key])
        for key in ANALYSIS_FLAGS:require(type(value[key]) is bool,'Analysis flags must be explicit booleans.')
        with self.ws._writer(),self.repo.transaction():
            candidate=self._candidate(candidate_id);row=self._concept(candidate['concept_id']);analysis=str(uuid4())
            path=self._file(row['request_id'],'analysis',analysis+'.json',encode_json(value))
            self.db.execute('INSERT INTO reference_analyses VALUES(?,?,?,?,?)',(analysis,candidate_id,path,encode_json(value),now()))
            self._event(row['request_id'],'reference_analyzed',{'candidate_id':candidate_id,'analysis_id':analysis})
        return analysis

    @read_snapshot
    def review_binding(self,candidate_id):
        candidate=self._candidate(candidate_id);analysis=self.db.execute(
            'SELECT * FROM reference_analyses WHERE candidate_id=? ORDER BY rowid DESC LIMIT 1',(candidate_id,)).fetchone()
        if analysis is not None:
            self._verify_file(analysis['path'])
            require(self.ws.read_bytes(analysis['path'])==analysis['payload'],'Analysis database/file mismatch.')
        return digest(encode_json({'candidate':{k:candidate[k].hex() if isinstance(candidate[k],bytes) else candidate[k]
                                    for k in ('id','concept_id','prompt_id','path','properties','provenance','lineage')},
                  'image':self._verify_file(candidate['path']),'concept':self.concept_binding(candidate['concept_id']),
                  'analysis':self._verify_file(analysis['path']) if analysis is not None else None}))

    def review_reference(self,candidate_id,*,actor,decision,reason,confirmed_binding):
        text(actor);text(reason);require(decision in ('approved','rejected'),'Invalid reference decision.')
        with self.ws._writer(),self.repo.transaction():
            candidate=self._candidate(candidate_id);concept=self._concept(candidate['concept_id'])
            binding=self.review_binding(candidate_id);require(binding==confirmed_binding,'Stale reference confirmation.')
            analysis=self.db.execute('SELECT * FROM reference_analyses WHERE candidate_id=? ORDER BY rowid DESC LIMIT 1',(candidate_id,)).fetchone()
            if decision=='approved':
                require(analysis is not None,'Record visual/feasibility analysis before approval.')
                self._approval_checks(candidate,analysis)
            review=str(uuid4())
            self.db.execute('INSERT INTO reference_reviews VALUES(?,?,?,?,?,?,?,?)',
                (review,candidate_id,analysis['id'] if analysis is not None else None,decision,actor,reason,binding,now()))
            if decision=='approved':self.db.execute('INSERT INTO reference_selections VALUES(?,?,?) ON CONFLICT(concept_id) DO UPDATE SET candidate_id=excluded.candidate_id,review_id=excluded.review_id',
                                                   (concept['id'],candidate_id,review))
            self._event(concept['request_id'],'reference_reviewed',{'candidate_id':candidate_id,'decision':decision})
        return review

    def _approval_checks(self,candidate,analysis):
        properties=decode_json(candidate['properties']);provenance=decode_json(candidate['provenance'])
        require(properties['technical_valid'],'Reference failed deterministic decode checks.')
        require(inspect_png(self.ws.read_bytes(candidate['path']))==properties,'Reference properties changed.')
        require(provenance['rights_status']=='confirmed','Resolve rights before approval.')
        report=decode_json(analysis['payload']);require(all(report[key] is True for key in ANALYSIS_FLAGS),
                                                     'Resolve visual/rights/feasibility findings before approval.')

    @read_snapshot
    def production_bindings(self,request_id):
        uid(request_id);concept=self.db.execute('SELECT id FROM concepts WHERE request_id=? ORDER BY revision DESC LIMIT 1',(request_id,)).fetchone()
        require(concept is not None,'Production needs an intake concept.')
        row=self._novelty_ready(concept[0]);selected=self.db.execute('SELECT * FROM reference_selections WHERE concept_id=?',(row['id'],)).fetchone()
        require(selected is not None,'No confirmed reference; production remains blocked.')
        candidate=self._candidate(selected['candidate_id'])
        require(candidate['concept_id']==row['id'],'Selected reference belongs to a different concept.')
        review=self.db.execute(
            'SELECT * FROM reference_reviews WHERE candidate_id=? ORDER BY rowid DESC LIMIT 1',(candidate['id'],)).fetchone()
        require(review is not None and review['id']==selected['review_id'] and review['decision']=='approved'
                and review['binding']==self.review_binding(candidate['id']),'Reference confirmation stale/rejected.')
        analysis=self.db.execute('SELECT * FROM reference_analyses WHERE id=?',(review['analysis_id'],)).fetchone()
        self._approval_checks(candidate,analysis)
        return {'concept':self._verify_file(row['path']),'reference':self._verify_file(candidate['path'])}

    @read_snapshot
    def inspect_reference(self,candidate_id):
        candidate=self._candidate(candidate_id);concept=self._concept(candidate['concept_id'])
        prompt=self._prompt(candidate['prompt_id'])
        analysis=self.db.execute('SELECT path FROM reference_analyses WHERE candidate_id=? ORDER BY rowid DESC LIMIT 1',(candidate_id,)).fetchone()
        return {'candidate_id':candidate_id,'concept_id':concept['id'],'image':self._verify_file(candidate['path']),
                'concept':self._verify_file(concept['path']),'prompt':self._verify_file(prompt['path']),
                'evidence':self._verify_file(f"runtime/intake/{concept['request_id']}/reference-records/{candidate_id}.json"),
                'analysis':self._verify_file(analysis[0]) if analysis else None,
                'properties':decode_json(candidate['properties']),
                'rights_status':decode_json(candidate['provenance'])['rights_status'],
                'binding':self.review_binding(candidate_id),'human_review_required':True}

    def history(self,request_id,*,limit=20):
        uid(request_id);require(type(limit) is int and 1<=limit<=200,'Invalid history limit.')
        require(self.db.execute('SELECT 1 FROM requests WHERE id=?',(request_id,)).fetchone(),'Unknown request.')
        return [dict(row) for row in self.db.execute(
            'SELECT id,type,created_at FROM intake_events WHERE request_id=? ORDER BY id DESC LIMIT ?',
            (request_id,limit))]

    @read_snapshot
    def status(self,request_id):
        uid(request_id);require(self.db.execute('SELECT 1 FROM requests WHERE id=?',(request_id,)).fetchone(),'Unknown request.')
        row=self.db.execute('SELECT * FROM concepts WHERE request_id=? ORDER BY revision DESC LIMIT 1',(request_id,)).fetchone()
        result={'request_id':request_id,'state':'requested','concept_id':None,'production_allowed':False}
        if row is None:return result
        concept=self._concept(row['id']);result.update(concept_id=concept['id'],revision=concept['revision'],state='concept_ready',
                     similarity=decode_json(concept['report']),concept_binding=self.concept_binding(concept['id']))
        try:self._novelty_ready(concept['id'])
        except ContractError:result['state']='awaiting_concept_review';return result
        prompt=self.db.execute('SELECT * FROM reference_prompts WHERE concept_id=? ORDER BY rowid DESC LIMIT 1',(concept['id'],)).fetchone()
        if prompt:
            self._verify_file(prompt['path']);result.update(state='awaiting_reference',prompt_id=prompt['id'],prompt_path=prompt['path'])
        candidates=self.db.execute('SELECT id,properties FROM reference_candidates WHERE concept_id=? ORDER BY rowid',(concept['id'],)).fetchall()
        result['candidates']=[{'id':r['id'],'properties':decode_json(r['properties'])} for r in candidates]
        if candidates:
            result['state']='awaiting_reference_review'
            review=self.db.execute('SELECT decision FROM reference_reviews WHERE candidate_id=? ORDER BY rowid DESC LIMIT 1',
                                   (candidates[-1]['id'],)).fetchone()
            if not decode_json(candidates[-1]['properties'])['technical_valid']:
                result.update(state='awaiting_reference',blocked_reason='technical_reference_failed')
            elif review and review['decision']=='rejected':
                result.update(state='awaiting_reference',blocked_reason='reference_rejected')
        try:
            result['bindings']=self.production_bindings(request_id);result['state']='reference_verified'
            if 'blocked_reason' in result:result['pending_candidate_problem']=result.pop('blocked_reason')
            result['production_allowed']=False  # consolidated plan + Phase 3 capability are still required
        except ContractError:pass
        return result
