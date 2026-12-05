import {
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  rmSync,
  writeFileSync,
} from 'node:fs'
import { join, posix, sep } from 'node:path'
import { sourceUrl } from './site.mjs'

export class ToolDocsError extends Error {
  constructor(problems) {
    super(problems.map((problem) => `${problem.source}: ${problem.reason}`).join('\n'))
    this.name = 'ToolDocsError'
    this.problems = problems
  }
}

/**
 * One page per tool. The page content is the tool package's own README, so
 * the site cannot drift from the shipped documentation. `heading` is the
 * required title heading; a README that loses it fails the build.
 *
 * The suite README has no per-tool sections; each tool documents itself in
 * its package README, and that README heading is the no-drift anchor.
 */
export const TOOLS = [
  { name: 'crap4C', dir: 'crap4C' },
  { name: 'dry4C', dir: 'dry4C' },
  { name: 'mutate4C', dir: 'mutate4C' },
]

export const REQUIRED_TOOL_HEADINGS = TOOLS.map((tool) => `# ${tool.name} `)

export function toolRoute(tool) {
  return `/tools/${tool.name}`
}

export function repoToolPaths(repoRoot) {
  return {
    repoRoot,
    readmes: TOOLS.map((tool) => join(repoRoot, tool.dir, 'README.md')),
  }
}

function normalizeNewlines(text) {
  return text.replace(/\r\n?/g, '\n').replace(/^\uFEFF/, '')
}

function firstSentence(paragraph) {
  const flat = paragraph.replaceAll('\n', ' ').replace(/\s+/g, ' ').trim()
  const end = flat.indexOf('. ')
  return end === -1 ? flat : flat.slice(0, end + 1)
}

function readTool(readmePath, tool) {
  let source
  try {
    source = readFileSync(readmePath, 'utf8')
  } catch (error) {
    if (error.code === 'ENOENT') {
      return { problem: { source: readmePath, reason: 'missing README' } }
    }
    throw error
  }

  const lines = normalizeNewlines(source).split('\n')
  const title = /^#\s+(.+?)\s*$/.exec(lines[0] ?? '')
  if (!title || title[1] !== tool.name) {
    return {
      problem: {
        source: readmePath,
        reason: `required heading "# ${tool.name}" is missing (found "${lines[0]}")`,
      },
    }
  }

  const body = lines.slice(1)
  const paragraphStart = body.findIndex((line) => line.trim() !== '')
  if (paragraphStart === -1) {
    return {
      problem: { source: readmePath, reason: 'no content after the title heading' },
    }
  }
  const paragraphEnd = body.findIndex(
    (line, index) => index >= paragraphStart && line.trim() === '',
  )
  const paragraph = body.slice(
    paragraphStart,
    paragraphEnd === -1 ? body.length : paragraphEnd,
  )

  return { body: body.join('\n'), description: firstSentence(paragraph.join('\n')) }
}

export function readTools({ readmes }) {
  if (readmes.length !== TOOLS.length) {
    throw new ToolDocsError([
      { source: 'repo', reason: `expected ${TOOLS.length} tool READMEs, got ${readmes.length}` },
    ])
  }

  const problems = []
  const tools = []
  for (const [index, tool] of TOOLS.entries()) {
    const read = readTool(readmes[index], tool)
    if (read.problem) problems.push(read.problem)
    else tools.push({ ...tool, body: read.body, description: read.description })
  }

  if (problems.length > 0) throw new ToolDocsError(problems)
  return tools
}

function escapeText(text) {
  return text.replaceAll('<', '&lt;')
}

// Links the rewriter must leave alone: external, anchors, and site-absolute.
const FOREIGN_LINK = /^(https?:|mailto:|#|\/)/

/**
 * Map a link target relative to a tool README to either another tool's page
 * (a sibling package reference, e.g. `../crap4C` from mutate4C) or the file's
 * URL on GitHub, so generated pages have no broken relative links.
 */
function rewriteTarget(target, tool, tools) {
  const hash = target.indexOf('#')
  const path = hash === -1 ? target : target.slice(0, hash)
  const fragment = hash === -1 ? '' : target.slice(hash)

  const relative = path.startsWith('./') ? path.slice(2) : path
  const repoPath = posix.normalize(posix.join(tool.dir.split(sep).join('/'), relative))

  const sibling = tools.find(
    (other) =>
      other !== tool &&
      (repoPath === other.dir || repoPath === `${other.dir}/README.md`),
  )
  if (sibling) return `${toolRoute(sibling)}${fragment}`
  return `${sourceUrl(repoPath)}${fragment}`
}

function transformText(text, tool, tools) {
  return escapeText(text).replace(
    /\[([^\]]*)\]\((?!https?:|mailto:|#|\/)([^)\s]+)\)/g,
    (_match, label, target) => `[${label}](${rewriteTarget(target, tool, tools)})`,
  )
}

function transformInline(line, tool, tools) {
  let output = ''
  let index = 0
  while (index < line.length) {
    if (line[index] !== '`') {
      const next = line.indexOf('`', index)
      const end = next === -1 ? line.length : next
      output += transformText(line.slice(index, end), tool, tools)
      index = end
      continue
    }

    // Inside a code span, links are literal text: copy verbatim.
    const run = /^`+/.exec(line.slice(index))[0]
    let scan = index + run.length
    let close = -1
    while (scan < line.length) {
      if (line[scan] === '`') {
        const closing = /^`+/.exec(line.slice(scan))[0]
        if (closing.length === run.length) {
          close = scan + closing.length
          break
        }
        scan += closing.length
      } else {
        scan += 1
      }
    }

    if (close === -1) {
      output += run
      index += run.length
    } else {
      output += line.slice(index, close)
      index = close
    }
  }
  return output
}

function transformBody(body, tool, tools) {
  const output = []
  let fence = null
  for (const line of normalizeNewlines(body).split('\n')) {
    if (fence) {
      output.push(line)
      const closing = /^([ \t]*)(`{3,}|~{3,})[ \t]*$/.exec(line)
      if (
        closing &&
        closing[2][0] === fence.character &&
        closing[2].length >= fence.length &&
        closing[1].length <= Math.max(fence.indent, 3)
      ) {
        fence = null
      }
      continue
    }

    const opening = /^([ \t]*)(`{3,}|~{3,})/.exec(line)
    if (opening) {
      fence = {
        character: opening[2][0],
        length: opening[2].length,
        indent: opening[1].length,
      }
      output.push(line)
    } else {
      output.push(transformInline(line, tool, tools))
    }
  }
  return output.join('\n')
}

function renderToolPage(tool, tools) {
  const body = transformBody(tool.body, tool, tools)
  return [
    '---',
    `title: ${tool.name}`,
    `description: ${JSON.stringify(tool.description)}`,
    '---',
    '',
    `# ${tool.name}`,
    '',
    body.replace(/^\n+/, '').replace(/\s*$/, '\n'),
  ].join('\n')
}

function renderToolsIndex(tools) {
  const lines = [
    '---',
    'title: Tools',
    'description: One page per quality4C tool, generated from its package README.',
    '---',
    '',
    '# Tools',
    '',
    'One page per tool. Each page is generated from the tool package\'s own README, so it cannot drift from the shipped documentation.',
    '',
  ]
  for (const tool of tools) {
    lines.push(`- [${tool.name}](${toolRoute(tool)}) — ${escapeText(tool.description)}`)
  }
  return lines.join('\n')
}

export function buildTools({ readmes, outDir }) {
  const tools = readTools({ readmes })

  const pages = new Map()
  pages.set('index.md', renderToolsIndex(tools))
  for (const tool of tools) {
    pages.set(`${tool.name}.md`, renderToolPage(tool, tools))
  }

  mkdirSync(outDir, { recursive: true })
  const written = []
  const unchanged = []
  for (const [file, content] of pages) {
    const path = join(outDir, file)
    if (existsSync(path) && readFileSync(path, 'utf8') === content) {
      unchanged.push(file)
    } else {
      writeFileSync(path, content)
      written.push(file)
    }
  }

  const removed = []
  for (const entry of readdirSync(outDir, { withFileTypes: true })) {
    if (!entry.isFile() || !entry.name.endsWith('.md')) continue
    if (!pages.has(entry.name)) {
      rmSync(join(outDir, entry.name))
      removed.push(entry.name)
    }
  }

  return { tools, written, unchanged, removed }
}
