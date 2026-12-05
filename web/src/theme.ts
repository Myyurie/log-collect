// Copyright 2026 Myyurie (https://github.com/Myyurie)
/**
 * UI theme (light / dark).
 *
 * Approach: toggle the `dark` class on <html>.
 * - Element Plus's bundled theme-chalk/dark/css-vars.css only recognizes `html.dark`;
 * - This project's styles/index.css defines semantic tokens with `:root`, and `html.dark` overrides same-named variables.
 * So toggling the class name makes both take effect together, no per-component checks needed.
 */
import cache from '@/utils/cache'

export type ThemeMode = 'light' | 'dark'

export function normalizeTheme(raw: string | null | undefined): ThemeMode {
	return raw === 'dark' ? 'dark' : 'light'
}

export const initialTheme = normalizeTheme(cache.getTheme())

/** Switch theme: class name + local cache (browser UI colors change too) */
export function applyTheme(mode: ThemeMode): void {
	document.documentElement.classList.toggle('dark', mode === 'dark')
	document.documentElement.style.colorScheme = mode
	cache.setTheme(mode)
}
