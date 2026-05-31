import { fileURLToPath } from 'node:url'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

export default defineConfig({
  base: './',
  plugins: [vue()],
  define: {
    'process.env': {},
    '__APP_VERSION__': JSON.stringify('v2.13.3'),
    '__BUILD_TIME__': JSON.stringify('0'),
  },
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
      '@core': fileURLToPath(new URL('./src/@core', import.meta.url)),
      '@layouts': fileURLToPath(new URL('./src/@layouts', import.meta.url)),
    },
  },
  build: {
    target: 'esnext',
    minify: false,
  },
})
