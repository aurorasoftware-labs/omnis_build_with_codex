import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'OMNIS_');
  return {
    plugins: [react(), tailwindcss()],
    server: {
      host: '127.0.0.1',
      proxy: {
        '/api': {
          target: 'http://127.0.0.1:8000',
          configure(proxy) {
            proxy.on('proxyReq', (request) => {
              // Local single-operator mode only: this token never enters the browser bundle.
              const demoCookie = /(?:^|;\s*)omnis_demo=/.test(String(request.getHeader('Cookie') || ''));
              if ((env.OMNIS_AUTH_MODE || 'local') === 'local' && env.OMNIS_DEV_TOKEN && !request.getHeader('Authorization') && !demoCookie) {
                request.setHeader('Authorization', `Bearer ${env.OMNIS_DEV_TOKEN}`);
              }
            });
          },
        },
      },
    },
    build: { outDir: 'dist' },
  };
});
