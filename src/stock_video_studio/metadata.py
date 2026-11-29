"""Grounded English metadata, exact human decisions and local-only preparation."""
from datetime import date, datetime, timedelta, timezone
from fractions import Fraction
import os
import re
from uuid import uuid4

from .blender import binding, verify
from .configuration import decode_json, digest, encode_json, fields, require, text
from .keywords import KeywordLibrary, word_key
from .previews import Previews
from .renders import Renders
from .workflow import Workflow

CONTRACT='phase-6-metadata-v001'
FLAGS=('whole_video_reviewed','titles_description_accurate','keyword_relevance_order','job_terms_reviewed','facts_verified','interpretations_accepted','rights_ai_reviewed')
SOURCES={
 'video':'https://helpx.adobe.com/stock/contributor/submit-your-content/submit-videos/technical-requirements-for-video-submissions.html',
 'metadata':'https://helpx.adobe.com/stock/contributor/content-policies-guidelines/metadata/tips-effective-titles-keywords.html',
 'csv':'https://helpx.adobe.com/stock/contributor/manage-your-portfolio/csv-requirements-content.html',
 'ai':'https://helpx.adobe.com/stock/contributor/submit-your-content/submit-generative-ai-content/generative-ai-content-guidelines.html',
 'upload':'https://helpx.adobe.com/stock/contributor/submit-your-content/submit-videos/submit-videos.html'}


def english(value):
    text(value);require(value.isascii() and not any(ord(c)<32 for c in value),'Use single-line English text.')


def thai(value):text(value);require(bool(re.search('[\u0e00-\u0e7f]',value)),'Thai explanation required.')


class Metadata:
    def __init__(self,repo):
        self.repo=repo;self.ws=repo.workspace;self.flow=Workflow(repo);self.files=Previews(repo)

    def deliveries(self,render_id,hd_id):
        renders=Renders(self.repo);native=renders.approved(render_id)[0];hd=renders.approved(hd_id)[0]
        r=self.flow.job(render_id);c=self.flow.job(hd_id)
        self.flow._result_valid(r);self.flow._result_valid(c)
        require(r['stage']=='render' and c['stage']=='convert' and r['project_id']==c['project_id'] and
                render_id in decode_json(c['specification'])['dependencies'],'Select the approved native and its HD derivative.')
        require(hd['validation']['original']=={k:native['video'][k] for k in ('path','sha256','bytes')},'HD source differs from native.')
        model=self.repo.snapshot(r['project_id']);require(len(model.presentations)==1,'MVP common text requires one explicit presentation; additional aspects need an intersection review.')
        return r,model,{'native':native,'hd':hd}

    def _validate(self,value,model,deliveries):
        fields(value,('schema_version','titles','title_choice','description','keywords','selected','claims','rights','ai_usage','inspection','user_edits'))
        require(type(value['schema_version']) is int and value['schema_version']==1,'Unsupported metadata schema.')
        fields(value['titles'],('visual','conceptual'));require(isinstance(value['title_choice'],str) and value['title_choice'] in value['titles'],'Choose a title.')
        for title in value['titles'].values():fields(title,('text','reason_th'));english(title['text']);thai(title['reason_th'])
        english(value['description']);require(1<=len(re.split(r'(?<=[.!?])\s+',value['description']))<=2,'Description needs 1–2 natural sentences.')
        require(isinstance(value['keywords'],list) and bool(value['keywords']),'Keywords required.')
        seen=set();ids=set();library=KeywordLibrary(self.ws,self.repo.catalog);packs=[]
        for term in value['keywords']:
            fields(term,('id','text','pool','reason_th','evidence','claim','pack'),('production_evidence',))
            from .configuration import identifier, strings
            identifier(term['id']);english(term['text']);thai(term['reason_th']);strings(term['evidence'],nonempty=True)
            require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 '\-]*",term['text']) is not None,'Invalid keyword spelling.')
            key=word_key(term['text']);require(term['id'] not in ids and key not in seen,'Duplicate keyword ID/spelling.')
            ids.add(term['id']);seen.add(key);require(term['pool'] in ('primary','supplementary') and term['claim'] in ('visible','concept','technique'),'Invalid keyword role.')
            if term['claim']=='technique':
                proof=term.get('production_evidence');require(isinstance(proof,list) and bool(proof),'Technique requires hash-bound production evidence, not a label.')
                for item in proof:verify(self.ws,item)
                native_spec=decode_json(self.flow.job(deliveries['native']['job_id'])['specification'])
                scene=native_spec['inputs']['scene']
                require(any(all(item[k]==scene[k] for k in ('path','sha256')) for item in proof),'Technique evidence must include the actual approved native Scene.')
            if term['pack'] is not None:
                fields(term['pack'],('dimension','scope_id','version'))
                ref=term['pack'];scope={'categories':[model.project.category_id],'subcategories':[model.project.subcategory_id],
                    'styles':model.project.style_ids,'techniques':model.project.technique_ids,'motions':model.project.motion_ids}
                require(ref['scope_id'] in scope.get(ref['dimension'],()),'Keyword pack outside project classification.')
                pack=library.approved_pack(ref['dimension'],ref['scope_id'],ref['version'])
                require(any(word_key(t['canonical'])==key for t in pack['terms']),'Keyword not in selected approved Master.')
                path=f"catalog/keywords/{ref['dimension']}/{ref['scope_id']}/{ref['version']}.json"
                packs.append(binding(self.ws,path))
        require(isinstance(value['selected'],list) and bool(value['selected']) and all(isinstance(key,str) for key in value['selected']) and len(set(value['selected']))==len(value['selected']) and set(value['selected'])<=ids,'Explicit unique ordered export selection required.')
        references=[]
        for term in value['keywords']:
            if term['pack'] is not None and term['pack'] not in references:references.append(term['pack'])
        candidates=library.candidates(references)
        selected=[t for key in value['selected'] for t in value['keywords'] if t['id']==key]
        for candidate in candidates:
            require(sum(word_key(t['text']) in candidate['aliases'] for t in selected)<=1,'Duplicate synonyms in selected keywords.')
        fields(value['inspection'],('whole_video','stills','technical','gaps'))
        require(all(value['inspection'][k] is True for k in ('whole_video','stills','technical')) and value['inspection']['gaps']==[],
                'Whole-video/still/technical inspection gaps must be resolved by the reviewer.')
        fields(value['rights'],('resolved','no_brands_people_ip','evidence'))
        require(value['rights']['resolved'] is True and value['rights']['no_brands_people_ip'] is True,'Unresolved rights or MVP imagery issue.')
        require(isinstance(value['rights']['evidence'],list) and bool(value['rights']['evidence']),'Rights evidence required.')
        for item in value['rights']['evidence']:verify(self.ws,item)
        require(isinstance(value['ai_usage'],list),'Record AI use separately from platform disclosure.')
        request=self.repo.db.execute('SELECT request_id FROM projects WHERE id=?',(model.project.id,)).fetchone()[0]
        concept=self.repo.db.execute('SELECT id,payload FROM concepts WHERE request_id=? ORDER BY revision DESC LIMIT 1',(request,)).fetchone()
        known_ai=decode_json(concept['payload'])['ai_assisted']
        for candidate in self.repo.db.execute('SELECT provenance FROM reference_candidates WHERE concept_id=?',(concept['id'],)).fetchall():known_ai=known_ai or decode_json(candidate['provenance'])['ai_generated']
        require(not known_ai or bool(value['ai_usage']),'Do not omit AI use already recorded in intake history.')
        for item in value['ai_usage']:
            fields(item,('stage','tool','usage','evidence'));text(item['stage']);text(item['tool']);text(item['usage']);verify(self.ws,item['evidence'])
        require(isinstance(value['claims'],list) and isinstance(value['user_edits'],str),'Invalid claims/edit history.')
        for claim in value['claims']:
            fields(claim,('text','kind','evidence','reason_th'));english(claim['text']);thai(claim['reason_th'])
            require(claim['kind'] in ('fact','interpretation') and isinstance(claim['evidence'],list) and bool(claim['evidence']),'Facts/interpretations require evidence.')
            for item in claim['evidence']:verify(self.ws,item)
        combined=' '.join([t['text'] for t in value['titles'].values()]+[value['description']]+[t['text'] for t in selected]).casefold()
        require(re.search(r'\b(?:4k|uhd|1080p|2160p|\d+\s?fps|\d{3,4}x\d{3,4})\b',combined) is None,'Keep resolution/FPS in per-file technical metadata for shared HD/native text.')
        if 'seamless' in combined:
            require(all(d['clip_kind']=='loop' for d in deliveries.values()),'Seamless claim requires final loop review evidence.')
        return list({item['path']:item for item in packs}.values())

    def request(self,render_id,hd_id,value,*,source_job=None):
        value=decode_json(encode_json(value));r,model,deliveries=self.deliveries(render_id,hd_id)
        packs=self._validate(value,model,deliveries)
        if source_job:
            source=self.flow.job(source_job);row=self.files._latest(source,'metadata-bundle');require(row is not None,'Source metadata absent.');self.flow._artifact(row['id'],source)
            require(self.flow.job(source_job)['project_id']==r['project_id'] or model.project.source_project_id==self.flow.job(source_job)['project_id'],'Metadata source must be this project or recorded variant parent.')
        return self.flow.enqueue(r['project_id'],stage='metadata',scope_id=r['scope_id'],inputs={'video':{k:deliveries['native']['video'][k] for k in ('path','sha256')}},
            dependencies=[render_id,hd_id],parameters={'metadata_contract':CONTRACT,'value':value,'packs':packs,'render_job':render_id,'hd_job':hd_id,'source_job':source_job},versions={'metadata':CONTRACT})

    def _job(self,job_id):
        job=self.flow.job(job_id);spec=decode_json(job['specification']);params=spec['parameters']
        require(job['stage']=='metadata' and params.get('metadata_contract')==CONTRACT,'Not a Phase 6 metadata job.')
        self.flow._ready(job);_,model,deliveries=self.deliveries(params['render_job'],params['hd_job'])
        for pack in params['packs']:verify(self.ws,pack)
        require(self._validate(params['value'],model,deliveries)==params['packs'],'Metadata dependencies changed.')
        return job,spec,model,deliveries

    def build(self,job_id):
        job,spec,model,deliveries=self._job(job_id)
        if job['status']=='succeeded':self.flow._result_valid(job);return self.packet(job_id)
        require(job['status'] in ('queued','waiting_input'),'Resume explicitly before a new metadata attempt.')
        claim=self.flow.claim('metadata-service',process_identity='metadata-'+uuid4().hex,job_id=job_id);require(claim is not None,'Single worker or prerequisites block metadata.')
        try:
            with self.ws._writer():
                prefix=model.project.relative_dir+'/metadata/drafts/'+uuid4().hex
                bundle=self.files._json(job,prefix+'/metadata.json',{'contract':CONTRACT,'job_id':job_id,'value':spec['parameters']['value'],
                    'deliveries':{k:{'video':d['video'],'technical':d['validation']['media'],'review_binding':d['binding']} for k,d in deliveries.items()},
                    'packs':spec['parameters']['packs'],'scope':self.flow._scope_signature(model,'metadata',job['scope_id'])},'metadata-bundle','metadata')
                report=self.files._json(job,prefix+'/validation.json',{'contract':CONTRACT,'bundle':bundle,'technical':True,'visual':'review_required'},'validation-report','metadata-check')
                self.flow.record_checks(job_id,claim['claim_token'],technical_pass=True,visual='review_required',report_artifact=report['artifact_id'],outputs={'metadata':bundle['artifact_id']})
                with self.repo.transaction():self.flow._stop(job,'waiting_input','Human review of actual video and exact English text/order required.')
            return self.packet(job_id)
        except BaseException:
            current=self.flow.job(job_id)
            if current['status']=='running' and current['claim_token']==claim['claim_token']:self.flow.fail(job_id,claim['claim_token'],reason='Metadata attempt retained for review.')
            raise

    def packet(self,job_id):
        job,spec,model,deliveries=self._job(job_id);row=self.files._latest(job,'metadata-bundle');require(row is not None,'Build metadata draft first.')
        self.flow._artifact(row['id'],job);bundle=decode_json(self.ws.read_bytes(row['path']))
        require(bundle['value']==spec['parameters']['value'] and encode_json(bundle['scope'])==encode_json(self.flow._scope_signature(model,'metadata',job['scope_id'])),'Metadata scope/content stale.')
        require(bundle['deliveries']=={k:{'video':d['video'],'technical':d['validation']['media'],'review_binding':d['binding']} for k,d in deliveries.items()},'Final-video bindings changed.')
        value=bundle['value'];terms={t['id']:t for t in value['keywords']};selected=[terms[key] for key in value['selected']]
        report=self.repo.db.execute('SELECT * FROM workflow_checks WHERE job_id=? ORDER BY id DESC LIMIT 1',(job_id,)).fetchone()
        require(report is not None and report['technical_pass']==1 and decode_json(report['outputs'])=={'metadata':row['id']},'Metadata validation missing/mismatched.');evidence=self.flow._artifact(report['report_artifact'],job)
        validation=decode_json(self.ws.read_bytes(evidence['path']));require(validation['contract']==CONTRACT and validation['bundle']['artifact_id']==row['id'] and validation['bundle']['sha256']==binding(self.ws,row['path'])['sha256'],'Metadata report differs from current package.')
        return {'job_id':job_id,'bundle_artifact':row['id'],'bundle':bundle,'binding':digest(encode_json({'bundle':binding(self.ws,row['path']),'scope':bundle['scope']})),
                'title':value['titles'][value['title_choice']]['text'],'description':value['description'],'keywords':[t['text'] for t in selected],
                'top10':[{'text':t['text'],'reason_th':t['reason_th']} for t in selected[:10]],'comma_keywords':', '.join(t['text'] for t in selected),
                'report_artifact':report['report_artifact'],'source_changes':self.changes(spec['parameters']['source_job'],value)}

    def changes(self,source_job,value):
        if not source_job:return None
        row=self.files._latest(self.flow.job(source_job),'metadata-bundle');require(row is not None,'Source metadata absent.')
        self.flow._artifact(row['id'],self.flow.job(source_job));before=decode_json(self.ws.read_bytes(row['path']))['value']
        return {'changed_fields':[key for key in value if value[key]!=before[key]],'previous_user_edits':before['user_edits'],'derived_text_requires_review':True}

    def review(self,job_id,*,actor,decision,reason,confirmed_binding,checklist):
        text(actor);text(reason);fields(checklist,FLAGS);require(decision in ('approved','rejected') and all(type(v) is bool for v in checklist.values()),'Explicit human metadata decision required.')
        with self.ws._writer():
            packet=self.packet(job_id);job=self.flow.job(job_id)
            require(job['status'] in ('waiting_input','failed','interrupted','succeeded') and confirmed_binding==packet['binding'],'Stale/active metadata review.')
            if decision=='approved':require(all(checklist.values()),'Unresolved metadata/rights/interpretation findings.')
            review=self.files._json(job,self.repo.snapshot(job['project_id']).project.relative_dir+'/metadata/reviews/'+uuid4().hex+'.json',
                {'job_id':job_id,'binding':confirmed_binding,'actor':actor,'decision':decision,'reason':reason,'checklist':checklist},'metadata-human-review','metadata-review')
        if decision=='approved':self.complete(job_id)
        return {'job_id':job_id,'decision':decision,'review':review}

    def _text_approval(self,job_id,depth=0):
        require(depth<64,'Refresh human text approval after a long technical lineage.')
        job=self.flow.job(job_id);bundle_row=self.files._latest(job,'metadata-bundle');review_row=self.files._latest(job,'metadata-human-review')
        require(bundle_row is not None and review_row is not None and self.files._latest(job,'metadata-hold') is None,'No usable historical text approval.')
        self.flow._artifact(bundle_row['id'],job);self.flow._artifact(review_row['id'],job)
        bundle=decode_json(self.ws.read_bytes(bundle_row['path']));receipt=decode_json(self.ws.read_bytes(review_row['path']))
        expected=digest(encode_json({'bundle':binding(self.ws,bundle_row['path']),'scope':bundle['scope']}))
        require(receipt['job_id']==job_id and receipt['binding']==expected and receipt['decision']=='approved','Historical English approval rejected/stale.')
        if 'inherited_from' in receipt:
            prior,_=self._text_approval(receipt['inherited_from'],depth+1)
            require(prior['value']==bundle['value'] and prior['scope']==bundle['scope'],'Historical text/scope changed.')
        return bundle,receipt

    def approved(self,job_id):
        packet=self.packet(job_id);job=self.flow.job(job_id);require(job['status'] not in ('cancelled','invalidated'),'Metadata cancelled/invalidated.')
        require(self.files._latest(job,'metadata-hold') is None,'Known factual/rights issue blocks export; create a corrected draft.')
        row=self.files._latest(job,'metadata-human-review');require(row is not None,'Metadata human review missing.')
        self.flow._artifact(row['id'],job);value=decode_json(self.ws.read_bytes(row['path']))
        require(value['job_id']==job_id and value['binding']==packet['binding'] and value['decision']=='approved','Metadata rejected/stale.')
        if 'inherited_from' in value:
            prior,prior_review=self._text_approval(value['inherited_from'])
            require(prior['value']==packet['bundle']['value'] and prior['scope']==packet['bundle']['scope'],'Inherited text/scope changed.')
        return packet,value

    def complete(self,job_id):
        packet,review=self.approved(job_id);job=self.flow.job(job_id)
        if job['status']=='succeeded':return 'succeeded'
        self.flow.resume(job_id,actor=review['actor']);claim=self.flow.claim('metadata-review',process_identity='metadata-review-'+uuid4().hex,job_id=job_id)
        require(claim is not None,'Metadata completion blocked.')
        try:
            packet,_=self.approved(job_id)
            self.flow.record_checks(job_id,claim['claim_token'],technical_pass=True,visual='pass',report_artifact=packet['report_artifact'],outputs={'metadata':packet['bundle_artifact']})
            self.flow.finish(job_id,claim['claim_token'])
        except BaseException:self.flow.fail(job_id,claim['claim_token'],reason='Metadata completion retained.');raise
        return 'succeeded'

    def rebind(self,source_job,render_id,hd_id,*,actor,reason):
        text(actor);text(reason);previous,_=self._text_approval(source_job)
        old=self.flow.job(source_job);old_spec=decode_json(old['specification'])
        r,model,deliveries=self.deliveries(render_id,hd_id)
        require(old['project_id']==r['project_id'] and encode_json(previous['scope'])==encode_json(self.flow._scope_signature(model,'metadata',r['scope_id'])),'Only technical-output changes may inherit text approval.')
        before=decode_json(self.flow.job(old_spec['parameters']['render_job'])['specification'])['inputs']['scene']
        require(before==decode_json(r['specification'])['inputs']['scene'],'Scene content changed; fresh metadata review required.')
        job_id=self.request(render_id,hd_id,previous['value'],source_job=source_job);packet=self.build(job_id);job=self.flow.job(job_id)
        with self.ws._writer():self.files._json(job,model.project.relative_dir+'/metadata/reviews/'+uuid4().hex+'.json',
            {'job_id':job_id,'binding':packet['binding'],'actor':actor,'decision':'approved','reason':reason,
             'inherited_from':source_job,'scope':'Unchanged English approval; current outputs independently reviewed.'},'metadata-human-review','metadata-review')
        self.complete(job_id);return job_id

    def preference_proposal(self,job_id,*,dimension,scope_id,rule_th,reason_th):
        thai(rule_th);thai(reason_th);packet,_=self.approved(job_id);job=self.flow.job(job_id);model=self.repo.snapshot(job['project_id'])
        require((dimension=='categories' and scope_id==model.project.category_id) or (dimension=='styles' and scope_id in model.project.style_ids),'Reusable preference requires an explicit category/style scope; job-only edits stay in the draft.')
        with self.ws._writer():return self.files._json(job,model.project.relative_dir+'/metadata/preferences/'+uuid4().hex+'.json',
            {'dimension':dimension,'scope_id':scope_id,'rule_th':rule_th,'generalization_reason_th':reason_th,'source_job':job_id,'source_binding':packet['binding'],'approved':False},'metadata-preference-proposal','metadata-preference-proposal')

    def preference_approve(self,artifact_id,*,actor,reason,confirmed_binding):
        text(actor);text(reason);intent=self.repo._intent(artifact_id)
        require(intent['kind']=='metadata-preference-proposal' and self.repo.artifact_status(artifact_id)=='registered_verified','Unknown preference proposal.')
        proposal=decode_json(self.ws.read_bytes(intent['path']));packet,_=self.approved(proposal['source_job'])
        require(proposal['source_binding']==packet['binding'] and binding(self.ws,intent['path'])['sha256']==confirmed_binding,'Confirm exact reviewed reusable rule.')
        job=self.flow.job(proposal['source_job'])
        with self.ws._writer():return self.files._json(job,intent['path'].rsplit('/',1)[0]+'/approved-'+uuid4().hex+'.json',
            {'proposal':binding(self.ws,intent['path']),'value':proposal,'actor':actor,'reason':reason,'approved':True},'metadata-preference-approved','metadata-preference-approved')

    def preferences(self,project_id):
        model=self.repo.snapshot(project_id);items=[]
        for row in self.repo.db.execute("SELECT i.id,i.path FROM artifacts a JOIN artifact_intents i ON i.id=a.id WHERE i.kind='metadata-preference-approved' ORDER BY a.rowid").fetchall():
            require(self.repo.artifact_status(row['id'])=='registered_verified','Reusable preference record changed.')
            record=decode_json(self.ws.read_bytes(row['path']));verify(self.ws,record['proposal'])
            require(decode_json(self.ws.read_bytes(record['proposal']['path']))==record['value'] and record['approved'] is True,'Reusable preference differs from approved proposal.')
            value=record['value']
            if (value['dimension']=='categories' and value['scope_id']==model.project.category_id) or (value['dimension']=='styles' and value['scope_id'] in model.project.style_ids):items.append(record)
        return {'preferences':items,'automatic_edits':False,'requires_per_video_review':True}

    def hold(self,job_id,*,actor,reason):
        text(actor);text(reason);job,spec,model,deliveries=self._job(job_id)
        with self.ws._writer():return self.files._json(job,model.project.relative_dir+'/metadata/holds/'+uuid4().hex+'.json',
            {'job_id':job_id,'actor':actor,'reason':reason,'export_blocked':True},'metadata-hold','metadata-hold')

    def impacts(self,pack_path):
        text(pack_path);result=[]
        for row in self.repo.db.execute("SELECT id,specification,project_id FROM workflow_jobs WHERE stage='metadata'").fetchall():
            spec=decode_json(row['specification'])
            if any(p['path']==pack_path for p in spec['parameters'].get('packs',[])):result.append({'job_id':row['id'],'project_id':row['project_id'],'action':'review per project; preserve approved text and original pack version'})
        return {'affected':result,'automatic_changes':False,'rerender':False}

    def overview(self,job_id):
        packet,_=self.approved(job_id);job=self.flow.job(job_id);model=self.repo.snapshot(job['project_id'])
        lines=['# Stock video metadata','',packet['title'],'',packet['description'],'','Keywords: '+packet['comma_keywords'],'',
            'Category: '+model.project.category_id,'Subcategory: '+str(model.project.subcategory_id),'Motion types: '+', '.join(model.project.motion_ids),
            'Styles: '+', '.join(model.project.style_ids),'Techniques: '+', '.join(model.project.technique_ids),
            'Clip kind: '+model.shots[0].clip_kind,'Loop status: final encoded human review recorded; no automatic seamless certification.',
            'AI usage: '+str(packet['bundle']['value']['ai_usage']),
            'Platform notes: generic approved text; disclosure/eligibility and local preparation are recorded separately under submissions/.','','## Files']
        for kind,item in packet['bundle']['deliveries'].items():lines.extend(['',kind+': '+item['video']['path'],'',str(item['technical'])])
        raw=('\n'.join(lines)+'\n').encode();path=model.project.relative_dir+'/metadata.md'
        with self.ws._writer():
            latest=self.repo.db.execute("SELECT a.id,i.path FROM artifacts a JOIN artifact_intents i ON a.id=i.id WHERE i.kind='metadata-overview' AND i.path LIKE ? ORDER BY a.rowid DESC LIMIT 1",(model.project.relative_dir+'/%',)).fetchone()
            actual=binding(self.ws,path)['sha256'] if self.ws.path(path).exists() else None
            if latest:
                require(self.repo.artifact_status(latest['id'])=='registered_verified','Overview journal changed.')
                record=decode_json(self.ws.read_bytes(latest['path']))
                require(actual in (record['sha256'],record['previous_sha256']),'Overview edited externally; preserve/import edits.')
                if actual!=record['sha256']:
                    pending=record['body_utf8'].encode();require(digest(pending)==record['sha256'],'Overview intent invalid.')
                    temp=path+'.'+uuid4().hex+'.tmp';self.ws._create(temp,pending);os.replace(self.ws.path(temp),self.ws.path(path));actual=record['sha256']
            else:require(actual is None,'Existing overview is not system-owned; preserve/import edits.')
            if actual==digest(raw):return path
            self.files._json(job,model.project.relative_dir+'/metadata/overview-history/'+uuid4().hex+'.json',
                {'sha256':digest(raw),'previous_sha256':actual,'body_utf8':raw.decode(),'job_id':job_id},'metadata-overview','metadata-overview')
            if actual is None:self.ws._create(path,raw)
            else:
                temp=path+'.'+uuid4().hex+'.tmp';self.ws._create(temp,raw);os.replace(self.ws.path(temp),self.ws.path(path))
        return path

    def prepare(self,job_id,*,profile_path=None,disclosure=None):
        packet,_=self.approved(job_id);job=self.flow.job(job_id);self.flow._result_valid(job)
        platform=None
        if profile_path:platform=PlatformProfiles(self.ws).check(profile_path,packet,disclosure)
        if any(d['technical'].get('mode')=='fixtures' for d in packet['bundle']['deliveries'].values()):require(platform is None or platform['scope']=='fixtures','Fixtures cannot become platform-ready.')
        prefix=self.repo.snapshot(job['project_id']).project.relative_dir+'/submissions/'+uuid4().hex
        with self.ws._writer():
            result=self.files._json(job,prefix+'/preparation.json',{'metadata_job':job_id,'metadata_binding':packet['binding'],
                'status':'platform_prepared' if platform else 'generic_prepared','platform':platform,'disclosure':disclosure,
                'files':{k:d['video'] for k,d in packet['bundle']['deliveries'].items()},'uploads':False,'submission':'human_only','validation_mode':'fixtures' if any(d['technical'].get('mode')=='fixtures' for d in packet['bundle']['deliveries'].values()) else 'real-tools','mvp_accepted':False},'local-preparation','preparation')
        return result


def bangkok_today():return datetime.now(timezone(timedelta(hours=7))).date()


class PlatformProfiles:
    def __init__(self,ws,*,today=bangkok_today):self.ws=ws;self.today=today
    def _validate(self,value):
        fields(value,('id','version','scope','checked_on','expires_on','sources','reviewer','notes'))
        from .configuration import version
        require(value['id']=='adobe-stock' and value['scope'] in ('production','fixtures'),'Only Adobe Stock profile is enabled.');version(value['version']);text(value['reviewer']);text(value['notes'])
        require(value['sources']==SOURCES,'Official source set required.')
        text(value['checked_on']);text(value['expires_on'])
        try:checked=date.fromisoformat(value['checked_on']);expires=date.fromisoformat(value['expires_on'])
        except ValueError:require(False,'Invalid policy dates.')
        require(checked<=self.today()<=expires and 0<(expires-checked).days<=30,'Policy profile must be checked/current with at most 30-day review window.')
        return value
    def create(self,value):
        self._validate(value)
        path=f"runtime/intake/platform-profiles/adobe-stock/{value['version']}.json";self.ws.create_bytes(path,encode_json(value));return path
    def check(self,path,packet,disclosure):
        profile=self._validate(decode_json(self.ws.read_bytes(path)));require(path==f"runtime/intake/platform-profiles/adobe-stock/{profile['version']}.json",'Select a published platform profile.')
        require(profile['scope'] in ('production','fixtures') and profile['id']=='adobe-stock' and profile['sources']==SOURCES and date.fromisoformat(profile['checked_on'])<=self.today()<=date.fromisoformat(profile['expires_on']),'Missing/stale platform policy.')
        require(len(packet['title'])<=70 and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 '\-]*",packet['title']) is not None and 5<=len(packet['keywords'])<=49,'Adobe CSV title/keyword limits failed; never pad.')
        fields(disclosure,('classification','created_using_generative_ai','actor','reason','evidence'))
        require(disclosure['classification'] in ('generative-content','reference-only','no-generative-content') and type(disclosure['created_using_generative_ai']) is bool,'Resolve AI classification explicitly.')
        text(disclosure['actor']);text(disclosure['reason']);require(bool(disclosure['evidence']),'Policy interpretation evidence required.')
        for item in disclosure['evidence']:verify(self.ws,item)
        require(disclosure['classification']!='generative-content' or disclosure['created_using_generative_ai'] is True,'Generated content needs Adobe AI disclosure.')
        require(disclosure['classification']!='reference-only' or bool(packet['bundle']['value']['ai_usage']),'Reference-only claim needs recorded AI use.')
        if profile['scope']=='production':
            fps_allowed={Fraction(24),Fraction(25),Fraction(30),Fraction(50),Fraction(60),Fraction(24000,1001),Fraction(30000,1001),Fraction(60000,1001)}
            for item in packet['bundle']['deliveries'].values():
                props=item['technical'];require(props['mode']=='real-tools' and props['full_decode'] is True,'Actual media evidence required.')
                duration=Fraction(props['frames']*props['fps_den'],props['fps_num'])
                require(5<=duration<=60 and [props['width'],props['height']] in ([3840,2160],[1920,1080]) and Fraction(props['fps_num'],props['fps_den']) in fps_allowed and item['video']['bytes']<=3900000000,'Adobe video technical limits failed.')
        return {'id':'adobe-stock','scope':profile['scope'],'profile':binding(self.ws,path),'checked_on':profile['checked_on'],'expires_on':profile['expires_on'],'top10':packet['top10']}
