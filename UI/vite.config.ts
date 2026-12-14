import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'

const base = (process.env.VITE_BASE_PATH || '/').replace(/\/?$/, '/')
const backendProxy = {
  target: 'http://localhost:8000',
  changeOrigin: true,
  rewrite: (path: string) => path.slice(base.length - 1),
}

export default defineConfig({
  base,
  // Keep Vite's prebundle cache out of node_modules on Windows to avoid
  // intermittent ENOTEMPTY/EPERM cleanup failures around deps_temp_* dirs.
  cacheDir: resolve(__dirname, '.vite-cache'),
  plugins: [
    vue(),
    AutoImport({
      imports: ['vue', 'vue-router', 'pinia'],
      resolvers: [ElementPlusResolver()],
      dts: 'src/auto-imports.d.ts',
    }),
    Components({
      resolvers: [ElementPlusResolver()],
      dts: 'src/components.d.ts',
    }),
  ],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
    },
  },
  css: {
    preprocessorOptions: {
      scss: {
        additionalData: `@use "@/assets/styles/variables.scss" as *;`,
      },
    },
  },
  server: {
    port: 3000,
    proxy: {
      [`${base}api`]: backendProxy,
      [`${base}uploads`]: backendProxy,
    },
  },
})
