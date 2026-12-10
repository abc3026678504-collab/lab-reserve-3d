import { fileURLToPath, URL } from 'node:url'
import { defineConfig, type ProxyOptions } from 'vite'
import vue from '@vitejs/plugin-vue'

const target = process.env.LAB_API_ORIGIN || 'http://127.0.0.1:8080'
const backendProxy: ProxyOptions = {
  target,
  changeOrigin: true,
  configure(proxy) {
    proxy.on('proxyReq', (upstream, request) => {
      // 浏览器访问 Vite 同源路径时，向 Spring 保留同源语义。
      const origin = request.headers.origin
      if (origin === 'http://' + request.headers.host || origin === 'https://' + request.headers.host) {
        upstream.setHeader('Origin', new URL(target).origin)
      }
    })
  },
}

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    proxy: {
      '/api': backendProxy,
      '/uploads': backendProxy,
    },
    port: 5173,
    strictPort: false,
  },
  build: {
    // three.js 单独成块，避免主包过大
    rollupOptions: {
      output: {
        manualChunks: {
          three: ['three'],
        },
      },
    },
    chunkSizeWarningLimit: 800,
  },
})
