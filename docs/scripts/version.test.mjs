import test from 'node:test'
import assert from 'node:assert/strict'
import { DEV_VERSION, displayVersion, resolveVersion, VERSION_ENV } from './version.mjs'

test('a release tag becomes a v-prefixed display version', () => {
  assert.equal(displayVersion('v0.1.0'), 'v0.1.0')
  assert.equal(displayVersion('1.2.3'), 'v1.2.3')
  assert.equal(displayVersion('v2.0.0-rc.1'), 'v2.0.0-rc.1')
  assert.equal(displayVersion('quality4C-v0.1.0'), 'v0.1.0')
  assert.equal(displayVersion('release-1.4.0'), 'v1.4.0')
})

test('a build without release metadata shows the development fallback', () => {
  assert.equal(displayVersion(undefined), DEV_VERSION)
  assert.equal(displayVersion(''), DEV_VERSION)
  assert.equal(displayVersion('   '), DEV_VERSION)
  assert.equal(DEV_VERSION, 'dev')
})

test('a value that is not a semver tag passes through trimmed', () => {
  assert.equal(displayVersion(' release-2026.1 '), 'release-2026.1')
})

test('resolveVersion reads the build-time environment variable', () => {
  assert.equal(VERSION_ENV, 'Q4C_VERSION')
  assert.equal(resolveVersion({}), DEV_VERSION)
  assert.equal(resolveVersion({ Q4C_VERSION: '' }), DEV_VERSION)
  assert.equal(resolveVersion({ Q4C_VERSION: 'v0.1.0' }), 'v0.1.0')
})
