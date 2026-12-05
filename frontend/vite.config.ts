import { defineConfig } from 'vite'

const api = process.env.HUB_API_TARGET || 'http://127.0.0.1:8000'
const proxy = { '/api': api }

export default defineConfig({ server: { proxy }, preview: { proxy } })
