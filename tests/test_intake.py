"""Phase 2 capability-only fixtures; retained locally, never actual production."""
from copy import deepcopy
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import test_repository as fixtures
from stock_video_studio.backup import BackupService
from stock_video_studio.configuration import ContractError, decode_json, digest, encode_json
from stock_video_studio.intake import Intake, ANALYSIS_TEXT, ANALYSIS_FLAGS, provider_contract
from stock_video_studio.reference_image import inspect_png
from stock_video_studio.repository import Repository
from stock_video_studio.workflow import Workflow
from stock_video_studio.workspace import Workspace, WorkspaceError


def proposal(label='Synthetic tunnel',different=False):
    return {'schema_version':1,'summary':label,'seed':42,'category_id':'cybersecurity','subcategory_id':None,
            'style_ids':[],'technique_ids':[],'motion_ids':['tunnel-loop'],
            'visual':{'subject':'protective rings','composition':'centered vanishing point','palette':'blue cyan',
                      'motion':'forward circular travel','geometry':'modular rings','materials':'matte glowing edges',
                      'lighting':'restrained rim lights'} if not different else
                     {'subject':'revealed cube','composition':'side view floating pedestal','palette':'red gold',
                      'motion':'slow upward rotation','geometry':'single block','materials':'polished metal','lighting':'soft daylight'},
            'clip_kind':'loop','loop_strategy':'periodic shared phase','route':'template',
            'novelty_rationale':'Synthetic test descriptors; no legal originality claim.','ai_assisted':False}


def png(color=(10,20,30),channels=3,mode=0):
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    width,height=320,180;row=bytes(color)*width;previous=bytes(len(row));rows=[]
    for y in range(height):
        filtered=bytearray()
        for i,value in enumerate(row):
            a=row[i-channels] if i>=channels else 0;b=previous[i];c=previous[i-channels] if i>=channels else 0
            if mode==1:predict=a
            elif mode==2:predict=b
            elif mode==3:predict=(a+b)//2
            elif mode==4:
                p=a+b-c;pa=abs(p-a);pb=abs(p-b);pc=abs(p-c)
                predict=a if pa<=pb and pa<=pc else b if pb<=pc else c
            else:predict=0
            filtered.append((value-predict)&255)
        rows.append(bytes([mode])+filtered);previous=row
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2 if channels==3 else 6,0,0,0))
            +chunk(b'IDAT',zlib.compress(b''.join(rows)))+chunk(b'IEND',b''))


def provenance(confirmed=True):
    return {'source_kind':'manual','creator':'synthetic fixture','source_locator':'test_intake.py synthetic RGB data',
            'rights_status':'confirmed' if confirmed else 'unresolved','rights_evidence':'Synthetic test-only pixels; not a production license.',
            'ai_generated':False,'provider':'none','model':'none','generation_id':'synthetic'}


def analysis(**overrides):
    return {**{key:'Synthetic review evidence: '+key for key in ANALYSIS_TEXT},
            **{key:True for key in ANALYSIS_FLAGS},**overrides}


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.base=fixtures.RepositoryTests(methodName='runTest');self.base.setUp();self.addCleanup(self.base.doCleanups)
        self.repo=self.base.repo;self.ws=self.base.ws;self.root=self.base.root
        Workflow.install(self.repo,quiesced=True)
        self.migration=Intake.install(self.repo,quiesced=True);self.intake=Intake(self.repo)
        self.ws.create_bytes('prompts/reference-eevee-v001.txt',(ROOT/'prompts/reference-eevee-v001.txt').read_bytes())
        self.request=self.repo.create_request('Synthetic Phase 2 request')

    def propose(self,value=None,request=None,**kwargs):return self.intake.propose(request or self.request,value or proposal(),**kwargs)

    def candidate(self,concept=None,rights=True,raw=None):
        concept=concept or self.propose();prompt=self.intake.save_prompt(concept)
        path='assets/fixtures/'+uuid4().hex+'.png';self.ws.create_bytes(path,raw or png())
        candidate=self.intake.import_reference(prompt,path,provenance(rights))
        return concept,prompt,candidate,path

    def approve(self,candidate):
        self.intake.analyze(candidate,analysis())
        return self.intake.review_reference(candidate,actor='synthetic human',decision='approved',reason='test review',
                    confirmed_binding=self.intake.review_binding(candidate))

    def test_explicit_migration_backup_and_supported_schema(self):
        backup=BackupService(self.ws).verify(self.migration)
        self.assertEqual(backup['database']['schema_version'],2)
        with Repository(self.ws,read_only=True) as repo:
            self.assertEqual(repo.db.execute('PRAGMA user_version').fetchone()[0],3)
            Workflow(repo);Intake(repo)
        with self.assertRaises(ContractError):Intake.install(self.repo,quiesced=True)

    def test_migration_requires_quiescence_and_rolls_back(self):
        with Repository(self.ws,'runtime/other.sqlite3',create=True) as repo:
            Workflow.install(repo,quiesced=True)
            with self.assertRaises(ContractError):Intake.install(repo,quiesced=False)
            with patch('stock_video_studio.intake.INTAKE_SCHEMA',('CREATE TABLE synthetic_partial(id TEXT)', 'INVALID SQL')):
                with self.assertRaises(sqlite3.Error):Intake.install(repo,quiesced=True)
            self.assertEqual(repo.db.execute('PRAGMA user_version').fetchone()[0],2)
            self.assertIsNone(repo.db.execute("SELECT name FROM sqlite_master WHERE name='synthetic_partial'").fetchone())
            repo._validate_schema()

    def test_no_provider_saves_prompt_waits_and_reopens(self):
        concept=self.propose();prompt=self.intake.save_prompt(concept)
        with Repository(self.ws) as repo:
            state=Intake(repo).status(self.request)
            self.assertEqual(state['state'],'awaiting_reference');self.assertEqual(state['prompt_id'],prompt)
            self.assertFalse(state['production_allowed'])
        text=self.ws.read_bytes(state['prompt_path']).decode()
        self.assertIn('no collage',text);self.assertIn('16:9',text);self.assertIn('42',text)
        self.assertFalse((self.root/'projects').exists())
        with self.assertRaises(ContractError):self.intake.production_bindings(self.request)

    def test_exact_text_and_descriptor_reservations_block_seed_changes(self):
        self.propose();request=self.repo.create_request('second')
        value=proposal();value['seed']=999
        with self.assertRaises(ContractError):self.propose(value,request)
        value=proposal('Different wording')
        with self.assertRaises(ContractError):self.propose(value,request)
        value=proposal(different=True)
        with self.assertRaises(ContractError):self.propose(value,request)
        value['summary']='ＳＹＮＴＨＥＴＩＣ ＴＵＮＮＥＬ!!!'
        with self.assertRaises(ContractError):self.propose(value,request)
        self.assertEqual(self.repo.db.execute('SELECT COUNT(*) FROM concepts').fetchone()[0],1)

    def test_likely_similarity_needs_bound_human_decision(self):
        self.propose();request=self.repo.create_request('similar')
        value=proposal('Related concept');value['visual']['subject']='different protective shell'
        concept=self.propose(value,request)
        self.assertEqual(self.intake.status(request)['state'],'awaiting_concept_review')
        with self.assertRaises(ContractError):self.intake.save_prompt(concept)
        with self.assertRaises(ContractError):self.intake.decide_concept(concept,actor='human',decision='proceed',reason='review',confirmed_binding='0'*64)
        self.intake.decide_concept(concept,actor='human',decision='proceed',reason='composition differences reviewed',
                                   confirmed_binding=self.intake.concept_binding(concept))
        self.intake.save_prompt(concept)

    def test_distinct_concept_proceeds_and_catalog_is_validated(self):
        self.propose();request=self.repo.create_request('distinct');self.propose(proposal('Reveal',True),request)
        self.assertEqual(self.intake.status(request)['state'],'concept_ready')
        bad=proposal('Unknown category',True);bad['category_id']='missing'
        with self.assertRaises(ContractError):self.propose(bad)

    def test_corrupt_nonpng_and_wrong_aspect_never_approved(self):
        concept=self.propose()
        for raw in (b'not an image',b'\xff\xd8JPEG input',png()[:-10]):
            _,_,candidate,path=self.candidate(concept,raw=raw)
            self.assertFalse(decode_json(self.intake._candidate(candidate)['properties'])['technical_valid'])
            self.intake.analyze(candidate,analysis())
            with self.assertRaises(ContractError):self.intake.review_reference(candidate,actor='human',decision='approved',reason='cannot waive',confirmed_binding=self.intake.review_binding(candidate))
            self.assertEqual(self.ws.read_bytes(path),raw)
        with self.assertRaises(ContractError):self.intake.production_bindings(self.request)

    def test_visual_and_rights_failures_block_confirmation(self):
        concept,_,candidate,_=self.candidate(rights=False)
        with self.assertRaises(ContractError):self.approve(candidate)
        _,_,candidate,_=self.candidate(concept)
        for flag in ANALYSIS_FLAGS:
            self.intake.analyze(candidate,analysis(**{flag:False}))
            with self.assertRaises(ContractError):self.intake.review_reference(candidate,actor='human',decision='approved',reason='unresolved',confirmed_binding=self.intake.review_binding(candidate))
        with self.assertRaises(ContractError):self.intake.production_bindings(self.request)

    def test_confirmation_bound_to_analysis_image_and_current_concept(self):
        concept,_,candidate,path=self.candidate();self.intake.analyze(candidate,analysis())
        old=self.intake.review_binding(candidate);self.intake.analyze(candidate,analysis(camera='updated camera'))
        with self.assertRaises(ContractError):self.intake.review_reference(candidate,actor='human',decision='approved',reason='stale',confirmed_binding=old)
        self.approve(candidate);self.assertEqual(self.intake.status(self.request)['state'],'reference_verified')
        self.intake.analyze(candidate,analysis(eevee_feasible=False))
        with self.assertRaises(ContractError):self.intake.production_bindings(self.request)
        self.approve(candidate)
        self.propose(proposal('New concept',True))
        with self.assertRaises(ContractError):self.intake.production_bindings(self.request)
        with self.assertRaises(ContractError):self.intake.review_binding(candidate)

    def test_project_creation_rejects_foundation_only_fake_evidence(self):
        with self.assertRaises(ContractError):self.base.register()
        self.assertFalse((self.root/'projects').exists())
        self.assertEqual(self.repo.db.execute('SELECT COUNT(*) FROM projects').fetchone()[0],0)

    def test_verified_reference_handoff_requires_matching_plan_and_no_scene_created(self):
        _,_,candidate,_=self.candidate();self.approve(candidate)
        bindings=self.intake.production_bindings(self.request)
        ref=self.repo.record_approval(self.request,gate='reference',actor='test human',bindings=bindings)
        plan_path='runtime/intake/'+self.request+'/plans/plan.txt';self.ws.create_text(plan_path,'Synthetic approved plan')
        planbindings={**bindings,'plan':{'path':plan_path,'sha256':digest(b'Synthetic approved plan')}}
        plan=self.repo.record_approval(self.request,gate='plan',actor='test human',bindings=planbindings)
        self.repo.register_project(self.base.model,request_id=self.request,reference_approval=ref,plan_approval=plan)
        self.assertFalse((self.root/'projects').exists())
        flow=Workflow(self.repo)
        job=flow.enqueue(self.base.model.project.id,stage='scene',scope_id=self.base.model.revision.id,inputs=planbindings,versions={'fixture':'v1'})
        # Job exists as a request, with no executor or automatic claim.
        self.assertEqual(flow.job(job)['status'],'queued')
        self.intake.analyze(candidate,analysis(concept_match=False))
        with self.assertRaises(ContractError):flow._verify_inputs(flow.job(job))

    def test_external_source_copy_authorization_and_symlink_rejection(self):
        concept=self.propose();prompt=self.intake.save_prompt(concept)
        source=ROOT/'runtime/intake-external-tests'/uuid4().hex/'source.png';source.parent.mkdir(parents=True);source.write_bytes(png())
        with self.assertRaises(ContractError):self.intake.import_reference(prompt,source,provenance())
        before=source.read_bytes();candidate=self.intake.import_reference(prompt,source,provenance(),allow_external=True)
        self.assertEqual(source.read_bytes(),before)
        self.assertEqual(self.ws.read_bytes(self.intake._candidate(candidate)['path']),before)
        linked=self.root/'assets/linked.png';linked.parent.mkdir(exist_ok=True)
        try:linked.symlink_to(source)
        except (OSError,NotImplementedError) as error:self.skipTest('Symlink creation unavailable: '+str(error))
        with self.assertRaises((ContractError,WorkspaceError)):self.intake.import_reference(prompt,'assets/linked.png',provenance())
        with self.assertRaises(WorkspaceError):self.intake.import_reference(prompt,'../escape.png',provenance())

    def test_provider_contracts_do_not_execute_or_fallback(self):
        concept=self.propose()
        with patch('subprocess.run',side_effect=AssertionError('no provider execution')):
            for kind in ('none','manual','interactive','api','comfyui'):
                contract=provider_contract({'kind':kind,'name':'test','version':'v1','available':True})
                self.assertEqual(contract['count'],1)
                self.intake.save_prompt(concept,provider={k:contract[k] for k in ('kind','name','version','available')})
        self.assertEqual(self.intake.status(self.request)['state'],'awaiting_reference')
        with self.assertRaises(ContractError):provider_contract({'kind':'api','name':'test','version':'v1','available':True,'api_key':'secret'})

    def test_backup_restore_waiting_and_verified_state_survive(self):
        concept=self.propose();self.intake.save_prompt(concept)
        service=BackupService(self.ws);backup=service.create(quiesced=True)
        restored=service.restore(backup,destination='runtime/restores/phase2-waiting')
        with Repository(Workspace(self.root/restored),read_only=True) as repo:
            self.assertEqual(Intake(repo).status(self.request)['state'],'awaiting_reference')
        _,_,candidate,_=self.candidate(concept);self.approve(candidate)
        before=self.intake.production_bindings(self.request);backup=service.create(quiesced=True)
        restored=service.restore(backup,destination='runtime/restores/phase2-verified')
        with Repository(Workspace(self.root/restored),read_only=True) as repo:
            self.assertEqual(Intake(repo).production_bindings(self.request),before)
            self.assertEqual(repo.db.execute('SELECT COUNT(*) FROM intake_events').fetchone()[0],self.repo.db.execute('SELECT COUNT(*) FROM intake_events').fetchone()[0])

    def test_import_failure_preserves_files_and_retry_uses_unique_name(self):
        concept=self.propose();prompt=self.intake.save_prompt(concept);self.ws.create_bytes('assets/source.png',png())
        with patch.object(self.intake,'_event',side_effect=RuntimeError('interrupted before commit')):
            with self.assertRaises(RuntimeError):self.intake.import_reference(prompt,'assets/source.png',provenance())
        files=list((self.root/'runtime/intake'/self.request/'references').glob('*.png'));self.assertEqual(len(files),1)
        self.assertEqual(self.repo.db.execute('SELECT COUNT(*) FROM reference_candidates').fetchone()[0],0)
        self.intake.import_reference(prompt,'assets/source.png',provenance())
        self.assertEqual(len(list((self.root/'runtime/intake'/self.request/'references').glob('*.png'))),2)

    def test_variant_minor_reuse_requires_fresh_confirmation_major_blocks_reuse(self):
        original,_,candidate,_=self.candidate();self.approve(candidate)
        request=self.repo.create_request('minor variant');value=proposal('Blue variant');value['visual']['subject']='updated ring spacing'
        variant=self.propose(value,request,source_concept_id=original,changes=['ring spacing'])
        with self.assertRaises(ContractError):self.intake.save_prompt(variant)
        self.intake.decide_concept(variant,actor='human',decision='proceed',reason='variant changes confirmed',confirmed_binding=self.intake.concept_binding(variant))
        _,_,ref,_=self.candidate(variant)
        with self.assertRaises(ContractError):self.intake.production_bindings(request)
        self.approve(ref);self.intake.production_bindings(request)
        request2=self.repo.create_request('major variant');value=proposal('Major variant',True)
        major=self.propose(value,request2,source_concept_id=original,changes=['new composition'],major_composition=True)
        self.intake.decide_concept(major,actor='human',decision='proceed',reason='new reference required',confirmed_binding=self.intake.concept_binding(major))
        _,_,ref,_=self.candidate(major)
        self.assertFalse(decode_json(self.intake._candidate(ref)['properties'])['technical_valid'])

    def test_analysis_is_not_approval_and_selection_is_explicit(self):
        concept,_,first,_=self.candidate();self.intake.analyze(first,analysis())
        with self.assertRaises(ContractError):self.intake.production_bindings(self.request)
        self.approve(first);old=self.intake.production_bindings(self.request)
        _,_,second,_=self.candidate(concept,raw=png(color=(11,12,13)))
        self.assertEqual(self.intake.production_bindings(self.request),old)
        self.approve(second)
        self.assertNotEqual(self.intake.production_bindings(self.request)['reference'],old['reference'])
        self.assertEqual(self.repo.db.execute('SELECT COUNT(*) FROM reference_selections').fetchone()[0],1)
        self.assertEqual(self.repo.db.execute('SELECT COUNT(*) FROM reference_candidates').fetchone()[0],2)
        self.candidate(concept,raw=b'failed new candidate')
        state=self.intake.status(self.request)
        self.assertEqual(state['state'],'reference_verified')
        self.assertNotIn('blocked_reason',state)
        self.assertEqual(state['pending_candidate_problem'],'technical_reference_failed')

    def test_verified_input_mismatch_prevents_project_creation(self):
        _,_,candidate,_=self.candidate();self.approve(candidate)
        _,reference,plan,_=self.base.evidence(self.request)
        with self.assertRaises(ContractError):self.repo.register_project(self.base.model,request_id=self.request,
                                                                      reference_approval=reference,plan_approval=plan)
        self.assertFalse((self.root/'projects').exists())

    def test_rejection_without_analysis_and_rejection_after_selection_block_handoff(self):
        concept,_,candidate,_=self.candidate()
        self.intake.review_reference(candidate,actor='human',decision='rejected',reason='requires new reference',
                                     confirmed_binding=self.intake.review_binding(candidate))
        with self.assertRaises(ContractError):self.intake.production_bindings(self.request)
        self.approve(candidate)
        self.intake.review_reference(candidate,actor='human',decision='rejected',reason='later concern',
                                     confirmed_binding=self.intake.review_binding(candidate))
        with self.assertRaises(ContractError):self.intake.production_bindings(self.request)
        self.candidate(concept,raw=png(color=(11,21,31)))

    def test_changed_imported_image_and_recipe_are_not_reused(self):
        concept,_,candidate,_=self.candidate();self.approve(candidate)
        path=self.intake._candidate(candidate)['path'];(self.root/path).write_bytes(png(color=(99,99,99)))
        with self.assertRaises(ContractError):self.intake.production_bindings(self.request)
        prompt=self.intake.save_prompt(concept)
        provider=decode_json(self.repo.db.execute('SELECT provider FROM reference_prompts WHERE id=?',(prompt,)).fetchone()[0])
        (self.root/provider['recipe']['path']).write_bytes(b'changed')
        with self.assertRaises(ContractError):self.intake._prompt(prompt)

    def test_reservations_coordinate_independent_connections(self):
        from concurrent.futures import ThreadPoolExecutor
        requests=[self.repo.create_request('concurrent 1'),self.repo.create_request('concurrent 2')]
        def propose(request):
            try:
                with Repository(self.ws) as repo:return Intake(repo).propose(request,proposal())
            except (ContractError,WorkspaceError):return None
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(propose,requests))
        self.assertEqual(sum(result is not None for result in results),1)
        self.assertEqual(self.repo.db.execute('SELECT COUNT(*) FROM concepts').fetchone()[0],1)

    def test_png_wrong_aspect_apng_and_excess_decoded_data_rejected(self):
        def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
        raw=png()
        square=raw[:8]+chunk(b'IHDR',struct.pack('>IIBBBBB',320,320,8,2,0,0,0))+raw[33:]
        animated=raw[:33]+chunk(b'acTL',struct.pack('>II',1,0))+raw[33:]
        overflow=raw[:33]+chunk(b'IDAT',zlib.compress(b'\x00'*((320*3+1)*180+1)))+chunk(b'IEND',b'')
        for bad in (square,animated,overflow):
            with self.assertRaises(ContractError):inspect_png(bad)

    def test_decode_filters_normalized_pixels_and_bounded_invalid_input(self):
        expected=inspect_png(png())['pixel_sha256']
        for mode in range(5):self.assertEqual(inspect_png(png(mode=mode))['pixel_sha256'],expected)
        self.assertEqual(inspect_png(png(color=(10,20,30,255),channels=4))['pixel_sha256'],expected)
        raw=bytearray(png());raw[20]^=1
        for bad in (bytes(raw),png()+b'trailing',b'\x89PNG\r\n\x1a\n'):
            with self.assertRaises(ContractError):inspect_png(bad)
