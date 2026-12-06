import { defineConfig } from 'vitepress'
import { TOOLS, toolRoute } from '../scripts/tools.mjs'
import {
  footerCopyright,
  REPO,
  routeFromPath,
  SITE_BASE,
  SITE_DESCRIPTION,
  SITE_HOSTNAME,
  SITE_LANG,
  SITE_NAME,
  siteUrl,
} from '../scripts/site.mjs'
import { resolveVersion } from '../scripts/version.mjs'

const repo = `https://github.com/${REPO}`
const version = resolveVersion(process.env)
const toolNav = TOOLS.map((tool) => ({ text: tool.name, link: toolRoute(tool) }))

export default defineConfig({
  lang: SITE_LANG,
  title: SITE_NAME,
  description: SITE_DESCRIPTION,
  base: SITE_BASE,
  cleanUrls: true,
  // Internal docs stay in the repository: they never become site pages.
  srcExclude: ['agents/**', 'adr/**'],
  vite: {
    define: {
      __Q4C_VERSION__: JSON.stringify(version),
    },
  },
  head: [
    ['meta', { name: 'theme-color', content: '#4f46e5' }],
    ['meta', { name: 'color-scheme', content: 'light dark' }],
  ],
  sitemap: {
    hostname: `${SITE_HOSTNAME}${SITE_BASE}`,
    transformItems: (items) =>
      items.filter((item) => !['404', '/404', '/404.html'].includes(item.url)),
  },
  transformHead({ pageData, title, description }) {
    const url = siteUrl(routeFromPath(pageData.relativePath))
    return [
      ['link', { rel: 'canonical', href: url }],
      ['meta', { property: 'og:title', content: title || SITE_NAME }],
      ['meta', { property: 'og:description', content: description }],
      [
        'meta',
        {
          property: 'og:type',
          content: pageData.frontmatter.layout === 'home' ? 'website' : 'article',
        },
      ],
      ['meta', { property: 'og:url', content: url }],
    ]
  },
  themeConfig: {
    siteTitle: SITE_NAME,
    nav: [
      { text: 'Quick start', link: '/guides/quick-start' },
      ...toolNav,
      { text: 'GitHub', link: repo },
    ],
    sidebar: {
      '/guides/': [{ text: 'Quick start', link: '/guides/quick-start' }, { text: 'Learn', link: '/learn/' }],
      '/learn/': [{ text: 'Quick start', link: '/guides/quick-start' }, { text: 'Learn', link: '/learn/' }],
      '/': [{ text: 'Quick start', link: '/guides/quick-start' }, { text: 'Learn', link: '/learn/' }],
      '/tools/': [{ text: 'Tools', link: '/tools/' }, ...toolNav],
    },
    search: { provider: 'local' },
    socialLinks: [{ icon: 'github', link: repo }],
    outline: { level: [2, 3] },
    docFooter: { prev: false, next: false },
    footer: {
      message: 'Each tool page is generated from its section of the repository README.',
      copyright: footerCopyright(version),
    },
  },
})
