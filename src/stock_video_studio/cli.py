"""Guarded foundation, scene and Preview operator CLI; no automatic submission."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import shutil
import sys

from .backup import BackupService
from .catalogs import Catalog, DIMENSIONS, load_keyword_seed
from .configuration import ContractError, load_config, require, fields
from .environment import inspect
from .git_policy import audit as audit_git
from .intake import Intake
from .blender import BlenderRunner, probe, binding
from .blender_mcp import readiness_report as mcp_readiness_report
from .templates import Templates
from .scenes import ScenePlans, SceneExecutor, readiness
from .metadata import Metadata, PlatformProfiles
from .batches import Batches, ExpansionLibrary
from .uploads import Uploads, ManualUploads
from .renders import Renders
from .delivery import DeliveryBackend, DeliveryProfiles
from .previews import Previews
from .preview_metrics import PreviewProfiles
from .preview_media import FFmpegInspector
from .configuration import decode_json
from .projects import uid
from .repository import Repository
from .workflow import Workflow
from .workspace import Workspace, WorkspaceError


class UsageError(ValueError):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally echoes user arguments, which may include accidental secrets.
        raise UsageError('Invalid command or arguments. Use --help.')


def parser():
    p=Parser(description=__doc__)
    p.add_argument('--workspace', help='Explicit StockVideoStudio workspace root.')
    p.add_argument('--database', default='runtime/studio.sqlite3', help='Workspace-relative database path.')
    sub=p.add_subparsers(dest='command', required=True, parser_class=Parser)
    doctor=sub.add_parser('doctor', help='Read-only environment/config/catalog capability check.')
    doctor.add_argument('--settings');doctor.add_argument('--local')
    config=sub.add_parser('config').add_subparsers(dest='action',required=True,parser_class=Parser)
    validate=config.add_parser('validate')
    validate.add_argument('--settings');validate.add_argument('--local')
    catalog=sub.add_parser('catalog').add_subparsers(dest='action',required=True,parser_class=Parser)
    listing=catalog.add_parser('list')
    listing.add_argument('--dimension',choices=DIMENSIONS)
    listing.add_argument('--catalog',default='catalog/catalog-v001.json')
    status=sub.add_parser('status');status.add_argument('--project')
    history=sub.add_parser('history');history.add_argument('--project');history.add_argument('--limit',type=int,default=20)
    init=sub.add_parser('init',help='Explicitly create an absent foundation database.')
    init.add_argument('--workflow',action='store_true')
    init.add_argument('--quiesced',action='store_true')
    migration=sub.add_parser('workflow').add_subparsers(dest='action',required=True,parser_class=Parser)
    migrate=migration.add_parser('migrate');migrate.add_argument('--quiesced',action='store_true')
    jobs=sub.add_parser('jobs').add_subparsers(dest='action',required=True,parser_class=Parser)
    show=jobs.add_parser('show');show.add_argument('job_id')
    for action in ('cancel','resume'):
        command=jobs.add_parser(action);command.add_argument('job_id');command.add_argument('--actor',required=True)
        if action=='cancel':command.add_argument('--reason',required=True)
    manifest=sub.add_parser('manifest').add_subparsers(dest='action',required=True,parser_class=Parser)
    for action in ('status','publish'):
        command=manifest.add_parser(action);command.add_argument('project_id')
    sub.add_parser('git-audit',help='Read-only tracking/exclusion policy audit.')
    backup=sub.add_parser('backup').add_subparsers(dest='action',required=True,parser_class=Parser)
    create=backup.add_parser('create');create.add_argument('--quiesced',action='store_true')
    create.add_argument('--source-only',action='store_true');create.add_argument('--id',dest='backup_id')
    verify=backup.add_parser('verify');verify.add_argument('snapshot')
    restore=backup.add_parser('restore');restore.add_argument('snapshot');restore.add_argument('--destination',required=True)
    intake=sub.add_parser('intake').add_subparsers(dest='action',required=True,parser_class=Parser)
    intake.add_parser('migrate').add_argument('--quiesced',action='store_true')
    request=sub.add_parser('request').add_subparsers(dest='action',required=True,parser_class=Parser)
    request.add_parser('create').add_argument('--label',required=True)
    request.add_parser('show').add_argument('request_id')
    history=request.add_parser('history');history.add_argument('request_id');history.add_argument('--limit',type=int,default=20)
    concept=sub.add_parser('concept').add_subparsers(dest='action',required=True,parser_class=Parser)
    proposal=concept.add_parser('propose');proposal.add_argument('request_id');proposal.add_argument('--file',required=True)
    proposal.add_argument('--source-concept');proposal.add_argument('--changes',nargs='+',default=[])
    proposal.add_argument('--major-composition',action='store_true')
    concept.add_parser('binding').add_argument('concept_id')
    review=concept.add_parser('review');review.add_argument('concept_id')
    review.add_argument('--decision',choices=('proceed','rejected'),required=True)
    for name in ('actor','reason','binding'):review.add_argument('--'+name,required=True)
    reference=sub.add_parser('reference').add_subparsers(dest='action',required=True,parser_class=Parser)
    prompt=reference.add_parser('prompt');prompt.add_argument('concept_id');prompt.add_argument('--provider')
    imported=reference.add_parser('import');imported.add_argument('prompt_id')
    imported.add_argument('--source',required=True);imported.add_argument('--provenance',required=True)
    imported.add_argument('--allow-external-source',action='store_true')
    analysis=reference.add_parser('analyze');analysis.add_argument('candidate_id');analysis.add_argument('--file',required=True)
    reference.add_parser('binding').add_argument('candidate_id')
    reference.add_parser('inspect').add_argument('candidate_id')
    review=reference.add_parser('review');review.add_argument('candidate_id')
    review.add_argument('--decision',choices=('approved','rejected'),required=True)
    for name in ('actor','reason','binding'):review.add_argument('--'+name,required=True)
    blender=sub.add_parser('blender').add_subparsers(dest='action',required=True,parser_class=Parser)
    ready=blender.add_parser('readiness');ready.add_argument('--executable');ready.add_argument('--request')
    blender.add_parser('mcp-readiness')
    blender.add_parser('mcp-inspect')
    blender.add_parser('mcp-scene-readiness')
    probe_parser=blender.add_parser('probe');probe_parser.add_argument('--executable')
    template=sub.add_parser('template').add_subparsers(dest='action',required=True,parser_class=Parser)
    imported=template.add_parser('import');imported.add_argument('--source-root',required=True);imported.add_argument('--inventory',required=True)
    imported.add_argument('--allow-external-source',action='store_true')
    inventory=template.add_parser('inventory');inventory.add_argument('intake');inventory.add_argument('--capability',required=True);inventory.add_argument('--executable')
    inspect_template=template.add_parser('inspect');inspect_template.add_argument('intake');inspect_template.add_argument('--definition',required=True)
    inspect_template.add_argument('--capability',required=True);inspect_template.add_argument('--executable')
    for action in ('binding','promote'):
        command=template.add_parser(action);command.add_argument('review');command.add_argument('--executable')
        if action=='promote':
            for name in ('actor','reason','binding'):command.add_argument('--'+name,required=True)
    plan=sub.add_parser('scene-plan').add_subparsers(dest='action',required=True,parser_class=Parser)
    proposed=plan.add_parser('propose');proposed.add_argument('request_id');proposed.add_argument('--file',required=True);proposed.add_argument('--executable')
    for action in ('binding','approve','allocate'):
        command=plan.add_parser(action);command.add_argument('plan');command.add_argument('--executable')
        if action=='approve':
            for name in ('actor','reason','binding'):command.add_argument('--'+name,required=True)
        if action=='allocate':command.add_argument('--approval',required=True);command.add_argument('--slug',required=True)
    scene=sub.add_parser('scene').add_subparsers(dest='action',required=True,parser_class=Parser)
    execute=scene.add_parser('build');execute.add_argument('job_id');execute.add_argument('--executable')
    preview=sub.add_parser('preview').add_subparsers(dest='action',required=True,parser_class=Parser)
    preview.add_parser('readiness')
    profiles=preview.add_parser('profile').add_subparsers(dest='profile_action',required=True,parser_class=Parser)
    proposal=profiles.add_parser('propose');proposal.add_argument('--file',required=True);proposal.add_argument('--cases',required=True)
    for action in ('binding','approve'):
        command=profiles.add_parser(action);command.add_argument('proposal')
        if action=='approve':
            for name in ('actor','reason','binding'):command.add_argument('--'+name,required=True)
    request=preview.add_parser('request');request.add_argument('project_id')
    for name in ('presentation','scene-job','profile'):request.add_argument('--'+name,required=True)
    request.add_argument('--round',default='v001')
    request.add_argument('--require-still-gate',action='store_true')
    for action in ('publish','inspect','status','review','complete'):
        command=preview.add_parser(action);command.add_argument('job_id')
        if action=='publish':command.add_argument('--manifest',required=True)
        if action=='review':command.add_argument('--file',required=True)
    render=sub.add_parser('render').add_subparsers(dest='action',required=True,parser_class=Parser)
    render.add_parser('readiness')
    profile=render.add_parser('profile-create');profile.add_argument('--file',required=True)
    select=render.add_parser('profile-select');select.add_argument('project_id');select.add_argument('--presentation',required=True);select.add_argument('--profile',required=True)
    sample=render.add_parser('sample-request');sample.add_argument('preview_job');sample.add_argument('--profile',required=True)
    request=render.add_parser('request');request.add_argument('sample_job');request.add_argument('--seconds',required=True,type=int);request.add_argument('--bytes',required=True,type=int,dest='bytes_limit')
    convert=render.add_parser('convert-request');convert.add_argument('render_job')
    for action in ('run','authorization','authorize','inspect','inventory','review','complete'):
        command=render.add_parser(action);command.add_argument('job_id')
        if action in ('authorize','review'):command.add_argument('--file',required=True)
    metadata=sub.add_parser('metadata').add_subparsers(dest='action',required=True,parser_class=Parser)
    request=metadata.add_parser('request');request.add_argument('render_job');request.add_argument('--hd-job',required=True);request.add_argument('--file',required=True);request.add_argument('--source-job')
    profile=metadata.add_parser('profile-create');profile.add_argument('--file',required=True)
    rebind=metadata.add_parser('rebind');rebind.add_argument('source_job');rebind.add_argument('--render-job',required=True);rebind.add_argument('--hd-job',required=True);rebind.add_argument('--actor',required=True);rebind.add_argument('--reason',required=True)
    prefs=metadata.add_parser('preferences');prefs.add_argument('project_id')
    proposal=metadata.add_parser('preference-propose');proposal.add_argument('job_id');proposal.add_argument('--file',required=True)
    approve=metadata.add_parser('preference-approve');approve.add_argument('artifact_id');approve.add_argument('--actor',required=True);approve.add_argument('--reason',required=True);approve.add_argument('--binding',required=True)
    impact=metadata.add_parser('impacts');impact.add_argument('pack_path')
    for action in ('build','inspect','review','complete','overview','prepare','hold'):
        command=metadata.add_parser(action);command.add_argument('job_id')
        if action=='review':command.add_argument('--file',required=True)
        if action=='prepare':command.add_argument('--profile');command.add_argument('--disclosure')
        if action=='hold':command.add_argument('--actor',required=True);command.add_argument('--reason',required=True)
    batch=sub.add_parser('batch').add_subparsers(dest='action',required=True,parser_class=Parser)
    create=batch.add_parser('create');create.add_argument('--file',required=True);create.add_argument('--label',required=True)
    for action in ('status','step','cancel','resume','retry','next','run-one'):
        command=batch.add_parser(action);command.add_argument('batch_id')
        if action in ('cancel','resume','retry'):command.add_argument('--index',required=True,type=int);command.add_argument('--actor',required=True)
        if action=='cancel':command.add_argument('--reason',required=True)
    library=sub.add_parser('expansion').add_subparsers(dest='action',required=True,parser_class=Parser)
    library.add_parser('readiness');propose=library.add_parser('propose');propose.add_argument('--file',required=True)
    approve=library.add_parser('approve');approve.add_argument('proposal');approve.add_argument('--scene-job',required=True);approve.add_argument('--preview-job',required=True);approve.add_argument('--actor',required=True);approve.add_argument('--reason',required=True);approve.add_argument('--binding',required=True)
    upload=sub.add_parser('upload').add_subparsers(dest='action',required=True,parser_class=Parser)
    upload.add_parser('readiness')
    package=upload.add_parser('prepare');package.add_argument('preparation_id');package.add_argument('--variant',choices=('native','hd'),required=True)
    for action in ('inspect','status','csv','record-status','legacy-status','legacy-reconcile'):
        command=upload.add_parser(action);command.add_argument('request_id')
        if action in ('record-status','legacy-reconcile'):command.add_argument('--file',required=True)
    return p


def _doctor(ws,settings=None,local=None):
    report=inspect(ws.root)
    try:
        config=load_config(ws,settings=settings,local=local)
        for name,value in config.values['executables'].items():
            candidate=Path(value).expanduser()
            if candidate.is_absolute():
                found=str(candidate) if candidate.is_file() else None
            else:
                found=shutil.which(value)
                if found is None:
                    try:
                        candidate=ws.path(value)
                        found=str(candidate) if candidate.is_file() else None
                    except WorkspaceError:
                        found=None
            report['tool_paths'][name]=found
        catalog=Catalog.load(ws)
        load_keyword_seed(ws,catalog)
        report['contracts_valid']=True
    except (ValueError,OSError):
        report['contracts_valid']=False
    report['workspace_writable']=os.access(ws.root,os.W_OK)
    report['foundation_ready']=(report['python_matches'] and report['sqlite_backup_available']
                                and report['contracts_valid'] and report['workspace_writable'])
    report['later_stage_missing']=[name for name in ('blender','ffmpeg','ffprobe') if not report['tool_paths'][name]]
    report['tool_check']='PATH/configured-file discovery only; versions/GPU/render not executed.'
    return report,0 if report['foundation_ready'] else 1


def dispatch(args):
    ws=Workspace(args.workspace) if args.workspace else Workspace.discover(Path(__file__).resolve())
    if args.command=='doctor':return _doctor(ws,args.settings,args.local)
    required=(ws.root/'.python-version').read_text(encoding='utf-8').strip()
    require(inspect(ws.root)['actual_python']==required,'Run the exact pinned Python interpreter.')
    if args.command=='config':
        result=load_config(ws,settings=args.settings,local=args.local)
        # Do not print machine-local values, arbitrary config payloads or credentials.
        return {'valid':True,'source_hashes':[{'path':path,'sha256':sha} for path,sha in result.sources],
                'python_version':result.values['python_version'],'render':result.values['render']},0
    if args.command=='catalog':
        catalog=Catalog.load(ws,args.catalog)
        dimensions=(args.dimension,) if args.dimension else DIMENSIONS
        # Public, validated entries; no arbitrary document forwarding.
        return {'catalog':args.catalog,'dimensions':{name:catalog.entries(name) for name in dimensions}},0
    if args.command=='git-audit':
        result=audit_git(ws)
        return result,0 if result['passed'] else 1
    if args.command=='backup':
        service=BackupService(ws)
        if args.action=='create':
            path=service.create(quiesced=args.quiesced,source_only=args.source_only,
                                database=args.database,backup_id=args.backup_id)
            return {'snapshot':path,'source_only':args.source_only},0
        if args.action=='verify':
            manifest=service.verify(args.snapshot)
            return {'verified':True,'id':manifest['id'],'files':len(manifest['files']),
                    'source_only':manifest['source_only'],'database':manifest['database']},0
        path=service.restore(args.snapshot,destination=args.destination)
        return {'destination':path,'review_required':True,'jobs_resumed':False},0
    if args.command in ('metadata','batch','expansion','upload'):
        load=lambda path:decode_json(ws.read_bytes(path))
        if args.command=='expansion':
            if args.action=='propose':return {'proposal':ExpansionLibrary(ws).propose(load(args.file))},0
            if not Repository.database_path(ws,args.database).is_file():
                require(args.action=='readiness','Expansion acceptance needs an existing repository.')
                return ExpansionLibrary(ws).readiness(),0
            with Repository(ws,args.database,read_only=True) as repo:
                library=ExpansionLibrary(ws,repo)
                if args.action=='readiness':return library.readiness(),0
                return {'accepted':library.approve(args.proposal,scene_job=args.scene_job,preview_job=args.preview_job,actor=args.actor,reason=args.reason,confirmed_binding=args.binding)},0
        if args.command=='metadata' and args.action=='profile-create':return {'profile':PlatformProfiles(ws).create(load(args.file))},0
        if args.command=='upload' and args.action=='readiness':
            return {'platform':'adobe-stock','mode':'manual-only','network_used':False,'automatic_upload':False,'sftp_required':False,'submission':'human_only'},0
        with Repository(ws,args.database,read_only=args.action in ('inspect','status','impacts','next','preferences','legacy-status')) as repo:
            if args.command=='metadata':
                service=Metadata(repo)
                if args.action=='preferences':return service.preferences(args.project_id),0
                if args.action=='preference-propose':
                    value=load(args.file);fields(value,('dimension','scope_id','rule_th','reason_th'))
                    return service.preference_proposal(args.job_id,**value),0
                if args.action=='preference-approve':return service.preference_approve(args.artifact_id,actor=args.actor,reason=args.reason,confirmed_binding=args.binding),0
                if args.action=='rebind':return {'job_id':service.rebind(args.source_job,args.render_job,args.hd_job,actor=args.actor,reason=args.reason)},0
                if args.action=='request':return {'job_id':service.request(args.render_job,args.hd_job,load(args.file),source_job=args.source_job)},0
                if args.action=='build':return service.build(args.job_id),0
                if args.action=='inspect':return service.packet(args.job_id),0
                if args.action=='impacts':return service.impacts(args.pack_path),0
                if args.action=='complete':return {'state':service.complete(args.job_id)},0
                if args.action=='overview':return {'overview':service.overview(args.job_id)},0
                if args.action=='hold':return service.hold(args.job_id,actor=args.actor,reason=args.reason),0
                if args.action=='prepare':return service.prepare(args.job_id,profile_path=args.profile,disclosure=load(args.disclosure) if args.disclosure else None),0
                value=load(args.file);fields(value,('actor','decision','reason','binding','checklist'))
                return service.review(args.job_id,actor=value['actor'],decision=value['decision'],reason=value['reason'],confirmed_binding=value['binding'],checklist=value['checklist']),0
            if args.command=='batch':
                service=Batches(repo)
                if args.action=='create':return {'batch_id':service.create(load(args.file),label=args.label)},0
                if args.action=='status':return service.status(args.batch_id),0
                if args.action=='step':return service.step(args.batch_id),0
                if args.action=='next':return service.eligible(args.batch_id),0
                if args.action=='run-one':
                    tools=load_config(ws).values['executables']
                    def delivery(job_id):return Renders(repo,DeliveryBackend(ws,blender=tools.get('blender','blender'),ffmpeg=tools.get('ffmpeg','ffmpeg'),ffprobe=tools.get('ffprobe','ffprobe'))).run(job_id)
                    return service.run_one(args.batch_id,{'sample':delivery,'render':delivery,'convert':delivery,'metadata':Metadata(repo).build,
                        'scene':lambda job_id:SceneExecutor(repo,BlenderRunner(ws,tools.get('blender','blender'))).execute(job_id)}),0
                if args.action=='cancel':return service.cancel(args.batch_id,args.index,actor=args.actor,reason=args.reason),0
                if args.action=='resume':return service.resume_member(args.batch_id,args.index,actor=args.actor),0
                return service.retry(args.batch_id,args.index,actor=args.actor),0
            if args.action=='legacy-status':return Uploads(repo).status(args.request_id),0
            if args.action=='legacy-reconcile':
                value=load(args.file);fields(value,('actor','reason','binding','outcome','evidence'))
                return Uploads(repo).reconcile(args.request_id,actor=value['actor'],reason=value['reason'],confirmed_binding=value['binding'],outcome=value['outcome'],evidence=value['evidence']),0
            service=ManualUploads(repo)
            if args.action=='prepare':return {'request_id':service.request(args.preparation_id,variant=args.variant),'mode':'manual-only'},0
            if args.action=='inspect':return service.packet(args.request_id),0
            if args.action=='status':return service.status(args.request_id),0
            if args.action=='csv':return service.csv(args.request_id),0
            value=load(args.file);fields(value,('actor','reason','binding','status','evidence'))
            return service.record(args.request_id,actor=value['actor'],reason=value['reason'],confirmed_binding=value['binding'],status=value['status'],evidence=value['evidence']),0
    if args.command=='render':
        load=lambda relative:decode_json(ws.read_bytes(relative))
        tools=load_config(ws).values['executables']
        if args.action=='readiness':
            def found(name):
                value=tools.get(name,name);candidate=Path(value).expanduser()
                return candidate.is_file() if candidate.is_absolute() else bool(shutil.which(value) or ws.path(value).is_file())
            return {'tools':{name:found(name) for name in ('blender','ffmpeg','ffprobe')},
                    'database_initialized':Repository.database_path(ws,args.database).is_file(),
                    'actual_outputs_accepted':False,'required':'Actual Scene, human-approved Preview, selected delivery profile, benchmark and explicit resource authorization.'},0
        if args.action=='profile-create':return {'profile':DeliveryProfiles(ws).create(load(args.file))},0
        with Repository(ws,args.database,read_only=args.action in ('authorization','inspect','inventory')) as repo:
            service=Renders(repo)
            if args.action=='profile-select':return {'revision':service.select_profile(args.project_id,args.presentation,args.profile)},0
            if args.action in ('sample-request','run'):
                service.backend=DeliveryBackend(ws,blender=tools.get('blender','blender'),ffmpeg=tools.get('ffmpeg','ffmpeg'),ffprobe=tools.get('ffprobe','ffprobe'))
            if args.action=='sample-request':return {'job_id':service.sample_request(args.preview_job,args.profile)},0
            if args.action=='request':return {'job_id':service.render_request(args.sample_job,seconds=args.seconds,bytes_limit=args.bytes_limit)},0
            if args.action=='convert-request':return {'job_id':service.convert_request(args.render_job)},0
            if args.action=='run':return service.run(args.job_id),0
            if args.action=='authorization':return service.authorization(args.job_id),0
            if args.action=='inspect':return service.packet(args.job_id),0
            if args.action=='inventory':return service.inventory(args.job_id),0
            if args.action=='complete':return {'job_id':args.job_id,'state':service.complete(args.job_id)},0
            value=load(args.file)
            if args.action=='authorize':
                fields(value,('actor','reason','binding'))
                return service.authorize(args.job_id,actor=value['actor'],reason=value['reason'],confirmed_binding=value['binding']),0
            fields(value,('actor','reason','binding','decision','checklist'))
            return service.review(args.job_id,actor=value['actor'],reason=value['reason'],confirmed_binding=value['binding'],decision=value['decision'],checklist=value['checklist']),0
    if args.command=='preview':
        load=lambda relative:decode_json(ws.read_bytes(relative))
        if args.action=='readiness':
            tools=load_config(ws).values['executables']
            def found(name):
                value=tools.get(name,name);path=Path(value).expanduser()
                return path.is_file() if path.is_absolute() else bool(shutil.which(value) or ws.path(value).is_file())
            return {'ffmpeg_available':found('ffmpeg'),'ffprobe_available':found('ffprobe'),
                    'database_initialized':Repository.database_path(ws,args.database).is_file(),
                    'actual_preview_accepted':False,'scene_prerequisite':'Phase 3 actual Scene remains required; generation is a handoff.'},0
        if args.action=='profile':
            profiles=PreviewProfiles(ws)
            if args.profile_action=='propose':return {'proposal':profiles.propose(load(args.file),load(args.cases)),'approved':False},0
            if args.profile_action=='binding':return {'binding':profiles.binding(args.proposal)},0
            return {'profile':profiles.approve(args.proposal,actor=args.actor,reason=args.reason,confirmed_binding=args.binding)},0
        with Repository(ws,args.database,read_only=args.action in ('inspect','status')) as repo:
            previews=Previews(repo)
            if args.action=='request':return {'job_id':previews.request(args.project_id,args.presentation,args.scene_job,args.profile,round_version=args.round,require_still_gate=args.require_still_gate),'awaiting':'Still review before motion handoff' if args.require_still_gate else 'Preview producer handoff'},0
            if args.action=='publish':
                tools=load_config(ws).values['executables']
                previews.inspector=FFmpegInspector(ws,ffmpeg=tools.get('ffmpeg','ffmpeg'),ffprobe=tools.get('ffprobe','ffprobe'))
                return previews.publish(args.job_id,load(args.manifest)),0
            if args.action=='inspect':return previews.packet(args.job_id),0
            if args.action=='status':return previews.status(args.job_id),0
            if args.action=='complete':return {'job_id':args.job_id,'state':previews.complete(args.job_id)},0
            value=load(args.file);fields(value,('actor','decision','reason','binding','checklist','exceptions'))
            return previews.review(args.job_id,actor=value['actor'],decision=value['decision'],reason=value['reason'],
                  confirmed_binding=value['binding'],checklist=value['checklist'],exceptions=value['exceptions']),0
    if args.command in ('blender','template','scene-plan','scene'):
        load=lambda relative:decode_json(ws.read_bytes(relative))
        if args.command=='blender' and args.action=='mcp-readiness':
            return mcp_readiness_report(),0
        if args.command=='blender' and args.action=='mcp-inspect':
            from .mcp_sdk_transport import McpSdkReadOnlyTransport
            return McpSdkReadOnlyTransport().inspect(ws.root).to_dict(),0
        if args.command=='blender' and args.action=='mcp-scene-readiness':
            from .mcp_scene_backend import bridge_readiness
            return bridge_readiness(),0
        if args.command=='blender' and args.action=='readiness':
            executable=args.executable or load_config(ws).values['executables'].get('blender')
            if args.request and Repository.database_path(ws,args.database).is_file():
                with Repository(ws,args.database,read_only=True) as repo:return readiness(ws,executable=executable,repo=repo,request_id=args.request),0
            return readiness(ws,executable=executable),0
        if args.command=='template' and args.action=='import':
            path=Templates(ws).import_source(args.source_root,load(args.inventory),allow_external=args.allow_external_source)
            return {'intake':path,'originals_modified':False,'verified':False},0
        executable=args.executable or load_config(ws).values['executables'].get('blender','blender')
        runner=BlenderRunner(ws,executable)
        if args.command=='blender':return {'capability':probe(ws,runner),'render_verified':False},0
        if args.command=='template':
            service=Templates(ws,runner)
            if args.action=='inventory':return service.inventory(args.intake,args.capability),0
            if args.action=='inspect':return {'review':service.inspect(args.intake,load(args.definition),args.capability)},0
            if args.action=='binding':return {'binding':service.review_binding(args.review)},0
            return {'manifest':service.promote(args.review,actor=args.actor,reason=args.reason,confirmed_binding=args.binding)},0
        with Repository(ws,args.database,read_only=args.action=='binding') as repo:
            if args.command=='scene':return SceneExecutor(repo,runner).execute(args.job_id),0
            plans=ScenePlans(repo,runner)
            if args.action=='propose':return {'plan':plans.propose(args.request_id,load(args.file)),'approved':False},0
            if args.action=='binding':return {'binding':plans.review_binding(args.plan)},0
            if args.action=='approve':return {'approval':plans.approve(args.plan,actor=args.actor,reason=args.reason,confirmed_binding=args.binding)},0
            return plans.allocate(args.plan,args.approval,slug=args.slug),0
    if args.command=='init':
        require(not args.workflow or args.quiesced,'--workflow requires explicit --quiesced maintenance confirmation.')
        with Repository(ws,args.database,create=True) as repo:
            backup=Workflow.install(repo,quiesced=True) if args.workflow else None
            return {'database':args.database,'schema_version':repo.db.execute('PRAGMA user_version').fetchone()[0],
                    'migration_backup':backup,'production_ready':False},0
    if args.command=='workflow':
        require(args.quiesced,'Migration requires explicit --quiesced maintenance confirmation.')
        with Repository(ws,args.database) as repo:
            backup=Workflow.install(repo,quiesced=True)
            return {'schema_version':2,'migration_backup':backup},0
    if args.command in ('intake','request','concept','reference'):
        readonly=(args.command=='request' and args.action in ('show','history')) or args.action in ('binding','inspect')
        with Repository(ws,args.database,read_only=readonly) as repo:
            if args.command=='intake':return {'snapshot':Intake.install(repo,quiesced=args.quiesced),'schema_version':3},0
            intake=Intake(repo)
            load=lambda relative:decode_json(ws.read_bytes(relative))
            if args.command=='request':
                if args.action=='create':return {'request_id':repo.create_request(args.label),'state':'requested'},0
                if args.action=='history':return {'events':intake.history(args.request_id,limit=args.limit)},0
                return intake.status(args.request_id),0
            if args.command=='concept':
                if args.action=='propose':
                    concept=intake.propose(args.request_id,load(args.file),source_concept_id=args.source_concept,
                                           changes=args.changes,major_composition=args.major_composition)
                    return {'concept_id':concept,**intake.status(args.request_id)},0
                if args.action=='binding':return {'binding':intake.concept_binding(args.concept_id)},0
                intake.decide_concept(args.concept_id,actor=args.actor,decision=args.decision,
                                      reason=args.reason,confirmed_binding=args.binding)
                return {'concept_id':args.concept_id,'decision':args.decision},0
            if args.action=='inspect':return intake.inspect_reference(args.candidate_id),0
            if args.action=='prompt':
                prompt=intake.save_prompt(args.concept_id,provider=load(args.provider) if args.provider else None)
                return {'prompt_id':prompt,'automatic_generation':False},0
            if args.action=='import':
                candidate=intake.import_reference(args.prompt_id,args.source,load(args.provenance),
                                                  allow_external=args.allow_external_source)
                properties=decode_json(intake._candidate(candidate)['properties'])
                return {'candidate_id':candidate,'properties':properties,'verified':False},0
            if args.action=='analyze':
                return {'analysis_id':intake.analyze(args.candidate_id,load(args.file))},0
            if args.action=='binding':return {'binding':intake.review_binding(args.candidate_id)},0
            review=intake.review_reference(args.candidate_id,actor=args.actor,decision=args.decision,
                                           reason=args.reason,confirmed_binding=args.binding)
            return {'review_id':review,'decision':args.decision,'production_allowed':False},0
    readonly=(args.command in ('status','history') or
              (args.command=='jobs' and args.action=='show') or
              (args.command=='manifest' and args.action=='status'))
    if args.command=='status' and not os.path.lexists(Repository.database_path(ws,args.database)):
        if args.project:uid(args.project)
        return {'database':args.database,'initialized':False,'production_ready':False},0
    with Repository(ws,args.database,read_only=readonly) as repo:
        if args.command=='status':
            return repo.summary(args.project),0
        if args.command=='history':
            return {'events':repo.history(args.project,limit=args.limit)},0
        if args.command=='manifest':
            uid(args.project_id)
            if args.action=='status':return {'status':repo.manifest_status(args.project_id)},0
            return {'path':repo.publish_manifest(args.project_id)},0
        if args.command=='jobs':
            uid(args.job_id)
            flow=Workflow(repo)
            if args.action=='show':
                job=flow.job(args.job_id)
                public=('id','project_id','origin_revision','effective_revision','stage','scope_kind','scope_id',
                        'input_key','status','cancel_requested','wait_reason','attempt','lease_until')
                return {key:job[key] for key in public},0
            if args.action=='cancel':
                flow.cancel(args.job_id,actor=args.actor,reason=args.reason)
                return {'job_id':args.job_id,'status':flow.job(args.job_id)['status'],
                        'cancel_requested':True},0
            return {'job_id':args.job_id,'status':flow.resume(args.job_id,actor=args.actor)},0
    raise UsageError('Unsupported foundation operation.')


def main(argv=None):
    try:
        args=parser().parse_args(argv)
        value,code=dispatch(args)
        print(json.dumps({'ok':code==0,'result':value},ensure_ascii=False,indent=2))
        return code
    except UsageError:
        error={'code':'usage','message':'Invalid command or arguments. Use --help.'};code=2
    except (ContractError,WorkspaceError):
        error={'code':'contract','message':'Input or workspace contract rejected; check paths, IDs, prerequisites and current state.'};code=1
    except (OSError,sqlite3.Error):
        error={'code':'operation','message':'Operation failed; preserve existing files and inspect tool/database state.'};code=1
    print(json.dumps({'ok':False,'error':error},ensure_ascii=False),file=sys.stderr)
    return code
