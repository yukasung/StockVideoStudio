"""Pure model/impact fixtures; no production files, state engine or database."""
from dataclasses import FrozenInstanceError, replace
from fractions import Fraction
from pathlib import Path, PurePosixPath
import sys
import unittest
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from stock_video_studio.configuration import ContractError, decode_json, encode_json
from stock_video_studio.catalogs import Catalog
from stock_video_studio.projects import Project, Revision, Shot, Presentation, Output, ProjectSnapshot
from stock_video_studio.impact import compare_snapshots

U=lambda:str(uuid4())
H=lambda n: str(n)*64


def fixture():
    project=Project.new('blue-tunnel','cybersecurity',created_at='2026-11-30T18:00:00+00:00',
                        style_ids=('abstract',),technique_ids=('keyframes',),motion_ids=('tunnel-loop',))
    revision=Revision(U(),project.id,1,None,H(1),H(2),H(3),H(4))
    shot=Shot(U(),revision.id,'loop',300,30,1,H(5))
    landscape=Presentation(U(),shot.id,'16:9','landscape-camera',H(6),H(7),3840,2160)
    portrait=Presentation(U(),shot.id,'9:16','portrait-camera',H(6),H(7),2160,3840)
    outputs=(Output(U(),landscape.id,3840,2160,'h264',H(8)),
             Output(U(),landscape.id,1920,1080,'h264',H(8)),
             Output(U(),portrait.id,1080,1920,'h264',H(8)))
    return ProjectSnapshot(project,revision,(shot,),(landscape,portrait),outputs)


def next_revision(before,**changes):
    revision=replace(before.revision,id=U(),number=before.revision.number+1,
                     parent_id=before.revision.id,**changes)
    return replace(before,revision=revision,
                   shots=tuple(replace(s,revision_id=revision.id) for s in before.shots))


class ModelTests(unittest.TestCase):
    def setUp(self):self.model=fixture()

    def test_month_uses_timezone_and_path_ignores_category(self):
        project=self.model.project
        self.assertEqual(project.creation_month,'202612')
        self.assertEqual(project.relative_dir,replace(project,category_id='finance',collection_ids=(U(),)).relative_dir)
        self.assertNotIn('cybersecurity',project.relative_dir)
        utc=Project.new('utc-job','cybersecurity',created_at=project.created_at,timezone='UTC')
        self.assertEqual(utc.creation_month,'202611')

    def test_variant_has_new_identity_and_exact_source_pair(self):
        source=self.model
        variant=Project.new('variant','cybersecurity',created_at=source.project.created_at,
                            source_project_id=source.project.id,source_revision_id=source.revision.id)
        self.assertNotEqual(source.project.id,variant.id)
        with self.assertRaises(ContractError):replace(variant,source_project_id=variant.id)
        with self.assertRaises(ContractError):replace(variant,source_revision_id=None)

    def test_model_is_immutable_and_roundtrips_json(self):
        with self.assertRaises(FrozenInstanceError):self.model.project.slug='changed'
        payload=decode_json(encode_json(self.model.to_dict()))
        restored=ProjectSnapshot.from_dict(payload)
        self.assertEqual(restored,self.model)
        payload['project']['style_ids'].append('another')
        self.assertEqual(restored.project.style_ids,('abstract',))

    def test_unknown_fields_and_wrong_schema_rejected(self):
        for kind in ('schema','extra','nested'):
            value=self.model.to_dict()
            if kind=='schema':value['schema_version']=True
            elif kind=='extra':value['extra']='unknown'
            else:value['project']['unknown']='bad'
            with self.assertRaises(ContractError):ProjectSnapshot.from_dict(value)

    def test_invalid_identity_timestamp_slug_hash_and_timing(self):
        for change in [{'id':'../bad'},{'slug':'../bad'},{'slug':'has space'},
                       {'creation_month':'202699'},{'created_at':'2026-01-01'},
                       {'created_at':'2026-01-01T00:00:00+07:00'}]:
            with self.subTest(change=change),self.assertRaises(ContractError):replace(self.model.project,**change)
        for change in [{'fps_num':0},{'fps_den':True},{'frame_count':-1},{'clip_kind':'unknown'},
                       {'scene_scope_sha256':'bad'}]:
            with self.assertRaises(ContractError):replace(self.model.shots[0],**change)

    def test_exact_fractional_duration_and_clip_kind(self):
        shot=replace(self.model.shots[0],fps_num=30000,fps_den=1001,clip_kind='start_end')
        self.assertEqual(shot.duration,Fraction(1001,100))
        self.assertEqual(self.model.shots[0].duration,10)

    def test_referential_integrity_and_duplicate_ids(self):
        cases=[{'revision':replace(self.model.revision,project_id=U())},
               {'shots':(replace(self.model.shots[0],revision_id=U()),)},
               {'presentations':(replace(self.model.presentations[0],shot_id=U()),)},
               {'outputs':(replace(self.model.outputs[0],presentation_id=U()),)},
               {'outputs':(*self.model.outputs,self.model.outputs[0])},
               {'shots':()}]
        for change in cases:
            with self.assertRaises(ContractError):replace(self.model,**change)

    def test_aspect_dimensions_and_duplicate_profiles(self):
        output=self.model.outputs[0]
        with self.assertRaises(ContractError):replace(self.model,outputs=(replace(output,width=1000),*self.model.outputs[1:]))
        with self.assertRaises(ContractError):replace(self.model,outputs=(*self.model.outputs,replace(output,id=U())))
        with self.assertRaises(ContractError):replace(output,container='../../bad')
        with self.assertRaises(ContractError):replace(self.model.presentations[0],aspect='unknown')

    def test_hd_4k_share_exports_folder_and_filename_is_not_title(self):
        paths=[self.model.output_path(o.id) for o in self.model.outputs]
        self.assertEqual(len(paths),len(set(paths)))
        self.assertEqual({str(PurePosixPath(p).parent) for p in paths},{self.model.project.relative_dir+'/exports'})
        updated=next_revision(self.model,metadata_sha256=H(9))
        # A revision changes the filename revision; title itself never participates.
        self.assertTrue(all('blue-tunnel' in p for p in paths))
        with self.assertRaises(ContractError):self.model.output_path(U())
        mov=replace(self.model.outputs[0],container='mov',codec='prores')
        snapshot=replace(self.model,outputs=(mov,*self.model.outputs[1:]))
        self.assertTrue(snapshot.output_path(mov.id).endswith('.mov'))

    def test_output_cannot_claim_resolution_above_native_render(self):
        output=replace(self.model.outputs[0],width=7680,height=4320)
        with self.assertRaises(ContractError):replace(self.model,outputs=(output,*self.model.outputs[1:]))

    def test_initial_gate_blocks_future_aspects_but_schema_can_represent_them(self):
        with self.assertRaises(ContractError):self.model.validate_initial_capabilities()
        initial=replace(self.model,presentations=(self.model.presentations[0],),outputs=self.model.outputs[:2])
        initial.validate_initial_capabilities()

    def test_catalog_references_are_checked_without_approving_drafts(self):
        catalog=Catalog(decode_json((ROOT/'catalog/catalog-v001.json').read_bytes()))
        self.model.validate_catalog(catalog)
        bad=replace(self.model,project=replace(self.model.project,category_id='unknown'))
        with self.assertRaises(ContractError):bad.validate_catalog(catalog)


class ImpactTests(unittest.TestCase):
    def setUp(self):self.before=fixture()

    def test_no_changes_preserves_everything(self):
        report=compare_snapshots(self.before,self.before)
        self.assertEqual(report.reasons,())
        self.assertEqual(set(report.preserved_outputs),{o.id for o in self.before.outputs})
        self.assertEqual(report.preview_approvals,())

    def test_shared_animation_invalidates_all_presentations(self):
        after=next_revision(self.before,shared_sha256=H(9),scene_sha256=H(9))
        report=compare_snapshots(self.before,after)
        self.assertEqual(set(report.frame_presentations),{p.id for p in after.presentations})
        self.assertEqual(set(report.encode_outputs),{o.id for o in after.outputs})
        self.assertEqual(set(report.metadata_approvals),{p.id for p in after.presentations})

    def test_camera_only_preserves_other_aspect_with_verified_scopes(self):
        after=next_revision(self.before,scene_sha256=H(9),scope_evidence_sha256=H(9))
        portrait=replace(after.presentations[1],camera_sha256=H(9))
        after=replace(after,presentations=(after.presentations[0],portrait))
        report=compare_snapshots(self.before,after,scopes_verified=True)
        self.assertEqual(report.frame_presentations,(portrait.id,))
        self.assertEqual(report.preview_approvals,(portrait.id,))
        self.assertEqual(set(report.preserved_outputs),{o.id for o in self.before.outputs[:2]})

    def test_global_scene_change_without_proof_is_conservative(self):
        after=next_revision(self.before,scene_sha256=H(9))
        for flag in (False,True):
            report=compare_snapshots(self.before,after,scopes_verified=flag)
            self.assertEqual(set(report.frame_presentations),{p.id for p in after.presentations})
            self.assertIn('unverified_scene_change',report.reasons)

    def test_metadata_only_never_rerenders_or_invalidates_preview(self):
        after=next_revision(self.before,metadata_sha256=H(9))
        report=compare_snapshots(self.before,after)
        self.assertEqual(report.frame_presentations,())
        self.assertEqual(report.encode_outputs,())
        self.assertEqual(report.preview_approvals,())
        self.assertEqual(report.render_budget_approvals,())
        self.assertEqual(set(report.metadata_approvals),{p.id for p in after.presentations})
        self.assertEqual(set(report.package_outputs),{o.id for o in after.outputs})

    def test_reclassification_changes_metadata_not_path_or_render(self):
        after=next_revision(self.before)
        after=replace(after,project=replace(after.project,category_id='finance'))
        report=compare_snapshots(self.before,after)
        self.assertEqual(after.project.relative_dir,self.before.project.relative_dir)
        self.assertEqual(report.frame_presentations,())
        self.assertEqual(len(report.metadata_presentations),2)

    def test_codec_change_reencodes_one_output_but_retains_text_and_frames(self):
        after=next_revision(self.before)
        changed=replace(after.outputs[0],codec='prores',container='mov',profile_sha256=H(9))
        after=replace(after,outputs=(changed,*after.outputs[1:]))
        report=compare_snapshots(self.before,after)
        self.assertEqual(report.frame_presentations,())
        self.assertEqual(report.encode_outputs,(changed.id,))
        self.assertEqual(report.technical_metadata_outputs,(changed.id,))
        self.assertEqual(report.metadata_approvals,())
        self.assertEqual(report.package_outputs,(changed.id,))

    def test_timing_change_impacts_its_shot(self):
        after=next_revision(self.before)
        after=replace(after,shots=(replace(after.shots[0],frame_count=600),))
        report=compare_snapshots(self.before,after)
        self.assertEqual(set(report.frame_presentations),{p.id for p in after.presentations})

    def test_added_presentation_rechecks_common_metadata(self):
        before=replace(self.before,presentations=(self.before.presentations[0],),outputs=self.before.outputs[:2])
        after=next_revision(self.before)
        report=compare_snapshots(before,after)
        self.assertEqual(report.frame_presentations,(after.presentations[1].id,))
        self.assertEqual(set(report.metadata_approvals),{p.id for p in after.presentations})

    def test_removed_presentation_reports_old_artifacts_for_invalidation(self):
        after=next_revision(self.before)
        after=replace(after,presentations=(after.presentations[0],),outputs=after.outputs[:2])
        report=compare_snapshots(self.before,after)
        self.assertIn(self.before.presentations[1].id,report.preview_approvals)
        self.assertIn(self.before.outputs[2].id,report.package_outputs)

    def test_aspect_metadata_change_does_not_touch_frames_or_other_aspect(self):
        after=next_revision(self.before)
        portrait=replace(after.presentations[1],metadata_sha256=H(9))
        after=replace(after,presentations=(after.presentations[0],portrait))
        report=compare_snapshots(self.before,after)
        self.assertEqual(report.frame_presentations,())
        self.assertEqual(report.encode_outputs,())
        self.assertEqual(report.metadata_approvals,(portrait.id,))
        self.assertEqual(report.package_outputs,(after.outputs[2].id,))

    def test_motion_selection_changes_are_conservatively_shared(self):
        after=next_revision(self.before)
        after=replace(after,project=replace(after.project,motion_ids=('wave-loop',)))
        report=compare_snapshots(self.before,after)
        self.assertEqual(set(report.frame_presentations),{p.id for p in after.presentations})

    def test_multiple_shots_contract_only_invalidates_changed_shot(self):
        before=self.before
        second=replace(before.shots[0],id=U(),clip_kind='start_end')
        presentation=replace(before.presentations[0],id=U(),shot_id=second.id)
        output=replace(before.outputs[0],id=U(),presentation_id=presentation.id)
        before=replace(before,shots=(*before.shots,second),
                       presentations=(*before.presentations,presentation),outputs=(*before.outputs,output))
        with self.assertRaises(ContractError):before.validate_initial_capabilities()
        after=next_revision(before)
        after=replace(after,shots=(after.shots[0],replace(after.shots[1],frame_count=600)))
        report=compare_snapshots(before,after)
        self.assertEqual(report.frame_presentations,(presentation.id,))
        self.assertEqual(report.encode_outputs,(output.id,))
        self.assertEqual(len(report.preserved_outputs),3)

    def test_changed_snapshot_requires_new_adjacent_revision(self):
        with self.assertRaises(ContractError):
            compare_snapshots(self.before,replace(self.before,project=replace(self.before.project,category_id='finance')))
        after=next_revision(self.before)
        with self.assertRaises(ContractError):compare_snapshots(self.before,replace(after,project=replace(after.project,slug='renamed')))
        with self.assertRaises(ContractError):compare_snapshots(self.before,replace(after,revision=replace(after.revision,parent_id=U())))


if __name__=='__main__':unittest.main()
