import { resolve } from 'path'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { createSvgIconsPlugin } from 'vite-plugin-svg-icons'

// https://cn.vitejs.dev/config/
export default defineConfig({
	base: './',
	resolve: {
		alias: {
			'@': resolve(__dirname, './src')
		}
	},
	plugins: [
		vue(),
		// Bundle all svg under src/icons/svg into one sprite, referenced at runtime via <use href="#icon-xxx"/>
		createSvgIconsPlugin({
			iconDirs: [resolve(__dirname, 'src/icons/svg')],
			symbolId: 'icon-[name]'
		})
	],
	// public/ is the static asset dir (default publicDir); its files are not compiled,
	// output as-is in both dev and build
	server: {
		port: 3100,
		open: false,
		proxy: {
			// Backend API proxy, forwarded to web_api (python -m web_api.main, default 8000)
			'/api/v1': {
				target: 'http://localhost:8000',
				changeOrigin: true
			}
		}
	}
})
