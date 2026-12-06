import {
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  rmSync,
  writeFileSync,
} from 'node:fs'
import { join } from 'node:path'
import { sourceUrl } from './site.mjs'

export class ToolDocsError extends Error {
  constructor(problems) {
    super(problems.map((problem) => `${problem.source}: ${problem.reason}`).join('\n'))
    this.name = 'ToolDocsError'
    this.problems = problems
  }
}

/**
 * One page per tool. The page content is the tool's section of the root
 * README, so the site cannot drift from the shipped documentation. A tool
 * section is a `## <name>` heading and everything up to the next heading;
 * the heading is required — a README that loses it fails the build.
 */
export const TOOLS = [{ name: 'crap4C' }, { name: 'dry4C' }, { name: 'mutate4C' }]

export const REQUIRED_TOOL_HEADINGS = TOOLS.map((tool) => `## ${tool.name}`)

export function toolRoute(tool) {
  return `/tools/${tool.name}`
}

export function repoToolPaths(repoRoot) {
  return { readmePath: join(repoRoot, 'README.md') }
}

function normalizeNewlines(text) {
  return text.replace(/\r\n?/g, '\n').replace(/^\uFEFF/, '')
}

function firstSentence(paragraph) {
  const flat = paragraph.replaceAll('\n', ' ').replace(/\s+/g, ' ').trim()
  const end = flat.indexOf('. ')
  return end === -1 ? flat : flat.slice(0, end + 1)
}

const SECTION = /^##\s+(.+?)\s*$/

export function readTools({ readmePath }) {
  let source
  try {
    source = readFileSync(readmePath, 'utf8')
  } catch (error) {
    if (error.code === 'ENOENT') {
      throw new ToolDocsError([{ source: readmePath, reason: 'missing README' }])
    }
    throw error
  }

  const lines = normalizeNewlines(source).split('\n')
  const sections = new Map()
  let current = null
  for (const line of lines) {
    const heading = SECTION.exec(line)
    if (heading) {
      current = []
      sections.set(heading[1], current)
    } else if (current) {
      current.push(line)
    }
  }

  const problems = []
  const tools = []
  for (const tool of TOOLS) {
    const body = sections.get(tool.name)
    if (!body) {
      problems.push({
        source: readmePath,
        reason: `required heading "${REQUIRED_TOOL_HEADINGS[TOOLS.indexOf(tool)]}" is missing`,
      })
      continue
    }

    const paragraphStart = body.findIndex((line) => line.trim() !== '')
    if (paragraphStart === -1) {
      problems.push({
        source: readmePath,
        reason: `section "${tool.name}" has no content`,
      })
      continue
    }
    const paragraphEnd = body.findIndex(
      (line, index) => index >= paragraphStart && line.trim() === '',
    )
    const paragraph = body.slice(
      paragraphStart,
      paragraphEnd === -1 ? body.length : paragraphEnd,
    )

    tools.push({
      ...tool,
      body: body.join('\n'),
      description: firstSentence(paragraph.join('\n')),
    })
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
 * Map a link target relative to the repository README to its URL on GitHub,
 * so generated pages have no broken relative links.
 */
function rewriteTarget(target) {
  const hash = target.indexOf('#')
  const path = hash === -1 ? target : target.slice(0, hash)
  const fragment = hash === -1 ? '' : target.slice(hash)

  const relative = path.startsWith('./') ? path.slice(2) : path
  return `${sourceUrl(relative)}${fragment}`
}

function transformText(text) {
  return escapeText(text).replace(
    /\[([^\]]*)\]\((?!https?:|mailto:|#|\/)([^)\s]+)\)/g,
    (_match, label, target) => `[${label}](${rewriteTarget(target)})`,
  )
}

function transformInline(line) {
  let output = ''
  let index = 0
  while (index < line.length) {
    if (line[index] !== '`') {
      const next = line.indexOf('`', index)
      const end = next === -1 ? line.length : next
      output += transformText(line.slice(index, end))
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

function transformBody(body) {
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
      output.push(transformInline(line))
    }
  }
  return output.join('\n')
}

// Every entry links back to the concepts behind its tool (see links.md:
// Reference to Learn). The generator emits the line so the link cannot be
// dropped from the README section it wraps.
const TOOL_PAGE_FOOTER =
  'The concepts behind this tool — the snapshot, and how its measurements work — are taught in [Learn](/learn/).'

function renderToolPage(tool) {
  const body = transformBody(tool.body)
  return [
    '---',
    `title: ${tool.name}`,
    `description: ${JSON.stringify(tool.description)}`,
    '---',
    '',
    `# ${tool.name}`,
    '',
    body.replace(/^\n+/, '').replace(/\s*$/, '\n'),
    '',
    TOOL_PAGE_FOOTER,
    '',
  ].join('\n')
}

function renderToolsIndex(tools) {
  const lines = [
    '---',
    'title: Tools',
    'description: One page per quality4C tool, generated from its section of the repository README.',
    '---',
    '',
    '# Tools',
    '',
    'One page per tool. Each page is generated from the tool\'s section of the repository README, so it cannot drift from the shipped documentation.',
    '',
  ]
  for (const tool of tools) {
    lines.push(`- [${tool.name}](${toolRoute(tool)}) — ${escapeText(tool.description)}`)
  }
  return lines.join('\n')
}

export function buildTools({ readmePath, outDir }) {
  const tools = readTools({ readmePath })

  const pages = new Map()
  pages.set('index.md', renderToolsIndex(tools))
  for (const tool of tools) {
    pages.set(`${tool.name}.md`, renderToolPage(tool))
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
