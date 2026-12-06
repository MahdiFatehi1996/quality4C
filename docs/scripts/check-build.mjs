import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { join, relative, sep } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { TOOLS } from './tools.mjs'
import { footerCopyright } from './site.mjs'
import { resolveVersion } from './version.mjs'

// Internal docs are repo-only: their directories must never reach the site.
export const EXCLUDED_DIRS = ['agents', 'adr']

export function expectedPages(tools = TOOLS) {
  return [
    'index.html',
    '404.html',
    'tools/index.html',
    ...tools.map((tool) => `tools/${tool.name}.html`),
  ]
}

export function missingRoutes({ distDir, tools, pages = expectedPages(tools) }) {
  return pages.filter((page) => !existsSync(join(distDir, page)))
}

function listFiles(root) {
  const files = []
  for (const entry of readdirSync(root, { withFileTypes: true })) {
    const path = join(root, entry.name)
    if (entry.isDirectory()) files.push(...listFiles(path))
    else if (entry.isFile()) files.push(path)
  }
  return files
}

export function excludedRoutes(distDir, excludedDirs = EXCLUDED_DIRS) {
  if (!existsSync(distDir)) return []
  return listFiles(distDir)
    // readdir order is filesystem-dependent: sort for stable reports.
    .sort()
    .map((file) => relative(distDir, file).split(sep))
    .filter((parts) => parts.length > 1 && excludedDirs.includes(parts[0]))
    .map((parts) => parts.join('/'))
}

// The version's slot is the footer copyright line (site.mjs renders it from
// the same helper). Checking the exact line, not any occurrence of the
// version string, is what makes this check meaningful: a page that happens
// to mention "v0.1.0" in a code sample is not a page that shows the
// version.
export function versionProblems({
  distDir,
  tools = TOOLS,
  version,
  pages = tools.map((tool) => `tools/${tool.name}.html`),
}) {
  const problems = []
  const copyright = footerCopyright(version)
  for (const page of pages) {
    const html = readFileSync(join(distDir, page), 'utf8')
    if (!html.includes(copyright)) {
      problems.push(`${page}: version "${version}" is not shown in the footer copyright`)
    }
    if (html.includes('undefined')) {
      problems.push(`${page}: literal "undefined" in the built page`)
    }
  }
  return problems
}

function main() {
  const docsDir = fileURLToPath(new URL('..', import.meta.url))
  const distDir = join(docsDir, '.vitepress', 'dist')
  const version = resolveVersion(process.env)

  const missing = missingRoutes({ distDir })
  const excluded = excludedRoutes(distDir)
  const present = expectedPages().filter((page) => !missing.includes(page))
  const versionIssues = existsSync(distDir)
    ? versionProblems({ distDir, tools: TOOLS, version, pages: present })
    : []

  const problems = [
    ...missing.map((page) => `missing page: ${page}`),
    ...excluded.map((route) => `internal doc leaked into the site: ${route}`),
    ...versionIssues,
  ]

  if (problems.length > 0) {
    console.error(`Build check failed: ${problems.length} problem(s)`)
    for (const problem of problems) console.error(`  ${problem}`)
    process.exitCode = 1
  } else {
    console.log(
      `Build check: all ${expectedPages().length} pages present, ` +
        `no repo-only docs leaked, footer shows version ${version}`,
    )
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main()
