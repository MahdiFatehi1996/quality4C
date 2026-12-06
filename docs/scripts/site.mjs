// One place for the production site identity. The VitePress config and the
// post-build checks both read from here so the base path cannot drift.
export const REPO = 'MahdiFatehi1996/quality4C'
export const SITE_HOSTNAME = 'https://mahdifatehi1996.github.io'
export const SITE_BASE = '/quality4C/'
export const SITE_NAME = 'quality4C'
export const SITE_LANG = 'en-US'
export const SITE_DESCRIPTION =
  'C code quality tools that share one metrics snapshot: CRAP scores, structural duplication, and mutation testing.'

export const SOURCE_BASE = `https://github.com/${REPO}/blob/main`

export function sourceUrl(repoPath) {
  return `${SOURCE_BASE}/${repoPath}`
}

export function siteUrl(route = '') {
  return `${SITE_HOSTNAME}${SITE_BASE}${route.replace(/^\/+/, '')}`
}

// The one version slot on every rendered page: the footer's copyright line
// carries the version the site was built from. The VitePress config renders
// it and the post-build check (check-build.mjs) asserts the built HTML
// shows it there, so neither can drift from the other.
export function footerCopyright(version) {
  return `© Mohammad Fatehi · ${version}`
}

// `index.md` and `index.html` collapse to the directory route; clean URLs drop
// the extension everywhere else.
export function routeFromPath(relativePath) {
  return relativePath.replace(/(^|\/)index\.md$/, '$1').replace(/\.md$/, '')
}

export function routeFromHtml(file) {
  return file.replace(/(^|\/)index\.html$/, '$1').replace(/\.html$/, '')
}

export function urlFromHtml(file) {
  return siteUrl(routeFromHtml(file))
}
