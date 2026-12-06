import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { buildTools, repoToolPaths, ToolDocsError } from './tools.mjs'

const docsDir = fileURLToPath(new URL('..', import.meta.url))
const outDir = join(docsDir, 'tools')

try {
  const { tools, written, unchanged, removed } = buildTools({
    ...repoToolPaths(join(docsDir, '..')),
    outDir,
  })
  console.log(
    `Tool pages: ${tools.length} tools, ` +
      `${written.length} written, ${unchanged.length} unchanged, ${removed.length} removed`,
  )
} catch (error) {
  if (!(error instanceof ToolDocsError)) throw error
  console.error('Tool docs build failed:')
  for (const problem of error.problems) {
    console.error(`  ${problem.source}: ${problem.reason}`)
  }
  process.exitCode = 1
}
