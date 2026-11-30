"""Phase 1.3 behavioral contracts; retain all fixtures in ignored runtime/."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from stock_video_studio.configuration import ContractError, decode_json, encode_json, load_config
from stock_video_studio.catalogs import Catalog, compatible, validate_library, load_keyword_seed
from stock_video_studio.keywords import KeywordLibrary
from stock_video_studio.workspace import Workspace, WorkspaceError


def term(id='cybersecurity', canonical='cybersecurity'):
    return {'id': id, 'canonical': canonical, 'meaning_th': 'ความปลอดภัยไซเบอร์',
            'use_when': ['ภาพสื่อการปกป้องข้อมูล'], 'avoid_when': ['ไม่ใช้กับภาพทั่วไป'],
            'evidence_required': ['ตรวจภาพจากวิดีโอจริง'], 'synonyms': [], 'examples': []}


def definition(id='abstract', kind='style'):
    return {'schema_version':1,'kind':kind,'id':id,'version':'v001','status':'approved',
            'engines':['eevee'],'techniques':['keyframes'],'dependencies':[],
            'parameters': {'speed':{'type':'number','description':'Motion speed'}},
            'provenance':'synthetic fixture only','tests':['fixture test record'],
            'artifact':{'path':'assets/fixture.txt','sha256':'a'*64}}


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.root = ROOT / 'runtime/catalog-tests' / uuid.uuid4().hex
        self.root.mkdir(parents=True)
        for name in ('README.md', 'AGENTS.md', '.python-version'):
            (self.root / name).write_bytes((ROOT / name).read_bytes())
        self.ws = Workspace(self.root)
        for name in ('config/defaults.json','catalog/catalog-v001.json','catalog/keywords/seed-v001.json'):
            self.ws.create_bytes(name,(ROOT/name).read_bytes())
        self.catalog = Catalog.load(self.ws)
        self.library = KeywordLibrary(self.ws,self.catalog)

    def source(self, id='user-input'):
        return self.library.preserve_source(id,b'cybersecurity, cyber security',label='user fixture',
                                            dimension='categories',scope_id='cybersecurity')

    def review(self, id='draft', terms=None, dimension='categories', scope_id='cybersecurity'):
        self.source(id+'-source')
        draft = self.library.create_draft(id,dimension=dimension,scope_id=scope_id,
                    source_ids=[id+'-source'],terms=terms or [term()],changes_th='จัดคำเพื่อให้ตรวจ')
        return self.library.advance(draft,status='review_required')

    def approve(self, ref, selected=None, version='v001'):
        return self.library.approve(ref,pack_version=version,selected_ids=selected or ['cybersecurity'],
                    reviewer='test human fixture',confirmed_digest=self.library.review_digest(ref))

    def test_config_precedence_and_provenance(self):
        self.ws.create_bytes('config/settings.json',encode_json({'timezone':'UTC'}))
        self.ws.create_bytes('config/local.json',encode_json({'executables':{'blender':'C:/Apps/Blender/blender.exe'}}))
        result=load_config(self.ws,settings='config/settings.json',local='config/local.json',
                           overrides={'timezone':'Asia/Bangkok'})
        self.assertEqual(result.values['timezone'],'Asia/Bangkok')
        self.assertEqual(result.values['executables']['blender'],'C:/Apps/Blender/blender.exe')
        self.assertEqual(len(result.sources),4)
        self.assertEqual(load_config(self.ws).values['executables'],{})

    def test_unknown_secret_override_and_invalid_values_rejected_without_echo(self):
        for patch in [{'api_key':'sensitive-value'},{'render':{'workers':True}},
                      {'render':{'workers':2}},{'render':{'engine':'cycles'}},
                      {'render':{'aspect':'9:16'}},{'render':{'simulation':True}},
                      {'executables':{'unknown':'secret'}},{'timezone':'Unknown'}]:
            with self.subTest(patch=patch),self.assertRaises(ContractError) as error:
                load_config(self.ws,overrides=patch)
            self.assertNotIn('sensitive-value',str(error.exception))

    def test_missing_explicit_file_never_falls_back(self):
        with self.assertRaises(FileNotFoundError):
            load_config(self.ws,local='config/missing.json')

    def test_json_rejects_duplicate_keys_nonfinite_and_bad_encoding(self):
        for raw in [b'{"x":1,"x":2}',b'{"x":NaN}',b'not json',b'\xff']:
            with self.subTest(raw=raw),self.assertRaises(ContractError):
                decode_json(raw)

    def test_add_category_without_code_change(self):
        value=decode_json(self.ws.read_bytes('catalog/catalog-v001.json'))
        value['version']='v002'
        value['dimensions']['categories'].append({'id':'new-topic','label':'New topic','status':'draft'})
        self.ws.create_bytes('catalog/catalog-v002.json',encode_json(value))
        catalog=Catalog.load(self.ws,'catalog/catalog-v002.json')
        self.assertEqual(catalog.get('categories','new-topic')['status'],'draft')
        with self.assertRaises(ContractError):
            catalog.get('categories','new-topic',approved=True)
        with self.assertRaises(ContractError):
            self.catalog.get('categories','new-topic')

    def test_invalid_catalog_ids_duplicates_unknown_and_parent(self):
        original=decode_json(self.ws.read_bytes('catalog/catalog-v001.json'))
        cases=[]
        value=deepcopy(original);value['dimensions']['categories'].append(value['dimensions']['categories'][0]);cases.append(value)
        value=deepcopy(original);value['dimensions']['categories'][0]['id']='../bad';cases.append(value)
        value=deepcopy(original);value['extra']=1;cases.append(value)
        value=deepcopy(original);value['dimensions']['subcategories']=[{'id':'sub','label':'Sub','status':'draft','parent_id':'missing'}];cases.append(value)
        for value in cases:
            with self.assertRaises(ContractError):Catalog(value)
        with self.assertRaises(ContractError):self.catalog.get('unknown','anything')

    def test_seeds_all_categories_are_unapproved_and_not_master(self):
        seed=load_keyword_seed(self.ws,self.catalog)
        self.assertEqual(set(seed['categories']),
                         {entry['id'] for entry in self.catalog.entries('categories')})
        self.assertEqual(seed['status'],'draft')
        self.assertEqual(self.library.candidates([]),[])
        with self.assertRaises(FileNotFoundError):
            self.library.approved_pack('categories','cybersecurity','v001')

    def test_library_parameters_and_engine_dependency_compatibility(self):
        style=definition()
        self.assertTrue(compatible([style],self.catalog,engine='eevee',techniques=['keyframes']))
        for engine,technique in [('cycles','keyframes'),('eevee','geometry-nodes')]:
            with self.assertRaises(ContractError):compatible([style],self.catalog,engine=engine,techniques=[technique])
        draft=deepcopy(style);draft['status']='draft'
        with self.assertRaises(ContractError):compatible([draft],self.catalog,engine='eevee',techniques=[])
        wrong=deepcopy(style);wrong['parameters']['speed']['type']='executable'
        with self.assertRaises(ContractError):validate_library(wrong,self.catalog)

    def test_dependency_conflicts_missing_versions_and_cycles(self):
        style=definition();asset=definition('material','asset')
        style['dependencies']=[{'kind':'asset','id':'material','version':'v001'}]
        with self.assertRaises(ContractError):compatible([style],self.catalog,engine='eevee',techniques=[])
        self.assertTrue(compatible([style,asset],self.catalog,engine='eevee',techniques=[]))
        asset2=deepcopy(asset);asset2['version']='v002'
        with self.assertRaises(ContractError):compatible([style,asset,asset2],self.catalog,engine='eevee',techniques=[])
        asset['dependencies']=[{'kind':'style','id':'abstract','version':'v001'}]
        with self.assertRaises(ContractError):compatible([style,asset],self.catalog,engine='eevee',techniques=[])

    def test_original_source_preserved_and_cannot_be_replaced(self):
        ref=self.source();source=self.library.source('user-input')
        self.assertEqual(self.ws.read_bytes(ref.replace('source.json','original.txt')),b'cybersecurity, cyber security')
        with self.assertRaises(ContractError):self.source()
        self.assertEqual(self.library.source('user-input'),source)

    def test_incomplete_term_can_be_drafted_but_not_reviewed_then_corrected(self):
        self.source()
        incomplete=term();incomplete['meaning_th']='';incomplete['evidence_required']=[]
        draft=self.library.create_draft('incomplete',dimension='categories',scope_id='cybersecurity',
                source_ids=['user-input'],terms=[incomplete],changes_th='ร่างยังไม่ครบ')
        with self.assertRaises(ContractError):self.library.advance(draft,status='review_required')
        revised=self.library.advance(draft,status='normalized_draft',terms=[term()],changes_th='เพิ่มข้อมูล')
        self.assertEqual(self.library._draft(revised)['revision'],'v002')
        review=self.library.advance(revised,status='review_required')
        self.assertEqual(self.library._draft(review)['status'],'review_required')
        self.assertEqual(self.library._draft(draft)['terms'][0]['meaning_th'],'')

    def test_review_partial_approval_excludes_other_terms(self):
        review=self.review(terms=[term(),term('network-security','network security')])
        pack=self.approve(review)
        loaded=self.library.approved_pack('categories','cybersecurity','v001')
        self.assertEqual([t['id'] for t in loaded['terms']],['cybersecurity'])
        self.assertEqual(len(self.library._draft(review)['terms']),2)
        with self.assertRaises(FileExistsError):self.approve(review)
        self.assertEqual(pack,'catalog/keywords/categories/cybersecurity/v001.json')

    def test_approval_requires_exact_digest_reviewer_and_selection(self):
        review=self.review()
        for selected,reviewer,hash in [(['cybersecurity'],'human','wrong'),(['missing'],'human',self.library.review_digest(review)),(['cybersecurity'],'',self.library.review_digest(review))]:
            with self.assertRaises(ContractError):
                self.library.approve(review,pack_version='v001',selected_ids=selected,
                                     reviewer=reviewer,confirmed_digest=hash)
        self.assertFalse((self.root/'catalog/keywords/categories').exists())

    def test_approval_from_normalized_draft_is_rejected(self):
        self.source()
        draft=self.library.create_draft('draft',dimension='categories',scope_id='cybersecurity',source_ids=['user-input'],terms=[term()],changes_th='ร่าง')
        with self.assertRaises(ContractError):self.approve(draft)

    def test_return_edit_rereview_preserves_all_versions(self):
        review=self.review()
        returned=self.library.advance(review,status='returned_for_revision',reviewer='human',reason='แก้ข้อความ')
        amended=self.library.advance(returned,status='normalized_draft',terms=[term()],changes_th='แก้แล้ว')
        final=self.library.advance(amended,status='review_required')
        self.approve(final)
        self.assertEqual(self.library._draft(review)['status'],'review_required')
        self.assertEqual(self.library._draft(returned)['review']['reason'],'แก้ข้อความ')

    def test_pack_version_does_not_modify_old_pack(self):
        review=self.review();old_path=self.approve(review);before=self.ws.read_bytes(old_path)
        new_path=self.approve(review,version='v002')
        self.assertNotEqual(old_path,new_path)
        self.assertEqual(self.ws.read_bytes(old_path),before)
        with self.assertRaises(ContractError):self.library.approved_pack('categories','cybersecurity','latest')

    def test_category_motion_composition_deduplicates_and_retains_provenance(self):
        self.approve(self.review())
        motion=self.review('motion',terms=[term('digital-security','digital security')],dimension='motions',scope_id='tunnel-loop')
        # Different words remain distinct unless an explicitly reviewed synonym joins them.
        self.approve(motion,selected=['digital-security'])
        refs=[{'dimension':'categories','scope_id':'cybersecurity','version':'v001'},
              {'dimension':'motions','scope_id':'tunnel-loop','version':'v001'}]
        self.assertEqual(len(self.library.candidates(refs)),2)
        second=self.review('wave',terms=[term()],dimension='motions',scope_id='wave-loop')
        self.approve(second)
        refs[1]['scope_id']='wave-loop'
        result=self.library.candidates(refs)
        self.assertEqual(len(result),1)
        self.assertEqual(len(result[0]['provenance']),2)
        self.assertTrue(result[0]['requires_video_review'])

    def test_term_alias_duplicates_and_unsafe_ids_rejected(self):
        self.source()
        duplicate=term('another','CYBERSECURITY')
        for terms in [[term(),duplicate],[term('../bad')]]:
            with self.assertRaises(ContractError):
                self.library.create_draft('draft',dimension='categories',scope_id='cybersecurity',
                    source_ids=['user-input'],terms=terms,changes_th='ตรวจคำ')

    def test_changed_source_or_pack_blocks_loading(self):
        review=self.review();pack=self.approve(review)
        # Simulate unauthorized external editing to prove hash/evidence mismatch detection.
        p=self.root/pack;value=json.loads(p.read_text(encoding='utf-8'));value['terms'][0]['canonical']='tampered'
        p.write_text(json.dumps(value),encoding='utf-8')
        with self.assertRaises(ContractError):self.library.approved_pack('categories','cybersecurity','v001')
        original=self.root/'catalog/keywords/sources/draft-source/original.txt'
        original.write_bytes(b'externally changed')
        with self.assertRaises(ContractError):self.library.source('draft-source')

    def test_library_artifact_paths_and_unknown_techniques_rejected(self):
        for path in ['../outside.blend','C:/outside.blend','assets/CON.blend']:
            value=definition();value['artifact']['path']=path
            with self.assertRaises(WorkspaceError):validate_library(value,self.catalog)
        value=definition();value['techniques']=['unknown-technique']
        with self.assertRaises(ContractError):validate_library(value,self.catalog)
        value=definition();value['artifact']['sha256']='not-a-hash'
        with self.assertRaises(ContractError):validate_library(value,self.catalog)

    def test_modified_parent_draft_blocks_review(self):
        review=self.review()
        parent=self.root/'catalog/keywords/drafts/draft/v001.json'
        value=json.loads(parent.read_text(encoding='utf-8'));value['changes_th']='เปลี่ยนภายหลัง'
        parent.write_text(json.dumps(value),encoding='utf-8')
        with self.assertRaises(ContractError):self.approve(review)

    def test_seed_cannot_be_marked_approved(self):
        value=load_keyword_seed(self.ws,self.catalog);value['status']='approved'
        self.ws.create_bytes('catalog/keywords/bad-seed.json',encode_json(value))
        with self.assertRaises(ContractError):
            load_keyword_seed(self.ws,self.catalog,'catalog/keywords/bad-seed.json')

    def test_duplicate_and_unknown_pack_refs_rejected(self):
        self.approve(self.review())
        ref={'dimension':'categories','scope_id':'cybersecurity','version':'v001'}
        with self.assertRaises(ContractError):self.library.candidates([ref,ref])
        with self.assertRaises(ContractError):self.library.approved_pack('categories','unknown','v001')

    def test_workspace_guard_still_applies_to_config_reads(self):
        with self.assertRaises(WorkspaceError):load_config(self.ws,local='../outside.json')


if __name__=='__main__':unittest.main()
