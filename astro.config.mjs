// @ts-check
import { defineConfig } from 'astro/config';

// GitHub Pages のプロジェクトサイトでは /<リポジトリ名>/ 以下に配信される。
// デプロイ時は .github/workflows/deploy.yml が ATHENA_SITE と ATHENA_BASE を渡す。
export default defineConfig({
  site: process.env.ATHENA_SITE || 'http://localhost:4321',
  base: process.env.ATHENA_BASE || '/',
  trailingSlash: 'ignore',
  build: { format: 'directory' },
  devToolbar: { enabled: false },
});
