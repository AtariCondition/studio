"""AUTO-GENERATED from schemas/*.schema.json — do not edit by hand.
Single-file fallback so a validate.py installed without a schemas/ directory (e.g. via a
single-file skill install) can still load every JSON Schema. Regenerate with
examples/build_schema_bundle.py in the standard package."""

SCHEMAS = {'asset.schema.json': {'$id': 'https://standards.lucasai.fyi/production-method/v1/asset.schema.json',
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
