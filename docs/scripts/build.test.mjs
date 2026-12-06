import test from 'node:test'
import assert from 'node:assert/strict'
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import {
  excludedRoutes,
  EXCLUDED_DIRS,
  expectedPages,
  missingRoutes,
  versionProblems,
} from './check-build.mjs'

function makeDist(files) {
  const distDir = mkdtempSync(join(tmpdir(), 'q4c-dist-'))
  const entries = Array.isArray(files) ? files.map((file) => [file, '']) : Object.entries(files)
  for (const [file, content] of entries) {
    mkdirSync(dirname(join(distDir, file)), { recursive: true })
    writeFileSync(join(distDir, file), content)
  }
  return distDir
}

test('the expected site has one page per tool and no internal docs', () => {
  const pages = expectedPages()
  assert.deepEqual(EXCLUDED_DIRS, ['agents', 'adr'])

  assert.deepEqual(pages, [
    'index.html',
    '404.html',
    'tools/index.html',
    'tools/crap4C.html',
    'tools/dry4C.html',
    'tools/mutate4C.html',
  ])
  assert.ok(!pages.some((page) => /agents|adr/.test(page)))
})

test('missingRoutes reports absent pages', (t) => {
  const distDir = makeDist(['index.html'])
  t.after(() => rmSync(distDir, { recursive: true, force: true }))

  assert.deepEqual(missingRoutes({ distDir }), [
    '404.html',
    'tools/index.html',
    'tools/crap4C.html',
    'tools/dry4C.html',
    'tools/mutate4C.html',
  ])
})

test('excludedRoutes reports repo-only docs that leaked into dist', (t) => {
  const distDir = makeDist([
    'index.html',
    'agents/domain.html',
    'agents/issue-tracker.html',
    'adr/0002-docs-site.html',
  ])
  t.after(() => rmSync(distDir, { recursive: true, force: true }))

  assert.deepEqual(excludedRoutes(distDir), [
    'adr/0002-docs-site.html',
    'agents/domain.html',
    'agents/issue-tracker.html',
  ])
})

test('excludedRoutes is silent for a clean build', (t) => {
  const distDir = makeDist(['index.html', 'tools/crap4C.html'])
  t.after(() => rmSync(distDir, { recursive: true, force: true }))

  assert.deepEqual(excludedRoutes(distDir), [])
})

test('versionProblems requires the built version in the footer copyright', (t) => {
  const distDir = makeDist({
    'tools/crap4C.html': '<footer>© Mohammad Fatehi · v0.1.0</footer>',
    'tools/dry4C.html': '<footer>© Mohammad Fatehi · v0.1.0</footer>',
    'tools/mutate4C.html': '<footer>© Mohammad Fatehi · dev</footer>',
  })
  t.after(() => rmSync(distDir, { recursive: true, force: true }))

  assert.deepEqual(versionProblems({ distDir, version: 'v0.1.0' }), [
    'tools/mutate4C.html: version "v0.1.0" is not shown in the footer copyright',
  ])
  assert.deepEqual(versionProblems({ distDir, version: 'dev' }), [
    'tools/crap4C.html: version "dev" is not shown in the footer copyright',
    'tools/dry4C.html: version "dev" is not shown in the footer copyright',
  ])
})

test('versionProblems rejects a version outside its footer slot', (t) => {
  // Substring presence anywhere would let a code sample that mentions the
  // version pass; only the footer copyright line is the version display.
  const distDir = makeDist({
    'tools/crap4C.html': '<code>history shows v0.1.0 shipped</code>',
  })
  t.after(() => rmSync(distDir, { recursive: true, force: true }))

  assert.deepEqual(versionProblems({ distDir, version: 'v0.1.0', pages: ['tools/crap4C.html'] }), [
    'tools/crap4C.html: version "v0.1.0" is not shown in the footer copyright',
  ])
})

test('versionProblems flags a literal undefined in the page', (t) => {
  const distDir = makeDist({
    'tools/crap4C.html': '<p>undefined</p><footer>© Mohammad Fatehi · v0.1.0</footer>',
  })
  t.after(() => rmSync(distDir, { recursive: true, force: true }))

  assert.deepEqual(versionProblems({ distDir, version: 'v0.1.0', pages: ['tools/crap4C.html'] }), [
    'tools/crap4C.html: literal "undefined" in the built page',
  ])
})
