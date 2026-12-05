// Copyright 2026 Myyurie (https://github.com/Myyurie)
/// <reference types="vite/client" />
/// <reference types="vite-plugin-svg-icons/client" />

declare module '*.vue' {
	import type { DefineComponent } from 'vue'
	const component: DefineComponent<{}, {}, any>
	export default component
}
