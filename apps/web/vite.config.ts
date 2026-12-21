import {defineConfig} from 'vitest/config';
export default defineConfig({server:{proxy:{'/api': process.env.API_TARGET || 'http://127.0.0.1:8000','/health':process.env.API_TARGET || 'http://127.0.0.1:8000'}},test:{include:['tests/**/*.test.ts']}});
