# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.3.1] - 2026-12-07

### Changed
- Renamed rules
- Update dependencies

### Fixed
- Use raw string for reqex
- Check real akeyless permissions on create and update

## [2.3.0] - 2026-12-07

### Added
- Add route_in_order and log routing decisions in [#132](https://github.com/clearskies-py/clearskies/pull/132)
- Add Tom Nijboer as author in [#134](https://github.com/clearskies-py/clearskies/pull/134)

### Changed
- Bump version to v2.3.0 by @github-actions[bot]
- Build count query via as_kwargs instead of copy
- Replace wrapt with functools.wraps in [#121](https://github.com/clearskies-py/clearskies/pull/121)
- Drop typing-extensions marker that never applies
- Route to the most specific matching endpoint
- Share routing data validation in Endpoint
- Reuse unpack_column_name_with_relationship in [#129](https://github.com/clearskies-py/clearskies/pull/129)
- Send X-Total-Count and answer HEAD requests in [#133](https://github.com/clearskies-py/clearskies/pull/133)
- Advertise the next page in a Link header

### Fixed
- Expect count SQL without trailing space in [#128](https://github.com/clearskies-py/clearskies/pull/128)
- Keep LEFT joins in count when a condition uses them
- Avoid KeyError on concurrent memory cache removal in [#122](https://github.com/clearskies-py/clearskies/pull/122)
- Key akeyless cache by json_path
- Harden jwks token and key handling
- Compare bearer secrets in constant time
- Round-trip include_microseconds values correctly in [#123](https://github.com/clearskies-py/clearskies/pull/123)
- Store aware values in the column timezone
- Compute is_required and is_unique from validators
- Run pre_save again only when data changed
- Keep request state per request with a context variable in [#124](https://github.com/clearskies-py/clearskies/pull/124)
- Document callables that have no model or output schema in [#135](https://github.com/clearskies-py/clearskies/pull/135)
- Let nested routes reach endpoints listed after their parent
- Expect LIMIT ... OFFSET in belongs-to preload query in [#126](https://github.com/clearskies-py/clearskies/pull/126)
- Allow PUT, QUERY and HEAD request methods
- Build wsgi path as script name then path info
- Save request data under internal column names
- Unpack sort table and column in the right order
- Default list searchable columns to an empty list
- Return client errors for bad advanced search input
- Search SimpleSearch on related columns
- Use LIMIT ... OFFSET in CursorBackend queries in [#125](https://github.com/clearskies-py/clearskies/pull/125)
- Make the PostgreSQL cursor build valid connections
- Stop MemoryBackend from wiping tables on construction
- Parse NOT IN lists and support them in MemoryBackend
- Escape record ids and routing values in API URLs
- Keep autocommit on when env var is unset
- Load belongs-to parents with the list query in [#127](https://github.com/clearskies-py/clearskies/pull/127)
- Make SecretsBackend usable and export it in [#130](https://github.com/clearskies-py/clearskies/pull/130)
- Document ManyToManyIds without dependency injection in [#131](https://github.com/clearskies-py/clearskies/pull/131)
- Akeyless paramaters for for predefined auth methods

## [2.2.1] - 2026-10-20

### Changed
- Bump version to v2.2.1 by @github-actions[bot]
- Update dependencies and require certifi 2026.10.19

### Fixed
- Make ty pass on all supported Python versions
- Silence new ty override errors

## [2.2.0] - 2026-10-13

### Added
- Support SQL LIKE wildcards in [#118](https://github.com/clearskies-py/clearskies/pull/118)

### Changed
- Bump version to v2.2.0 by @github-actions[bot]
- Make input error status code configurable in [#117](https://github.com/clearskies-py/clearskies/pull/117)
- Type BelongsToId input conversion as int | str
- Type BelongsToId values as int | str
- Spell out abbreviated variable names
- Cache parent_id_column resolution on BelongsToId
- Type relationship ids from the related id column
- Allow custom success status codes in [#116](https://github.com/clearskies-py/clearskies/pull/116)
- Document v2 connection setup

### Fixed
- Validate empty and falsy relationship ids in [#113](https://github.com/clearskies-py/clearskies/pull/113)
- Cover Boolean.condition_value_to_backend coercion
- Scope many-to-many pivot deletes to the saving record
- Normalise related ids in ManyToManyIdsWithData.post_save
- Catch TypeError in Integer.input_error_for_value
- Stop nesting id output in ManyToManyModels and ManyToManyPivots
- Fix integer id handling in ManyToManyIds
- Normalise incoming ids before diffing in HasMany
- Return 301 with Location header for redirects in [#115](https://github.com/clearskies-py/clearskies/pull/115)
- Forward explicit empty column lists in [#119](https://github.com/clearskies-py/clearskies/pull/119)
- Reject non-clearskies cursors with a clear error in [#120](https://github.com/clearskies-py/clearskies/pull/120)

### Removed
- Remove unused related_table_name in ManyToManyIds.add_search

## [2.1.15] - 2026-10-13

### Changed
- Bump version to v2.1.15 by @github-actions[bot]
- Regexp validator by @cmancone in [#111](https://github.com/clearskies-py/clearskies/pull/111)

### Fixed
- Handle CORS preflight before auth check in [#114](https://github.com/clearskies-py/clearskies/pull/114)

## [2.1.14] - 2026-09-29

### Changed
- Bump version to v2.1.14 by @github-actions[bot]

### Fixed
- Encode boolean URL params as lowercase strings

## [2.1.13] - 2026-09-29

### Changed
- Bump version to v2.1.13 by @github-actions[bot]

### Fixed
- Fix where_for_request_all silently discarding column filters in [#112](https://github.com/clearskies-py/clearskies/pull/112)
- Preserve model subtype in where_for_request signature

## [2.1.12] - 2026-09-22

### Changed
- Bump version to v2.1.12 by @github-actions[bot]

### Fixed
- Share baseurl with url adapter by @cmancone in [#110](https://github.com/clearskies-py/clearskies/pull/110)
- Missing injectables for input schema by @cmancone in [#109](https://github.com/clearskies-py/clearskies/pull/109)

## [2.1.11] - 2026-09-17

### Changed
- Bump version to v2.1.11 by @github-actions[bot]
- Update dependencies

### Fixed
- Normalise condition values for typed columns (Boolean, Integer, Float) by @tnijboer in [#108](https://github.com/clearskies-py/clearskies/pull/108)

## [2.1.10] - 2026-09-08

### Added
- Add SecretKind config for explicit secret type specification in [#107](https://github.com/clearskies-py/clearskies/pull/107)

### Changed
- Bump version to v2.1.10 by @github-actions[bot]

## [2.1.9] - 2026-09-03

### Added
- Add backend adapters to the reference tree

### Changed
- Bump version to v2.1.9 by @github-actions[bot]
- Use functional.json.get_nested_attribute in BodyCountAdapter in [#106](https://github.com/clearskies-py/clearskies/pull/106)
- Make URL, pagination, and counting pluggable

## [2.1.8] - 2026-09-02

### Added
- Support dynamic secrets and JSON attribute extraction in SecretBearer by @github-actions[bot] in [#105](https://github.com/clearskies-py/clearskies/pull/105)

### Changed
- Bump version to v2.1.8 by @github-actions[bot]
- Rename json_attribute to json_path in SecretBearer and Akeyless

## [2.1.7] - 2026-08-26

### Changed
- Bump version to v2.1.7 by @github-actions[bot]

### Fixed
- Improper date math in oauth cache by @cmancone in [#104](https://github.com/clearskies-py/clearskies/pull/104)

## [2.1.6] - 2026-08-25

### Added
- Add HalJsonResponseAdapter and JsonApiResponseAdapter in [#103](https://github.com/clearskies-py/clearskies/pull/103)

### Changed
- Bump version to v2.1.6 by @github-actions[bot]

## [2.1.5] - 2026-08-20

### Added
- Add JWKS claims validation and fix descriptor map inheritance in [#102](https://github.com/clearskies-py/clearskies/pull/102)
- Support response_adapter config and DI binding fallback
- Add pluggable ResponseAdapter extension point to ApiBackend

### Changed
- Bump version to v2.1.5 by @github-actions[bot]

### Fixed
- Enforce configured adapter extraction in [#100](https://github.com/clearskies-py/clearskies/pull/100)

## [2.1.4] - 2026-07-29

### Changed
- Bump version to v2.1.4 by @github-actions[bot]

### Fixed
- Auto enable/disable strict mapping for better response detection by @cmancone in [#99](https://github.com/clearskies-py/clearskies/pull/99)

## [2.1.3] - 2026-07-20

### Changed
- Bump version to v2.1.3 by @github-actions[bot]
- Inject by class accepts a model reference. by @cmancone in [#98](https://github.com/clearskies-py/clearskies/pull/98)

## [2.1.2] - 2026-07-17

### Changed
- Bump version to v2.1.2 by @github-actions[bot]
- Make has many writeable by @cmancone in [#97](https://github.com/clearskies-py/clearskies/pull/97)

## [2.1.1] - 2026-07-16

### Changed
- Bump version to v2.1.1 by @github-actions[bot]

### Fixed
- Cover edgecase for overrides during tests by @cmancone in [#96](https://github.com/clearskies-py/clearskies/pull/96)

## [2.1.0] - 2026-07-15

### Added
- Add tests by @cmancone

### Changed
- Bump version to v2.1.0 by @github-actions[bot]
- The basics by @cmancone
- Saving work by @cmancone

### Fixed
- Use di directly to build-by-name by @cmancone in [#95](https://github.com/clearskies-py/clearskies/pull/95)
- Update docs by @cmancone in [#94](https://github.com/clearskies-py/clearskies/pull/94)

## [2.0.68] - 2026-07-14

### Changed
- Bump version to v2.0.68 by @github-actions[bot]

### Fixed
- Only handle 401, 403 are valid creds but forbidden

## [2.0.67] - 2026-07-09

### Changed
- Bump version to v2.0.67 by @github-actions[bot]

### Fixed
- Exclude Injectable subclasses from add_modules() auto-registration in [#93](https://github.com/clearskies-py/clearskies/pull/93)

## [2.0.66] - 2026-07-02

### Added
- Support dotted submodule imports in standard lib builder

### Changed
- Bump version to v2.0.66 by @github-actions[bot]

## [2.0.65] - 2026-07-01

### Changed
- Bump version to v2.0.65 by @github-actions[bot]

### Fixed
- Fix typing issues

## [2.0.64] - 2026-07-01

### Added
- Add typing for model references

### Changed
- Bump version to v2.0.64 by @github-actions[bot]

## [2.0.63] - 2026-07-01

### Changed
- Bump version to v2.0.63 by @github-actions[bot]

### Fixed
- Improve relation typing inference in [#92](https://github.com/clearskies-py/clearskies/pull/92)

## [2.0.62] - 2026-07-01

### Changed
- Bump version to v2.0.62 by @github-actions[bot]
- Dispatch auth response handling by status by @tnijboer in [#91](https://github.com/clearskies-py/clearskies/pull/91)

### Removed
- Remove unused jose-jwt in [#90](https://github.com/clearskies-py/clearskies/pull/90)

## [2.0.61] - 2026-06-29

### Added
- Add BelongsToModel documentation schema in [#88](https://github.com/clearskies-py/clearskies/pull/88)
- Add external validation corpus coverage
- Add configurable OpenAPI version output
- Support full OpenAPI component sections
- Add operation-level OpenAPI fields
- Add parameter examples and content support
- Support multi-content request bodies in OAI3
- Add allOf/anyOf/not and schema constraints
- Add default OpenAPI info metadata
- Add OneOf support for OAI3 request bodies

### Changed
- Bump version to v2.0.61 by @github-actions[bot]
- Document List column as OpenAPI array
- Install all deps
- Expand OpenAPI schema keyword coverage
- Extend OpenAPI components and response objects

### Fixed
- Skip external validation tests when dependency missing
- Validate generated OpenAPI with external validator
- Normalize nested schema nodes in root_properties
- Extra comma by @cmancone in [#87](https://github.com/clearskies-py/clearskies/pull/87)

## [2.0.60] - 2026-06-23

### Added
- Add python declaration to docstrings by @cmancone in [#84](https://github.com/clearskies-py/clearskies/pull/84)
- Add python declaration to docstrings by @cmancone
- Add custom css
- Add dostring for class Callable
- Add modules nav to doc site, update links by @cmancone in [#83](https://github.com/clearskies-py/clearskies/pull/83)
- Add List column with configurable item-type enforcement by @cmancone in [#82](https://github.com/clearskies-py/clearskies/pull/82)
- Address review comments on List column
- Add List column with optional element-type enforcement
- Add missing docstrings
- Add typing for relationships

### Changed
- Bump version to v2.0.60 by @github-actions[bot]
- Docs for offset backend by @cmancone in [#85](https://github.com/clearskies-py/clearskies/pull/85)
- PR comment responses and docs by @cmancone
- Validation only applies if model class is set by @cmancone in [#86](https://github.com/clearskies-py/clearskies/pull/86)
- Type fixes by @cmancone
- Update to latest dependencies
- Allow class overrides for authentication and authorization by @cmancone in [#79](https://github.com/clearskies-py/clearskies/pull/79)
- Merge branch 'main' into ty-check-fix by @tnijboer
- Merge branch 'main' into ty-check-fix by @tnijboer
- Split check_dict_and_map_to_model into is_model_data + map_to_model
- Update workflow to include ty

### Fixed
- Gql reorg by @cmancone
- Exceptions to avoid duplicate methods by @cmancone in [#81](https://github.com/clearskies-py/clearskies/pull/81)

### Removed
- Remove value_type enforcement from from_backend
- Remove type: ignore suppressions and improve type safety by @cmancone in [#76](https://github.com/clearskies-py/clearskies/pull/76)
- Remove type: ignore suppressions and improve type safety across codebase

## [2.0.59] - 2026-04-01

### Added
- Add None value tests for Column, String, Boolean, Float from_backend()
- Add cursor_class support to Mygrations endpoint with tests
- Add support for url in mygration so it can be added to a scheme
- Add module migration filtering to Mygrations
- Add set_autocommit
- Add auto configs and pathlist
- Add AdditionalMygrationsAutoImport for dynamic migration path discovery

### Changed
- Bump version to v2.0.59 by @github-actions[bot]
- Dynamic Migration Path Discovery via `AdditionalMygrationsAutoImport` by @cmancone in [#77](https://github.com/clearskies-py/clearskies/pull/77)
- Rename cursor_class to cursor, drop @parameters_to_properties

### Fixed
- Prevent false injectable_properties cache hits from id() reuse on Python 3.13 in [#78](https://github.com/clearskies-py/clearskies/pull/78)
- Return None from from_backend() when value is None for Column, String, Boolean, Float

## [2.0.58] - 2026-03-25

### Changed
- Bump version to v2.0.58 by @github-actions[bot]

### Fixed
- Cors should check the request url

## [2.0.57] - 2026-03-25

### Changed
- Bump version to v2.0.57 by @github-actions[bot]

### Fixed
- Cors import

## [2.0.56] - 2026-03-25

### Changed
- Bump version to v2.0.56 by @github-actions[bot]

### Fixed
- Audience should be string

## [2.0.55] - 2026-03-23

### Changed
- Bump version to v2.0.55 by @github-actions[bot]

### Fixed
- Typing for endpoint group

## [2.0.54] - 2026-03-16

### Changed
- Bump version to v2.0.54 by @github-actions[bot]

### Fixed
- Akeyless expiry on the object

## [2.0.53] - 2026-03-13

### Added
- Add opt-in input type forcing via `transform_input_types` by @tnijboer in [#72](https://github.com/clearskies-py/clearskies/pull/72)
- Address maintainer review feedback on SAML auth and token handling

### Changed
- Bump version to v2.0.53 by @github-actions[bot]
- Validate Akeyless auth token expiry and improve SAML authentication by @cmancone in [#73](https://github.com/clearskies-py/clearskies/pull/73)
- Merge IntegerMinMax into Integer and add missing tests
- Reauth on saml
- Check if akeyless token is expired our not

## [2.0.52] - 2026-03-12

### Changed
- Bump version to v2.0.52 by @github-actions[bot]

### Fixed
- Override to_json, documentation, and __set__ for single-record semantics

## [2.0.51] - 2026-03-11

### Changed
- Bump version to v2.0.51 by @github-actions[bot]

### Fixed
- Honor config defaults before finalization in Configurable._get_config() by @cmancone in [#74](https://github.com/clearskies-py/clearskies/pull/74)
- Honor config defaults before finalization; DRY model column filtering
- Handle KeyError on unfinalized columns in model column configs

## [2.0.50] - 2026-02-23

### Changed
- Bump version to v2.0.50 by @github-actions[bot]

### Fixed
- Store of json data in secrets cache

## [2.0.49] - 2026-02-23

### Changed
- Bump version to v2.0.49 by @github-actions[bot]
- Set headers for all methods by @tnijboer in [#71](https://github.com/clearskies-py/clearskies/pull/71)

## [2.0.48] - 2026-02-19

### Added
- Add hooks for create/request data

### Changed
- Bump version to v2.0.48 by @github-actions[bot]

## [2.0.47] - 2026-02-18

### Changed
- Bump version to v2.0.47 by @github-actions[bot]
- Strong type di by @cmancone in [#67](https://github.com/clearskies-py/clearskies/pull/67)
- Strong type di
- Build classes as parameter

### Fixed
- Build class uses default values if provided by @cmancone in [#70](https://github.com/clearskies-py/clearskies/pull/70)
- Build class uses default values if provided

## [2.0.46] - 2026-02-10

### Changed
- Bump version to v2.0.46 by @github-actions[bot]
- Ensure full OpenAPI 3.0 specification compliance by @cmancone in [#68](https://github.com/clearskies-py/clearskies/pull/68)
- Ensure full OpenAPI 3.0 specification compliance

### Fixed
- Prevent RestfulApi from duplicating URL parameters by @cmancone in [#69](https://github.com/clearskies-py/clearskies/pull/69)
- Prevent RestfulApi from duplicating URL parameters

## [2.0.45] - 2026-02-10

### Changed
- Bump version to v2.0.45 by @github-actions[bot]

### Fixed
- Environment

## [2.0.44] - 2026-02-04

### Changed
- Bump version to v2.0.44 by @github-actions[bot]

### Fixed
- More columns with documentation problem for the schema

## [2.0.43] - 2026-02-04

### Changed
- Bump version to v2.0.43 by @github-actions[bot]

### Fixed
- Documentation on none readable columns

## [2.0.42] - 2026-02-04

### Added
- Add typing to config and configurable by @cmancone in [#65](https://github.com/clearskies-py/clearskies/pull/65)
- Add typing to config and configurable
- Add backend permissions by @cmancone in [#64](https://github.com/clearskies-py/clearskies/pull/64)
- Add backend permissions

### Changed
- Bump version to v2.0.42 by @github-actions[bot]

### Fixed
- Do not use the di for schema by @cmancone in [#66](https://github.com/clearskies-py/clearskies/pull/66)
- Parent_properties
- Do not use the di for schema

## [2.0.41] - 2026-01-28

### Changed
- Bump version to v2.0.41 by @github-actions[bot]

### Fixed
- Use count data if available

## [2.0.40] - 2026-01-28

### Changed
- Bump version to v2.0.40 by @github-actions[bot]

### Fixed
- Secret cache di
- Fix dependencies

## [2.0.39] - 2026-01-28

### Added
- Add cache for secrets by @tnijboer in [#62](https://github.com/clearskies-py/clearskies/pull/62)

### Changed
- Bump version to v2.0.39 by @github-actions[bot]
- Update to latest doc builder

## [2.0.38] - 2026-01-27

### Changed
- Bump version to v2.0.38 by @github-actions[bot]

### Removed
- Remove totals from next_page_data

## [2.0.37] - 2026-01-22

### Added
- Add subclasses for the query results
- Add query response
- Add test for model._count for x-total*
- Add totals to next_page_data

### Changed
- Bump version to v2.0.37 by @github-actions[bot]
- Pagination count query response by @cmancone in [#55](https://github.com/clearskies-py/clearskies/pull/55)
- Retrieve count from next-page-data

### Fixed
- Inject environment
- Formatting
- Fix pytest with retry by @tnijboer in [#61](https://github.com/clearskies-py/clearskies/pull/61)

### Removed
- Remove unused arguments

## [2.0.36] - 2026-01-21

### Changed
- Bump version to v2.0.36 by @github-actions[bot]

### Fixed
- Di by-standard-lib sub items by @tnijboer in [#59](https://github.com/clearskies-py/clearskies/pull/59)

## [2.0.35] - 2026-01-21

### Added
- Add configs and environment to the docs
- Add non existing path
- Add option to set environment items

### Changed
- Bump version to v2.0.35 by @github-actions[bot]
- Environment by @cmancone in [#58](https://github.com/clearskies-py/clearskies/pull/58)
- Move Environment to configurable

## [2.0.34] - 2026-01-20

### Added
- Add mygrations by @cmancone in [#50](https://github.com/clearskies-py/clearskies/pull/50)

### Changed
- Bump version to v2.0.34 by @github-actions[bot]
- Typing for cursor classes
- Find the latest clearskies by @cmancone in [#57](https://github.com/clearskies-py/clearskies/pull/57)
- Broken doc build by @cmancone in [#56](https://github.com/clearskies-py/clearskies/pull/56)
- Broken doc build by @cmancone

### Fixed
- For contexts without an url by @cmancone in [#53](https://github.com/clearskies-py/clearskies/pull/53)
- For contexts without an url

## [2.0.33] - 2026-01-14

### Added
- Add request data in [#51](https://github.com/clearskies-py/clearskies/pull/51)
- Add routing by request data

### Changed
- Bump version to v2.0.33 by @github-actions[bot]
- Route request data alt approach by @cmancone in [#52](https://github.com/clearskies-py/clearskies/pull/52)
- Minimalist approach by @cmancone

## [2.0.32] - 2026-01-12

### Changed
- Bump version to v2.0.32 by @github-actions[bot]

### Fixed
- Insert di for port fowarding

## [2.0.31] - 2026-01-12

### Added
- Add injectable to port_fowarder

### Changed
- Bump version to v2.0.31 by @github-actions[bot]

## [2.0.30] - 2026-01-09

### Added
- Add port forwarder and update docs in [#49](https://github.com/clearskies-py/clearskies/pull/49)
- Add sockets and subsystems

### Changed
- Bump version to v2.0.30 by @github-actions[bot]

### Fixed
- Lastrowid for mysql
- The cursors

## [2.0.29] - 2026-01-06

### Changed
- Bump version to v2.0.29 by @github-actions[bot]
- Update dependencies

### Fixed
- Type of subclass

## [2.0.28] - 2026-01-06

### Changed
- Bump version to v2.0.28 by @github-actions[bot]

### Fixed
- Manytomany params types

## [2.0.27] - 2025-12-17

### Added
- Add grahpql backend by @cmancone in [#48](https://github.com/clearskies-py/clearskies/pull/48)
- Add grahpql backend

### Changed
- Bump version to v2.0.27 by @github-actions[bot]
- Update docstrings
- Inject the default client by name

### Fixed
- Use requests auth instead of headers
- Use the built-in functions of clearskies now
- Fix various bugs around the many2many columns by @cmancone in [#47](https://github.com/clearskies-py/clearskies/pull/47)
- Fix various bugs around the many2many columns

## [2.0.26] - 2025-12-11

### Changed
- Bump version to v2.0.26 by @github-actions[bot]

### Fixed
- Let value be none for none type, do not stringify it in [#46](https://github.com/clearskies-py/clearskies/pull/46)
- We need the query not the model it self
- Correty field for join is join_type not type
- Swap case for query params too by @cmancone in [#45](https://github.com/clearskies-py/clearskies/pull/45)
- Swap case for query params too

## [2.0.25] - 2025-12-10

### Changed
- Bump version to v2.0.25 by @github-actions[bot]

### Fixed
- Don't overwrite the table name when there is a sort by @cmancone in [#44](https://github.com/clearskies-py/clearskies/pull/44)
- Don't overwrite the table name when there is a sort

## [2.0.24] - 2025-12-09

### Added
- Add logger by @tnijboer in [#42](https://github.com/clearskies-py/clearskies/pull/42)

### Changed
- Bump version to v2.0.24 by @github-actions[bot]

## [2.0.23] - 2025-12-09

### Changed
- Bump version to v2.0.23 by @github-actions[bot]
- Final query by @cmancone in [#43](https://github.com/clearskies-py/clearskies/pull/43)

## [2.0.22] - 2025-12-04

### Changed
- Bump version to v2.0.22 by @github-actions[bot]
- Condition not in by @tnijboer in [#40](https://github.com/clearskies-py/clearskies/pull/40)

## [2.0.21] - 2025-12-04

### Changed
- Bump version to v2.0.21 by @github-actions[bot]

### Fixed
- Misc column bugs by @cmancone in [#41](https://github.com/clearskies-py/clearskies/pull/41)

## [2.0.20] - 2025-12-03

### Added
- Add get_columns_data by @cmancone in [#39](https://github.com/clearskies-py/clearskies/pull/39)
- Add get_columns_data

### Changed
- Bump version to v2.0.20 by @github-actions[bot]

### Fixed
- Key error on api mapping
- Lastrowid and autocommit for sqlite by @cmancone in [#38](https://github.com/clearskies-py/clearskies/pull/38)
- Lastrowid and autocommit for sqlite
- Column_equals_with_placeholder missing the escape after column name

## [2.0.19] - 2025-12-01

### Changed
- Bump version to v2.0.19 by @github-actions[bot]
- Changes needed for clearskies AWS by @cmancone in [#37](https://github.com/clearskies-py/clearskies/pull/37)

## [2.0.18] - 2025-11-17

### Added
- Add default profile for Akeyless

### Changed
- Bump version to v2.0.18 by @github-actions[bot]

## [2.0.17] - 2025-11-17

### Changed
- Bump version to v2.0.17 by @github-actions[bot]
- Connections take three by @tnijboer in [#33](https://github.com/clearskies-py/clearskies/pull/33)
- Use bindings with caching off, more injectable properties by @cmancone in [#34](https://github.com/clearskies-py/clearskies/pull/34)

### Fixed
- Move all tests to the tests folder by @cmancone in [#36](https://github.com/clearskies-py/clearskies/pull/36)
- Move all tests to the tests folder
- Use getattr instead of .get on model by @tnijboer in [#35](https://github.com/clearskies-py/clearskies/pull/35)

## [2.0.16] - 2025-10-16

### Added
- Add json attribute to api backend by @cmancone in [#30](https://github.com/clearskies-py/clearskies/pull/30)
- Add json attribute to api backend

### Changed
- Bump version to v2.0.16 by @github-actions[bot]

### Fixed
- Reorder map_records_response
- Reorder mapping steps
- Use empty instead of empty_model

## [2.0.15] - 2025-10-16

### Changed
- Bump version to v2.0.15 by @github-actions[bot]

### Removed
- Remove unused imports by @tnijboer in [#29](https://github.com/clearskies-py/clearskies/pull/29)

## [2.0.14] - 2025-10-16

### Added
- Add auto guess for akeyless secrets by @tnijboer in [#27](https://github.com/clearskies-py/clearskies/pull/27)

### Changed
- Bump version to v2.0.14 by @github-actions[bot]

## [2.0.13] - 2025-10-10

### Changed
- Bump version to v2.0.13 by @github-actions[bot]
- Broken imports by @cmancone in [#25](https://github.com/clearskies-py/clearskies/pull/25)
- Broken imports by @cmancone

### Fixed
- Callable be none by @cmancone in [#26](https://github.com/clearskies-py/clearskies/pull/26)
- Callable be none

## [2.0.12] - 2025-10-09

### Changed
- Bump version to v2.0.12 by @github-actions[bot]
- Use dict for Header class by @cmancone in [#23](https://github.com/clearskies-py/clearskies/pull/23)
- Make headers a dict

## [2.0.11] - 2025-10-09

### Changed
- Bump version to v2.0.11 by @github-actions[bot]
- Typos by @cmancone in [#24](https://github.com/clearskies-py/clearskies/pull/24)
- Input Output reorg by @cmancone

## [2.0.10] - 2025-10-06

### Changed
- Bump version to v2.0.10 by @github-actions[bot]
- Include injectable props for base secret class, and detection of… by @cmancone in [#22](https://github.com/clearskies-py/clearskies/pull/22)
- Black by @cmancone
- Include injectable props for base secret class, and detection of missing class by @cmancone

## [2.0.9] - 2025-10-01

### Added
- Add email configs by @tnijboer in [#21](https://github.com/clearskies-py/clearskies/pull/21)
- Add regex to string_list/string_list_callable and reuse them
- Add email configs

### Changed
- Bump version to v2.0.9 by @github-actions[bot]

### Removed
- Remove extra call, token is already in credentials json in [#20](https://github.com/clearskies-py/clearskies/pull/20)

## [2.0.8] - 2025-09-22

### Changed
- Bump version to v2.0.8 by @github-actions[bot]
- Move typing import to IF TYPE_CHECKING by @cmancone in [#19](https://github.com/clearskies-py/clearskies/pull/19)
- Move typing import to IF TYPE_CHECKING:

### Fixed
- Importing reorder

## [2.0.7] - 2025-09-16

### Added
- Add secrets: inherit

### Changed
- Bump version to v2.0.7 by @github-actions[bot]
- Pull latest changes from repo

### Fixed
- Uv.lock
- Import of di modules

## [2.0.6] - 2025-09-09

### Changed
- Bump version to v2.0.6 by @github-actions[bot]
- Undo local dep

### Fixed
- Fix local dependencies
- Fix docs dependency
- Fix docs use latest changelog;

## [2.0.5] - 2025-09-09

### Added
- Add changelog.md
- Add uv and release workflow
- Add uv and release workflow

### Changed
- Bump version to v2.0.5 by @github-actions[bot]
- Switch build to uv by @tnijboer in [#18](https://github.com/clearskies-py/clearskies/pull/18)
- Reuse readme.md
- Switch build to uv by @cmancone
- Workflows by @cmancone in [#17](https://github.com/clearskies-py/clearskies/pull/17)
- Merge pull request #14 from clearskies-py/docs-switch by @cmancone in [#14](https://github.com/clearskies-py/clearskies/pull/14)
- R2G? by @cmancone
- Moving along by @cmancone
- Bug fix for error message by @cmancone

### Fixed
- Allow list for json default and setable by @cmancone in [#16](https://github.com/clearskies-py/clearskies/pull/16)
- Set default and setable for json column to any config
- Allow list for json default and setable
- Right include for readme
- Docs missing folder
- Pyproject.toml
- Set input/output schema to type[Schema] by @cmancone in [#15](https://github.com/clearskies-py/clearskies/pull/15)
- Set input/output schema to type[Schema]

### Removed
- Remove dupes by @cmancone

## New Contributors
* @github-actions[bot] made their first contribution
## [2.0.4] - 2025-08-27

### Added
- Add input_outputs to the __init__.py

### Changed
- Merge pull request #13 from clearskies-py/fix/endpointgroup by @cmancone in [#13](https://github.com/clearskies-py/clearskies/pull/13)
- Merge pull request #12 from clearskies-py/autodoc by @cmancone in [#12](https://github.com/clearskies-py/clearskies/pull/12)
- Tooling fixes by @cmancone
- Url prefix ignored by endpoint group, example fixes by @cmancone
- Merge pull request #11 from clearskies-py/autodoc by @cmancone in [#11](https://github.com/clearskies-py/clearskies/pull/11)
- Schema by @cmancone
- Merge pull request #10 from clearskies-py/fix/import by @cmancone in [#10](https://github.com/clearskies-py/clearskies/pull/10)

### Fixed
- Bug in endpoint group for 404s by @cmancone
- Bug in endpoint group for 404s by @cmancone

## [2.0.3] - 2025-07-29

### Changed
- Merge pull request #9 from clearskies-py/moar-moar-docs by @cmancone in [#9](https://github.com/clearskies-py/clearskies/pull/9)
- Make the tooling happy by @cmancone
- Context docs by @cmancone

## [2.0.2] - 2025-07-24

### Changed
- Merge pull request #8 from clearskies-py/fix/decorators by @cmancone in [#8](https://github.com/clearskies-py/clearskies/pull/8)
- Merge pull request #6 from clearskies-py/moar-docs by @cmancone in [#6](https://github.com/clearskies-py/clearskies/pull/6)
- Tooling by @cmancone
- Merge branch 'main' into moar-docs by @cmancone
- ENDLESS TESTSgit add .git add . by @cmancone
- NEVER ENDING DOCSgit add .! by @cmancone

### Fixed
- Rename parameters_to_properties.py to decorators.py

## [2.0.1] - 2025-07-24

### Changed
- Merge pull request #7 from clearskies-py/hotfix by @cmancone in [#7](https://github.com/clearskies-py/clearskies/pull/7)
- Merge pull request #5 from clearskies-py/moar-docs by @cmancone in [#5](https://github.com/clearskies-py/clearskies/pull/5)
- MOAR docs by @cmancone
- MOAR documentation by @cmancone
- MOAR docs by @cmancone
- Merge pull request #4 from clearskies-py/docs by @cmancone in [#4](https://github.com/clearskies-py/clearskies/pull/4)
- Docs only on main by @cmancone
- Pre-commit by @cmancone
- And push to S3? by @cmancone
- Sigh by @cmancone
- Sigh by @cmancone
- Sudo? by @cmancone
- Ruby? by @cmancone
- The lazy way by @cmancone
- Triggers help by @cmancone
- Playing with doc building by @cmancone
- Wheee! by @cmancone
- Moving along by @cmancone
- Merge branch 'main' into docs by @cmancone
- MOAR docs by @cmancone
- Good progress on autodocs by @cmancone

### Fixed
- Wrong key, missing types by @cmancone

## [2.0.0] - 2025-07-05

### Added
- Add black ruff check
- Add code formatting
- Add ruff, remove black, add github actions
- Added create endpoint and continuing to document column by @cmancone
- Support 3.12 and 3.11 by @cmancone
- Add some more typecasting for self
- Add timezone to test + assertEquals is deprected in favor of asserEqual
- Add configurable timezone
- Add backend to __init__.py
- Add optional deps
- Add extensions module
- Add new secret bearer flags to decorator by @cmancone
- Add issuer to JWKS check by @cmancone
- Add profile for saml auth in Akeyless
- Adding a 'mixin' like functionality to DI configuration by @cmancone
- Adding more helpers to the handler baser by @cmancone

### Changed
- Merge pull request #3 from clearskies-py/publish by @cmancone in [#3](https://github.com/clearskies-py/clearskies/pull/3)
- New version by @cmancone
- Load version via plugin by @cmancone
- Fixes per comments by @cmancone
- Re-enable tests by @cmancone
- Release test 2 by @cmancone
- Release strategy? by @cmancone
- Test out switch to tag version by @cmancone
- Try a differnt action just for kicks by @cmancone
- S/var/action by @cmancone
- Test basic pypi publishing by @cmancone
- Merge pull request #2 from clearskies-py/cleanup by @cmancone in [#2](https://github.com/clearskies-py/clearskies/pull/2)
- Happy tooling? by @cmancone
- Merge main by @cmancone
- Merge pull request #1 from tnijboer/feat/secrets-backend by @cmancone in [#1](https://github.com/clearskies-py/clearskies/pull/1)
- Move secrets backend to v2
- Mypy cleanup by @cmancone
- Tweaks while documenting by @cmancone
- Lock update by @cmancone
- Minor fixes by @cmancone
- Merge pull request #31 from tnijboer/v2 by @cmancone
- Update secrets backend to v2
- Merge pull request #30 from tnijboer/v2 by @cmancone
- Merge branch 'cmancone:v2' into v2 by @tnijboer
- Merge pull request #29 from tnijboer/v2 by @cmancone
- Allow test to fail for now
- Disable older python versions
- Enable black again
- Linter fixes
- Ruff format
- Ruff linter
- Merge pull request #28 from tnijboer/v2 by @cmancone
- Mypy + pytest by @cmancone
- MOAR mypy cleanup by @cmancone
- Mypy by @cmancone
- MOAR test cleanup by @cmancone
- Cleanup by @cmancone
- Cleanup by @cmancone
- Restful API by @cmancone
- Endpoint Groups by @cmancone
- Advanced search, finally by @cmancone
- More endpoints by @cmancone
- More endpoints by @cmancone
- More endpoints and tweaks by @cmancone
- The last columns! by @cmancone
- MOAR columns by @cmancone
- MOAR columns by @cmancone
- More column docs and tests by @cmancone
- Base column docs and tests by @cmancone
- Starting on base column by @cmancone
- Belongs to docs+tests by @cmancone
- API backend tests by @cmancone
- More backends! by @cmancone
- Working API Backend by @cmancone
- Test for cursor backend by @cmancone
- Cursor Backend by @cmancone
- Working through examples by @cmancone
- More tests for endpoints by @cmancone
- Callable docs by @cmancone
- Docs on endpoint by @cmancone
- Input validation callable by @cmancone
- ... by @cmancone
- Working through validators by @cmancone
- Wheee! by @cmancone
- Some first working endpoints by @cmancone
- It's probably coming together by @cmancone
- Wheee! by @cmancone
- Base endpoint by @cmancone
- Making this up as I go by @cmancone
- Some progress on default endpoint by @cmancone
- Working through supporting stuff for endpoint base by @cmancone
- Starting on endpoints by @cmancone
- Security headers by @cmancone
- MOAR fixes by @cmancone
- Column cleanup by @cmancone
- Working through more columns by @cmancone
- Bringing in autodocs and filling out more columns by @cmancone
- Moving aong by @cmancone
- Working on the backend reorg by @cmancone
- Saving so I can change branches by @cmancone
- Merging models into model and separating out the query by @cmancone
- Filling out some columns by @cmancone
- Docs and test by @cmancone
- Just need some docs? by @cmancone
- Endless overhauls... by @cmancone
- To/from backend for columns by @cmancone
- Mypy cleanup by @cmancone
- More cleanup for configs by @cmancone
- Moving through our tests quicker now... by @cmancone
- Starting up tests for examples by @cmancone
- DI documentation and typing by @cmancone
- Whee! by @cmancone
- Importable! by @cmancone
- Continuing to polish the column definitions by @cmancone
- Slowly filling out all the columns by @cmancone
- MOAR columns by @cmancone
- Save my work! by @cmancone
- Starting to make sense by @cmancone
- A quick rundown by @cmancone
- Duh by @cmancone
- Just testing by @cmancone
- Finding a new org by @cmancone
- Saving some work by @cmancone
- Pytest in pre-commit by @cmancone
- DI via type hinting and switch to pytest by @cmancone
- Minor bugfix by @cmancone
- HasMany always overrides parent id column name by @cmancone
- Better handling of 'where' in HasMany by @cmancone
- Cache control for additional configs by @cmancone
- Update for has many by @cmancone
- A fix for the children of HasMany by @cmancone
- Finalize the ApiGetOnlyBackend by @cmancone
- Small bug fix by @cmancone
- Bug fix by @cmancone
- Missed a param by @cmancone
- Where for belong to + has many by @cmancone
- Auth pass through by @cmancone
- More flexible URL scheme for API backend by @cmancone
- And better by @cmancone
- Early test on some changes to the category tree by @cmancone
- Version bump, python-dependent python-extensions by @cmancone
- Merge pull request #19 from tnijboer/master by @cmancone
- Version bump, timestamp update, system-wide timezone by @cmancone
- Merge pull request #18 from tnijboer/master by @cmancone
- Fine then! :p by @cmancone
- And the lock by @cmancone
- Version bump by @cmancone
- Merge pull request #16 from tnijboer/master by @cmancone
- Update akeyless
- Has one column type by @cmancone
- Timestamp column type by @cmancone
- Version bump by @cmancone
- Merge pull request #15 from tnijboer/master by @cmancone
- Fix an edge case in the audit system by @cmancone
- Phone column by @cmancone
- CLI should have authorization data, even if it will always be empty by @cmancone
- Min/max value input requirements by @cmancone
- Minor updates by @cmancone
- Catch more errors by @cmancone
- Better audience check by @cmancone
- Ancient bug in autodocs for non-Auth0 JWKS by @cmancone
- JWCrypto for those who prefer it by @cmancone
- Rename dependency before we get too far by @cmancone
- Version bump by @cmancone
- Merge pull request #14 from tnijboer/optional-deps by @cmancone
- Minor updates by @cmancone
- Always include table name in where conditions by @cmancone
- A little date/string helper by @cmancone
- Created by only on create by @cmancone
- Edge case! by @cmancone
- Mix created by sources with different types by @cmancone
- Misc fixes, allow group on another table by @cmancone
- Some edge cases in auditing by @cmancone
- Audit needs masking and excludes by @cmancone
- Need another option for audit field by @cmancone
- Forgot to expose the new requirements by @cmancone
- More date-related input requirements by @cmancone
- Time-related input requirements by @cmancone
- Email validation was too strict by @cmancone
- Update get to match update in terms of fetching id via hook by @cmancone
- Didn't properly support fall-back routes by @cmancone
- Check where_for_request when checking belongs to input values by @cmancone
- Provide default status code for consistency by @cmancone
- Really shouldn't cache now by @cmancone
- Date formats and microsecond column types by @cmancone
- Make context specifics reachable for test context by @cmancone
- Sigh by @cmancone
- And the import by @cmancone
- Missed a change by @cmancone
- More ways to set values for columns by @cmancone
- Allow DI names on output map by @cmancone
- Minor addition by @cmancone
- Fixes/improvements for exposing belongs to via list/search handlers by @cmancone
- Don't drop the table by @cmancone
- Rotated secrets by @cmancone
- Version bump by @cmancone
- Proper handling of input errors by @cmancone
- Better string comparison by @cmancone
- Bugfix for list folders by @cmancone
- Merge pull request #12 from tnijboer/master by @cmancone
- Args for dynamic secrets by @cmancone
- Fix for repeating cors by @cmancone
- Ability to turn off greedy matching by @cmancone
- Strict email not required when fuzzy searching, list sub folders for secrets by @cmancone
- Better kwarg handling when calling functions through DI by @cmancone
- Version bump by @cmancone
- Death to backticks by @cmancone
- Audit headers by @cmancone
- Minor bug fi by @cmancone
- Minor bug fix by @cmancone
- A bit more flexibility by @cmancone
- Version bump by @cmancone
- A bit of flexibility for descendents by @cmancone
- Minor bug fix by @cmancone
- Minor tweak by @cmancone
- Route debugging by @cmancone
- Misc updates and fixes by @cmancone
- Version bump by @cmancone
- Auto import configs for modules by @cmancone
- Oops by @cmancone
- Working through the edge cases by @cmancone
- More minor updates/fixes by @cmancone
- Misc bugfixes by @cmancone
- Misc bug fixes by @cmancone
- Handler hooks by @cmancone
- Bug for an edge case by @cmancone
- Getting base caught up with the rest by @cmancone
- Columns for auditing by @conormancone-cimpress
- Don't need that import by @conormancone-cimpress
- No more json body for GET requests to search by @cmancone
- Version bump by @cmancone
- Extra input columns for validators by @cmancone
- Normalize the return value of to_json by @cmancone
- Allow authn|z to return 404 by @cmancone
- Fix for url quoting in lambdas... by @cmancone
- One more small tweak by @cmancone
- Better support for stand alone update handlers by @cmancone
- And test updates by @cmancone
- Need slightly different behavior by @cmancone
- Bugfix by @cmancone
- Misc bugfixes + minor reorg by @cmancone
- Minor bugfix + minor audit reorg by @cmancone
- Play nice by @cmancone
- Default by @cmancone
- Merge pull request #11 from cmancone/reformat by @cmancone
- Black by @cmancone
- Black by @cmancone
- Preparing for black by @cmancone
- Bug fixes for audit by @cmancone
- Audit by @cmancone
- Context-specifics by @cmancone
- Switch to poetry by @cmancone
- Ruff? by @cmancone
- S/yapf/ruff by @cmancone
- Use 0 for an example of pagination params by @cmancone
- More cleanup by @cmancone
- Deprecations... by @cmancone
- The ability to mock out classes from binding configs by @cmancone
- No more implicit readable ids, bugs regarding inconsistent autodoc path params by @cmancone
- Null dates FTW by @cmancone
- :( by @cmancone
- Version bump by @cmancone
- Forward/backward support for requests 2 by @cmancone
- Separate out schema by @cmancone
- Src/clearskies/ by @cmancone
- Triggers! by @cmancone
- Separate out schema helper as it will be needed elsewhere by @cmancone
- Better support for sub-routing in callables by @cmancone
- Misc bug fixes by @cmancone
- Expose the silent flag by @cmancone
- Bump by @cmancone
- Input validation hook by @cmancone
- Allow names for authz by @cmancone
- Search endpoint should accept GET for simple search by @cmancone
- Another oldie by @cmancone
- Oldest bug ever by @cmancone
- Tiny bit of logging by @cmancone
- Missing datetime as an injectable by @cmancone
- Better Handling for missing secrets by @cmancone
- Upsert by @cmancone
- Missing options for secret bearer by @cmancone
- Optionally convert to date by @cmancone
- Minor bug fixes by @cmancone
- Bugfix by @cmancone
- Merge pull request #10 from cmancone/decorators by @cmancone
- Version bump by @cmancone
- Finishing touches for now by @cmancone
- Handle DI config by @cmancone
- Starting on decorator usage by @cmancone
- Basic decorators done by @cmancone
- Working down the list by @cmancone
- Moving along by @cmancone
- Getting started by @cmancone
- Misc updates by @cmancone
- Misc bug fixes by @cmancone
- That bug was hiding for a while by @cmancone
- Return actual JSON by @cmancone
- Silent by default by @cmancone
- File backends by @cmancone
- Misc bug fixes by @cmancone
- Version bump by @cmancone
- Merge pull request #8 from tnijboer/akeyless-saml-profiles by @cmancone
- Levels and docs were backwards by @cmancone
- Boolean type by @cmancone
- Input output for converting models by @cmancone
- Category tree! by @cmancone
- Extend wheres to other operations by @cmancone
- Filter functions for list/search handlers by @cmancone
- Final authn/z tests by @cmancone
- More robust authz but needs more tests by @cmancone
- Official support for nested simple routers by @cmancone
- Better handling of relationship columns for docs by @cmancone
- Configurable model column name by @cmancone
- Clearly needs tests by @cmancone
- Minor bug by @cmancone
- Better type control by @cmancone
- Client side by @cmancone
- Related search by @cmancone
- Searching on parents via API by @cmancone
- Regrets by @cmancone
- Version bump by @cmancone
- And done by @cmancone
- N plus one done? by @cmancone
- Ground work for N+1 by @cmancone
- Cache some stuff for performance by @cmancone
- Logging by @cmancone
- Better column transformations and backend control by @cmancone
- Updates for autodocs and callables by @cmancone
- Minor fixes by @cmancone
- Give control to the handler by @cmancone
- Types! by @cmancone
- Security headers for hosted schema endpoint by @cmancone
- CLI routing data by @cmancone
- My shame is complete by @cmancone
- Better CORS routing by @cmancone
- Some missing CORS automation by @cmancone
- Misc fixes by @cmancone
- Slightly different expansion for child columns by @cmancone
- Include route parameters in autodocs by @cmancone
- Merge pull request #7 from cmancone/security-headers by @cmancone
- G2G? by @cmancone
- Merge branch 'master' into security-headers by @cmancone
- Resource routing for callables by @cmancone
- Couple more minor fixes by @cmancone
- Missing import for readable columns by @cmancone
- Minor tweak by @cmancone
- Stop hiding downstream errors by @cmancone
- And tests by @cmancone
- Return of the auto-integration by @cmancone
- 3.10 support by @cmancone
- Gt-lt could not compare non-numbers by @cmancone
- Merge pull request #6 from cmancone/many-to-many-with-data by @cmancone
- Excellent by @cmancone
- First go, needs tests by @cmancone
- Simplify routing for callables by @cmancone
- Better error handling for callables by @cmancone
- Better cooperation between simple routing and CLI by @cmancone
- Need base_url in callables to use with routing by @cmancone
- Make auth data more generally available by @cmancone
- Starting on CORS by @cmancone
- Working through the list by @cmancone
- Skeleton for a better approach to security headers by @cmancone
- No need for a security scheme for public auth by @cmancone
- Extra call by @cmancone
- Proper OAPI3.0 support, more flexible components for future by @cmancone
- Wasn't including root parameters in request doc by @cmancone
- Properly pass response headers through simple routing handler by @cmancone
- Version bump by @cmancone
- Schema bug, include respond headers on schema by @cmancone
- Properly pass through response header config by @cmancone
- More fine-tuning of routing by @cmancone
- Health Check handler by @cmancone
- Minor routing bug in schema endpoint by @cmancone
- Fix routing inconsistencies by @cmancone
- Forgot to set default value by @cmancone
- Bug fix with test by @cmancone
- Sigh by @cmancone
- Forgot to hook new backend up in DI by @cmancone
- More secrets by @cmancone
- More flexibility from datetime column by @cmancone
- Version bump, id column name bug by @cmancone
- Fixed memory backend to work with autoincrementing ids by @cmancone
- Minor bugs by @cmancone
- Test fix by @cmancone
- Minor bug fix by @cmancone
- Upstream changes in mygrations by @cmancone
- Version bump by @cmancone
- Various bug fixes/updates by @cmancone
- Minor bug fixes by @cmancone
- Version bump by @cmancone
- Minor tweaks by @cmancone
- Making use of additional configs by @cmancone
- New build process by @cmancone
- Merge pull request #5 from cmancone/moar_aws by @cmancone
- Ready for real-world testing by @cmancone
- Basic mygrations integration by @cmancone
- Pre-commit and another yapf round by @cmancone
- Doc updates by @cmancone
- Final details for callable schema and docs by @cmancone
- Tests for callable handler by @cmancone
- Starting on callable+schema, needs more tests by @cmancone
- Starting on schema for CLI handler by @cmancone
- Moving pagination to backend is complete (hopefully)! by @cmancone
- Next level of overhaul to move pagination into backends by @cmancone
- Moving pagination to backends by @cmancone
- Update one last test for auto case by @cmancone
- Done with autocasing by @cmancone
- Read cleanup, start on case swapping by @cmancone
- Final overhaul of handler separation by @cmancone
- New restful API by @cmancone
- Get handler by @cmancone
- Advanced search + tests by @cmancone
- Starting advanced search by @cmancone
- Simple search done! by @cmancone
- Slowly working through things... by @cmancone
- Finalizing details of simple search by @cmancone
- Test overhaul and separating list and search by @cmancone
- Updating tests for latest overhaul by @cmancone
- Separating out read controllers and finishing transition to single model class by @cmancone
- Combine model and models by @cmancone
- Start reorg of model/models to combine by @cmancone
- Tests! by @cmancone
- Start of dynamodb tests by @cmancone
- DynamoDB! (needs tests) by @cmancone
- DynamoDB backend that needs lots of tests by @cmancone
- String IDs, configurable id column name, and start of AWS by @cmancone
- Test docs by @cmancone
- One more silly bug by @cmancone
- Forgot to return on success by @cmancone
- Subtle logic error by @cmancone
- Version bump by @cmancone
- Fix an issue with auto import by @cmancone
- Debug mode? by @cmancone
- Searching with in operator by @cmancone
- Simple tweaks by @cmancone
- Moar docs! by @cmancone
- More docs and declare di_class at application level by @cmancone
- No periods in links by @cmancone
- Documentation updates and new DI priorities by @cmancone
- Lots more docs by @cmancone
- API backends by @cmancone
- Docs and optional memory backend replacement on tests by @cmancone
- Docs, docs, docs by @cmancone
- Docs, docs, docs by @cmancone
- Obnoxious bug fix by @cmancone
- Docs, docs, more docs by @cmancone
- Normalization and version bump by @cmancone
- More flexible context input by @cmancone
- Version bump by @cmancone
- Misc bug fixes by @cmancone
- MOAR documentation by @cmancone
- More docs by @cmancone
- Version bump by @cmancone
- Auth method documentation fixes by @cmancone
- Updates by @cmancone
- Cleanup and documentation by @cmancone
- Fixes by @cmancone
- Models by @cmancone
- Clarification and typos by @cmancone
- Nav by @cmancone
- SRP by @cmancone
- More docs! by @cmancone
- Outline of next steps by @cmancone
- Less is more by @cmancone
- Now with schema endpoint! by @cmancone
- OAI3! by @cmancone
- Very close to functional OAI3 autodoc by @cmancone
- Docs with routing by @cmancone
- Basic autodocs for the 'root' handlers by @cmancone
- Working through autodoc by @cmancone
- Version bump by @cmancone
- Starting on autodoc by @cmancone
- Version bump by @cmancone
- Another bug by @cmancone
- Bug fix by @cmancone
- Version bump by @cmancone
- Minor tweak and G2G by @cmancone
- Starting on docs, small adjustment to backend by @cmancone
- Update README.md by @cmancone
- README update by @cmancone
- Searching many-to-many (untested) by @cmancone
- Search by query parameters by @cmancone
- Some (almost) e2e tests by @cmancone
- Less caching, more input checking by @cmancone
- Tests look good by @cmancone
- First tests and minor bug fixes by @cmancone
- Untested attempt at joins by @cmancone
- JOIN parsing by @cmancone
- Working on join parsing by @cmancone
- Various fixes by @cmancone
- Minor improvements by @cmancone
- Misc bug fixes by @cmancone
- Also cache for function calls by @cmancone
- Bug fixes by @cmancone
- Missed the bind method on context by @cmancone
- Various bug fixes by @cmancone
- Untested ManyToMany by @cmancone
- Version bump by @cmancone
- AWS Contexts by @cmancone
- Tweak for config info by @cmancone
- Switching to pymysql because it is pure python and works on a lambda by @cmancone
- Minor bug is swallowing errors by @cmancone
- Authorization? by @cmancone
- Auth0 JWKs auth by @cmancone
- Untested attempt to add routing to CLI by @cmancone
- Minor updates after some production use by @cmancone
- Merge pull request #4 from cmancone/feature/native_di by @cmancone
- Pinject is dead by @cmancone
- Ditch pinject by @cmancone
- Starting on tests for DI by @cmancone
- Just laying some basic thoughts by @cmancone
- Minor fixes by @cmancone
- Version bump by @cmancone
- Merge pull request #3 from cmancone/feature/callable-cli by @cmancone
- Cli, secrets, and API backend overhaul by @cmancone
- Untested callable handler by @cmancone
- Version bump by @cmancone
- Merge pull request #2 from cmancone/feature/relationships by @cmancone
- Final changes after tests by @cmancone
- Test context (needs tests) by @cmancone
- Separate application configuration from execution context by @cmancone
- Input output is now passed in at call time rather than a singleton by @cmancone
- Load backend results in memory to avoid cursor confusion by @cmancone
- Working but issues with a shared cursor by @cmancone
- Simple routing + tests by @cmancone
- Simple routing, needs more tests by @cmancone
- WIP by @cmancone
- Column overrides by @cmancone
- Output map by @cmancone
- Better way of setting input requirements by @cmancone
- Final HasMany + tests by @cmancone
- WIP but want to save by @cmancone
- Rolling this back: this feature will cause more confusion then it will solve problems by @cmancone
- Working out just how crazy I want to get with this feature by @cmancone
- Working on can_create functionality for belongs_to by @cmancone
- Updates per codereview answers by @cmancone
- Version bump by @cmancone
- Merge pull request #1 from cmancone/feature/configurable_auth by @cmancone
- Cleanup by @cmancone
- Verified changes for auth-in-handler-config by @cmancone
- Finished tweaks and tests for auth in configuration by @cmancone
- Flow seems to work but haven't updated all the tests by @cmancone
- Finished with tests by @cmancone
- Version bump by @cmancone
- Working changes for integration testing, needs a double check by @cmancone
- Final touches and tests by @cmancone
- Testing by @cmancone
- Working filtering by @cmancone
- All operators covered by @cmancone
- Possibly the most ridiculous python I've ever written by @cmancone
- Version bump by @cmancone
- Minor tweaks by @cmancone
- Version bump by @cmancone
- Latest changes working by @cmancone
- Some more tweaks for new config method by @cmancone
- Experimenting with a new way of managing DI config by @cmancone
- Bumping version for new release by @cmancone
- Restful API with basic tests by @cmancone
- Restful API - needs tests by @cmancone
- Last changes for working example by @cmancone
- Working through changes for a fully functional example by @cmancone
- Reorg for input checking, easier column generation, and email column type by @cmancone
- Sigh by @cmancone
- Routed handlers and CRUD by @cmancone
- Basics and one working test for routing handlers by @cmancone
- Working on some basic routing by @cmancone
- Updated everything to use InputOutput by @cmancone
- Convert handlers to use new InputOutput object by @cmancone
- First public release by @cmancone
- Preparing for packaging by @cmancone
- WSGI ready? by @cmancone
- Done with column types for now by @cmancone
- Select column and more input checks/tests by @cmancone
- Tested belongs to by @cmancone
- BelongsTo - needs tests by @cmancone
- Tests for created and updated by @cmancone
- Forgot to update init.py by @cmancone
- Starting on created and updated columns - need tests by @cmancone
- Better consistency and concept of writeable column types by @cmancone
- Rename + add a brief overview of the project by @cmancone
- Fill in some tests by @cmancone
- Filling out search helpers by @cmancone
- Close to finishing up read handler by @cmancone
- Starting on read by @cmancone
- Delete functionality by @cmancone
- Auth tests + update + update tests by @cmancone
- Create handler working and tested by @cmancone
- First test on create handler: needs more! by @cmancone
- Ready to test create handler, but need some mocks by @cmancone
- Updating columns for some better config checking and adding in input checks by @cmancone
- Tests for input requirements by @cmancone
- Starting up on organization for input requirements/checking by @cmancone
- JSON conversion? by @cmancone
- Starting to fill out create handler by @cmancone
- Finished tests for handler base by @cmancone
- Couple more quick tests by @cmancone
- Start on handlers by @cmancone
- SecretBearer authentication by @cmancone
- Finished tests for api backend by @cmancone
- Small reorg, working on cursor backend tests by @cmancone
- Finished test on new models class by @cmancone
- Working on tests for models by @cmancone
- Tests on new cursor backend by @cmancone
- Moved searching to backend - needs tests everywhere by @cmancone
- Switching model to backend system by @cmancone
- JSON column type by @cmancone
- Tests for environment file by @cmancone
- Working through tests and final details by @cmancone
- More details on environment and secret configuration: needs tests by @cmancone
- Working models, some tests, starting up on environment/secrets by @cmancone
- Working on model and columns by @cmancone
- Filling out model, needs tests by @cmancone
- Len for models by @cmancone
- Query building by @cmancone
- Building out query builder by @cmancone
- Working condition parser by @cmancone
- Models and model base in progress by @cmancone

### Fixed
- Exit 1 on pytest error
- Github actions
- Pre-commit fail on poetry
- Use built-in function for non count backend
- Fix workflow black
- Fix tests
- Fix workflow
- Fix workflow
- Timestamp issue
- Fix list_sub_folders
- Tests for WSGI input/output by @cmancone

### Removed
- Remove old handlers by @cmancone
- Remove auto dependency loading by @cmancone

## New Contributors
* @ made their first contribution
* @tnijboer made their first contribution
* @conormancone-cimpress made their first contribution
[2.3.1]: https://github.com/clearskies-py/clearskies/compare/v2.3.0..v2.3.1
[2.3.0]: https://github.com/clearskies-py/clearskies/compare/v2.2.1..v2.3.0
[2.2.1]: https://github.com/clearskies-py/clearskies/compare/v2.2.0..v2.2.1
[2.2.0]: https://github.com/clearskies-py/clearskies/compare/v2.1.15..v2.2.0
[2.1.15]: https://github.com/clearskies-py/clearskies/compare/v2.1.14..v2.1.15
[2.1.14]: https://github.com/clearskies-py/clearskies/compare/v2.1.13..v2.1.14
[2.1.13]: https://github.com/clearskies-py/clearskies/compare/v2.1.12..v2.1.13
[2.1.12]: https://github.com/clearskies-py/clearskies/compare/v2.1.11..v2.1.12
[2.1.11]: https://github.com/clearskies-py/clearskies/compare/v2.1.10..v2.1.11
[2.1.10]: https://github.com/clearskies-py/clearskies/compare/v2.1.9..v2.1.10
[2.1.9]: https://github.com/clearskies-py/clearskies/compare/v2.1.8..v2.1.9
[2.1.8]: https://github.com/clearskies-py/clearskies/compare/v2.1.7..v2.1.8
[2.1.7]: https://github.com/clearskies-py/clearskies/compare/v2.1.6..v2.1.7
[2.1.6]: https://github.com/clearskies-py/clearskies/compare/v2.1.5..v2.1.6
[2.1.5]: https://github.com/clearskies-py/clearskies/compare/v2.1.4..v2.1.5
[2.1.4]: https://github.com/clearskies-py/clearskies/compare/v2.1.3..v2.1.4
[2.1.3]: https://github.com/clearskies-py/clearskies/compare/v2.1.2..v2.1.3
[2.1.2]: https://github.com/clearskies-py/clearskies/compare/v2.1.1..v2.1.2
[2.1.1]: https://github.com/clearskies-py/clearskies/compare/v2.1.0..v2.1.1
[2.1.0]: https://github.com/clearskies-py/clearskies/compare/v2.0.68..v2.1.0
[2.0.68]: https://github.com/clearskies-py/clearskies/compare/v2.0.67..v2.0.68
[2.0.67]: https://github.com/clearskies-py/clearskies/compare/v2.0.66..v2.0.67
[2.0.66]: https://github.com/clearskies-py/clearskies/compare/v2.0.65..v2.0.66
[2.0.65]: https://github.com/clearskies-py/clearskies/compare/v2.0.64..v2.0.65
[2.0.64]: https://github.com/clearskies-py/clearskies/compare/v2.0.63..v2.0.64
[2.0.63]: https://github.com/clearskies-py/clearskies/compare/v2.0.62..v2.0.63
[2.0.62]: https://github.com/clearskies-py/clearskies/compare/v2.0.61..v2.0.62
[2.0.61]: https://github.com/clearskies-py/clearskies/compare/v2.0.60..v2.0.61
[2.0.60]: https://github.com/clearskies-py/clearskies/compare/v2.0.59..v2.0.60
[2.0.59]: https://github.com/clearskies-py/clearskies/compare/v2.0.58..v2.0.59
[2.0.58]: https://github.com/clearskies-py/clearskies/compare/v2.0.57..v2.0.58
[2.0.57]: https://github.com/clearskies-py/clearskies/compare/v2.0.56..v2.0.57
[2.0.56]: https://github.com/clearskies-py/clearskies/compare/v2.0.55..v2.0.56
[2.0.55]: https://github.com/clearskies-py/clearskies/compare/v2.0.54..v2.0.55
[2.0.54]: https://github.com/clearskies-py/clearskies/compare/v2.0.53..v2.0.54
[2.0.53]: https://github.com/clearskies-py/clearskies/compare/v2.0.52..v2.0.53
[2.0.52]: https://github.com/clearskies-py/clearskies/compare/v2.0.51..v2.0.52
[2.0.51]: https://github.com/clearskies-py/clearskies/compare/v2.0.50..v2.0.51
[2.0.50]: https://github.com/clearskies-py/clearskies/compare/v2.0.49..v2.0.50
[2.0.49]: https://github.com/clearskies-py/clearskies/compare/v2.0.48..v2.0.49
[2.0.48]: https://github.com/clearskies-py/clearskies/compare/v2.0.47..v2.0.48
[2.0.47]: https://github.com/clearskies-py/clearskies/compare/v2.0.46..v2.0.47
[2.0.46]: https://github.com/clearskies-py/clearskies/compare/v2.0.45..v2.0.46
[2.0.45]: https://github.com/clearskies-py/clearskies/compare/v2.0.44..v2.0.45
[2.0.44]: https://github.com/clearskies-py/clearskies/compare/v2.0.43..v2.0.44
[2.0.43]: https://github.com/clearskies-py/clearskies/compare/v2.0.42..v2.0.43
[2.0.42]: https://github.com/clearskies-py/clearskies/compare/v2.0.41..v2.0.42
[2.0.41]: https://github.com/clearskies-py/clearskies/compare/v2.0.40..v2.0.41
[2.0.40]: https://github.com/clearskies-py/clearskies/compare/v2.0.39..v2.0.40
[2.0.39]: https://github.com/clearskies-py/clearskies/compare/v2.0.38..v2.0.39
[2.0.38]: https://github.com/clearskies-py/clearskies/compare/v2.0.37..v2.0.38
[2.0.37]: https://github.com/clearskies-py/clearskies/compare/v2.0.36..v2.0.37
[2.0.36]: https://github.com/clearskies-py/clearskies/compare/v2.0.35..v2.0.36
[2.0.35]: https://github.com/clearskies-py/clearskies/compare/v2.0.34..v2.0.35
[2.0.34]: https://github.com/clearskies-py/clearskies/compare/v2.0.33..v2.0.34
[2.0.33]: https://github.com/clearskies-py/clearskies/compare/v2.0.32..v2.0.33
[2.0.32]: https://github.com/clearskies-py/clearskies/compare/v2.0.31..v2.0.32
[2.0.31]: https://github.com/clearskies-py/clearskies/compare/v2.0.30..v2.0.31
[2.0.30]: https://github.com/clearskies-py/clearskies/compare/v2.0.29..v2.0.30
[2.0.29]: https://github.com/clearskies-py/clearskies/compare/v2.0.28..v2.0.29
[2.0.28]: https://github.com/clearskies-py/clearskies/compare/v2.0.27..v2.0.28
[2.0.27]: https://github.com/clearskies-py/clearskies/compare/v2.0.26..v2.0.27
[2.0.26]: https://github.com/clearskies-py/clearskies/compare/v2.0.25..v2.0.26
[2.0.25]: https://github.com/clearskies-py/clearskies/compare/v2.0.24..v2.0.25
[2.0.24]: https://github.com/clearskies-py/clearskies/compare/v2.0.23..v2.0.24
[2.0.23]: https://github.com/clearskies-py/clearskies/compare/v2.0.22..v2.0.23
[2.0.22]: https://github.com/clearskies-py/clearskies/compare/v2.0.21..v2.0.22
[2.0.21]: https://github.com/clearskies-py/clearskies/compare/v2.0.20..v2.0.21
[2.0.20]: https://github.com/clearskies-py/clearskies/compare/v2.0.19..v2.0.20
[2.0.19]: https://github.com/clearskies-py/clearskies/compare/v2.0.18..v2.0.19
[2.0.18]: https://github.com/clearskies-py/clearskies/compare/v2.0.17..v2.0.18
[2.0.17]: https://github.com/clearskies-py/clearskies/compare/v2.0.16..v2.0.17
[2.0.16]: https://github.com/clearskies-py/clearskies/compare/v2.0.15..v2.0.16
[2.0.15]: https://github.com/clearskies-py/clearskies/compare/v2.0.14..v2.0.15
[2.0.14]: https://github.com/clearskies-py/clearskies/compare/v2.0.13..v2.0.14
[2.0.13]: https://github.com/clearskies-py/clearskies/compare/v2.0.12..v2.0.13
[2.0.12]: https://github.com/clearskies-py/clearskies/compare/v2.0.11..v2.0.12
[2.0.11]: https://github.com/clearskies-py/clearskies/compare/v2.0.10..v2.0.11
[2.0.10]: https://github.com/clearskies-py/clearskies/compare/v2.0.9..v2.0.10
[2.0.9]: https://github.com/clearskies-py/clearskies/compare/v2.0.8..v2.0.9
[2.0.8]: https://github.com/clearskies-py/clearskies/compare/v2.0.7..v2.0.8
[2.0.7]: https://github.com/clearskies-py/clearskies/compare/v2.0.6..v2.0.7
[2.0.6]: https://github.com/clearskies-py/clearskies/compare/v2.0.5..v2.0.6
[2.0.5]: https://github.com/clearskies-py/clearskies/compare/v2.0.4..v2.0.5
[2.0.4]: https://github.com/clearskies-py/clearskies/compare/v2.0.3..v2.0.4
[2.0.3]: https://github.com/clearskies-py/clearskies/compare/v2.0.2..v2.0.3
[2.0.2]: https://github.com/clearskies-py/clearskies/compare/v2.0.1..v2.0.2
[2.0.1]: https://github.com/clearskies-py/clearskies/compare/v2.0.0..v2.0.1

<!-- generated by git-cliff -->
