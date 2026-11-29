"""Pure, immutable project hierarchy contracts. No filesystem or DB writes."""
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone as datetime_timezone
from fractions import Fraction
from uuid import UUID, uuid4

from .configuration import fields, identifier, require, text
from .catalogs import _hash
from .workspace import _parts


def uid(value):
    require(isinstance(value, str), 'ID must be a canonical UUID string.')
    try:
        require(str(UUID(value)) == value, 'ID must be a canonical UUID string.')
    except ValueError:
        require(False, 'Invalid UUID.')


def positive(value):
    require(type(value) is int and value > 0, 'Expected a positive integer.')


def ids(values):
    require(isinstance(values, tuple), 'Use immutable ID tuples.')
    for value in values:
        identifier(value)
    require(len(values) == len(set(values)), 'Duplicate catalog references.')


@dataclass(frozen=True, slots=True)
class Project:
    id: str
    slug: str
    created_at: str
    timezone: str
    creation_month: str
    category_id: str
    subcategory_id: str | None = None
    style_ids: tuple = ()
    technique_ids: tuple = ()
    motion_ids: tuple = ()
    collection_ids: tuple = ()
    source_project_id: str | None = None
    source_revision_id: str | None = None

    def __post_init__(self):
        uid(self.id); identifier(self.slug); identifier(self.category_id)
        require(len(self.slug) <= 64, 'Project slug is too long.')
        require(self.timezone in ('UTC', 'Asia/Bangkok'), 'Unsupported workspace timezone.')
        text(self.created_at)
        try:
            stamp = datetime.fromisoformat(self.created_at)
        except ValueError:
            require(False, 'Invalid creation timestamp.')
        require(stamp.utcoffset() == timedelta(0), 'Creation timestamp must be UTC.')
        local = stamp.astimezone(datetime_timezone(timedelta(hours=7 if self.timezone == 'Asia/Bangkok' else 0)))
        require(self.creation_month == local.strftime('%Y%m'), 'Creation month/timezone mismatch.')
        if self.subcategory_id is not None:
            identifier(self.subcategory_id)
        for values in (self.style_ids, self.technique_ids, self.motion_ids):
            ids(values)
        require(isinstance(self.collection_ids, tuple), 'Collections must be an immutable tuple.')
        for value in self.collection_ids:
            uid(value)
        require(len(self.collection_ids) == len(set(self.collection_ids)), 'Duplicate collection ID.')
        require((self.source_project_id is None) == (self.source_revision_id is None),
                'Source project/revision must be supplied together.')
        if self.source_project_id is not None:
            uid(self.source_project_id); uid(self.source_revision_id)
            require(self.source_project_id != self.id, 'Variant cannot refer to itself.')
        _parts(self.relative_dir)

    @property
    def relative_dir(self):
        return f'projects/{self.creation_month}/{self.id}-{self.slug}'

    @classmethod
    def new(cls, slug, category_id, *, created_at, timezone='Asia/Bangkok', **classification):
        text(created_at)
        try:
            stamp = datetime.fromisoformat(created_at)
        except ValueError:
            require(False, 'Invalid creation timestamp.')
        require(timezone in ('UTC', 'Asia/Bangkok') and stamp.utcoffset() == timedelta(0),
                'Use supported timezone and UTC creation timestamp.')
        month = stamp.astimezone(datetime_timezone(
            timedelta(hours=7 if timezone == 'Asia/Bangkok' else 0))).strftime('%Y%m')
        return cls(str(uuid4()), slug, created_at, timezone, month, category_id, **classification)


@dataclass(frozen=True, slots=True)
class Revision:
    id: str
    project_id: str
    number: int
    parent_id: str | None
    shared_sha256: str
    scene_sha256: str
    metadata_sha256: str
    scope_evidence_sha256: str | None = None

    def __post_init__(self):
        uid(self.id); uid(self.project_id); positive(self.number)
        if self.parent_id is not None:
            uid(self.parent_id)
            require(self.parent_id != self.id, 'Revision cannot parent itself.')
        require((self.number == 1) == (self.parent_id is None), 'Invalid revision parent/number.')
        for value in (self.shared_sha256, self.scene_sha256, self.metadata_sha256):
            _hash(value)
        if self.scope_evidence_sha256 is not None:
            _hash(self.scope_evidence_sha256)

    @property
    def label(self):
        return f'r{self.number:03d}'


@dataclass(frozen=True, slots=True)
class Shot:
    id: str
    revision_id: str
    clip_kind: str
    frame_count: int
    fps_num: int
    fps_den: int
    scene_scope_sha256: str

    def __post_init__(self):
        uid(self.id); uid(self.revision_id)
        require(self.clip_kind in ('loop', 'start_end'), 'Unknown clip kind.')
        for value in (self.frame_count, self.fps_num, self.fps_den):
            positive(value)
        _hash(self.scene_scope_sha256)

    @property
    def duration(self):
        return Fraction(self.frame_count * self.fps_den, self.fps_num)


ASPECTS = {'16:9': (16, 9), '9:16': (9, 16), '1:1': (1, 1)}


@dataclass(frozen=True, slots=True)
class Presentation:
    id: str
    shot_id: str
    aspect: str
    camera_id: str
    camera_sha256: str
    settings_sha256: str
    render_width: int
    render_height: int
    metadata_sha256: str | None = None

    def __post_init__(self):
        uid(self.id); uid(self.shot_id); identifier(self.camera_id)
        require(self.aspect in ASPECTS, 'Unsupported presentation aspect.')
        _hash(self.camera_sha256); _hash(self.settings_sha256)
        positive(self.render_width); positive(self.render_height)
        width, height = ASPECTS[self.aspect]
        require(self.render_width * height == self.render_height * width, 'Render/aspect mismatch.')
        if self.metadata_sha256 is not None:
            _hash(self.metadata_sha256)


@dataclass(frozen=True, slots=True)
class Output:
    id: str
    presentation_id: str
    width: int
    height: int
    codec: str
    profile_sha256: str
    container: str = 'mp4'

    def __post_init__(self):
        uid(self.id); uid(self.presentation_id)
        positive(self.width); positive(self.height); identifier(self.codec)
        _hash(self.profile_sha256)
        require(self.container in ('mp4', 'mov'), 'Unsupported output container.')


@dataclass(frozen=True, slots=True)
class ProjectSnapshot:
    project: Project
    revision: Revision
    shots: tuple
    presentations: tuple
    outputs: tuple

    def __post_init__(self):
        require(isinstance(self.project, Project) and isinstance(self.revision, Revision),
                'Invalid project/revision record.')
        require(self.revision.project_id == self.project.id, 'Revision/project mismatch.')
        for records, model in ((self.shots, Shot), (self.presentations, Presentation), (self.outputs, Output)):
            require(isinstance(records, tuple) and bool(records), 'Hierarchy needs immutable nonempty tuples.')
            require(all(isinstance(item, model) for item in records), 'Invalid hierarchy record.')
        all_ids = [self.project.id, self.revision.id, *[x.id for x in self.shots],
                   *[x.id for x in self.presentations], *[x.id for x in self.outputs]]
        require(len(all_ids) == len(set(all_ids)), 'Duplicate hierarchy identity.')
        shot_ids = {item.id for item in self.shots}
        presentation_ids = {item.id for item in self.presentations}
        require(all(item.revision_id == self.revision.id for item in self.shots), 'Shot/revision mismatch.')
        require(all(item.shot_id in shot_ids for item in self.presentations), 'Unknown presentation shot.')
        require(all(item.presentation_id in presentation_ids for item in self.outputs), 'Unknown output presentation.')
        require({p.shot_id for p in self.presentations} == shot_ids, 'Shot lacks a presentation.')
        require({o.presentation_id for o in self.outputs} == presentation_ids, 'Presentation lacks an output.')
        require(len({(p.shot_id, p.aspect) for p in self.presentations}) == len(self.presentations),
                'Duplicate aspect in one shot.')
        require(len({(o.presentation_id, o.width, o.height, o.codec, o.profile_sha256, o.container)
                     for o in self.outputs}) == len(self.outputs), 'Duplicate output profile.')
        lookup = {p.id: p for p in self.presentations}
        for output in self.outputs:
            width, height = ASPECTS[lookup[output.presentation_id].aspect]
            require(output.width * height == output.height * width, 'Output/aspect mismatch.')
            render = lookup[output.presentation_id]
            require(output.width <= render.render_width and output.height <= render.render_height,
                    'Output exceeds native render dimensions; update presentation render inputs first.')

    def validate_catalog(self, catalog):
        catalog.get('categories', self.project.category_id)
        if self.project.subcategory_id is not None:
            sub = catalog.get('subcategories', self.project.subcategory_id)
            require(sub['parent_id'] == self.project.category_id, 'Subcategory/category mismatch.')
        for dimension, values in (('styles', self.project.style_ids), ('techniques', self.project.technique_ids),
                                  ('motions', self.project.motion_ids)):
            for value in values:
                catalog.get(dimension, value)

    def validate_initial_capabilities(self):
        require(len(self.shots) == 1 and all(p.aspect == '16:9' for p in self.presentations),
                'Multiple shots/additional aspects are model contracts, not initial production capabilities.')

    def to_dict(self):
        return {'schema_version': 1, **asdict(self)}

    @classmethod
    def from_dict(cls, value):
        fields(value, ('schema_version', 'project', 'revision', 'shots', 'presentations', 'outputs'))
        require(type(value['schema_version']) is int and value['schema_version'] == 1,
                'Unsupported snapshot schema.')
        def record(model, payload):
            fields(payload, model.__dataclass_fields__)
            payload = dict(payload)
            if model is Project:
                for key in ('style_ids', 'technique_ids', 'motion_ids', 'collection_ids'):
                    require(isinstance(payload[key], (list, tuple)), 'Invalid ID list.')
                    payload[key] = tuple(payload[key])
            return model(**payload)
        records = []
        for key, model in (('shots', Shot), ('presentations', Presentation), ('outputs', Output)):
            require(isinstance(value[key], (list, tuple)), 'Invalid hierarchy collection.')
            records.append(tuple(record(model, payload) for payload in value[key]))
        return cls(record(Project, value['project']), record(Revision, value['revision']), *records)

    def output_path(self, output_id):
        uid(output_id)
        output = next((o for o in self.outputs if o.id == output_id), None)
        require(output is not None, 'Unknown output ID.')
        presentation = next(p for p in self.presentations if p.id == output.presentation_id)
        # Full IDs avoid shortened-ID collisions. Names never depend on metadata title.
        return (f'{self.project.relative_dir}/exports/{self.project.slug}-{self.revision.label}-'
                f'{presentation.aspect.replace(":", "x")}-{output.width}x{output.height}-'
                f'{output.id}.{output.container}')
