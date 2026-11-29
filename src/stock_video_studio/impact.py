"""Pure dependency-impact reports. No approval mutation, DB, queue or rendering."""
from dataclasses import dataclass
from .configuration import require
from .projects import ProjectSnapshot


@dataclass(frozen=True, slots=True)
class ImpactReport:
    reasons: tuple
    frame_presentations: tuple
    preview_presentations: tuple
    visual_validation_presentations: tuple
    encode_outputs: tuple
    delivery_validation_outputs: tuple
    metadata_presentations: tuple
    technical_metadata_outputs: tuple
    preview_approvals: tuple
    render_budget_approvals: tuple
    metadata_approvals: tuple
    package_outputs: tuple
    preserved_presentations: tuple
    preserved_outputs: tuple


def compare_snapshots(before, after, *, scopes_verified=False):
    """Compare adjacent snapshots of ONE animation.

    scopes_verified is an explicit caller assertion that scope manifests were
    independently validated. A global .blend checksum alone never proves camera
    independence. This phase records requirements, not human approvals.
    """
    require(isinstance(before, ProjectSnapshot) and isinstance(after, ProjectSnapshot),
            'Compare validated snapshots only.')
    require(type(scopes_verified) is bool, 'scopes_verified must be boolean.')
    fixed = ('id', 'slug', 'created_at', 'timezone', 'creation_month',
             'source_project_id', 'source_revision_id')
    require(all(getattr(before.project, key) == getattr(after.project, key) for key in fixed),
            'Different animation or immutable project identity; create a new variant project.')
    if before != after:
        require(after.revision.parent_id == before.revision.id and
                after.revision.number == before.revision.number + 1 and
                after.revision.id != before.revision.id, 'Changes require an adjacent new revision.')
    old_shots = {s.id: s for s in before.shots}; new_shots = {s.id: s for s in after.shots}
    old_p = {p.id: p for p in before.presentations}; new_p = {p.id: p for p in after.presentations}
    old_o = {o.id: o for o in before.outputs}; new_o = {o.id: o for o in after.outputs}
    all_p = set(old_p) | set(new_p); all_o = set(old_o) | set(new_o)
    reasons = []
    changed_shots = set(old_shots) ^ set(new_shots)
    for key in set(old_shots) & set(new_shots):
        fields = ('clip_kind', 'frame_count', 'fps_num', 'fps_den', 'scene_scope_sha256')
        if any(getattr(old_shots[key], f) != getattr(new_shots[key], f) for f in fields):
            changed_shots.add(key)
    shared_changed = (before.revision.shared_sha256 != after.revision.shared_sha256 or
                      any(getattr(before.project, f) != getattr(after.project, f)
                          for f in ('style_ids', 'technique_ids', 'motion_ids')))
    raw_scene_changed = before.revision.scene_sha256 != after.revision.scene_sha256
    verified = (scopes_verified and before.revision.scope_evidence_sha256 is not None
                and after.revision.scope_evidence_sha256 is not None
                and before.revision.scope_evidence_sha256 != after.revision.scope_evidence_sha256)
    if shared_changed or (raw_scene_changed and not verified):
        frames = set(all_p)
        reasons.append('shared_inputs_changed' if shared_changed else 'unverified_scene_change')
    else:
        frames = set(old_p) ^ set(new_p)
        for key in set(old_p) & set(new_p):
            render_fields = ('shot_id', 'aspect', 'camera_id', 'camera_sha256',
                             'settings_sha256', 'render_width', 'render_height')
            if any(getattr(old_p[key], f) != getattr(new_p[key], f) for f in render_fields):
                frames.add(key)
        for p in (*before.presentations, *after.presentations):
            if p.shot_id in changed_shots:
                frames.add(p.id)
        if changed_shots:
            reasons.append('shot_inputs_changed')
        if frames:
            reasons.append('presentation_inputs_changed')
    encode = set(old_o) ^ set(new_o)
    encode.update(key for key in set(old_o) & set(new_o) if old_o[key] != new_o[key])
    encode.update(o.id for o in (*before.outputs, *after.outputs) if o.presentation_id in frames)
    if encode:
        reasons.append('delivery_outputs_changed')
    common_fields = ('category_id', 'subcategory_id', 'style_ids', 'technique_ids', 'motion_ids')
    common_metadata_changed = (before.revision.metadata_sha256 != after.revision.metadata_sha256 or
                              any(getattr(before.project, f) != getattr(after.project, f)
                                  for f in common_fields))
    # Shared metadata is the intersection of the delivery presentations.
    scope_changed = set(old_p) != set(new_p)
    metadata = set(all_p) if common_metadata_changed or scope_changed else set(frames)
    metadata.update(key for key in set(old_p) & set(new_p)
                    if old_p[key].metadata_sha256 != new_p[key].metadata_sha256)
    if common_metadata_changed or scope_changed:
        reasons.append('common_metadata_or_delivery_scope_changed')
    budget = set(frames)
    budget.update(o.presentation_id for o in (*before.outputs, *after.outputs) if o.id in encode)
    ordered = lambda values: tuple(sorted(values))
    return ImpactReport(
        tuple(reasons), ordered(frames), ordered(frames), ordered(frames),
        ordered(encode), ordered(encode), ordered(metadata), ordered(encode),
        ordered(frames), ordered(budget), ordered(metadata),
        ordered(encode | {o.id for o in (*before.outputs, *after.outputs)
                          if o.presentation_id in metadata}),
        ordered(all_p - frames), ordered(all_o - encode),
    )
