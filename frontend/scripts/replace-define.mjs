/**
 * Post-build script: replace __APP_VERSION__ and __BUILD_TIME__
 * in all JS files under dist/ with actual values from package.json.
 *
 * This is a workaround for Vite's define not working in combination
 * with the @originjs/vite-plugin-federation plugin, which creates
 * chunks in a context that bypasses Vite's standard define mechanism.
 */
import { readFileSync, writeFileSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { globSync } from 'node:fs'

const __dirname = dirname(fileURLToPath(import.meta.url))
const rootDir = resolve(__dirname, '..')
const distDir = resolve(rootDir, 'dist')

// Read package.json
const pkg = JSON.parse(readFileSync(resolve(rootDir, 'package.json'), 'utf-8'))
const appVersion = JSON.stringify(`v${pkg.version}`)
const buildTime = JSON.stringify(Date.now().toString())

console.log(`[replace-define] APP_VERSION = ${appVersion}`)
console.log(`[replace-define] BUILD_TIME = ${buildTime}`)

// Use recursive directory walk to find all .js files
function walkDir(dir) {
  const entries = readdirSyncCompat(dir)
  const files = []
  for (const entry of entries) {
    const fullPath = resolve(dir, entry.name)
    if (entry.isDirectory()) {
      files.push(...walkDir(fullPath))
    } else if (entry.name.endsWith('.js')) {
      files.push(fullPath)
    }
  }
  return files
}

function readdirSyncCompat(dir) {
  const { readdirSync, statSync } = await_import_fs()
  try {
    return readdirSync(dir, { withFileTypes: true })
  } catch {
    return []
  }
}

// Simpler approach: use fs.readdirSync directly
import { readdirSync, statSync } from 'node:fs'

function walkDirSync(dir) {
  const files = []
  try {
    const entries = readdirSync(dir, { withFileTypes: true })
    for (const entry of entries) {
      const fullPath = resolve(dir, entry.name)
      if (entry.isDirectory()) {
        files.push(...walkDirSync(fullPath))
      } else if (entry.name.endsWith('.js')) {
        files.push(fullPath)
      }
    }
  } catch {
    // Directory not found or unreadable
  }
  return files
}

const jsFiles = walkDirSync(distDir)
let patchedCount = 0

for (const filePath of jsFiles) {
  let content
  try {
    content = readFileSync(filePath, 'utf-8')
  } catch {
    continue
  }

  if (!content.includes('__APP_VERSION__') && !content.includes('__BUILD_TIME__')) {
    continue
  }

  const modified = content
    .replace(/__APP_VERSION__/g, appVersion)
    .replace(/__BUILD_TIME__/g, buildTime)

  try {
    writeFileSync(filePath, modified, 'utf-8')
    console.log(`[replace-define] Patched: ${filePath}`)
    patchedCount++
  } catch (e) {
    console.error(`[replace-define] Failed to patch ${filePath}:`, e.message)
  }
}

console.log(`[replace-define] Total files patched: ${patchedCount}`)

if (patchedCount === 0) {
  console.log('[replace-define] WARNING: No files contained __APP_VERSION__ or __BUILD_TIME__')
}
