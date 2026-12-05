// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { onActivated } from 'vue'

/**
 * Refresh the list when switching back to this page from another tab.
 *
 * After a page is cached by KeepAlive, onMounted only runs on first entry; switching back
 * does not re-fetch, so the list stays as the old snapshot from when you left. This adds a
 * refresh via onActivated; the page's own filters, page number, and scroll position are kept by KeepAlive and unaffected.
 *
 * On first mount onActivated fires right after onMounted, skip it with initializing
 * to avoid firing two concurrent requests on page entry.
 */
export function useActivatedRefresh(fetcher: () => void | Promise<void>) {
	let initializing = true
	onActivated(() => {
		if (initializing) {
			initializing = false
			return
		}
		fetcher()
	})
}
