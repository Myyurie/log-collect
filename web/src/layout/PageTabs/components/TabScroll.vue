<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'

/**
 * Tab horizontal scrollbar: only responsible for the scroll container itself (wheel-to-horizontal-scroll, arrows on both ends, edge gradient hints).
 * Content is provided by the slot, tab open/close interactions are all outside.
 */
const { t } = useI18n()
const trackRef = ref<HTMLElement>()
const canLeft = ref(false)
const canRight = ref(false)

function updateArrows() {
	const el = trackRef.value
	if (!el) return
	canLeft.value = el.scrollLeft > 1
	canRight.value = el.scrollLeft < el.scrollWidth - el.clientWidth - 1
}

function scrollBy(dir: 1 | -1) {
	const el = trackRef.value
	if (!el) return
	el.scrollBy({ left: dir * el.clientWidth * 0.8, behavior: 'smooth' })
	// scroll events are discontinuous during smooth scrolling, sync arrow visibility once after a delay
	window.setTimeout(updateArrows, 400)
}

function onWheel(e: WheelEvent) {
	const el = trackRef.value
	if (!el) return
	const max = el.scrollWidth - el.clientWidth
	if (max <= 0) return
	// Allow wheel through when already at either end, avoid trapping whole-page scroll
	if (e.deltaY < 0 && el.scrollLeft <= 0) return
	if (e.deltaY > 0 && el.scrollLeft >= max) return
	e.preventDefault()
	el.scrollLeft = Math.max(0, Math.min(max, el.scrollLeft + e.deltaY))
	updateArrows()
}

/** Tab width changes after add/remove, recalculate arrows */
function refresh() {
	nextTick(updateArrows)
}

/** Scroll the specified tab into view (if the active tab is outside the viewport) */
function scrollIntoView(el: HTMLElement | null | undefined) {
	if (!el) return
	el.scrollIntoView({ block: 'nearest', inline: 'nearest' })
	window.setTimeout(updateArrows, 200)
}

defineExpose({ refresh, scrollIntoView })

onMounted(() => {
	updateArrows()
	window.addEventListener('resize', updateArrows)
})
onBeforeUnmount(() => window.removeEventListener('resize', updateArrows))
</script>

<template>
	<div class="tab-scroll" :class="{ 'has-left': canLeft, 'has-right': canRight }" @wheel="onWheel">
		<div ref="trackRef" class="tab-track" @scroll="updateArrows">
			<slot />
		</div>

		<button
			v-show="canLeft"
			class="tab-arrow left"
			type="button"
			:title="t('common.scrollLeft')"
			@click="scrollBy(-1)"
		>
			<el-icon><ArrowLeft /></el-icon>
		</button>
		<button
			v-show="canRight"
			class="tab-arrow right"
			type="button"
			:title="t('common.scrollRight')"
			@click="scrollBy(1)"
		>
			<el-icon><ArrowRight /></el-icon>
		</button>
	</div>
</template>

<style scoped lang="scss">
.tab-scroll {
	position: relative;
	flex: 1;
	min-width: 0;
	height: 100%;
}

.tab-track {
	display: flex;
	align-items: center;
	gap: 6px;
	height: 100%;
	padding: 0 4px;
	overflow-x: auto;
	overflow-y: hidden;
	overscroll-behavior-x: contain;
	/* Scrollbar hidden: slide via wheel / arrows */
	scrollbar-width: none;

	&::-webkit-scrollbar {
		display: none;
	}
}

/* Arrows on both ends: white circular background overlays the tabs, darkens on hover */
.tab-arrow {
	position: absolute;
	top: 50%;
	transform: translateY(-50%);
	z-index: 3;
	display: flex;
	align-items: center;
	justify-content: center;
	width: 24px;
	height: 24px;
	padding: 0;
	border: 1px solid var(--line-field);
	border-radius: 50%;
	background: var(--bg-card);
	color: var(--primary-deep);
	box-shadow: 0 2px 8px rgba(61, 140, 255, 0.22);
	font-size: 12px;
	cursor: pointer;
	transition:
		border-color 0.16s ease,
		box-shadow 0.16s ease,
		color 0.16s ease;

	&.left {
		left: 0;
	}

	&.right {
		right: 0;
	}

	&:hover {
		border-color: var(--primary-border);
		color: var(--primary-color);
		box-shadow: 0 3px 10px rgba(61, 140, 255, 0.34);
	}
}

/* Gradient masks on both sides: same color as the white tab bar background, hinting there are clipped tabs */
.tab-scroll::before,
.tab-scroll::after {
	content: '';
	position: absolute;
	top: 0;
	bottom: 0;
	width: 56px;
	z-index: 2;
	pointer-events: none;
	opacity: 0;
	transition: opacity 0.18s ease;
}

.tab-scroll::before {
	left: 0;
	background: linear-gradient(90deg, var(--bg-card) 22%, transparent);
}

.tab-scroll::after {
	right: 0;
	background: linear-gradient(270deg, var(--bg-card) 22%, transparent);
}

.tab-scroll.has-left::before,
.tab-scroll.has-right::after {
	opacity: 1;
}
</style>
