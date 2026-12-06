import test from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  buildTools,
  readTools,
  REQUIRED_TOOL_HEADINGS,
  repoToolPaths,
  TOOLS,
  ToolDocsError,
} from './tools.mjs'

const REAL_REPO_ROOT = fileURLToPath(new URL('../..', import.meta.url))

function fixtureReadme({ toolHeadings = ['crap4C', 'dry4C', 'mutate4C'] } = {}) {
  const tool = (name) =>
    toolHeadings.includes(name)
      ? `## ${name}\n\n${name} is a tool.\n\n### Run\n\n\`\`\`bash\nbin/${name.toLowerCase()}\n\`\`\`\n`
      : ''
  return [
    '# quality4C',
    '',
    'C code quality tools that share one metrics snapshot.',
    '',
    '## Install',
    '',
    '```bash',
    'pip install -e ".[dev]"',
    '```',
    '',
    tool('crap4C') +
      tool('dry4C') +
      tool('mutate4C') +
      '## License',
    '',
    '0BSD. See [LICENSE](LICENSE).',
    '',
  ].join('\n')
}

function makeFixtureRepo(readme) {
  const root = mkdtempSync(join(tmpdir(), 'q4c-repo-'))
  writeFileSync(join(root, 'README.md'), readme)
  return root
}

function fixtureOut() {
  return mkdtempSync(join(tmpdir(), 'q4c-tools-'))
}

test('every required tool section exists in the README at HEAD', () => {
  const { readmePath } = repoToolPaths(REAL_REPO_ROOT)
  const tools = readTools({ readmePath })

  assert.deepEqual(REQUIRED_TOOL_HEADINGS, ['## crap4C', '## dry4C', '## mutate4C'])
  assert.deepEqual(tools.map((tool) => tool.name), TOOLS.map((tool) => tool.name))
  assert.match(tools[0].body, /CRAP = CC² × \(1 − coverage\)³ \+ CC/)
})

test('buildTools generates one page per tool section of the README', () => {
  const repoRoot = makeFixtureRepo(
    fixtureReadme() +
      '## mutate4C-extra-marker\nNot part of any tool section.\n',
  )
  const outDir = fixtureOut()
  try {
    const { tools, written } = buildTools({ ...repoToolPaths(repoRoot), outDir })

    assert.equal(tools.length, 3)
    assert.deepEqual(written, ['index.md', 'crap4C.md', 'dry4C.md', 'mutate4C.md'])

    const crapPage = readFileSync(join(outDir, 'crap4C.md'), 'utf8')
    assert.match(crapPage, /^title: crap4C$/m)
    assert.match(crapPage, /^description: "crap4C is a tool\."$/m)
    assert.match(crapPage, /^### Run$/m)
    assert.match(crapPage, /bin\/crap4c/)
    // Every entry links to Learn (reference.md: Reference to Learn).
    assert.match(crapPage, /\[Learn\]\(\/learn\/\)/)

    // Each page carries only its own section.
    const dryPage = readFileSync(join(outDir, 'dry4C.md'), 'utf8')
    assert.match(dryPage, /^# dry4C$/m)
    assert.ok(!dryPage.includes('mutate4C is a tool.'))
    assert.ok(!dryPage.includes('pip install'))
    assert.ok(!readFileSync(join(outDir, 'index.md'), 'utf8').includes('mutate4C-extra-marker'))

    const index = readFileSync(join(outDir, 'index.md'), 'utf8')
    for (const tool of TOOLS) {
      assert.match(index, new RegExp(`\\[${tool.name}\\]\\(/tools/${tool.name}\\)`))
    }
  } finally {
    rmSync(repoRoot, { recursive: true, force: true })
    rmSync(outDir, { recursive: true, force: true })
  }
})

test('relative links are rewritten to GitHub sources, others left alone', () => {
  const readme = fixtureReadme().replace(
    'bin/mutate4c\n```',
    'bin/mutate4c\n```\n\nSee [LICENSE](LICENSE) and [the site](https://example.com) and [the tool](#crap4c).',
  )
  const repoRoot = makeFixtureRepo(readme)
  const outDir = fixtureOut()
  try {
    buildTools({ ...repoToolPaths(repoRoot), outDir })
    const page = readFileSync(join(outDir, 'mutate4C.md'), 'utf8')
    assert.match(page, /\[LICENSE\]\(https:\/\/github\.com\/MahdiFatehi1996\/quality4C\/blob\/main\/LICENSE\)/)
    assert.match(page, /\[the site\]\(https:\/\/example\.com\)/)
    assert.match(page, /\[the tool\]\(#crap4c\)/)
  } finally {
    rmSync(repoRoot, { recursive: true, force: true })
    rmSync(outDir, { recursive: true, force: true })
  }
})

test('links inside code spans and fences are left alone', () => {
  const readme = fixtureReadme().replace(
    'bin/dry4c\n```',
    'bin/dry4c\n```\n\nRun `./dry4c --changed` then see `[doc](guide.md)`.\n\n```\n[not a link](x.md)\n```',
  )
  const repoRoot = makeFixtureRepo(readme)
  const outDir = fixtureOut()
  try {
    buildTools({ ...repoToolPaths(repoRoot), outDir })
    const page = readFileSync(join(outDir, 'dry4C.md'), 'utf8')
    assert.match(page, /`\[doc\]\(guide\.md\)`/)
    assert.match(page, /\[not a link\]\(x\.md\)/)
    assert.doesNotMatch(page, /blob\/main\/guide\.md/)
  } finally {
    rmSync(repoRoot, { recursive: true, force: true })
    rmSync(outDir, { recursive: true, force: true })
  }
})

test('a missing required tool heading fails the build', () => {
  const repoRoot = makeFixtureRepo(
    fixtureReadme({ toolHeadings: ['crap4C', 'mutate4C'] }),
  )
  const outDir = fixtureOut()
  try {
    assert.throws(
      () => buildTools({ ...repoToolPaths(repoRoot), outDir }),
      (error) => {
        assert.ok(error instanceof ToolDocsError)
        assert.match(error.message, /required heading "## dry4C" is missing/)
        return true
      },
    )
  } finally {
    rmSync(repoRoot, { recursive: true, force: true })
    rmSync(outDir, { recursive: true, force: true })
  }
})

test('a missing README fails the build', () => {
  const repoRoot = mkdtempSync(join(tmpdir(), 'q4c-repo-'))
  const outDir = fixtureOut()
  try {
    assert.throws(
      () => buildTools({ ...repoToolPaths(repoRoot), outDir }),
      (error) => {
        assert.ok(error instanceof ToolDocsError)
        assert.match(error.message, /missing README/)
        return true
      },
    )
  } finally {
    rmSync(repoRoot, { recursive: true, force: true })
    rmSync(outDir, { recursive: true, force: true })
  }
})

test('buildTools is idempotent and removes stale pages', () => {
  const repoRoot = makeFixtureRepo(fixtureReadme())
  const outDir = fixtureOut()
  try {
    buildTools({ ...repoToolPaths(repoRoot), outDir })
    writeFileSync(join(outDir, 'stale.md'), 'stale')

    const second = buildTools({ ...repoToolPaths(repoRoot), outDir })
    assert.deepEqual(second.written, [])
    assert.deepEqual(second.unchanged, ['index.md', 'crap4C.md', 'dry4C.md', 'mutate4C.md'])
    assert.deepEqual(second.removed, ['stale.md'])
  } finally {
    rmSync(repoRoot, { recursive: true, force: true })
    rmSync(outDir, { recursive: true, force: true })
  }
})
