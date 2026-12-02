import { defineConfig, loadEnv } from 'vite';

export default defineConfig(({ mode }) => {
  const { BACKEND_URL = 'http://127.0.0.1:8080' } = loadEnv(mode, '.', 'BACKEND_');

  return {
    server: {
      proxy: {
        '/prices': BACKEND_URL,
        '/docs': BACKEND_URL,
        '/openapi.json': BACKEND_URL,
      },
    },
  };
});
