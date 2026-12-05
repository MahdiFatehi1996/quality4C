import test from 'node:test'
import assert from 'node:assert/strict'
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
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

function makeFixtureRepo(readmes) {
  const root = mkdtempSync(join(tmpdir(), 'q4c-repo-'))
  for (const [path, content] of Object.entries(readmes)) {
    const file = join(root, path)
    mkdirSync(file.slice(0, file.lastIndexOf('/')), { recursive: true })
    writeFileSync(file, content)
  }
  return root
}

function fixtureOut() {
  return mkdtempSync(join(tmpdir(), 'q4c-tools-'))
}

function readme(name, extra = '') {
  return `# ${name}\n\n${name} is a tool.\n\n## Run\n\n\`\`\`bash\n./${name.toLowerCase()}\n\`\`\`\n${extra}`
}

test('every tool README at HEAD carries its required title heading', () => {
  const { readmes } = repoToolPaths(REAL_REPO_ROOT)
  const tools = readTools({ readmes })

  assert.deepEqual(REQUIRED_TOOL_HEADINGS, ['# crap4C ', '# dry4C ', '# mutate4C '])
  assert.deepEqual(tools.map((tool) => tool.name), TOOLS.map((tool) => tool.name))
})

test('buildTools generates one page per tool from its README', () => {
  const repoRoot = makeFixtureRepo({
    'crap4C/README.md': readme('crap4C', '\nCRAP = CC² × (1 − coverage)³ + CC\n'),
    'dry4C/README.md': readme('dry4C'),
    'mutate4C/README.md': readme('mutate4C'),
  })
  const outDir = fixtureOut()
  try {
    const { tools, written } = buildTools({ ...repoToolPaths(repoRoot), outDir })

    assert.equal(tools.length, 3)
    assert.deepEqual(written, ['index.md', 'crap4C.md', 'dry4C.md', 'mutate4C.md'])

    const crapPage = readFileSync(join(outDir, 'crap4C.md'), 'utf8')
    assert.match(crapPage, /^title: crap4C$/m)
    assert.match(crapPage, /^description: "crap4C is a tool\."$/m)
    assert.match(crapPage, /CRAP = CC² × \(1 − coverage\)³ \+ CC/)

    const index = readFileSync(join(outDir, 'index.md'), 'utf8')
    for (const tool of TOOLS) {
      assert.match(index, new RegExp(`\\[${tool.name}\\]\\(/tools/${tool.name}\\)`))
    }
  } finally {
    rmSync(repoRoot, { recursive: true, force: true })
    rmSync(outDir, { recursive: true, force: true })
  }
})

test('relative links are rewritten to sibling routes or GitHub sources', () => {
  const repoRoot = makeFixtureRepo({
    'crap4C/README.md': readme('crap4C'),
    'dry4C/README.md': readme('dry4C'),
    'mutate4C/README.md':
      readme('mutate4C', '\nSee [crap4C](../crap4C) and [LICENSE](LICENSE) and [the site](https://example.com).\n'),
  })
  const outDir = fixtureOut()
  try {
    buildTools({ ...repoToolPaths(repoRoot), outDir })
    const page = readFileSync(join(outDir, 'mutate4C.md'), 'utf8')
    assert.match(page, /\[crap4C\]\(\/tools\/crap4C\)/)
    assert.match(
      page,
      /\[LICENSE\]\(https:\/\/github\.com\/MahdiFatehi1996\/quality4C\/blob\/main\/mutate4C\/LICENSE\)/,
    )
    assert.match(page, /\[the site\]\(https:\/\/example\.com\)/)
  } finally {
    rmSync(repoRoot, { recursive: true, force: true })
    rmSync(outDir, { recursive: true, force: true })
  }
})

test('links inside code spans and fences are left alone', () => {
  const repoRoot = makeFixtureRepo({
    'crap4C/README.md':
      readme('crap4C', '\nRun `./crap4c --changed` then see `[doc](guide.md)`.\n\n```\n[not a link](x.md)\n```\n'),
    'dry4C/README.md': readme('dry4C'),
    'mutate4C/README.md': readme('mutate4C'),
  })
  const outDir = fixtureOut()
  try {
    buildTools({ ...repoToolPaths(repoRoot), outDir })
    const page = readFileSync(join(outDir, 'crap4C.md'), 'utf8')
    assert.match(page, /`\[doc\]\(guide\.md\)`/)
    assert.match(page, /\[not a link\]\(x\.md\)/)
    assert.doesNotMatch(page, /blob\/main\/crap4C\/guide\.md/)
  } finally {
    rmSync(repoRoot, { recursive: true, force: true })
    rmSync(outDir, { recursive: true, force: true })
  }
})

test('a missing required heading fails the build', () => {
  const repoRoot = makeFixtureRepo({
    'crap4C/README.md': readme('crap4C'),
    'dry4C/README.md': '# Duplication tool\n\nBody.\n',
    'mutate4C/README.md': readme('mutate4C'),
  })
  const outDir = fixtureOut()
  try {
    assert.throws(
      () => buildTools({ ...repoToolPaths(repoRoot), outDir }),
      (error) => {
        assert.ok(error instanceof ToolDocsError)
        assert.match(error.message, /dry4C/)
        assert.match(error.message, /"# dry4C" is missing/)
        return true
      },
    )
  } finally {
    rmSync(repoRoot, { recursive: true, force: true })
    rmSync(outDir, { recursive: true, force: true })
  }
})

test('a missing README fails the build', () => {
  const repoRoot = makeFixtureRepo({
    'crap4C/README.md': readme('crap4C'),
    'dry4C/README.md': readme('dry4C'),
  })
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
  const repoRoot = makeFixtureRepo({
    'crap4C/README.md': readme('crap4C'),
    'dry4C/README.md': readme('dry4C'),
    'mutate4C/README.md': readme('mutate4C'),
  })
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
