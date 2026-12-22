import {defineConfig} from "vitest/config";
export default defineConfig({cacheDir:"/tmp/vite-cache",test:{include:["acceptance/**/*.test.ts"],cache:false}});
