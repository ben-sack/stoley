// The hands' tracks are plain JSON that their modules import as the site's bundler allows. Node wants an import attribute for that: this stands in for it.
const { registerHooks } = require('node:module'), { readFileSync } = require('node:fs'), { fileURLToPath } = require('node:url')
registerHooks({ load(url, context, next) {
  if (/\/hands\/pov\/[^/]+\.json$/.test(url)) return { format: 'module', shortCircuit: true, source: 'export default ' + readFileSync(fileURLToPath(url), 'utf8') }
  return next(url, context)
} })
