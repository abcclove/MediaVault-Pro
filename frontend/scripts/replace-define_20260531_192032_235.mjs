/**
 * Post-build script: replace __APP_VERSION__ and __BUILD_TIME__
 * placeholders in all JS files under dist/ with actual values.
 *
 * Workaround for @originjs/vite-plugin-federation bypassing Vite's define.
 */
import { readFileSync, writeFileSync, readdirSync, statSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = dirname(fileURLToPath(import.meta.url))
const rootDir = resolve(__dirname, '..')
const distDir = resolve(rootDir, 'dist')

const pkg = JSON.parse(readFileSync(resolve(rootDir, 'package.json'), 'utf-8'))
const appVersion = JSON.stringify(`v${pkg.version}`)
const buildTime = JSON.stringify(Date.now().toString())

console.log(`[replace-define] APP_VERSION = ${appVersion}`)
console.log(`[replace-define] BUILD_TIME = ${buildTime}`)

function walkDir(dir) {
  const files = []
  try {
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      const full = resolve(dir, entry.name)
      if (entry.isDirectory()) {
        files.push(...walkDir(full))
      } else if (entry.name.endsWith('.js')) {
        files.push(full)
      }
    }
  } catch { /* skip unreadable */ }
  return files
}

const jsFiles = walkDir(distDir)
let patched = 0

for (const fp of jsFiles) {
  let content
  try { content = readFileSync(fp, 'utf-8') } catch { continue }
  if (!content.includes('__APP_VERSION__') && !content.includes('__BUILD_TIME__')) continue

  const modified = content
    .replace(/__APP_VERSION__/g, appVersion)
    .replace(/__BUILD_TIME__/g, buildTime)

  try {
    writeFileSync(fp, modified, 'utf-8')
    console.log(`[replace-define] Patched: ${fp}`)
    patched++
  } catch (e) {
    console.error(`[replace-define] FAIL: ${fp} — ${e.message}`)
  }
}

console.log(`[replace-define] Done. Patched ${patched} file(s).`)
if (patched === 0) {
  console.warn('[replace-define] WARNING: No placeholders found in dist/')
}
