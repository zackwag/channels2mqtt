# Changelog

## [2.0.0](https://github.com/zackwag/channels2mqtt/compare/v1.7.1...v2.0.0) (2027-01-01)


### ⚠ BREAKING CHANGES

* run the container as a non-root user ([#44](https://github.com/zackwag/channels2mqtt/issues/44))

### Features

* run the container as a non-root user ([#44](https://github.com/zackwag/channels2mqtt/issues/44)) ([564808f](https://github.com/zackwag/channels2mqtt/commit/564808f3f7f37689a4189bc0e04786a9bd2c8c3b))

## [1.7.1](https://github.com/zackwag/channels2mqtt/compare/v1.7.0...v1.7.1) (2026-12-14)


### Bug Fixes

* exclude only imports when INCLUDE_IMPORTS is false ([#38](https://github.com/zackwag/channels2mqtt/issues/38)) ([8eb0c41](https://github.com/zackwag/channels2mqtt/commit/8eb0c4174ce889abeaf4b979d1a7e391e0cb3619))

## [1.7.0](https://github.com/zackwag/channels2mqtt/compare/v1.6.0...v1.7.0) (2026-12-12)


### Features

* support running as a Home Assistant add-on ([#31](https://github.com/zackwag/channels2mqtt/issues/31)) ([2751f33](https://github.com/zackwag/channels2mqtt/commit/2751f33ea40c5b770ea4a7f25e837fda5f632c0e))

## [1.6.0](https://github.com/zackwag/channels2mqtt/compare/v1.5.1...v1.6.0) (2026-11-29)


### Features

* TLS and client certificate options for the MQTT connection ([#23](https://github.com/zackwag/channels2mqtt/issues/23)) ([8db93b6](https://github.com/zackwag/channels2mqtt/commit/8db93b618a8445dfe5f07172747b7f3411b44b8c))


### Bug Fixes

* treat an empty MQTT_PORT as unset ([#22](https://github.com/zackwag/channels2mqtt/issues/22)) ([bd9dd25](https://github.com/zackwag/channels2mqtt/commit/bd9dd250f77c33dbd129dc3c12b13b4dd20a2c83))

## [1.5.1](https://github.com/zackwag/channels2mqtt/compare/v1.5.0...v1.5.1) (2026-11-21)


### Bug Fixes

* exclude skipped jobs from upcoming recordings ([#20](https://github.com/zackwag/channels2mqtt/issues/20)) ([93dd616](https://github.com/zackwag/channels2mqtt/commit/93dd616881a3420e657dcc3617d1545ed9ab2d14))

## [1.5.0](https://github.com/zackwag/channels2mqtt/compare/v1.4.1...v1.5.0) (2026-11-20)


### Features

* add INCLUDE_IMPORTS flag to filter out watched-folder recordings ([#17](https://github.com/zackwag/channels2mqtt/issues/17)) ([4b19b26](https://github.com/zackwag/channels2mqtt/commit/4b19b26285f50aa720bd6dcda6859e60b0c154cb))

## [1.4.1](https://github.com/zackwag/channels2mqtt/compare/v1.4.0...v1.4.1) (2026-11-11)


### Miscellaneous Chores

* **deps:** bump paho-mqtt from 2.1.0 to 2.2.0 ([#16](https://github.com/zackwag/channels2mqtt/issues/16)) ([6448529](https://github.com/zackwag/channels2mqtt/commit/64485290b437b82ea3c8991801e6861bff562e1a))
* **deps:** bump python from 3.14-slim to 3.15-slim ([#15](https://github.com/zackwag/channels2mqtt/issues/15)) ([ad78df2](https://github.com/zackwag/channels2mqtt/commit/ad78df2374058a640315468a947665f01cbca001))
* fix dependabot commit-message prefixes for conventional commits ([#13](https://github.com/zackwag/channels2mqtt/issues/13)) ([4c084b9](https://github.com/zackwag/channels2mqtt/commit/4c084b93e5684a236288f3a07e06085f636745f0))

## [1.4.0](https://github.com/zackwag/channels2mqtt/compare/v1.3.1...v1.4.0) (2026-09-17)


### Features

* **ci:** add ruff lint + format check ([#10](https://github.com/zackwag/channels2mqtt/issues/10)) ([759ef68](https://github.com/zackwag/channels2mqtt/commit/759ef68194a7907dc407962dc878eb0773117cbf))

## [1.3.1](https://github.com/zackwag/channels2mqtt/compare/v1.3.0...v1.3.1) (2026-09-17)


### Bug Fixes

* **ci:** use RELEASE_PLEASE_TOKEN so releases trigger downstream workflows ([#8](https://github.com/zackwag/channels2mqtt/issues/8)) ([7831b7e](https://github.com/zackwag/channels2mqtt/commit/7831b7ec9f5138a224ba8234ac48dad04e0f3bc3))

## [1.3.0](https://github.com/zackwag/channels2mqtt/compare/v1.2.0...v1.3.0) (2026-09-17)


### Features

* **ci:** adopt release-please ([#6](https://github.com/zackwag/channels2mqtt/issues/6)) ([4c40b5a](https://github.com/zackwag/channels2mqtt/commit/4c40b5a8f59f58eaf746ce1f55d60bac1e2a3811))
