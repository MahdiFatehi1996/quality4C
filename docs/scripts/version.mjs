export const VERSION_ENV = 'Q4C_VERSION'
export const DEV_VERSION = 'dev'

const SEMVER_TAG = /(?:^|[^0-9A-Za-z])v?(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?)$/

/**
 * Turn the release tag supplied at build time into the version shown on the
 * site. A build without release metadata (local or CI without a release) has
 * no version, so it displays the development fallback.
 */
export function displayVersion(tag) {
  const value = typeof tag === 'string' ? tag.trim() : ''
  if (value === '') return DEV_VERSION

  const match = SEMVER_TAG.exec(value)
  return match ? `v${match[1]}` : value
}

/**
 * The environment is the only version source: no page hardcodes a number, so
 * the site always shows the version it was actually built from.
 */
export function resolveVersion(env = process.env) {
  return displayVersion(env?.[VERSION_ENV])
}
