#!/usr/bin/env python3
"""validate.py — reference validator for Studio Production Method v1.

Usage: python3 validate.py <project_root> --level L1|L2 [--historical] [--json]

Levels (explicit, required)
  L1 Core   project.json, non-empty project.md, script revision, breakdown.json, assets,
            shots, canonical registries, publish packages, run receipts.
  L2 Full   L1 + declared/resolvable editorial timeline + >=1 complete valid delivery package.

Options
  --historical  Downgrade verdict-gating findings (missing / rejected / revoked verdicts)
                to warnings; integrity checks remain errors. Verdicts only — nothing else.

Exit 0 = no errors (warnings allowed), 1 = errors, 2 = usage/setup problem.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import re
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
except Exception:  # pragma: no cover
    print("validator requires the 'jsonschema' python package (pip install jsonschema)", file=sys.stderr)
    sys.exit(2)

HERE = Path(__file__).resolve().parent
# schemas/ lives beside validate.py in the standard package; the bundled Hermes skill places it at
# the skill root (../schemas) and references/schemas — accept whichever exists.
SCHEMAS = next((p for p in (HERE / "schemas", HERE.parent / "schemas", HERE.parent / "references" / "schemas")
                if p.is_dir()), HERE / "schemas")

# <<SCHEMAS-BUNDLE-START>>
_EMBEDDED_SCHEMAS = {'asset.schema.json': {'$id': 'https://standards.lucasai.fyi/production-method/v1/asset.schema.json',
                       '$schema': 'https://json-schema.org/draft/2020-12/schema',
                       'additionalProperties': True,
                       'properties': {'asset_id': {'pattern': '^(chr|prp|loc|fx)-[a-z0-9-]+$',
                                                   'type': 'string'},
                                      'created': {'format': 'date-time', 'type': 'string'},
                                      'description': {'type': 'string'},
                                      'display_name': {'minLength': 1, 'type': 'string'},
                                      'labels': {'items': {'type': 'string'}, 'type': 'array'},
                                      'retired': {'description': 'True when the asset is retired; '
                                                                 'record and id stay in place.',
                                                  'type': 'boolean'},
                                      'rights': {'additionalProperties': True,
                                                 'properties': {'notes': {'type': 'string'},
                                                                'status': {'enum': ['owned',
                                                                                    'licensed',
                                                                                    'consent',
                                                                                    'public-domain',
                                                                                    'unknown']}},
                                                 'required': ['status'],
                                                 'type': 'object'},
                                      'schema_version': {'const': '1.0'},
                                      'sheet': {'description': 'Optional markdown sheet beside '
                                                               "asset.json, e.g. 'asset.md'.",
                                                'type': 'string'},
                                      'type': {'enum': ['chr', 'prp', 'loc', 'fx']}},
                       'required': ['schema_version', 'asset_id', 'type', 'display_name'],
                       'title': 'asset.json — Studio Production Method v1',
                       'type': 'object'},
 'breakdown.schema.json': {'$id': 'https://standards.lucasai.fyi/production-method/v1/breakdown.schema.json',
                           '$schema': 'https://json-schema.org/draft/2020-12/schema',
                           'additionalProperties': True,
                           'properties': {'project_id': {'pattern': '^[a-z][a-z0-9-]{2,31}$',
                                                         'type': 'string'},
                                          'scenes': {'items': {'additionalProperties': True,
                                                               'properties': {'beats': {'description': 'Optional '
                                                                                                       'scene-scoped '
                                                                                                       'story-beat '
                                                                                                       'annotations '
                                                                                                       '(btDDD). '
                                                                                                       'Must '
                                                                                                       'be '
                                                                                                       'unique '
                                                                                                       'within '
                                                                                                       'the '
                                                                                                       'scene.',
                                                                                        'items': {'additionalProperties': True,
                                                                                                  'properties': {'beat_id': {'pattern': '^bt[0-9]{3}$',
                                                                                                                             'type': 'string'},
                                                                                                                 'note': {'type': 'string'}},
                                                                                                  'required': ['beat_id',
                                                                                                               'note'],
                                                                                                  'type': 'object'},
                                                                                        'type': 'array'},
                                                                              'cues': {'items': {'additionalProperties': True,
                                                                                                 'properties': {'beat_id': {'description': 'Optional '
                                                                                                                                           'story-beat '
                                                                                                                                           'annotation; '
                                                                                                                                           'must '
                                                                                                                                           'exist '
                                                                                                                                           'in '
                                                                                                                                           'this '
                                                                                                                                           "scene's "
                                                                                                                                           'beats[].',
                                                                                                                            'pattern': '^bt[0-9]{3}$',
                                                                                                                            'type': ['string',
                                                                                                                                     'null']},
                                                                                                                'cue_id': {'pattern': '^cu[0-9]{3}$',
                                                                                                                           'type': 'string'},
                                                                                                                'script_ref': {'type': 'string'},
                                                                                                                'speaker': {'anyOf': [{'type': 'null'},
                                                                                                                                      {'pattern': '^chr-[a-z0-9-]+$',
                                                                                                                                       'type': 'string'}]},
                                                                                                                'text': {'type': 'string'}},
                                                                                                 'required': ['cue_id',
                                                                                                              'speaker'],
                                                                                                 'type': 'object'},
                                                                                       'type': 'array'},
                                                                              'order': {'minimum': 0,
                                                                                        'type': 'integer'},
                                                                              'requirements': {'additionalProperties': True,
                                                                                               'properties': {'cast': {'items': {'pattern': '^chr-[a-z0-9-]+$',
                                                                                                                                 'type': 'string'},
                                                                                                                       'type': 'array',
                                                                                                                       'uniqueItems': True},
                                                                                                              'departments': {'items': {'additionalProperties': True,
                                                                                                                                        'properties': {'note': {'type': 'string'},
                                                                                                                                                       'step': {'enum': ['design',
                                                                                                                                                                         'voice',
                                                                                                                                                                         'visual',
                                                                                                                                                                         'motion',
                                                                                                                                                                         'sound',
                                                                                                                                                                         'edit']}},
                                                                                                                                        'required': ['step',
                                                                                                                                                     'note'],
                                                                                                                                        'type': 'object'},
                                                                                                                              'type': 'array'},
                                                                                                              'fx': {'items': {'pattern': '^fx-[a-z0-9-]+$',
                                                                                                                               'type': 'string'},
                                                                                                                     'type': 'array',
                                                                                                                     'uniqueItems': True},
                                                                                                              'locations': {'items': {'pattern': '^loc-[a-z0-9-]+$',
                                                                                                                                      'type': 'string'},
                                                                                                                            'type': 'array',
                                                                                                                            'uniqueItems': True},
                                                                                                              'props': {'items': {'pattern': '^prp-[a-z0-9-]+$',
                                                                                                                                  'type': 'string'},
                                                                                                                        'type': 'array',
                                                                                                                        'uniqueItems': True}},
                                                                                               'required': ['cast',
                                                                                                            'props',
                                                                                                            'locations'],
                                                                                               'type': 'object'},
                                                                              'retired': {'description': 'True '
                                                                                                         'when '
                                                                                                         'the '
                                                                                                         'scene '
                                                                                                         'is '
                                                                                                         'retired; '
                                                                                                         'the '
                                                                                                         'record '
                                                                                                         'and '
                                                                                                         'its '
                                                                                                         'id '
                                                                                                         'stay '
                                                                                                         'in '
                                                                                                         'place.',
                                                                                          'type': 'boolean'},
                                                                              'scene_id': {'pattern': '^sc[0-9]{3}$',
                                                                                           'type': 'string'},
                                                                              'shots': {'description': 'Scoped '
                                                                                                       'shot '
                                                                                                       'references '
                                                                                                       'that '
                                                                                                       'realise '
                                                                                                       'this '
                                                                                                       'scene '
                                                                                                       '(unordered '
                                                                                                       'membership; '
                                                                                                       'editorial '
                                                                                                       'order '
                                                                                                       'is '
                                                                                                       'the '
                                                                                                       'timeline).',
                                                                                        'items': {'additionalProperties': False,
                                                                                                  'properties': {'sequence_id': {'pattern': '^sq[0-9]{3}$',
                                                                                                                                 'type': 'string'},
                                                                                                                 'shot_id': {'pattern': '^sh[0-9]{4}$',
                                                                                                                             'type': 'string'}},
                                                                                                  'required': ['sequence_id',
                                                                                                               'shot_id'],
                                                                                                  'type': 'object'},
                                                                                        'type': 'array',
                                                                                        'uniqueItems': True},
                                                                              'synopsis': {'type': 'string'},
                                                                              'title': {'minLength': 1,
                                                                                        'type': 'string'}},
                                                               'required': ['scene_id',
                                                                            'title',
                                                                            'order',
                                                                            'cues',
                                                                            'requirements',
                                                                            'shots'],
                                                               'type': 'object'},
                                                     'type': 'array'},
                                          'schema_version': {'const': '1.0'},
                                          'script_revision': {'pattern': '^v(00[1-9]|0[1-9][0-9]|[1-9][0-9]{2})$',
                                                              'type': 'string'}},
                           'required': ['schema_version',
                                        'project_id',
                                        'script_revision',
                                        'scenes'],
                           'title': 'breakdown.json — Studio Production Method v1 (script '
                                    'breakdown = master guide)',
                           'type': 'object'},
 'cast.schema.json': {'$defs': {'binding': {'additionalProperties': True,
                                            'properties': {'payload_role': {'default': 'primary',
                                                                            'enum': ['primary',
                                                                                     'preview',
                                                                                     'thumb',
                                                                                     'aux']},
                                                           'ref': {'$ref': '#/$defs/productRef'},
                                                           'sha256': {'$ref': '#/$defs/sha256'}},
                                            'required': ['ref', 'sha256'],
                                            'type': 'object'},
                                'productRef': {'oneOf': [{'additionalProperties': True,
                                                          'not': {'anyOf': [{'required': ['sequence_id']},
                                                                            {'required': ['shot_id']}]},
                                                          'properties': {'asset_id': {'pattern': '^(chr|prp|loc|fx)-[a-z0-9-]+$',
                                                                                      'type': 'string'},
                                                                         'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                                                     'type': 'string'},
                                                                         'scope': {'const': 'asset'},
                                                                         'step': {'$ref': '#/$defs/step'},
                                                                         'version': {'$ref': '#/$defs/version'}},
                                                          'required': ['scope',
                                                                       'asset_id',
                                                                       'step',
                                                                       'product',
                                                                       'version'],
                                                          'type': 'object'},
                                                         {'additionalProperties': True,
                                                          'not': {'required': ['asset_id']},
                                                          'properties': {'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                                                     'type': 'string'},
                                                                         'scope': {'const': 'shot'},
                                                                         'sequence_id': {'pattern': '^sq[0-9]{3}$',
                                                                                         'type': 'string'},
                                                                         'shot_id': {'pattern': '^sh[0-9]{4}$',
                                                                                     'type': 'string'},
                                                                         'step': {'$ref': '#/$defs/step'},
                                                                         'version': {'$ref': '#/$defs/version'}},
                                                          'required': ['scope',
                                                                       'sequence_id',
                                                                       'shot_id',
                                                                       'step',
                                                                       'product',
                                                                       'version'],
                                                          'type': 'object'}]},
                                'sha256': {'pattern': '^[0-9a-f]{64}$', 'type': 'string'},
                                'step': {'enum': ['design',
                                                  'voice',
                                                  'visual',
                                                  'motion',
                                                  'sound',
                                                  'edit']},
                                'version': {'pattern': '^v(00[1-9]|0[1-9][0-9]|[1-9][0-9]{2})$',
                                            'type': 'string'}},
                      '$id': 'https://standards.lucasai.fyi/production-method-v1/cast.schema.json',
                      '$schema': 'https://json-schema.org/draft/2020-12/schema',
                      'additionalProperties': True,
                      'properties': {'characters': {'additionalProperties': {'additionalProperties': True,
                                                                             'properties': {'audio': {'description': 'Approved '
                                                                                                                     'voice '
                                                                                                                     'publishes '
                                                                                                                     'bound '
                                                                                                                     'to '
                                                                                                                     'this '
                                                                                                                     'character '
                                                                                                                     '(exact '
                                                                                                                     'version '
                                                                                                                     '+ '
                                                                                                                     'sha256).',
                                                                                                      'items': {'$ref': '#/$defs/binding'},
                                                                                                      'type': 'array'},
                                                                                            'description': {'type': 'string'},
                                                                                            'display_name': {'type': 'string'},
                                                                                            'stills': {'description': 'Approved '
                                                                                                                      'look/portrait '
                                                                                                                      'publishes '
                                                                                                                      'bound '
                                                                                                                      'to '
                                                                                                                      'this '
                                                                                                                      'character '
                                                                                                                      '(exact '
                                                                                                                      'version '
                                                                                                                      '+ '
                                                                                                                      'sha256).',
                                                                                                       'items': {'$ref': '#/$defs/binding'},
                                                                                                       'type': 'array'},
                                                                                            'voice': {'additionalProperties': True,
                                                                                                      'properties': {'note': {'type': 'string'},
                                                                                                                     'provider': {'type': 'string'},
                                                                                                                     'voice_id': {'type': 'string'}},
                                                                                                      'type': 'object'}},
                                                                             'required': ['display_name',
                                                                                          'stills',
                                                                                          'audio'],
                                                                             'type': 'object'},
                                                    'propertyNames': {'pattern': '^chr-[a-z0-9-]+$'},
                                                    'type': 'object'},
                                     'schema_version': {'const': '1.0'}},
                      'required': ['schema_version', 'characters'],
                      'title': 'registries/cast.json — Studio Production Method v1 (character '
                               'binding sheet)',
                      'type': 'object'},
 'delivery.schema.json': {'$defs': {'productRef': {'oneOf': [{'additionalProperties': True,
                                                              'not': {'anyOf': [{'required': ['sequence_id']},
                                                                                {'required': ['shot_id']}]},
                                                              'properties': {'asset_id': {'pattern': '^(chr|prp|loc|fx)-[a-z0-9-]+$',
                                                                                          'type': 'string'},
                                                                             'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                                                         'type': 'string'},
                                                                             'scope': {'const': 'asset'},
                                                                             'step': {'$ref': '#/$defs/step'},
                                                                             'version': {'$ref': '#/$defs/version'}},
                                                              'required': ['scope',
                                                                           'asset_id',
                                                                           'step',
                                                                           'product',
                                                                           'version'],
                                                              'type': 'object'},
                                                             {'additionalProperties': True,
                                                              'not': {'required': ['asset_id']},
                                                              'properties': {'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                                                         'type': 'string'},
                                                                             'scope': {'const': 'shot'},
                                                                             'sequence_id': {'pattern': '^sq[0-9]{3}$',
                                                                                             'type': 'string'},
                                                                             'shot_id': {'pattern': '^sh[0-9]{4}$',
                                                                                         'type': 'string'},
                                                                             'step': {'$ref': '#/$defs/step'},
                                                                             'version': {'$ref': '#/$defs/version'}},
                                                              'required': ['scope',
                                                                           'sequence_id',
                                                                           'shot_id',
                                                                           'step',
                                                                           'product',
                                                                           'version'],
                                                              'type': 'object'}]},
                                    'sha256': {'pattern': '^[0-9a-f]{64}$', 'type': 'string'},
                                    'step': {'enum': ['design',
                                                      'voice',
                                                      'visual',
                                                      'motion',
                                                      'sound',
                                                      'edit']},
                                    'version': {'pattern': '^v(00[1-9]|0[1-9][0-9]|[1-9][0-9]{2})$',
                                                'type': 'string'}},
                          '$id': 'https://standards.lucasai.fyi/production-method/v1/delivery.schema.json',
                          '$schema': 'https://json-schema.org/draft/2020-12/schema',
                          'additionalProperties': True,
                          'properties': {'contents': {'items': {'additionalProperties': True,
                                                                'properties': {'bytes': {'minimum': 0,
                                                                                         'type': 'integer'},
                                                                               'derived_from': {'description': 'Human '
                                                                                                               'note '
                                                                                                               'on '
                                                                                                               'how '
                                                                                                               'this '
                                                                                                               'item '
                                                                                                               'was '
                                                                                                               'derived.',
                                                                                                'type': 'string'},
                                                                               'description': {'type': 'string'},
                                                                               'mime': {'type': 'string'},
                                                                               'path': {'description': 'Canonical '
                                                                                                       'relative '
                                                                                                       'path '
                                                                                                       'under '
                                                                                                       'the '
                                                                                                       'delivery '
                                                                                                       'directory.',
                                                                                        'type': 'string'},
                                                                               'role': {'enum': ['master',
                                                                                                 'stem',
                                                                                                 'captions',
                                                                                                 'readme',
                                                                                                 'edit-list',
                                                                                                 'conform',
                                                                                                 'source',
                                                                                                 'aux']},
                                                                               'sha256': {'$ref': '#/$defs/sha256'},
                                                                               'source': {'description': 'Exact '
                                                                                                         'source '
                                                                                                         'pins '
                                                                                                         'for '
                                                                                                         'this '
                                                                                                         'delivered '
                                                                                                         'item. '
                                                                                                         'Copies: '
                                                                                                         'sha256 '
                                                                                                         'equals '
                                                                                                         'one '
                                                                                                         'of '
                                                                                                         'the '
                                                                                                         'source '
                                                                                                         'payload '
                                                                                                         'hashes. '
                                                                                                         'Transforms: '
                                                                                                         'operation '
                                                                                                         'MUST '
                                                                                                         'be '
                                                                                                         'recorded '
                                                                                                         'and '
                                                                                                         'the '
                                                                                                         'hash '
                                                                                                         'may '
                                                                                                         'differ.',
                                                                                          'items': {'additionalProperties': True,
                                                                                                    'properties': {'operation': {'description': 'How '
                                                                                                                                                'this '
                                                                                                                                                'item '
                                                                                                                                                'was '
                                                                                                                                                'derived '
                                                                                                                                                'from '
                                                                                                                                                'the '
                                                                                                                                                'pin '
                                                                                                                                                '(e.g. '
                                                                                                                                                "'copy', "
                                                                                                                                                "'trim "
                                                                                                                                                '0.5s '
                                                                                                                                                'head; '
                                                                                                                                                'scale '
                                                                                                                                                "768x1344→1080x1920').",
                                                                                                                                 'type': 'string'},
                                                                                                                   'params': {'type': 'object'},
                                                                                                                   'payload_role': {'default': 'primary',
                                                                                                                                    'enum': ['primary',
                                                                                                                                             'preview',
                                                                                                                                             'thumb',
                                                                                                                                             'aux']},
                                                                                                                   'ref': {'$ref': '#/$defs/productRef'},
                                                                                                                   'sha256': {'$ref': '#/$defs/sha256'}},
                                                                                                    'required': ['ref',
                                                                                                                 'sha256'],
                                                                                                    'type': 'object'},
                                                                                          'minItems': 1,
                                                                                          'type': 'array'}},
                                                                'required': ['path',
                                                                             'role',
                                                                             'sha256',
                                                                             'bytes',
                                                                             'mime'],
                                                                'type': 'object'},
                                                      'minItems': 1,
                                                      'type': 'array'},
                                         'contract_ref': {'type': 'string'},
                                         'excludes': {'items': {'type': 'string'}, 'type': 'array'},
                                         'frozen_at': {'format': 'date-time', 'type': 'string'},
                                         'package_id': {'pattern': '^[a-z0-9][a-z0-9-]{1,47}$',
                                                        'type': 'string'},
                                         'project_id': {'pattern': '^[a-z][a-z0-9-]{2,31}$',
                                                        'type': 'string'},
                                         'schema_version': {'const': '1.0'},
                                         'source_refs': {'description': 'Typed pinned references '
                                                                        'the package was frozen '
                                                                        'from (resolved to publish '
                                                                        'packages with matching '
                                                                        'sha256).',
                                                         'items': {'additionalProperties': True,
                                                                   'properties': {'payload_role': {'default': 'primary',
                                                                                                   'enum': ['primary',
                                                                                                            'preview',
                                                                                                            'thumb',
                                                                                                            'aux']},
                                                                                  'ref': {'$ref': '#/$defs/productRef'},
                                                                                  'sha256': {'$ref': '#/$defs/sha256'}},
                                                                   'required': ['ref', 'sha256'],
                                                                   'type': 'object'},
                                                         'minItems': 1,
                                                         'type': 'array'},
                                         'version': {'$ref': '#/$defs/version'}},
                          'required': ['schema_version',
                                       'package_id',
                                       'version',
                                       'project_id',
                                       'frozen_at',
                                       'contents',
                                       'source_refs'],
                          'title': 'deliverables/<package>/vNNN/delivery.json — Studio Production '
                                   'Method v1',
                          'type': 'object'},
 'drafts.schema.json': {'$defs': {'productRef': {'oneOf': [{'additionalProperties': True,
                                                            'not': {'anyOf': [{'required': ['sequence_id']},
                                                                              {'required': ['shot_id']}]},
                                                            'properties': {'asset_id': {'pattern': '^(chr|prp|loc|fx)-[a-z0-9-]+$',
                                                                                        'type': 'string'},
                                                                           'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                                                       'type': 'string'},
                                                                           'scope': {'const': 'asset'},
                                                                           'step': {'$ref': '#/$defs/step'},
                                                                           'version': {'$ref': '#/$defs/version'}},
                                                            'required': ['scope',
                                                                         'asset_id',
                                                                         'step',
                                                                         'product',
                                                                         'version'],
                                                            'type': 'object'},
                                                           {'additionalProperties': True,
                                                            'not': {'required': ['asset_id']},
                                                            'properties': {'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                                                       'type': 'string'},
                                                                           'scope': {'const': 'shot'},
                                                                           'sequence_id': {'pattern': '^sq[0-9]{3}$',
                                                                                           'type': 'string'},
                                                                           'shot_id': {'pattern': '^sh[0-9]{4}$',
                                                                                       'type': 'string'},
                                                                           'step': {'$ref': '#/$defs/step'},
                                                                           'version': {'$ref': '#/$defs/version'}},
                                                            'required': ['scope',
                                                                         'sequence_id',
                                                                         'shot_id',
                                                                         'step',
                                                                         'product',
                                                                         'version'],
                                                            'type': 'object'}]},
                                  'sha256': {'pattern': '^[0-9a-f]{64}$', 'type': 'string'},
                                  'step': {'enum': ['design',
                                                    'voice',
                                                    'visual',
                                                    'motion',
                                                    'sound',
                                                    'edit']},
                                  'version': {'pattern': '^v(00[1-9]|0[1-9][0-9]|[1-9][0-9]{2})$',
                                              'type': 'string'}},
                        '$id': 'https://standards.lucasai.fyi/production-method/v1/drafts.schema.json',
                        '$schema': 'https://json-schema.org/draft/2020-12/schema',
                        'additionalProperties': True,
                        'properties': {'entries': {'additionalProperties': {'additionalProperties': True,
                                                                            'properties': {'approved_model_switch': {'additionalProperties': True,
                                                                                                                     'description': "Director's "
                                                                                                                                    'record '
                                                                                                                                    'permitting '
                                                                                                                                    'a '
                                                                                                                                    'different '
                                                                                                                                    'model '
                                                                                                                                    'family '
                                                                                                                                    'for '
                                                                                                                                    'the '
                                                                                                                                    'final '
                                                                                                                                    'render '
                                                                                                                                    'of '
                                                                                                                                    'this '
                                                                                                                                    'exact '
                                                                                                                                    'pair.',
                                                                                                                     'properties': {'at': {'format': 'date-time',
                                                                                                                                           'type': 'string'},
                                                                                                                                    'by': {'type': 'string'},
                                                                                                                                    'family_change': {'type': 'boolean'},
                                                                                                                                    'note': {'type': 'string'},
                                                                                                                                    'to_model': {'type': 'string'}},
                                                                                                                     'required': ['to_model',
                                                                                                                                  'family_change',
                                                                                                                                  'by',
                                                                                                                                  'at'],
                                                                                                                     'type': 'object'},
                                                                                           'audio_sha256': {'$ref': '#/$defs/sha256'},
                                                                                           'family': {'description': 'Model '
                                                                                                                     'family '
                                                                                                                     'key '
                                                                                                                     'used '
                                                                                                                     'for '
                                                                                                                     'the '
                                                                                                                     'switch '
                                                                                                                     'rule '
                                                                                                                     '(must '
                                                                                                                     'match '
                                                                                                                     'project.json '
                                                                                                                     'model_families).',
                                                                                                      'type': 'string'},
                                                                                           'model': {'minLength': 1,
                                                                                                     'type': 'string'},
                                                                                           'quality': {'type': 'string'},
                                                                                           'recorded_at': {'format': 'date-time',
                                                                                                           'type': 'string'},
                                                                                           'ref': {'additionalProperties': True,
                                                                                                   'description': 'Optional '
                                                                                                                  'published '
                                                                                                                  'ref '
                                                                                                                  'of '
                                                                                                                  'the '
                                                                                                                  'draft '
                                                                                                                  'clip '
                                                                                                                  '(pinned '
                                                                                                                  'binding).',
                                                                                                   'properties': {'payload_role': {'default': 'primary',
                                                                                                                                   'enum': ['primary',
                                                                                                                                            'preview',
                                                                                                                                            'thumb',
                                                                                                                                            'aux']},
                                                                                                                  'ref': {'$ref': '#/$defs/productRef'},
                                                                                                                  'sha256': {'$ref': '#/$defs/sha256'}},
                                                                                                   'required': ['ref',
                                                                                                                'sha256'],
                                                                                                   'type': 'object'},
                                                                                           'still_sha256': {'$ref': '#/$defs/sha256'}},
                                                                            'required': ['still_sha256',
                                                                                         'audio_sha256',
                                                                                         'model',
                                                                                         'recorded_at'],
                                                                            'type': 'object'},
                                                   'description': 'Keyed by '
                                                                  "'<still_sha256>:<audio_sha256>' "
                                                                  '(the key MUST equal the two '
                                                                  'hashes of the entry). Records '
                                                                  'the model that produced the '
                                                                  'approved draft for that pair; a '
                                                                  'final render in a different '
                                                                  'model family requires an '
                                                                  'approved_model_switch record on '
                                                                  'this entry.',
                                                   'type': 'object'},
                                       'schema_version': {'const': '1.0'}},
                        'required': ['schema_version', 'entries'],
                        'title': 'registries/drafts.json — Studio Production Method v1 '
                                 '(draft→final model lock)',
                        'type': 'object'},
 'frames.schema.json': {'$id': 'https://standards.lucasai.fyi/production-method/v1/frames.schema.json',
                        '$schema': 'https://json-schema.org/draft/2020-12/schema',
                        'additionalProperties': True,
                        'properties': {'frames': {'items': {'additionalProperties': True,
                                                            'properties': {'bytes': {'minimum': 0,
                                                                                     'type': 'integer'},
                                                                           'path': {'description': 'Plain '
                                                                                                   'lowercase '
                                                                                                   'filename '
                                                                                                   'in '
                                                                                                   'the '
                                                                                                   'package '
                                                                                                   'directory '
                                                                                                   '(no '
                                                                                                   'directories, '
                                                                                                   'no '
                                                                                                   'leading '
                                                                                                   'dot).',
                                                                                    'minLength': 1,
                                                                                    'pattern': '^[a-z0-9][a-z0-9._-]*$',
                                                                                    'type': 'string'},
                                                                           'sha256': {'pattern': '^[0-9a-f]{64}$',
                                                                                      'type': 'string'}},
                                                            'required': ['path', 'sha256', 'bytes'],
                                                            'type': 'object'},
                                                  'minItems': 1,
                                                  'type': 'array'}},
                        'required': ['frames'],
                        'title': 'frameset frames manifest (<stem>_vNNN_frames.json) — Studio '
                                 'Production Method v1',
                        'type': 'object'},
 'project.schema.json': {'$id': 'https://standards.lucasai.fyi/production-method/v1/project.schema.json',
                         '$schema': 'https://json-schema.org/draft/2020-12/schema',
                         'additionalProperties': True,
                         'properties': {'created': {'format': 'date-time', 'type': 'string'},
                                        'entries': {'additionalProperties': True,
                                                    'properties': {'breakdown': {'const': 'breakdown.json',
                                                                                 'type': 'string'},
                                                                   'editorial': {'description': 'Project-relative '
                                                                                                'path '
                                                                                                'to '
                                                                                                'the '
                                                                                                'editorial '
                                                                                                'timeline '
                                                                                                'of '
                                                                                                'record, '
                                                                                                'e.g. '
                                                                                                "'editorial/timeline.otio'. "
                                                                                                'Required '
                                                                                                'for '
                                                                                                'L2 '
                                                                                                'conformance.',
                                                                                 'type': 'string'},
                                                                   'extra_registries': {'additionalProperties': {'pattern': '^registries/[a-z0-9][a-z0-9-]{0,47}\\.json$',
                                                                                                                 'type': 'string'},
                                                                                        'description': 'Additional '
                                                                                                       'project '
                                                                                                       'registries: '
                                                                                                       'slug '
                                                                                                       '-> '
                                                                                                       'project-relative '
                                                                                                       'path '
                                                                                                       'under '
                                                                                                       'registries/.',
                                                                                        'type': 'object'},
                                                                   'registries': {'additionalProperties': False,
                                                                                  'description': 'Canonical '
                                                                                                 'registry '
                                                                                                 'paths '
                                                                                                 '(fixed '
                                                                                                 'by '
                                                                                                 'this '
                                                                                                 'standard; '
                                                                                                 'optional '
                                                                                                 '— '
                                                                                                 'present '
                                                                                                 'for '
                                                                                                 'explicitness).',
                                                                                  'properties': {'cast': {'const': 'registries/cast.json'},
                                                                                                 'drafts': {'const': 'registries/drafts.json'},
                                                                                                 'verdicts': {'const': 'registries/verdicts.json'}},
                                                                                  'type': 'object'}},
                                                    'required': ['breakdown'],
                                                    'type': 'object'},
                                        'format': {'additionalProperties': True,
                                                   'properties': {'aspect': {'type': 'string'},
                                                                  'audio_sample_rate': {'minimum': 8000,
                                                                                        'type': 'integer'},
                                                                  'color_space': {'type': 'string'},
                                                                  'frame_rate': {'description': 'Positive '
                                                                                                'rational '
                                                                                                'frame '
                                                                                                'rate, '
                                                                                                'e.g. '
                                                                                                "'24/1'.",
                                                                                 'pattern': '^[1-9][0-9]*(/[1-9][0-9]*)?$',
                                                                                 'type': 'string'},
                                                                  'master_height': {'minimum': 1,
                                                                                    'type': 'integer'},
                                                                  'master_width': {'minimum': 1,
                                                                                   'type': 'integer'}},
                                                   'required': ['frame_rate',
                                                                'master_width',
                                                                'master_height',
                                                                'audio_sample_rate'],
                                                   'type': 'object'},
                                        'model_families': {'additionalProperties': {'items': {'minLength': 1,
                                                                                              'type': 'string'},
                                                                                    'type': 'array'},
                                                           'description': 'Optional map family -> '
                                                                          '[model ids]. Used to '
                                                                          'evaluate the '
                                                                          'draft→final '
                                                                          'model-family lock: a '
                                                                          'final render whose '
                                                                          'model belongs to a '
                                                                          'different family than '
                                                                          'the draft record '
                                                                          'requires an '
                                                                          'approved_model_switch '
                                                                          'entry in '
                                                                          'registries/drafts.json.',
                                                           'type': 'object'},
                                        'products': {'additionalProperties': {'items': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                                                        'type': 'string'},
                                                                              'type': 'array'},
                                                     'description': 'Optional allowlist of product '
                                                                    'labels per step. When '
                                                                    'present, publishers MUST use '
                                                                    'listed labels and MUST NOT '
                                                                    'use a step absent from the '
                                                                    'map.',
                                                     'propertyNames': {'enum': ['design',
                                                                                'voice',
                                                                                'visual',
                                                                                'motion',
                                                                                'sound',
                                                                                'edit']},
                                                     'type': 'object'},
                                        'project_id': {'pattern': '^[a-z][a-z0-9-]{2,31}$',
                                                       'type': 'string'},
                                        'schema_version': {'const': '1.0'},
                                        'script_revision': {'pattern': '^v(00[1-9]|0[1-9][0-9]|[1-9][0-9]{2})$',
                                                            'type': 'string'},
                                        'title': {'minLength': 1, 'type': 'string'},
                                        'updated': {'format': 'date-time', 'type': 'string'}},
                         'required': ['schema_version',
                                      'project_id',
                                      'title',
                                      'format',
                                      'script_revision',
                                      'entries'],
                         'title': 'project.json — Studio Production Method v1',
                         'type': 'object'},
 'publish-manifest.schema.json': {'$defs': {'productRef': {'oneOf': [{'additionalProperties': True,
                                                                      'not': {'anyOf': [{'required': ['sequence_id']},
                                                                                        {'required': ['shot_id']}]},
                                                                      'properties': {'asset_id': {'pattern': '^(chr|prp|loc|fx)-[a-z0-9-]+$',
                                                                                                  'type': 'string'},
                                                                                     'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                                                                 'type': 'string'},
                                                                                     'scope': {'const': 'asset'},
                                                                                     'step': {'$ref': '#/$defs/step'},
                                                                                     'version': {'$ref': '#/$defs/version'}},
                                                                      'required': ['scope',
                                                                                   'asset_id',
                                                                                   'step',
                                                                                   'product',
                                                                                   'version'],
                                                                      'type': 'object'},
                                                                     {'additionalProperties': True,
                                                                      'not': {'required': ['asset_id']},
                                                                      'properties': {'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                                                                 'type': 'string'},
                                                                                     'scope': {'const': 'shot'},
                                                                                     'sequence_id': {'pattern': '^sq[0-9]{3}$',
                                                                                                     'type': 'string'},
                                                                                     'shot_id': {'pattern': '^sh[0-9]{4}$',
                                                                                                 'type': 'string'},
                                                                                     'step': {'$ref': '#/$defs/step'},
                                                                                     'version': {'$ref': '#/$defs/version'}},
                                                                      'required': ['scope',
                                                                                   'sequence_id',
                                                                                   'shot_id',
                                                                                   'step',
                                                                                   'product',
                                                                                   'version'],
                                                                      'type': 'object'}]},
                                            'sha256': {'pattern': '^[0-9a-f]{64}$',
                                                       'type': 'string'},
                                            'step': {'enum': ['design',
                                                              'voice',
                                                              'visual',
                                                              'motion',
                                                              'sound',
                                                              'edit']},
                                            'version': {'pattern': '^v(00[1-9]|0[1-9][0-9]|[1-9][0-9]{2})$',
                                                        'type': 'string'}},
                                  '$id': 'https://standards.lucasai.fyi/production-method/v1/publish-manifest.schema.json',
                                  '$schema': 'https://json-schema.org/draft/2020-12/schema',
                                  'additionalProperties': True,
                                  'allOf': [{'if': {'properties': {'step': {'const': 'motion'}},
                                                    'required': ['step']},
                                             'then': {'properties': {'provenance': {'anyOf': [{'required': ['imported']},
                                                                                              {'required': ['draft_pair']}]}}}}],
                                  'properties': {'approval': {'additionalProperties': True,
                                                              'description': 'Historical evidence '
                                                                             'only. The binding '
                                                                             'authority is the '
                                                                             'verdict registry '
                                                                             'entry for the actual '
                                                                             'primary payload '
                                                                             'hash.',
                                                              'properties': {'at': {'format': 'date-time',
                                                                                    'type': 'string'},
                                                                             'by': {'type': 'string'},
                                                                             'primary_sha256': {'$ref': '#/$defs/sha256'},
                                                                             'registry': {'const': 'registries/verdicts.json'},
                                                                             'status': {'enum': ['approved']}},
                                                              'required': ['status',
                                                                           'primary_sha256'],
                                                              'type': 'object'},
                                                 'asset_id': {'pattern': '^(chr|prp|loc|fx)-[a-z0-9-]+$',
                                                              'type': 'string'},
                                                 'created': {'format': 'date-time',
                                                             'type': 'string'},
                                                 'created_by': {'type': 'string'},
                                                 'dependencies': {'description': 'Exact published '
                                                                                 'inputs pinned to '
                                                                                 'package version '
                                                                                 '+ the sha256 of '
                                                                                 'the specific '
                                                                                 'payload consumed '
                                                                                 '(payload_role, '
                                                                                 'default '
                                                                                 "'primary'). "
                                                                                 'Never work/, '
                                                                                 'aliases or URLs.',
                                                                  'items': {'additionalProperties': True,
                                                                            'properties': {'payload_role': {'default': 'primary',
                                                                                                            'enum': ['primary',
                                                                                                                     'preview',
                                                                                                                     'thumb',
                                                                                                                     'aux']},
                                                                                           'ref': {'$ref': '#/$defs/productRef'},
                                                                                           'sha256': {'$ref': '#/$defs/sha256'}},
                                                                            'required': ['ref',
                                                                                         'sha256'],
                                                                            'type': 'object'},
                                                                  'type': 'array'},
                                                 'payloads': {'items': {'additionalProperties': True,
                                                                        'properties': {'bytes': {'minimum': 0,
                                                                                                 'type': 'integer'},
                                                                                       'media': {'additionalProperties': True,
                                                                                                 'properties': {'channels': {'type': 'integer'},
                                                                                                                'duration_sec': {'type': 'number'},
                                                                                                                'fps': {'type': 'string'},
                                                                                                                'frames': {'description': 'For '
                                                                                                                                          'frameset: '
                                                                                                                                          'number '
                                                                                                                                          'of '
                                                                                                                                          'frame '
                                                                                                                                          'files '
                                                                                                                                          'listed '
                                                                                                                                          'in '
                                                                                                                                          'the '
                                                                                                                                          'frames '
                                                                                                                                          'manifest.',
                                                                                                                           'type': 'integer'},
                                                                                                                'height': {'type': 'integer'},
                                                                                                                'kind': {'enum': ['image',
                                                                                                                                  'video',
                                                                                                                                  'audio',
                                                                                                                                  'text',
                                                                                                                                  'data',
                                                                                                                                  'frameset']},
                                                                                                                'sample_rate': {'type': 'integer'},
                                                                                                                'width': {'type': 'integer'}},
                                                                                                 'required': ['kind'],
                                                                                                 'type': 'object'},
                                                                                       'mime': {'type': 'string'},
                                                                                       'path': {'description': 'Payload '
                                                                                                               'path '
                                                                                                               'relative '
                                                                                                               'to '
                                                                                                               'the '
                                                                                                               'manifest '
                                                                                                               'directory '
                                                                                                               '(canonical, '
                                                                                                               'no '
                                                                                                               'absolute '
                                                                                                               'path, '
                                                                                                               'no '
                                                                                                               "'..', "
                                                                                                               'no '
                                                                                                               'URL). '
                                                                                                               'For '
                                                                                                               "media.kind='frameset', "
                                                                                                               'path '
                                                                                                               'points '
                                                                                                               'at '
                                                                                                               'the '
                                                                                                               'frames '
                                                                                                               'manifest '
                                                                                                               'JSON '
                                                                                                               'file.',
                                                                                                'type': 'string'},
                                                                                       'role': {'enum': ['primary',
                                                                                                         'preview',
                                                                                                         'thumb',
                                                                                                         'aux']},
                                                                                       'sha256': {'$ref': '#/$defs/sha256'}},
                                                                        'required': ['path',
                                                                                     'role',
                                                                                     'sha256',
                                                                                     'bytes',
                                                                                     'mime',
                                                                                     'media'],
                                                                        'type': 'object'},
                                                              'minItems': 1,
                                                              'type': 'array'},
                                                 'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                             'type': 'string'},
                                                 'project_id': {'pattern': '^[a-z][a-z0-9-]{2,31}$',
                                                                'type': 'string'},
                                                 'provenance': {'oneOf': [{'additionalProperties': True,
                                                                           'not': {'required': ['imported']},
                                                                           'properties': {'breakdown_sha256': {'$ref': '#/$defs/sha256'},
                                                                                          'brief_sha256': {'$ref': '#/$defs/sha256'},
                                                                                          'draft_pair': {'additionalProperties': True,
                                                                                                         'description': 'Optional '
                                                                                                                        'draft '
                                                                                                                        'gate '
                                                                                                                        'evidence: '
                                                                                                                        'the '
                                                                                                                        '(still, '
                                                                                                                        'audio) '
                                                                                                                        'pair '
                                                                                                                        'this '
                                                                                                                        'clip '
                                                                                                                        'was '
                                                                                                                        'rendered '
                                                                                                                        'from '
                                                                                                                        'and '
                                                                                                                        'the '
                                                                                                                        'draft '
                                                                                                                        'model '
                                                                                                                        'recorded '
                                                                                                                        'for '
                                                                                                                        'it '
                                                                                                                        'in '
                                                                                                                        'registries/drafts.json.',
                                                                                                         'properties': {'audio_sha256': {'$ref': '#/$defs/sha256'},
                                                                                                                        'family': {'type': 'string'},
                                                                                                                        'model': {'type': 'string'},
                                                                                                                        'still_sha256': {'$ref': '#/$defs/sha256'}},
                                                                                                         'required': ['still_sha256',
                                                                                                                      'audio_sha256',
                                                                                                                      'model',
                                                                                                                      'family'],
                                                                                                         'type': 'object'},
                                                                                          'inputs': {'description': 'Exact '
                                                                                                                    'consumed '
                                                                                                                    'inputs '
                                                                                                                    'and '
                                                                                                                    'per-modality '
                                                                                                                    'slot '
                                                                                                                    'order, '
                                                                                                                    'preserved '
                                                                                                                    'after '
                                                                                                                    'scratch '
                                                                                                                    'deletion.',
                                                                                                     'items': {'additionalProperties': True,
                                                                                                               'properties': {'payload_role': {'default': 'primary',
                                                                                                                                               'enum': ['primary',
                                                                                                                                                        'preview',
                                                                                                                                                        'thumb',
                                                                                                                                                        'aux']},
                                                                                                                              'ref': {'$ref': '#/$defs/productRef'},
                                                                                                                              'role': {'minLength': 1,
                                                                                                                                       'type': 'string'},
                                                                                                                              'sha256': {'$ref': '#/$defs/sha256'},
                                                                                                                              'slot_index': {'maximum': -1,
                                                                                                                                             'type': 'integer'}},
                                                                                                               'required': ['role',
                                                                                                                            'sha256',
                                                                                                                            'slot_index'],
                                                                                                               'type': 'object'},
                                                                                                     'type': 'array'},
                                                                                          'mode': {'type': 'string'},
                                                                                          'model': {'type': 'string'},
                                                                                          'params': {'type': 'object'},
                                                                                          'prompt': {'description': 'Exact '
                                                                                                                    'submitted '
                                                                                                                    'prompt '
                                                                                                                    '(survives '
                                                                                                                    'scratch '
                                                                                                                    'deletion '
                                                                                                                    'here).',
                                                                                                     'type': 'string'},
                                                                                          'provider': {'type': 'string'},
                                                                                          'recipe': {'additionalProperties': True,
                                                                                                     'properties': {'id': {'type': 'string'},
                                                                                                                    'version': {'type': 'string'}},
                                                                                                     'required': ['id',
                                                                                                                  'version'],
                                                                                                     'type': 'object'},
                                                                                          'run_id': {'pattern': '^r-[0-9a-f]{8}$',
                                                                                                     'type': 'string'},
                                                                                          'script_revision': {'$ref': '#/$defs/version'},
                                                                                          'shot_brief_snapshot': {'type': 'string'},
                                                                                          'timing': {'additionalProperties': True,
                                                                                                     'properties': {'audio_offset_sec': {'type': 'number'},
                                                                                                                    'duration_sec': {'type': 'number'},
                                                                                                                    'frame_rate': {'type': 'string'},
                                                                                                                    'frames': {'type': 'integer'},
                                                                                                                    'rounding': {'type': 'string'},
                                                                                                                    'sample_rate': {'type': 'integer'}},
                                                                                                     'type': 'object'}},
                                                                           'required': ['script_revision',
                                                                                        'run_id',
                                                                                        'recipe',
                                                                                        'prompt',
                                                                                        'params',
                                                                                        'provider',
                                                                                        'model',
                                                                                        'mode',
                                                                                        'timing',
                                                                                        'inputs'],
                                                                           'title': 'Generated '
                                                                                    'publish (from '
                                                                                    'a run '
                                                                                    'receipt)',
                                                                           'type': 'object'},
                                                                          {'additionalProperties': True,
                                                                           'not': {'required': ['prompt']},
                                                                           'properties': {'imported': {'additionalProperties': True,
                                                                                                       'properties': {'notes': {'type': 'string'},
                                                                                                                      'origin': {'description': 'Where '
                                                                                                                                                'it '
                                                                                                                                                'came '
                                                                                                                                                'from '
                                                                                                                                                '(studio '
                                                                                                                                                'library, '
                                                                                                                                                'vendor, '
                                                                                                                                                'manual '
                                                                                                                                                'build).',
                                                                                                                                 'type': 'string'},
                                                                                                                      'origin_version': {'type': 'string'},
                                                                                                                      'rights': {'type': 'string'},
                                                                                                                      'sha256': {'$ref': '#/$defs/sha256'}},
                                                                                                       'required': ['origin',
                                                                                                                    'origin_version',
                                                                                                                    'sha256',
                                                                                                                    'rights'],
                                                                                                       'type': 'object'},
                                                                                          'script_revision': {'$ref': '#/$defs/version'}},
                                                                           'required': ['script_revision',
                                                                                        'imported'],
                                                                           'title': 'Imported / '
                                                                                    'manual '
                                                                                    'publish (no '
                                                                                    'generative '
                                                                                    'run)',
                                                                           'type': 'object'}]},
                                                 'schema_version': {'const': '1.0'},
                                                 'scope': {'enum': ['asset', 'shot']},
                                                 'sequence_id': {'pattern': '^sq[0-9]{3}$',
                                                                 'type': 'string'},
                                                 'shot_id': {'pattern': '^sh[0-9]{4}$',
                                                             'type': 'string'},
                                                 'step': {'$ref': '#/$defs/step'},
                                                 'version': {'$ref': '#/$defs/version'}},
                                  'required': ['schema_version',
                                               'project_id',
                                               'scope',
                                               'step',
                                               'product',
                                               'version',
                                               'created',
                                               'payloads',
                                               'dependencies',
                                               'provenance'],
                                  'title': 'publish/<step>/<product>/vNNN/manifest.json — Studio '
                                           'Production Method v1',
                                  'type': 'object'},
 'run-receipt.schema.json': {'$defs': {'productRef': {'oneOf': [{'additionalProperties': True,
                                                                 'not': {'anyOf': [{'required': ['sequence_id']},
                                                                                   {'required': ['shot_id']}]},
                                                                 'properties': {'asset_id': {'pattern': '^(chr|prp|loc|fx)-[a-z0-9-]+$',
                                                                                             'type': 'string'},
                                                                                'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                                                            'type': 'string'},
                                                                                'scope': {'const': 'asset'},
                                                                                'step': {'$ref': '#/$defs/step'},
                                                                                'version': {'$ref': '#/$defs/version'}},
                                                                 'required': ['scope',
                                                                              'asset_id',
                                                                              'step',
                                                                              'product',
                                                                              'version'],
                                                                 'type': 'object'},
                                                                {'additionalProperties': True,
                                                                 'not': {'required': ['asset_id']},
                                                                 'properties': {'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                                                            'type': 'string'},
                                                                                'scope': {'const': 'shot'},
                                                                                'sequence_id': {'pattern': '^sq[0-9]{3}$',
                                                                                                'type': 'string'},
                                                                                'shot_id': {'pattern': '^sh[0-9]{4}$',
                                                                                            'type': 'string'},
                                                                                'step': {'$ref': '#/$defs/step'},
                                                                                'version': {'$ref': '#/$defs/version'}},
                                                                 'required': ['scope',
                                                                              'sequence_id',
                                                                              'shot_id',
                                                                              'step',
                                                                              'product',
                                                                              'version'],
                                                                 'type': 'object'}]},
                                       'sha256': {'pattern': '^[0-9a-f]{64}$', 'type': 'string'},
                                       'step': {'enum': ['design',
                                                         'voice',
                                                         'visual',
                                                         'motion',
                                                         'sound',
                                                         'edit']},
                                       'version': {'pattern': '^v(00[1-9]|0[1-9][0-9]|[1-9][0-9]{2})$',
                                                   'type': 'string'}},
                             '$id': 'https://standards.lucasai.fyi/production-method/v1/run-receipt.schema.json',
                             '$schema': 'https://json-schema.org/draft/2020-12/schema',
                             'additionalProperties': True,
                             'properties': {'asset_id': {'pattern': '^(chr|prp|loc|fx)-[a-z0-9-]+$',
                                                         'type': 'string'},
                                            'cost_reported': {'type': 'number'},
                                            'created': {'format': 'date-time', 'type': 'string'},
                                            'inputs': {'items': {'additionalProperties': True,
                                                                 'properties': {'path': {'type': 'string'},
                                                                                'payload_role': {'default': 'primary',
                                                                                                 'enum': ['primary',
                                                                                                          'preview',
                                                                                                          'thumb',
                                                                                                          'aux']},
                                                                                'ref': {'$ref': '#/$defs/productRef'},
                                                                                'role': {'minLength': 1,
                                                                                         'type': 'string'},
                                                                                'sha256': {'$ref': '#/$defs/sha256'},
                                                                                'slot_index': {'description': 'Per-modality '
                                                                                                              'ordered '
                                                                                                              'slot '
                                                                                                              'index '
                                                                                                              'sent '
                                                                                                              'to '
                                                                                                              'the '
                                                                                                              'model; '
                                                                                                              'negative '
                                                                                                              '(-1 '
                                                                                                              '= '
                                                                                                              'first '
                                                                                                              'slot '
                                                                                                              'of '
                                                                                                              'that '
                                                                                                              'modality).',
                                                                                               'maximum': -1,
                                                                                               'type': 'integer'}},
                                                                 'required': ['role',
                                                                              'sha256',
                                                                              'slot_index'],
                                                                 'type': 'object'},
                                                       'type': 'array'},
                                            'job_id': {'type': 'string'},
                                            'mode': {'type': 'string'},
                                            'model': {'type': 'string'},
                                            'notes': {'type': 'string'},
                                            'outputs': {'items': {'additionalProperties': True,
                                                                  'properties': {'bytes': {'minimum': 0,
                                                                                           'type': 'integer'},
                                                                                 'kind': {'enum': ['image',
                                                                                                   'video',
                                                                                                   'audio',
                                                                                                   'text',
                                                                                                   'data',
                                                                                                   'frameset']},
                                                                                 'path': {'description': 'Path '
                                                                                                         'relative '
                                                                                                         'to '
                                                                                                         'the '
                                                                                                         'run '
                                                                                                         'directory.',
                                                                                          'type': 'string'},
                                                                                 'sha256': {'$ref': '#/$defs/sha256'}},
                                                                  'required': ['path',
                                                                               'sha256',
                                                                               'bytes',
                                                                               'kind'],
                                                                  'type': 'object'},
                                                        'type': 'array'},
                                            'params': {'description': 'Exact submitted parameters.',
                                                       'type': 'object'},
                                            'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                        'type': 'string'},
                                            'prompt': {'description': 'Exact prompt submitted to '
                                                                      'the generative layer.',
                                                       'type': 'string'},
                                            'provider': {'type': 'string'},
                                            'recipe': {'additionalProperties': True,
                                                       'properties': {'id': {'type': 'string'},
                                                                      'version': {'type': 'string'}},
                                                       'required': ['id', 'version'],
                                                       'type': 'object'},
                                            'run_id': {'pattern': '^r-[0-9a-f]{8}$',
                                                       'type': 'string'},
                                            'schema_version': {'const': '1.0'},
                                            'scope': {'enum': ['asset', 'shot']},
                                            'seed': {'type': ['integer', 'string', 'null']},
                                            'sequence_id': {'pattern': '^sq[0-9]{3}$',
                                                            'type': 'string'},
                                            'shot_id': {'pattern': '^sh[0-9]{4}$',
                                                        'type': 'string'},
                                            'status': {'enum': ['completed', 'failed', 'partial']},
                                            'step': {'$ref': '#/$defs/step'},
                                            'timing': {'additionalProperties': True,
                                                       'description': 'Timing conversions actually '
                                                                      'applied (source frame '
                                                                      'rate/sample rate → provider '
                                                                      'units, offsets).',
                                                       'properties': {'audio_offset_sec': {'type': 'number'},
                                                                      'duration_sec': {'type': 'number'},
                                                                      'frame_rate': {'type': 'string'},
                                                                      'frames': {'type': 'integer'},
                                                                      'rounding': {'type': 'string'},
                                                                      'sample_rate': {'type': 'integer'}},
                                                       'type': 'object'},
                                            'workflow_id': {'type': 'string'}},
                             'required': ['schema_version',
                                          'run_id',
                                          'created',
                                          'scope',
                                          'step',
                                          'status',
                                          'provider',
                                          'model',
                                          'mode',
                                          'recipe',
                                          'prompt',
                                          'params',
                                          'inputs',
                                          'outputs'],
                             'title': 'work/<step>/<run_id>/run.json — Studio Production Method v1',
                             'type': 'object'},
 'shot.schema.json': {'$defs': {'beatRef': {'additionalProperties': False,
                                            'properties': {'beat_id': {'pattern': '^bt[0-9]{3}$',
                                                                       'type': 'string'},
                                                           'scene_id': {'pattern': '^sc[0-9]{3}$',
                                                                        'type': 'string'}},
                                            'required': ['scene_id', 'beat_id'],
                                            'type': 'object'},
                                'productRef': {'oneOf': [{'additionalProperties': True,
                                                          'not': {'anyOf': [{'required': ['sequence_id']},
                                                                            {'required': ['shot_id']}]},
                                                          'properties': {'asset_id': {'pattern': '^(chr|prp|loc|fx)-[a-z0-9-]+$',
                                                                                      'type': 'string'},
                                                                         'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                                                     'type': 'string'},
                                                                         'scope': {'const': 'asset'},
                                                                         'step': {'$ref': '#/$defs/step'},
                                                                         'version': {'$ref': '#/$defs/version'}},
                                                          'required': ['scope',
                                                                       'asset_id',
                                                                       'step',
                                                                       'product',
                                                                       'version'],
                                                          'type': 'object'},
                                                         {'additionalProperties': True,
                                                          'not': {'required': ['asset_id']},
                                                          'properties': {'product': {'pattern': '^[a-z][a-z0-9-]{0,31}$',
                                                                                     'type': 'string'},
                                                                         'scope': {'const': 'shot'},
                                                                         'sequence_id': {'pattern': '^sq[0-9]{3}$',
                                                                                         'type': 'string'},
                                                                         'shot_id': {'pattern': '^sh[0-9]{4}$',
                                                                                     'type': 'string'},
                                                                         'step': {'$ref': '#/$defs/step'},
                                                                         'version': {'$ref': '#/$defs/version'}},
                                                          'required': ['scope',
                                                                       'sequence_id',
                                                                       'shot_id',
                                                                       'step',
                                                                       'product',
                                                                       'version'],
                                                          'type': 'object'}]},
                                'step': {'enum': ['design',
                                                  'voice',
                                                  'visual',
                                                  'motion',
                                                  'sound',
                                                  'edit']},
                                'version': {'pattern': '^v(00[1-9]|0[1-9][0-9]|[1-9][0-9]{2})$',
                                            'type': 'string'}},
                      '$id': 'https://standards.lucasai.fyi/production-method/v1/shot.schema.json',
                      '$schema': 'https://json-schema.org/draft/2020-12/schema',
                      'additionalProperties': True,
                      'properties': {'acceptance_checks': {'items': {'type': 'string'},
                                                           'type': 'array'},
                                     'beats': {'description': 'Optional story-beat annotations '
                                                              'used by this shot, scoped by scene.',
                                               'items': {'$ref': '#/$defs/beatRef'},
                                               'type': 'array',
                                               'uniqueItems': True},
                                     'brief': {'description': 'Creative brief: prose string, or '
                                                              "{md: '<file in shot dir>'} pointing "
                                                              'at a markdown brief.',
                                               'oneOf': [{'minLength': 1, 'type': 'string'},
                                                         {'additionalProperties': True,
                                                          'properties': {'md': {'pattern': '^[a-z0-9][a-z0-9._-]{0,63}\\.md$',
                                                                                'type': 'string'}},
                                                          'required': ['md'],
                                                          'type': 'object'}]},
                                     'created': {'format': 'date-time', 'type': 'string'},
                                     'editorial_order': {'description': 'Planning hint / snapshot '
                                                                        'only. The editorial '
                                                                        'timeline is the cut of '
                                                                        'record.',
                                                         'minimum': 0,
                                                         'type': 'integer'},
                                     'handles_frames': {'additionalProperties': True,
                                                        'properties': {'head': {'minimum': 0,
                                                                                'type': 'integer'},
                                                                       'tail': {'minimum': 0,
                                                                                'type': 'integer'}},
                                                        'type': 'object'},
                                     'inputs': {'items': {'additionalProperties': True,
                                                          'properties': {'note': {'type': 'string'},
                                                                         'payload_role': {'default': 'primary',
                                                                                          'enum': ['primary',
                                                                                                   'preview',
                                                                                                   'thumb',
                                                                                                   'aux']},
                                                                         'ref': {'$ref': '#/$defs/productRef'},
                                                                         'role': {'minLength': 1,
                                                                                  'type': 'string'},
                                                                         'sha256': {'pattern': '^[0-9a-f]{64}$',
                                                                                    'type': 'string'}},
                                                          'required': ['role', 'ref', 'sha256'],
                                                          'type': 'object'},
                                                'type': 'array'},
                                     'planned_length_frames': {'minimum': 1, 'type': 'integer'},
                                     'retired': {'description': 'True when the shot is retired; '
                                                                'the record and its id stay in '
                                                                'place.',
                                                 'type': 'boolean'},
                                     'scene_refs': {'items': {'pattern': '^sc[0-9]{3}$',
                                                              'type': 'string'},
                                                    'minItems': 1,
                                                    'type': 'array',
                                                    'uniqueItems': True},
                                     'schema_version': {'const': '1.0'},
                                     'sequence_id': {'pattern': '^sq[0-9]{3}$', 'type': 'string'},
                                     'shot_id': {'pattern': '^sh[0-9]{4}$', 'type': 'string'},
                                     'tasks': {'items': {'additionalProperties': True,
                                                         'properties': {'note': {'type': 'string'},
                                                                        'status': {'enum': ['todo',
                                                                                            'in-progress',
                                                                                            'review',
                                                                                            'approved',
                                                                                            'blocked']},
                                                                        'step': {'$ref': '#/$defs/step'}},
                                                         'required': ['step'],
                                                         'type': 'object'},
                                               'type': 'array'},
                                     'title': {'type': 'string'}},
                      'required': ['schema_version',
                                   'shot_id',
                                   'sequence_id',
                                   'scene_refs',
                                   'editorial_order',
                                   'planned_length_frames',
                                   'inputs',
                                   'tasks',
                                   'acceptance_checks'],
                      'title': 'shot.json — Studio Production Method v1',
                      'type': 'object'},
 'verdicts.schema.json': {'$id': 'https://standards.lucasai.fyi/production-method/v1/verdicts.schema.json',
                          '$schema': 'https://json-schema.org/draft/2020-12/schema',
                          'additionalProperties': True,
                          'properties': {'entries': {'additionalProperties': {'additionalProperties': True,
                                                                              'properties': {'at': {'format': 'date-time',
                                                                                                    'type': 'string'},
                                                                                             'by': {'type': 'string'},
                                                                                             'keeper': {'description': 'Durable '
                                                                                                                       'copy '
                                                                                                                       'location '
                                                                                                                       'of '
                                                                                                                       'the '
                                                                                                                       'approved '
                                                                                                                       'payload '
                                                                                                                       '(relative '
                                                                                                                       'project '
                                                                                                                       'path '
                                                                                                                       'or '
                                                                                                                       'absolute '
                                                                                                                       'path).',
                                                                                                        'type': 'string'},
                                                                                             'name': {'type': 'string'},
                                                                                             'note': {'type': 'string'},
                                                                                             'path': {'type': 'string'},
                                                                                             'verdict': {'enum': ['approved',
                                                                                                                  'rejected',
                                                                                                                  'revoked']}},
                                                                              'required': ['verdict'],
                                                                              'type': 'object'},
                                                     'description': 'Keyed by the sha256 of the '
                                                                    'payload being judged. Verdict '
                                                                    'statuses: approved (usable '
                                                                    'for new consumption), '
                                                                    'rejected (artistically '
                                                                    'declined), revoked '
                                                                    '(rights/safety withdrawal). '
                                                                    'Rejected and revoked both '
                                                                    'block new use.',
                                                     'propertyNames': {'pattern': '^[0-9a-f]{64}$'},
                                                     'type': 'object'},
                                         'schema_version': {'const': '1.0'}},
                          'required': ['schema_version', 'entries'],
                          'title': 'registries/verdicts.json — Studio Production Method v1 '
                                   '(approval / curation truth)',
                          'type': 'object'}}
# <<SCHEMAS-BUNDLE-END>>

STEPS = ("design", "voice", "visual", "motion", "sound", "edit")
RE_SEQ = re.compile(r"^sq[0-9]{3}$")
RE_SHOT = re.compile(r"^sh[0-9]{4}$")
RE_ASSET = re.compile(r"^(chr|prp|loc|fx)-[a-z0-9-]+$")
RE_VER = re.compile(r"^v(00[1-9]|0[1-9][0-9]|[1-9][0-9]{2})$")
RE_RUN = re.compile(r"^r-[0-9a-f]{8}$")
RE_PKG = re.compile(r"^[a-z0-9][a-z0-9-]{1,47}$")
RE_PRODUCT = re.compile(r"^[a-z][a-z0-9-]{0,31}$")
AUX_ROLES = ("preview", "thumb", "aux")
ROLES = ("primary",) + AUX_ROLES

FAILED = object()  # sentinel: JSON parse failure (distinct from a parsed null)


def deep_equal(a, b) -> bool:
    """Type-strict structural equality (24 != 24.0, True != 1, dict key sets must match)."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(deep_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(deep_equal(x, y) for x, y in zip(a, b))
    return a == b


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_rel(rel: object) -> bool:
    if not isinstance(rel, str) or not rel:
        return False
    if rel.startswith("/") or "://" in rel or "\\" in rel or "\x00" in rel:
        return False
    if any(part in ("..", "", ".") for part in Path(rel).parts):
        return False
    return rel == Path(rel).as_posix()


def resolve_under(base: Path, rel: str) -> Path | None:
    if not safe_rel(rel):
        return None
    p = (base / rel).resolve()
    try:
        p.relative_to(base.resolve())
    except ValueError:
        return None
    return p


def ref_key(ref: dict) -> tuple:
    if ref.get("scope") == "asset":
        return ("asset", ref.get("asset_id"), ref.get("step"), ref.get("product"), ref.get("version"))
    return ("shot", ref.get("sequence_id"), ref.get("shot_id"), ref.get("step"), ref.get("product"), ref.get("version"))


def fmt_key(k: tuple) -> str:
    return "/".join(str(x) for x in k)


def dot_allowed(name: str) -> bool:
    """Dot-prefixed entries the standard permits inside publish/ trees."""
    return name.startswith(".staging-") or name in (".lock", ".burned")


def payload_by_role(manifest: dict, role: str = "primary") -> dict | None:
    for p in manifest.get("payloads") or []:
        if p.get("role") == role:
            return p
    return None


class Ctx:
    def __init__(self, root: Path, level: str, historical: bool):
        self.root = root
        self.level = level
        self.historical = historical
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self._validators: dict[str, Draft202012Validator] = {}
        self.verdicts: dict = {}
        self.drafts: dict | None = None
        self.model_families: dict = {}
        self.packages: dict[tuple, dict] = {}
        self.run_ids: dict[str, str] = {}
        self.run_receipts: dict[str, dict] = {}
        self.assets: dict[str, dict] = {}
        self.scenes: dict[str, dict] = {}
        self.shots: dict[tuple, dict] = {}
        self.project: dict = {}

    def err(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    def gated_error(self, msg: str) -> None:
        if self.historical:
            self.warn(msg + " [historical mode: integrity still verified]")
        else:
            self.err(msg)

    def validator(self, name: str) -> Draft202012Validator:
        if name not in self._validators:
            p = SCHEMAS / name
            if p.is_file():
                sch = json.loads(p.read_text())
            else:
                # single-file installs (skills hub) fetch only .md/.py — fall back to the embedded
                # schemas bundle (regenerated by examples/build_schema_bundle.py) then the side file
                if name in _EMBEDDED_SCHEMAS:
                    sch = _EMBEDDED_SCHEMAS[name]
                else:
                    import importlib.util
                    spec = importlib.util.spec_from_file_location("spms_schemas_bundle", HERE / "schemas_bundle.py")
                    if spec is None or spec.loader is None:
                        raise FileNotFoundError(f"schema {name} not found and no embedded/bundled schemas")
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    sch = mod.SCHEMAS[name]
            Draft202012Validator.check_schema(sch)
            self._validators[name] = Draft202012Validator(sch)
        return self._validators[name]

    def check_schema(self, doc, schema_name: str, label: str) -> bool:
        sv = self.validator(schema_name)
        errs = sorted(sv.iter_errors(doc), key=lambda e: [str(x) for x in e.absolute_path])
        if not errs:
            return True
        for e in errs[:12]:
            loc = "/".join(str(x) for x in e.absolute_path) or "(root)"
            self.err(f"{label}: schema violation at {loc}: {e.message}")
        if len(errs) > 12:
            self.err(f"{label}: … {len(errs) - 12} more schema violation(s)")
        return False

    def load(self, path: Path, label: str):
        try:
            return json.loads(path.read_text())
        except Exception as exc:  # noqa: BLE001
            self.err(f"{label}: unreadable JSON ({exc})")
            return FAILED

    def load_schema(self, path: Path, schema_name: str, label: str):
        """Load + schema-check; returns doc, or FAILED if unreadable/schema-invalid."""
        doc = self.load(path, label)
        if doc is FAILED:
            return FAILED
        if not self.check_schema(doc, schema_name, label):
            return FAILED
        return doc

    def ts(self, value, label: str, key: str) -> None:
        """Validate a schema-declared timestamp field."""
        if value is None:
            return
        if not isinstance(value, str):
            return  # schema reports the type error
        s = value[:-1] + "+00:00" if value.endswith("Z") else value
        try:
            d = _dt.datetime.fromisoformat(s)
        except ValueError:
            self.err(f"{label}: '{key}' is not valid ISO-8601: {value}")
            return
        if d.tzinfo is None:
            self.err(f"{label}: '{key}' timestamp lacks timezone: {value}")

    # ---- approval gate -----------------------------------------------------
    def gate_verdict(self, sha: str | None, label: str) -> None:
        verdict = (self.verdicts.get(sha or "") or {}).get("verdict")
        if verdict == "approved":
            return
        if verdict in ("rejected", "revoked"):
            self.gated_error(f"{label}: payload {str(sha)[:12]}… verdict is {verdict.upper()} — blocked for new use")
        else:
            self.gated_error(f"{label}: no verdict in registries/verdicts.json for payload {str(sha)[:12]}… (approved required)")

    # ---- shared pinned-ref resolver (shot, dependency, receipt, cast, delivery)
    def check_ref(self, ref: dict, label: str, expect_sha: str | None = None, role: str = "primary") -> dict | None:
        key = ref_key(ref)
        pkg = self.packages.get(key)
        if pkg is None:
            self.err(f"{label}: reference does not resolve to a publish package: {ref}")
            return None
        manifest = pkg["manifest"]
        for k in ("step", "product", "version", "scope"):
            if manifest.get(k) != ref.get(k):
                self.err(f"{label}: manifest {k}={manifest.get(k)} != ref {ref.get(k)}")
        if ref.get("scope") == "asset" and manifest.get("asset_id") != ref.get("asset_id"):
            self.err(f"{label}: manifest asset_id {manifest.get('asset_id')} != ref {ref.get('asset_id')}")
        if ref.get("scope") == "shot" and (manifest.get("shot_id") != ref.get("shot_id") or manifest.get("sequence_id") != ref.get("sequence_id")):
            self.err(f"{label}: manifest shot/sequence mismatch for {ref}")
        if role not in ROLES:
            self.err(f"{label}: unknown payload_role {role!r}")
            return pkg
        sel = payload_by_role(manifest, role)
        if sel is None:
            self.err(f"{label}: referenced package {fmt_key(key)} has no payload with role '{role}'")
            return pkg
        if expect_sha is not None and sel.get("sha256") != expect_sha:
            self.err(f"{label}: pinned sha256 {str(expect_sha)[:12]}… != package {role} payload sha {str(sel.get('sha256'))[:12]}…")
        # gate on the bytes actually selected
        if pkg.get("payload_verified", {}).get(sel.get("path")):
            pass
        self.gate_verdict(sel.get("sha256"), f"{label} [{role}]")
        return pkg


# ---------------------------------------------------------------------------
def validate_project(ctx: Ctx) -> None:
    root = ctx.root
    pj = root / "project.json"
    if not pj.is_file():
        ctx.err(f"project.json missing at {root}")
        return
    proj = ctx.load_schema(pj, "project.schema.json", "project.json")
    if proj is FAILED:
        return
    ctx.ts(proj.get("created"), "project.json", "created")
    ctx.ts(proj.get("updated"), "project.json", "updated")
    ctx.project = proj
    pid = proj["project_id"]
    products = proj.get("products")
    ctx.model_families = proj.get("model_families") or {}

    pj_md = root / "project.md"
    if not pj_md.is_file() or pj_md.stat().st_size == 0:
        ctx.err("project.md missing or empty (required for L1)")
    if not (root / "writing" / "script" / proj["script_revision"] / "script.md").is_file():
        ctx.err(f"script revision file missing: writing/script/{proj['script_revision']}/script.md")

    # ---- registries (canonical fixed paths) --------------------------------
    regs: dict = {}
    for name in ("verdicts", "cast", "drafts"):
        rel = f"registries/{name}.json"
        p = root / rel
        if not p.is_file():
            ctx.err(f"registry missing: {rel}")
            regs[name] = None
            continue
        doc = ctx.load_schema(p, f"{name}.schema.json", rel)
        regs[name] = None if doc is FAILED else doc
    if regs.get("verdicts") is not None:
        ctx.verdicts = regs["verdicts"].get("entries") or {}
        for vsha, ve in ctx.verdicts.items():
            if isinstance(ve, dict):
                ctx.ts(ve.get("at"), "registries/verdicts.json", "at")
                if ve.get("verdict") == "approved" and ve.get("keeper") and not str(ve["keeper"]).startswith("/"):
                    kp = resolve_under(root, str(ve["keeper"]))
                    if kp is None:
                        ctx.err(f"registries/verdicts.json: unsafe keeper path for {vsha[:12]}…")
                    elif kp.is_file():
                        if sha256(kp) != vsha:
                            ctx.err(f"registries/verdicts.json: keeper copy for {vsha[:12]}… does not match the approved hash")
                    else:
                        ctx.warn(f"registries/verdicts.json: keeper copy missing for approved {vsha[:12]}…")
    if regs.get("drafts") is not None:
        ctx.drafts = regs["drafts"].get("entries") or {}
    # drafts registry checks
    for dk, de in (ctx.drafts or {}).items():
        if not isinstance(de, dict):
            continue
        ctx.ts(de.get("recorded_at"), "registries/drafts.json", "recorded_at")
        want = f"{de.get('still_sha256')}:{de.get('audio_sha256')}"
        if dk != want:
            ctx.err(f"registries/drafts.json: entry key {dk[:24]}… != '<still_sha256>:<audio_sha256>' ({want[:24]}…)")
        sw = de.get("approved_model_switch")
        if isinstance(sw, dict):
            ctx.ts(sw.get("at"), "registries/drafts.json", "at")
    for slug, rel in ((proj.get("entries") or {}).get("extra_registries") or {}).items():
        p = root / rel
        if not p.is_file():
            ctx.err(f"extra registry declared but missing: {rel}")
        else:
            rdoc = ctx.load(p, rel)
            if rdoc is not FAILED and not isinstance(rdoc, dict):
                ctx.err(f"{rel}: extra registry must be a JSON object (got {type(rdoc).__name__}; null/array rejected)")

    # ---- breakdown (structure) ---------------------------------------------
    bd_path = root / proj["entries"]["breakdown"]
    breakdown = None
    if not bd_path.is_file():
        ctx.err("breakdown.json missing")
    else:
        doc = ctx.load_schema(bd_path, "breakdown.schema.json", "breakdown.json")
        if doc is not FAILED:
            breakdown = doc
    if breakdown is not None:
        if breakdown.get("project_id") != pid:
            ctx.err(f"breakdown.json project_id {breakdown.get('project_id')} != {pid}")
        if breakdown.get("script_revision") != proj["script_revision"]:
            ctx.err("breakdown.json script_revision differs from project.json script_revision")
        for s in breakdown.get("scenes", []):
            sid = s["scene_id"]
            if sid in ctx.scenes:
                ctx.err(f"breakdown.json: duplicate scene_id {sid}")
            ctx.scenes[sid] = s
            cue_ids, beat_ids = set(), set()
            for b in s.get("beats", []):
                if b["beat_id"] in beat_ids:
                    ctx.err(f"breakdown {sid}: duplicate beat_id {b['beat_id']}")
                beat_ids.add(b["beat_id"])
            for c in s.get("cues", []):
                if c["cue_id"] in cue_ids:
                    ctx.err(f"breakdown {sid}: duplicate cue_id {c['cue_id']}")
                cue_ids.add(c["cue_id"])
                bid = c.get("beat_id")
                if bid and bid not in beat_ids:
                    ctx.err(f"breakdown {sid} cue {c['cue_id']}: beat_id {bid} not declared in scene beats[]")
            seen_shots = set()
            for ref in s.get("shots", []):
                k = (ref["sequence_id"], ref["shot_id"])
                if k in seen_shots:
                    ctx.err(f"breakdown {sid}: duplicate shot reference {k[0]}/{k[1]}")
                seen_shots.add(k)

    # ---- assets ------------------------------------------------------------
    assets_dir = root / "assets"
    if assets_dir.is_dir():
        for ad in sorted(assets_dir.iterdir()):
            if not ad.is_dir():
                ctx.err(f"{ad.relative_to(root)}: unexpected non-directory entry")
                continue
            if not RE_ASSET.match(ad.name):
                ctx.err(f"assets/{ad.name}: invalid asset folder name")
            ap = ad / "asset.json"
            if not ap.is_file():
                ctx.err(f"assets/{ad.name}: asset.json missing")
                continue
            doc = ctx.load_schema(ap, "asset.schema.json", f"assets/{ad.name}/asset.json")
            if doc is FAILED:
                continue
            ctx.ts(doc.get("created"), f"assets/{ad.name}/asset.json", "created")
            if doc.get("asset_id") != ad.name:
                ctx.err(f"assets/{ad.name}/asset.json: asset_id {doc.get('asset_id')} != folder {ad.name}")
            prefix = ad.name.split("-", 1)[0]
            if doc.get("type") != prefix:
                ctx.err(f"assets/{ad.name}/asset.json: type '{doc.get('type')}' != id prefix '{prefix}'")
            if doc.get("sheet"):
                sp = resolve_under(ad, doc["sheet"])
                if sp is None or not sp.is_file():
                    ctx.err(f"assets/{ad.name}: sheet file missing: {doc['sheet']}")
            ctx.assets[ad.name] = doc
    else:
        ctx.err("assets/ directory missing")

    for sid, s in ctx.scenes.items():
        reqs = s.get("requirements") or {}
        for a in list(reqs.get("cast", [])) + list(reqs.get("props", [])) + list(reqs.get("locations", [])) + list(reqs.get("fx", [])):
            if a not in ctx.assets:
                ctx.err(f"breakdown {sid}: required asset missing: assets/{a}/asset.json")
        for c in s.get("cues", []):
            sp = c.get("speaker")
            if sp and sp not in ctx.assets:
                ctx.err(f"breakdown {sid} cue {c['cue_id']}: unknown speaker asset {sp}")

    # ---- shots (structure) --------------------------------------------------
    seq_dir = root / "sequences"
    if seq_dir.is_dir():
        for sq in sorted(seq_dir.iterdir()):
            if not sq.is_dir():
                ctx.err(f"{sq.relative_to(root)}: unexpected non-directory entry")
                continue
            if not RE_SEQ.match(sq.name):
                ctx.err(f"sequences/{sq.name}: invalid sequence id")
            shots_dir = sq / "shots"
            if not shots_dir.is_dir():
                ctx.err(f"sequences/{sq.name}: shots/ missing")
                continue
            for sh in sorted(shots_dir.iterdir()):
                if not sh.is_dir():
                    ctx.err(f"{sh.relative_to(root)}: unexpected non-directory entry")
                    continue
                if not RE_SHOT.match(sh.name):
                    ctx.err(f"{sh.relative_to(root)}: invalid shot id folder")
                sp = sh / "shot.json"
                if not sp.is_file():
                    ctx.err(f"{sh.relative_to(root)}: shot.json missing")
                    continue
                doc = ctx.load_schema(sp, "shot.schema.json", f"{sh.relative_to(root)}/shot.json")
                if doc is FAILED:
                    continue
                ctx.ts(doc.get("created"), f"{sh.relative_to(root)}/shot.json", "created")
                if doc.get("shot_id") != sh.name:
                    ctx.err(f"{sp}: shot_id {doc.get('shot_id')} != folder {sh.name}")
                if doc.get("sequence_id") != sq.name:
                    ctx.err(f"{sp}: sequence_id {doc.get('sequence_id')} != folder {sq.name}")
                key = (doc["sequence_id"], doc["shot_id"])
                if key in ctx.shots:
                    ctx.err(f"{sp}: duplicate shot identity {key}")
                ctx.shots[key] = doc
                for sref in doc.get("scene_refs", []):
                    if sref not in ctx.scenes:
                        ctx.err(f"{sp}: scene_ref {sref} not in breakdown")
                for bref in doc.get("beats") or []:
                    sc = ctx.scenes.get(bref["scene_id"])
                    if sc is None:
                        ctx.err(f"{sp}: beat {bref['beat_id']} references unknown scene {bref['scene_id']}")
                        continue
                    if bref["scene_id"] not in doc.get("scene_refs", []):
                        ctx.err(f"{sp}: beat scene {bref['scene_id']} is not in this shot's scene_refs")
                    elif bref["beat_id"] not in {b["beat_id"] for b in sc.get("beats", [])}:
                        ctx.err(f"{sp}: beat {bref['scene_id']}/{bref['beat_id']} not declared in scene beats[]")
                brief = doc.get("brief")
                if isinstance(brief, dict) and brief.get("md"):
                    bp = resolve_under(sh, brief["md"])
                    if bp is None or not bp.is_file():
                        ctx.err(f"{sp}: brief file missing: {brief['md']}")
    else:
        ctx.err("sequences/ directory missing")

    # scene <-> shot membership on triples (scene_id, sequence_id, shot_id) both ways
    listed3 = {(sid, r["sequence_id"], r["shot_id"]) for sid, s in ctx.scenes.items() for r in s.get("shots", [])}
    cited3 = {(sref, seq, sh) for (seq, sh), doc in ctx.shots.items() for sref in doc.get("scene_refs", []) if sref in ctx.scenes}
    for sid, seq, sh in sorted(listed3 - cited3):
        if not (seq, sh) in ctx.shots:
            ctx.err(f"breakdown {sid}: shot {seq}/{sh} has no sequences/{seq}/shots/{sh}/shot.json")
        else:
            ctx.err(f"breakdown {sid} lists shot {seq}/{sh} but that shot's scene_refs omit {sid}")
    for sid, seq, sh in sorted(cited3 - listed3):
        ctx.err(f"shot {seq}/{sh} cites scene {sid} but breakdown scene.shots does not list {seq}/{sh}")
    for (seq, sh), doc in ctx.shots.items():
        for sref in doc.get("scene_refs", []):
            if sref not in ctx.scenes:
                ctx.err(f"shot {seq}/{sh} cites unknown scene {sref}")

    # ---- publish packages: discovery (assets + shots), dot-dirs skipped ----
    bases: list[Path] = []
    if assets_dir.is_dir():
        bases += [ad for ad in sorted(assets_dir.iterdir()) if ad.is_dir() and not ad.name.startswith(".")]
    if seq_dir.is_dir():
        for sq in sorted(seq_dir.iterdir()):
            if sq.is_dir() and not sq.name.startswith(".") and (sq / "shots").is_dir():
                bases += [sh for sh in sorted((sq / "shots").iterdir()) if sh.is_dir() and not sh.name.startswith(".")]
    for b in bases:
        pub = b / "publish"
        if not pub.exists():
            continue
        if not pub.is_dir():
            ctx.err(f"{pub.relative_to(root)}: not a directory")
            continue
        for stepd in sorted(pub.iterdir()):
            if stepd.name.startswith("."):
                if dot_allowed(stepd.name):
                    continue
                ctx.err(f"{stepd.relative_to(root)}: unexpected dot entry in publish/ (only .staging-*, .lock, .burned allowed)")
                continue
            if not stepd.is_dir() or stepd.name not in STEPS:
                ctx.err(f"{stepd.relative_to(root)}: unexpected entry in publish/ (expected step folder)")
                continue
            for prodd in sorted(stepd.iterdir()):
                if prodd.name.startswith("."):
                    if dot_allowed(prodd.name):
                        continue
                    ctx.err(f"{prodd.relative_to(root)}: unexpected dot entry in publish/<step>/")
                    continue
                if not prodd.is_dir() or not RE_PRODUCT.match(prodd.name):
                    ctx.err(f"{prodd.relative_to(root)}: unexpected entry in publish/<step>/ (expected product folder)")
                    continue
                for verd in sorted(prodd.iterdir()):
                    if verd.name.startswith("."):
                        if dot_allowed(verd.name):
                            continue
                        ctx.err(f"{verd.relative_to(root)}: unexpected dot entry in publish/<step>/<product>/")
                        continue
                    if not verd.is_dir() or not RE_VER.match(verd.name):
                        ctx.err(f"{verd.relative_to(root)}: unexpected entry in publish/<step>/<product>/ (expected vNNN/)")
                        continue
                    check_package(ctx, verd, products)

    for key, pkg in ctx.packages.items():
        label = pkg["label"]
        for dep in pkg["manifest"].get("dependencies") or []:
            ctx.check_ref(dep.get("ref") or {}, f"{label} dependency", expect_sha=dep.get("sha256"), role=dep.get("payload_role", "primary"))
        for inp in (pkg["manifest"].get("provenance") or {}).get("inputs") or []:
            if isinstance(inp, dict) and inp.get("ref") is not None:
                ctx.check_ref(inp["ref"], f"{label} provenance input '{inp.get('role')}'",
                              expect_sha=inp.get("sha256"), role=inp.get("payload_role", "primary"))
    check_package_graph(ctx)

    # ---- shot inputs: pinned + gated ----------------------------------------
    for k, doc in ctx.shots.items():
        for inp in doc.get("inputs", []):
            ctx.check_ref(inp.get("ref") or {}, f"shot {k[0]}/{k[1]} input '{inp.get('role')}'",
                          expect_sha=inp.get("sha256"), role=inp.get("payload_role", "primary"))

    # ---- cast bindings -------------------------------------------------------
    for cid, cdoc in ((regs.get("cast") or {}).get("characters") or {}).items():
        if cid not in ctx.assets:
            ctx.err(f"cast.json: character {cid} has no assets/{cid}/asset.json")
        for arr in ("stills", "audio"):
            for b in cdoc.get(arr) or []:
                ctx.check_ref(b.get("ref") or {}, f"cast.json {cid}.{arr}", expect_sha=b.get("sha256"), role=b.get("payload_role", "primary"))

    # ---- drafts registry refs ----------------------------------------------
    for dk, de in (ctx.drafts or {}).items():
        if isinstance(de, dict) and isinstance(de.get("ref"), dict):
            rb = de["ref"]
            ctx.check_ref(rb.get("ref") or {}, f"drafts.json {dk[:12]}… ref", expect_sha=rb.get("sha256"), role=rb.get("payload_role", "primary"))

    # ---- work trees: walk every level ---------------------------------------
    work_roots: list[Path] = []
    for ad in ([x for x in assets_dir.iterdir() if x.is_dir() and not x.name.startswith(".")] if assets_dir.is_dir() else []):
        if (ad / "work").exists():
            work_roots.append(ad / "work")
    for sq in ([x for x in seq_dir.iterdir() if x.is_dir() and not x.name.startswith(".")] if seq_dir.is_dir() else []):
        if (sq / "shots").is_dir():
            for sh in [x for x in (sq / "shots").iterdir() if x.is_dir() and not x.name.startswith(".")]:
                if (sh / "work").exists():
                    work_roots.append(sh / "work")
    for wroot in work_roots:
        if not wroot.is_dir():
            ctx.err(f"{wroot.relative_to(root)}: work is not a directory")
            continue
        for step_entry in sorted(wroot.iterdir()):
            if step_entry.name.startswith("."):
                ctx.err(f"{step_entry.relative_to(root)}: unexpected dot entry in work/ (no dot entries are permitted in work trees)")
                continue
            if not step_entry.is_dir() or step_entry.name not in STEPS:
                ctx.err(f"{step_entry.relative_to(root)}: unexpected entry under work/ (expected <step>/<run_id>/)")
                continue
            for run_dir in sorted(step_entry.iterdir()):
                if run_dir.name.startswith("."):
                    ctx.err(f"{run_dir.relative_to(root)}: unexpected dot entry under work/<step>/ (no dot entries are permitted in work trees)")
                    continue
                if not run_dir.is_dir() or not RE_RUN.match(run_dir.name):
                    ctx.err(f"{run_dir.relative_to(root)}: unexpected entry under work/<step>/ (expected r-xxxxxxxx/)")
                    continue
                rid = run_dir.name
                if rid in ctx.run_ids:
                    ctx.err(f"{run_dir.relative_to(root)}: duplicate run_id {rid} (also {ctx.run_ids[rid]})")
                ctx.run_ids[rid] = str(run_dir.relative_to(root))
                rj = run_dir / "run.json"
                label = str(rj.relative_to(root))
                if not rj.is_file():
                    ctx.err(f"{run_dir.relative_to(root)}: run.json missing")
                    continue
                doc = ctx.load_schema(rj, "run-receipt.schema.json", label)
                for inner in sorted(run_dir.iterdir()):
                    if inner.is_dir():
                        ctx.err(f"{inner.relative_to(root)}: unexpected directory inside a run directory (outputs are files)")
                if doc is FAILED:
                    continue
                ctx.ts(doc.get("created"), label, "created")
                check_run(ctx, doc, run_dir, label)
                ctx.run_receipts[rid] = {"doc": doc, "dir": run_dir, "step": run_dir.parent.name, "label": label}
                outs = {o.get("path") for o in (doc.get("outputs") or []) if isinstance(o, dict)}
                for inner in sorted(run_dir.iterdir()):
                    if inner.name == "run.json":
                        continue
                    if inner.name.startswith("."):
                        ctx.err(f"{inner.relative_to(root)}: unexpected dot entry in run directory")
                    elif inner.is_file() and inner.name not in outs:
                        ctx.err(f"{inner.relative_to(root)}: undeclared file in run directory (not listed in receipt outputs)")

    # generated provenance ↔ run-receipt cross-checks (receipts are indexed now)
    check_generated_provenance(ctx)

    # ---- editorial ------------------------------------------------------------
    ed_rel = (proj.get("entries") or {}).get("editorial")
    if ed_rel:
        edp = resolve_under(root, ed_rel)
        if edp is None or not edp.is_file() or edp.stat().st_size == 0:
            ctx.err(f"editorial timeline declared but missing/empty: {ed_rel}")
        elif edp.suffix not in (".otio", ".json"):
            ctx.err(f"{ed_rel}: unsupported editorial format {edp.suffix!r} (OpenTimelineIO JSON .otio required)")
        else:
            eddoc = ctx.load(edp, ed_rel)
            if eddoc is not FAILED:
                if not isinstance(eddoc, dict):
                    ctx.err(f"{ed_rel}: timeline must be a JSON object")
                else:
                    if eddoc.get("OTIO_SCHEMA") != "Timeline.1":
                        ctx.err(f"{ed_rel}: timeline must be an OpenTimelineIO 'Timeline.1' object")
                    clips, comp_errs = collect_otio_clips(eddoc)
                    for ce in comp_errs[:12]:
                        ctx.err(f"{ed_rel}: timeline composition: {ce}")
                    if not clips and not comp_errs:
                        ctx.err(f"{ed_rel}: timeline contains no Clip.1 clips")
                    for i, cl in enumerate(clips):
                        check_otio_clip(ctx, cl, ed_rel, i)
    if ctx.level == "L2" and not ed_rel:
        ctx.err("L2 requires entries.editorial (timeline of record) in project.json")

    # ---- deliveries -------------------------------------------------------------
    deliv_root = root / "deliverables"
    valid_deliveries = 0
    if deliv_root.is_dir():
        for pk in sorted(deliv_root.iterdir()):
            if pk.name.startswith("."):
                continue
            if not pk.is_dir() or not RE_PKG.match(pk.name):
                ctx.err(f"{pk.relative_to(root)}: invalid delivery package folder")
                continue
            for vd in sorted(pk.iterdir()):
                if vd.name.startswith("."):
                    continue
                if not vd.is_dir() or not RE_VER.match(vd.name):
                    ctx.err(f"{vd.relative_to(root)}: invalid delivery version folder")
                    continue
                if check_delivery(ctx, vd, pk.name, pid):
                    valid_deliveries += 1
    if ctx.level == "L2" and valid_deliveries == 0:
        ctx.err("L2 requires at least one complete, valid delivery package under deliverables/")


CLIP_SCHEMAS = ("Clip.1", "Clip.2")


def check_generated_provenance(ctx: Ctx) -> None:
    """Cross-check every generated manifest's provenance against the project's run receipts."""
    for own, pkg in ctx.packages.items():
        m = pkg["manifest"]
        label = pkg["label"]
        pdir = pkg["dir"]
        prov = m.get("provenance") or {}
        if isinstance(prov.get("imported"), dict) or "run_id" not in prov:
            continue
        rid = str(prov.get("run_id"))
        step = m.get("step")
        owner = pdir.parents[3] if len(pdir.parents) > 3 else None
        rec = ctx.run_receipts.get(rid)
        if rec is None:
            continue  # receipt deleted with scratch: manifest stands on its own checks
        expected_dir = (owner / "work" / step / rid) if owner is not None else None
        if expected_dir is None or rec["dir"] != expected_dir:
            ctx.err(f"{label}: provenance.run_id {rid} names a receipt at another scope/step/location "
                    f"({rec['label']}); it must be the {step} run of this {m.get('scope')}")
            continue
        rcpt = rec["doc"]
        if rcpt.get("scope") != m.get("scope"):
            ctx.err(f"{label}: receipt {rid} scope {rcpt.get('scope')!r} != manifest scope {m.get('scope')!r}")
        elif m["scope"] == "asset" and rcpt.get("asset_id") != m.get("asset_id"):
            ctx.err(f"{label}: receipt {rid} asset_id {rcpt.get('asset_id')!r} != manifest asset_id {m.get('asset_id')!r}")
        elif m["scope"] == "shot" and (rcpt.get("sequence_id") != m.get("sequence_id") or rcpt.get("shot_id") != m.get("shot_id")):
            ctx.err(f"{label}: receipt {rid} sequence_id/shot_id do not match the manifest")
        if rcpt.get("product") is not None and rcpt.get("product") != m.get("product"):
            ctx.err(f"{label}: receipt {rid} declares product {rcpt.get('product')!r} != manifest product {m.get('product')!r}")
        for field in ("recipe", "prompt", "params", "provider", "model", "mode"):
            if not deep_equal(rcpt.get(field), prov.get(field)):
                ctx.err(f"{label}: provenance.{field} differs from the surviving receipt {rid} "
                        f"(must be copied forward verbatim, types included)")
        if rcpt.get("timing") is not None and not deep_equal(rcpt.get("timing"), prov.get("timing")):
            ctx.err(f"{label}: provenance.timing differs from the surviving receipt {rid}")
        if not deep_equal(rcpt.get("inputs"), prov.get("inputs")):
            ctx.err(f"{label}: provenance.inputs differs from the surviving receipt {rid}")
        r_outs = {o.get("sha256") for o in rcpt.get("outputs") or [] if isinstance(o, dict)}
        prim = payload_by_role(m, "primary")
        if prim is not None and prim.get("sha256") not in r_outs:
            ctx.err(f"{label}: primary payload sha256 is not among the receipt's declared outputs {rid} "
                    f"(the promoted output must be a receipt output)")


def collect_otio_clips(node) -> tuple[list[dict], list[str]]:
    """Validate timeline composition and return (clips, composition_errors).

    OTIO composition rules enforced: Timeline.tracks MUST be a Stack.1 with a children array;
    a Stack's children MUST be Track.1/Stack.1 (a Clip directly under a Stack is invalid);
    a Track's children are Clip.1/Clip.2/Gap.1/Stack.1. Clips are collected from tracks only;
    Clip.2 is accepted (OpenTimelineIO 0.18 default output) alongside legacy Clip.1.
    """
    clips: list[dict] = []
    errs: list[str] = []
    tracks = node.get("tracks") if isinstance(node, dict) else None
    if not isinstance(tracks, dict) or tracks.get("OTIO_SCHEMA") != "Stack.1":
        errs.append("tracks must be an OTIO Stack.1 object")
        return clips, errs
    kids = tracks.get("children")
    if not isinstance(kids, list):
        errs.append("tracks.children must be an array")
        return clips, errs

    def walk(n, where: str) -> None:
        if not isinstance(n, dict):
            errs.append(f"{where}: child is not an object")
            return
        sch = n.get("OTIO_SCHEMA")
        if sch in CLIP_SCHEMAS:
            clips.append(n)
            return
        if sch == "Gap.1":
            return
        if sch in ("Track.1", "Stack.1"):
            inner = n.get("children")
            if not isinstance(inner, list):
                errs.append(f"{where} ({sch}): children must be an array")
                return
            for j, k in enumerate(inner):
                ks = k.get("OTIO_SCHEMA") if isinstance(k, dict) else None
                if sch == "Stack.1" and ks not in ("Track.1", "Stack.1"):
                    errs.append(f"{where} ({sch}) children[{j}]: must be Track.1/Stack.1 (found {ks!r}); "
                                f"clips cannot be direct children of a Stack")
                    continue
                if sch == "Track.1" and ks not in ("Clip.1", "Clip.2", "Gap.1", "Stack.1"):
                    errs.append(f"{where} ({sch}) children[{j}]: must be Clip.1/Clip.2/Gap.1/Stack.1 (found {ks!r}); "
                                f"a Track.1 cannot be a direct child of a Track")
                    continue
                walk(k, f"{where}/children[{j}]")
            return
        errs.append(f"{where}: missing or unsupported OTIO_SCHEMA {sch!r}")

    for i, k in enumerate(kids):
        ks = k.get("OTIO_SCHEMA") if isinstance(k, dict) else None
        if ks not in ("Track.1", "Stack.1"):
            errs.append(f"tracks.children[{i}]: must be Track.1/Stack.1 (found {ks!r}); "
                        f"clips cannot be direct children of a Stack")
            continue
        walk(k, f"tracks.children[{i}]")
    return clips, errs


def ref_shape_ok(ref) -> str | None:
    """Scope-conditioned productRef contract; returns an error string or None."""
    if not isinstance(ref, dict):
        return "ref is not an object"
    scope = ref.get("scope")
    step = ref.get("step")
    product = ref.get("product")
    version = ref.get("version")
    if step not in STEPS:
        return f"invalid or missing step {step!r}"
    if not (isinstance(product, str) and RE_PRODUCT.match(product)):
        return f"invalid or missing product {product!r}"
    if not (isinstance(version, str) and RE_VER.match(version)):
        return f"invalid or missing version {version!r}"
    if scope == "asset":
        if "sequence_id" in ref or "shot_id" in ref:
            return "asset-scope ref must not carry sequence_id/shot_id (mixed scope)"
        if not (isinstance(ref.get("asset_id"), str) and RE_ASSET.match(ref["asset_id"])):
            return f"invalid or missing asset_id {ref.get('asset_id')!r}"
        return None
    if scope == "shot":
        if "asset_id" in ref:
            return "shot-scope ref must not carry asset_id (mixed scope)"
        if not (isinstance(ref.get("sequence_id"), str) and RE_SEQ.match(ref["sequence_id"])):
            return f"invalid or missing sequence_id {ref.get('sequence_id')!r}"
        if not (isinstance(ref.get("shot_id"), str) and RE_SHOT.match(ref["shot_id"])):
            return f"invalid or missing shot_id {ref.get('shot_id')!r}"
        return None
    return f"invalid or missing scope {scope!r}"


def check_otio_clip(ctx: Ctx, cl: dict, rel: str, i: int) -> None:
    label = f"{rel} clip[{i}] ({cl.get('name', '?')})"
    md = cl.get("metadata")
    spms = md.get("spms") if isinstance(md, dict) else None
    if not isinstance(spms, dict):
        ctx.err(f"{label}: missing metadata.spms pin block")
        spms = {}
    ref = spms.get("ref")
    sha = spms.get("sha256")
    role = spms.get("payload_role", "primary")
    pkg = None
    if not isinstance(ref, dict):
        ctx.err(f"{label}: missing metadata.spms.ref (pinned productRef)")
    else:
        shape_err = ref_shape_ok(ref)
        if shape_err:
            ctx.err(f"{label}: metadata.spms.ref violates the productRef contract: {shape_err}")
        elif not (isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha)):
            ctx.err(f"{label}: metadata.spms.sha256 is mandatory (hash of the selected payload)")
        else:
            pkg = ctx.check_ref(ref, label, expect_sha=sha, role=role)
    mr = None
    if cl.get("OTIO_SCHEMA") == "Clip.2":
        mrs = cl.get("media_references")
        key = cl.get("active_media_reference_key")
        if not isinstance(mrs, dict) or not mrs:
            ctx.err(f"{label}: Clip.2 requires a non-empty media_references object")
        else:
            for mk, mv in mrs.items():
                if not isinstance(mv, dict):
                    ctx.err(f"{label}: Clip.2 media_references[{mk!r}] is not a media reference object")
            if not isinstance(key, str):
                ctx.err(f"{label}: Clip.2 requires active_media_reference_key (string)")
            else:
                cand = mrs.get(key)
                if not isinstance(cand, dict):
                    ctx.err(f"{label}: Clip.2 active_media_reference_key {key!r} does not resolve to a media reference")
                else:
                    mr = cand
    else:
        mr = cl.get("media_reference")
    if isinstance(mr, dict) and mr.get("target_url") is not None:
        tu = mr.get("target_url")
        if not safe_rel(str(tu)):
            ctx.err(f"{label}: media_reference.target_url must be a project-relative path (resolved from the project root)")
        else:
            p = resolve_under(ctx.root, str(tu))
            if p is None or not p.is_file():
                ctx.err(f"{label}: media_reference.target_url does not resolve to a file from the project root: {tu}")
            elif pkg is not None:
                sel = payload_by_role(pkg["manifest"], role)
                if sel is not None:
                    expected = (pkg["dir"] / sel["path"]).resolve()
                    if p != expected:
                        ctx.err(f"{label}: media_reference.target_url points at a different file than the pinned "
                                f"selected payload ({role}) of the referenced publish package")


# ---------------------------------------------------------------------------
def check_package(ctx: Ctx, pdir: Path, products) -> None:
    root = ctx.root
    mpath = pdir / "manifest.json"
    label = str(mpath.relative_to(root))
    if not mpath.is_file():
        ctx.err(f"{pdir.relative_to(root)}: manifest.json missing (interrupted promotion or incomplete package)")
        return
    m = ctx.load_schema(mpath, "publish-manifest.schema.json", label)
    if m is FAILED:
        return
    ctx.ts(m.get("created"), label, "created")
    if isinstance(m.get("approval"), dict):
        ctx.ts(m["approval"].get("at"), label, "at")
    parts = pdir.relative_to(root).parts
    step, product, version = parts[-3], parts[-2], parts[-1]
    if (m.get("step"), m.get("product"), m.get("version")) != (step, product, version):
        ctx.err(f"{label}: step/product/version do not match folder ({step}/{product}/{version})")
    if m.get("project_id") != ctx.project.get("project_id"):
        ctx.err(f"{label}: project_id {m.get('project_id')} != project.json {ctx.project.get('project_id')}")
    if m.get("scope") == "asset":
        aid = parts[1] if parts and parts[0] == "assets" else None
        if m.get("asset_id") != aid:
            ctx.err(f"{label}: asset_id {m.get('asset_id')} != folder {aid}")
        if m.get("sequence_id") or m.get("shot_id"):
            ctx.err(f"{label}: asset-scope manifest must not carry sequence_id/shot_id")
        own = ("asset", m.get("asset_id"), step, product, version)
    else:
        seq = parts[1] if parts and parts[0] == "sequences" else None
        shot = parts[3] if len(parts) > 3 else None
        if m.get("sequence_id") != seq or m.get("shot_id") != shot:
            ctx.err(f"{label}: sequence_id/shot_id mismatch folder ({seq}/{shot})")
        if m.get("asset_id"):
            ctx.err(f"{label}: shot-scope manifest must not carry asset_id")
        if (seq, shot) not in ctx.shots:
            ctx.err(f"{label}: publish package for unknown shot {seq}/{shot}")
        own = ("shot", seq, shot, step, product, version)
    if products is not None:
        if step not in products:
            ctx.err(f"{label}: step '{step}' is not in project.json products allowlist (step omitted → denied)")
        elif product not in (products.get(step) or []):
            ctx.err(f"{label}: product '{product}' is not in project.json products.{step} allowlist")

    prov = m.get("provenance") or {}
    is_imported = isinstance(prov.get("imported"), dict)
    if is_imported and "run_id" in prov:
        ctx.err(f"{label}: imported provenance must not carry run_id")
    sr = prov.get("script_revision")
    if sr and not (root / "writing" / "script" / sr / "script.md").is_file():
        ctx.err(f"{label}: provenance.script_revision {sr} has no writing/script/{sr}/script.md")
    # every published provenance-input pin must also be a declared dependency (same triple)
    dep_set = {(ref_key(d.get("ref") or {}), d.get("payload_role", "primary"), d.get("sha256"))
               for d in (m.get("dependencies") or []) if isinstance(d, dict)}
    if not is_imported:
        for pinp in prov.get("inputs") or []:
            if isinstance(pinp, dict) and isinstance(pinp.get("ref"), dict):
                t = (ref_key(pinp["ref"]), pinp.get("payload_role", "primary"), pinp.get("sha256"))
                if t not in dep_set:
                    ctx.err(f"{label}: provenance input pin {fmt_key(t[0])} [{t[1]}]@{str(t[2])[:12]}… must also be a "
                            f"declared dependency (same ref, payload_role, sha256)")
    # draft gate evidence
    dp = prov.get("draft_pair")
    if isinstance(dp, dict) and is_imported:
        ctx.err(f"{label}: imported provenance must not carry draft_pair")
    if isinstance(dp, dict) and not is_imported:
        in_shas = {i.get("sha256") for i in (prov.get("inputs") or []) if isinstance(i, dict)}
        if dp.get("still_sha256") not in in_shas or dp.get("audio_sha256") not in in_shas:
            ctx.err(f"{label}: provenance.draft_pair still/audio hashes are not among provenance.inputs "
                    f"(the pair must bind to the actual consumed inputs)")
        if ctx.drafts is None:
            ctx.err(f"{label}: provenance.draft_pair present but drafts registry unavailable")
        else:
            dkey = f"{dp.get('still_sha256')}:{dp.get('audio_sha256')}"
            entry = ctx.drafts.get(dkey)
            if entry is None:
                ctx.err(f"{label}: provenance.draft_pair has no entry in registries/drafts.json ({dkey[:24]}…)")
            else:
                if entry.get("model") != dp.get("model") or entry.get("family") != dp.get("family"):
                    ctx.err(f"{label}: provenance.draft_pair model/family does not match registries/drafts.json record")
                fam_map = ctx.model_families
                if not fam_map:
                    ctx.err(f"{label}: draft gate requires a non-empty project.json model_families map "
                            f"to decide the family of the draft and final models")
                else:
                    efam = entry.get("family")
                    if efam not in fam_map:
                        ctx.err(f"{label}: draft family '{efam}' is not defined in project.json model_families")
                    d_fams = [f for f, ms in fam_map.items() if entry.get("model") in (ms or [])]
                    f_fams = [f for f, ms in fam_map.items() if prov.get("model") in (ms or [])]
                    if len(d_fams) > 1:
                        ctx.err(f"{label}: draft model '{entry.get('model')}' maps to multiple families "
                                f"{d_fams} in model_families (ambiguous)")
                    elif not d_fams:
                        ctx.err(f"{label}: draft model '{entry.get('model')}' is not listed in project.json model_families")
                    elif d_fams[0] != efam:
                        ctx.err(f"{label}: draft model '{entry.get('model')}' is listed under family '{d_fams[0]}' "
                                f"but the drafts entry records family '{efam}'")
                    if len(f_fams) > 1:
                        ctx.err(f"{label}: final model '{prov.get('model')}' maps to multiple families "
                                f"{f_fams} in model_families (ambiguous)")
                    elif not f_fams:
                        ctx.err(f"{label}: final model '{prov.get('model')}' is not listed in project.json model_families "
                                f"(both models need an unambiguous family mapping)")
                    elif d_fams and f_fams[0] != d_fams[0]:
                        sw = entry.get("approved_model_switch") or {}
                        if not (sw.get("to_model") == prov.get("model") and sw.get("family_change") is True):
                            ctx.err(f"{label}: final model '{prov.get('model')}' (family {f_fams[0]}) differs from draft "
                                    f"family '{d_fams[0]}' without an approved_model_switch record for this pair")

    payloads = m.get("payloads") or []
    primaries = [p for p in payloads if p.get("role") == "primary"]
    if len(primaries) != 1:
        ctx.err(f"{label}: exactly one payload with role 'primary' required (found {len(primaries)})")
    role_counts: dict[str, int] = {}
    for p in payloads:
        role_counts[p.get("role")] = role_counts.get(p.get("role"), 0) + 1
    for r, c in role_counts.items():
        if c > 1:
            ctx.err(f"{label}: payload role '{r}' used {c} times (roles must be unique per package; ambiguous selection)")
    stem = (f"{m.get('asset_id')}_{step}_{product}_{version}" if m["scope"] == "asset"
            else f"{m.get('sequence_id')}_{m.get('shot_id')}_{step}_{product}_{version}")
    seen_paths = set()
    frameset_files: set[str] = set()
    for p in payloads:
        relp = p.get("path", "")
        if relp in seen_paths:
            ctx.err(f"{label}: duplicate payload path {relp}")
        seen_paths.add(relp)
        if not safe_rel(relp):
            ctx.err(f"{label}: unsafe or non-canonical payload path {relp!r}")
            continue
        fp = resolve_under(pdir, relp)
        if fp is None:
            ctx.err(f"{label}: payload path escapes package directory: {relp!r}")
            continue
        if fp.parent != pdir.resolve():
            ctx.err(f"{label}: payload {relp} must live directly in the package directory")
        fname = Path(relp).name
        role = p.get("role")
        kind = (p.get("media") or {}).get("kind")
        if kind == "frameset":
            ok_name = role == "primary" and fname == f"{stem}_frames.json"
        elif role == "primary":
            ok_name = re.fullmatch(rf"{re.escape(stem)}\.[a-z0-9]+", fname) is not None
        else:
            ok_name = re.fullmatch(rf"{re.escape(stem)}_{role}\.[a-z0-9]+", fname) is not None
        if not ok_name:
            ctx.err(f"{label}: payload filename '{fname}' violates the v1 grammar (role={role}, kind={kind})")
        if not fp.is_file():
            ctx.err(f"{label}: payload missing {relp}")
            continue
        if fp.stat().st_size != p.get("bytes"):
            ctx.err(f"{label}: payload {relp} bytes {fp.stat().st_size} != declared {p.get('bytes')}")
        if sha256(fp) != p.get("sha256"):
            ctx.err(f"{label}: payload {relp} sha256 mismatch")
        if kind == "frameset":
            frameset_files |= check_frameset(ctx, label, pdir, fp, p, stem)
    # package directory must contain only files: no sub-directories, no stray dot entries
    for inner in sorted(pdir.iterdir()):
        if inner.is_dir():
            ctx.err(f"{label}: unexpected directory inside package: {inner.name}")
        elif inner.name.startswith("."):
            ctx.err(f"{label}: unexpected dot entry inside package: {inner.name}")
    # complete inventory: every file in the package dir is declared (except manifest.json
    # and the frame files declared by a frameset manifest)
    actual_files = {p.relative_to(pdir).as_posix() for p in pdir.rglob("*") if p.is_file()} - {"manifest.json"} - frameset_files
    for extra in sorted(actual_files - seen_paths):
        ctx.err(f"{label}: undeclared file in package directory: {extra}")
    for missing in sorted(seen_paths - actual_files):
        ctx.err(f"{label}: declared payload not present as a file: {missing}")

    # generated provenance must stand alone AND agree with the project's run receipt
    if "run_id" in prov and not is_imported:  # generated shape (schema guarantees the required fields)
        if step == "motion" and "draft_pair" not in prov:
            ctx.err(f"{label}: generated motion publish must carry provenance.draft_pair "
                    f"(draft-gate evidence cannot be skipped by omission)")
        kinds = {(p.get("media") or {}).get("kind") for p in payloads if isinstance(p, dict)}
        mt = prov.get("timing") if isinstance(prov.get("timing"), dict) else {}
        if {"video", "frameset"} & kinds:
            fr = mt.get("frame_rate")
            nf = mt.get("frames")
            if not (isinstance(fr, str) and re.fullmatch(r"[1-9][0-9]*(/[1-9][0-9]*)?", fr)):
                ctx.err(f"{label}: manifest provenance.timing.frame_rate is required for video/frameset payloads")
            if not (type(nf) is int and nf > 0):
                ctx.err(f"{label}: manifest provenance.timing.frames is required for video/frameset payloads")
        if "audio" in kinds:
            sr_t = mt.get("sample_rate")
            dur = mt.get("duration_sec")
            if not ((type(sr_t) is int and sr_t > 0) or (isinstance(dur, (int, float)) and not isinstance(dur, bool) and dur > 0)):
                ctx.err(f"{label}: manifest provenance.timing needs sample_rate or duration_sec for audio payloads")
        rid = str(prov.get("run_id"))
        # receipt cross-checks happen in the post-pass check_generated_provenance(ctx)
        # (run receipts are indexed after all package parsing).

    prim = primaries[0] if len(primaries) == 1 else None
    if prim is not None:
        ctx.gate_verdict(prim.get("sha256"), label)
    appr = m.get("approval")
    if appr and prim is not None and appr.get("primary_sha256") != prim.get("sha256"):
        ctx.err(f"{label}: manifest approval.primary_sha256 does not match the actual primary payload sha256")
    imp = prov.get("imported")
    if isinstance(imp, dict) and prim is not None and imp.get("sha256") != prim.get("sha256"):
        ctx.err(f"{label}: provenance.imported.sha256 must equal the primary payload sha256 (v1 imports are bit-identical to their origin)")
    for inp in prov.get("inputs") or []:
        pass  # resolved after all packages are indexed (see validate_project post-pass)
    for dep in m.get("dependencies") or []:
        if ref_key(dep.get("ref") or {}) == own:
            ctx.err(f"{label}: package depends on itself")
    ctx.packages[own] = {"manifest": m, "dir": pdir, "label": label}


def check_frameset(ctx: Ctx, label: str, pdir: Path, manifest_file: Path, payload: dict, stem: str) -> set:
    """Validate a frameset package payload; returns the set of declared frame file names."""
    media = payload.get("media") or {}
    declared = media.get("frames")
    if not isinstance(declared, int) or declared < 1:
        ctx.err(f"{label}: frameset payload must declare media.frames (integer >= 1)")
    doc = ctx.load_schema(manifest_file, "frames.schema.json", f"{label} frames manifest")
    if doc is FAILED:
        return set()
    frames = doc.get("frames")
    if isinstance(declared, int) and declared != len(frames):
        ctx.err(f"{label}: media.frames {declared} != frames listed {len(frames)}")
    frame_re = re.compile(rf"^{re.escape(stem)}\.[0-9]{{6}}\.[a-z0-9]+$")
    listed = set()
    for fr in frames:
        if not isinstance(fr, dict):
            ctx.err(f"{label}: malformed frames entry")
            continue
        rel = fr.get("path", "")
        if not isinstance(rel, str) or rel != Path(rel).name or not frame_re.match(rel):
            ctx.err(f"{label}: frame path '{rel}' violates the frameset grammar ({stem}.<6 digits>.<ext>, same directory)")
            continue
        if rel in listed:
            ctx.err(f"{label}: duplicate frame path {rel}")
        listed.add(rel)
        fp = resolve_under(pdir, rel)
        if fp is None or fp.parent != pdir.resolve() or not fp.is_file():
            ctx.err(f"{label}: frame missing or outside package dir {rel}")
            continue
        if fp.stat().st_size != fr.get("bytes"):
            ctx.err(f"{label}: frame {rel} bytes mismatch")
        if sha256(fp) != fr.get("sha256"):
            ctx.err(f"{label}: frame {rel} sha256 mismatch")
    # frameset inventory: numbered frame files present in dir == frames listed
    for fp in pdir.iterdir():
        if fp.is_file() and frame_re.match(fp.name) and fp.name not in listed:
            ctx.err(f"{label}: numbered frame present but not listed in frames manifest: {fp.name}")
    return listed


def check_package_graph(ctx: Ctx) -> None:
    state: dict[tuple, int] = {}

    def visit(key: tuple, stack: list) -> None:
        st = state.get(key, 0)
        if st == 1:
            cyc = stack[stack.index(key):] if key in stack else stack
            ctx.err("dependency cycle: " + " -> ".join(fmt_key(k) for k in cyc + [key]))
            return
        if st == 2 or key not in ctx.packages:
            return
        state[key] = 1
        edges = [ref_key(dep.get("ref") or {}) for dep in ctx.packages[key]["manifest"].get("dependencies") or []]
        for inp in (ctx.packages[key]["manifest"].get("provenance") or {}).get("inputs") or []:
            if isinstance(inp, dict) and isinstance(inp.get("ref"), dict):
                edges.append(ref_key(inp["ref"]))
        for dep in edges:
            visit(dep, stack + [key])
        state[key] = 2

    for key in list(ctx.packages):
        visit(key, [])


def work_output_name_ok(doc: dict, name: str) -> bool:
    if doc.get("scope") == "asset":
        base = f"{doc.get('asset_id')}_{doc.get('step')}"
    else:
        base = f"{doc.get('sequence_id')}_{doc.get('shot_id')}_{doc.get('step')}"
    if doc.get("product"):
        base += f"_{doc.get('product')}"
    return re.fullmatch(rf"{re.escape(base)}_{re.escape(str(doc.get('run_id')))}(_[a-z0-9]+)?\.[a-z0-9]+", name) is not None


def check_run(ctx: Ctx, doc: dict, wd: Path, label: str) -> None:
    if doc.get("run_id") != wd.name:
        ctx.err(f"{label}: run_id {doc.get('run_id')} != folder {wd.name}")
    if doc.get("step") != wd.parent.name:
        ctx.err(f"{label}: step {doc.get('step')} != folder {wd.parent.name}")
    rel_parts = wd.relative_to(ctx.root).parts
    if rel_parts[0] == "assets":
        if doc.get("scope") != "asset" or doc.get("asset_id") != (rel_parts[1] if len(rel_parts) > 1 else None):
            ctx.err(f"{label}: scope/asset_id do not match folder path")
        if doc.get("sequence_id") or doc.get("shot_id"):
            ctx.err(f"{label}: asset-scope receipt must not carry sequence_id/shot_id")
    elif rel_parts[0] == "sequences":
        seq = rel_parts[1] if len(rel_parts) > 1 else None
        shot = rel_parts[3] if len(rel_parts) > 3 else None
        if doc.get("scope") != "shot" or doc.get("sequence_id") != seq or doc.get("shot_id") != shot:
            ctx.err(f"{label}: scope/sequence_id/shot_id do not match folder path {seq}/{shot}")
        if doc.get("asset_id"):
            ctx.err(f"{label}: shot-scope receipt must not carry asset_id")
    for inp in doc.get("inputs") or []:
        if "slot_index" not in inp:
            ctx.err(f"{label}: input '{inp.get('role')}' missing slot_index (per-modality order is required)")
        ref = inp.get("ref")
        if ref is not None:
            ctx.check_ref(ref, f"{label} input '{inp.get('role')}'", expect_sha=inp.get("sha256"), role=inp.get("payload_role", "primary"))
    out_kinds = {o.get("kind") for o in doc.get("outputs") or [] if isinstance(o, dict)}
    timed = bool({"video", "audio", "frameset"} & out_kinds)
    timing = doc.get("timing")
    if timed and not isinstance(timing, dict):
        ctx.err(f"{label}: receipt has timed media outputs but no timing block (frame_rate/frames/rounding)")
    elif timed:
        if {"video", "frameset"} & out_kinds:
            fr = timing.get("frame_rate")
            nf = timing.get("frames")
            if not (isinstance(fr, str) and re.fullmatch(r"[1-9][0-9]*(/[1-9][0-9]*)?", fr)):
                ctx.err(f"{label}: timing.frame_rate (positive rational) is required for video/frameset outputs")
            if not (type(nf) is int and nf > 0):
                ctx.err(f"{label}: timing.frames (integer > 0) is required for video/frameset outputs")
        if "audio" in out_kinds:
            sr = timing.get("sample_rate")
            dur = timing.get("duration_sec")
            if not ((type(sr) is int and sr > 0) or (isinstance(dur, (int, float)) and not isinstance(dur, bool) and dur > 0)):
                ctx.err(f"{label}: timing must include sample_rate (>0) or duration_sec (>0) for audio outputs")
    seen = set()
    for out in doc.get("outputs") or []:
        rel = out.get("path", "")
        if rel in seen:
            ctx.err(f"{label}: duplicate output path {rel}")
        seen.add(rel)
        if isinstance(rel, str) and rel != Path(rel).name:
            ctx.err(f"{label}: output path must be a file directly in the run directory: {rel!r}")
        elif not work_output_name_ok(doc, Path(rel).name if isinstance(rel, str) else ""):
            ctx.err(f"{label}: output filename '{rel}' violates the work output grammar (<scope-stem>_<run_id>[_<label>].<ext>)")
        fp = resolve_under(wd, rel)
        if fp is None:
            ctx.err(f"{label}: unsafe output path {rel!r}")
        elif not fp.is_file():
            ctx.err(f"{label}: output file missing {rel}")
        else:
            if fp.stat().st_size != out.get("bytes"):
                ctx.err(f"{label}: output {rel} bytes mismatch")
            if sha256(fp) != out.get("sha256"):
                ctx.err(f"{label}: output {rel} sha256 mismatch")


def check_delivery(ctx: Ctx, vdir: Path, pkg_name: str, pid: str) -> bool:
    root = ctx.root
    dj = vdir / "delivery.json"
    label = str(dj.relative_to(root))
    if not dj.is_file():
        ctx.err(f"{vdir.relative_to(root)}: delivery.json missing")
        return False
    doc = ctx.load_schema(dj, "delivery.schema.json", label)
    if doc is FAILED:
        return False
    ctx.ts(doc.get("frozen_at"), label, "frozen_at")
    ok = True
    if doc.get("package_id") != pkg_name:
        ctx.err(f"{label}: package_id {doc.get('package_id')} != folder {pkg_name}")
        ok = False
    if doc.get("version") != vdir.name:
        ctx.err(f"{label}: version {doc.get('version')} != folder {vdir.name}")
        ok = False
    if doc.get("project_id") != pid:
        ctx.err(f"{label}: project_id {doc.get('project_id')} != {pid}")
        ok = False
    listed = set()
    for c in doc.get("contents") or []:
        rel = c.get("path", "")
        if rel in listed:
            ctx.err(f"{label}: duplicate content path {rel}")
        listed.add(rel)
        fp = resolve_under(vdir, rel)
        if fp is None:
            ctx.err(f"{label}: unsafe content path {rel!r}")
            ok = False
            continue
        if not fp.is_file():
            ctx.err(f"{label}: content missing {rel}")
            ok = False
            continue
        if fp.stat().st_size != c.get("bytes"):
            ctx.err(f"{label}: {rel} bytes mismatch")
            ok = False
        if sha256(fp) != c.get("sha256"):
            ctx.err(f"{label}: {rel} sha256 mismatch")
            ok = False
        # source binding rules
        srcs = c.get("source") or []
        is_readme = rel == "README.md"
        if c.get("role") == "readme" and not is_readme:
            ctx.err(f"{label}: role readme is reserved for README.md (got {rel})")
            ok = False
        if is_readme:
            if c.get("role") != "readme":
                ctx.err(f"{label}: README.md must have role readme")
                ok = False
        elif not srcs:
            ctx.err(f"{label}: content {rel} has no source pins (required for non-README items)")
            ok = False
        # any supplied source pins are validated for every item, README included
        any_match = False
        for s in srcs:
            ctx.check_ref(s.get("ref") or {}, f"{label} {rel} source", expect_sha=s.get("sha256"), role=s.get("payload_role", "primary"))
            if s.get("sha256") == c.get("sha256"):
                any_match = True
            if str(s.get("operation", "")).strip().lower() == "copy" and s.get("sha256") != c.get("sha256"):
                ctx.err(f"{label}: {rel} is labelled 'copy' but its bytes differ from the source pin sha256")
                ok = False
        if srcs and not any_match and not any(isinstance(s.get("operation"), str) and s.get("operation").strip() for s in srcs):
            ctx.err(f"{label}: {rel} differs from its source pins but records no operation (transforms must be described)")
            ok = False
    actual = {p.relative_to(vdir).as_posix() for p in vdir.rglob("*") if p.is_file()} - {"delivery.json"}
    for extra in sorted(actual - listed):
        ctx.err(f"{label}: file present but not listed in contents: {extra}")
        ok = False
    for missing in sorted(listed - actual):
        ctx.err(f"{label}: content listed but not present: {missing}")
        ok = False
    if "README.md" not in actual:
        ctx.err(f"{label}: README.md missing from delivery")
        ok = False
    for sr in doc.get("source_refs") or []:
        ctx.check_ref(sr.get("ref") or {}, f"{label} source_ref", expect_sha=sr.get("sha256"), role=sr.get("payload_role", "primary"))
    # an edit-scope package used as a source must contribute its own pin AND ALL its declared
    # dependency pins to the delivery source_refs, compared as (ref, selected role, sha256)
    sr_set = {(ref_key(s.get("ref") or {}), s.get("payload_role", "primary"), s.get("sha256"))
              for s in doc.get("source_refs") or []}
    for c in doc.get("contents") or []:
        for s in c.get("source") or []:
            k = ref_key(s.get("ref") or {})
            pkg = ctx.packages.get(k)
            if pkg is not None and pkg["manifest"].get("step") == "edit":
                role = s.get("payload_role", "primary")
                if (k, role, s.get("sha256")) not in sr_set:
                    ctx.err(f"{label}: delivery source_refs must include the edit anchor pin itself: "
                            f"{fmt_key(k)} [{role}]@{str(s.get('sha256'))[:12]}…")
                contrib = [(ref_key(dep.get("ref") or {}), dep.get("payload_role", "primary"), dep.get("sha256"))
                           for dep in pkg["manifest"].get("dependencies") or []]
                for pinp in (pkg["manifest"].get("provenance") or {}).get("inputs") or []:
                    if isinstance(pinp, dict) and isinstance(pinp.get("ref"), dict):
                        contrib.append((ref_key(pinp["ref"]), pinp.get("payload_role", "primary"), pinp.get("sha256")))
                for dk, drole, dsha in contrib:
                    if (dk, drole, dsha) not in sr_set:
                        ctx.err(f"{label}: delivery source_refs must include the contributing pin consumed by the "
                                f"edit package: {fmt_key(dk)} [{drole}]@{str(dsha)[:12]}…")
    return ok


def main(argv=None) -> int:
    argv = list(argv if argv is not None else sys.argv[1:])
    if not argv:
        print(__doc__)
        return 2
    if argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    root = Path(argv[0]).resolve()
    level = None
    historical = "--historical" in argv
    as_json = "--json" in argv
    if "--level" in argv:
        i = argv.index("--level")
        if i + 1 >= len(argv) or argv[i + 1].upper() not in ("L1", "L2"):
            print("--level requires L1 or L2", file=sys.stderr)
            return 2
        level = argv[i + 1].upper()
    if level is None:
        print("--level L1|L2 is required (explicit requested conformance level)", file=sys.stderr)
        return 2
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    ctx = Ctx(root, level, historical)
    validate_project(ctx)
    if as_json:
        print(json.dumps({"project": str(root), "level": level, "historical": historical,
                          "errors": ctx.errors, "warnings": ctx.warnings}, indent=1))
    else:
        for w in ctx.warnings:
            print("WARN:", w)
        for e in ctx.errors:
            print("ERROR:", e)
        print(f"{level}: {len(ctx.errors)} error(s), {len(ctx.warnings)} warning(s)")
    return 0 if not ctx.errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
