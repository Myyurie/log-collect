<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'

/**
 * Horizontal scroll container: only handles styling, arrows and scroll interaction, content comes from the slot.
 * Vertical wheel becomes horizontal scroll, arrows on both ends click to page, fade masks near the arrows.
 */
withDefaults(
	defineProps<{
		/** Whether to show the bottom border. Usually unnecessary when the table is its own card */
		bordered?: boolean
	}>(),
	{ bordered: true }
)

const { t } = useI18n()
const trackRef = ref<HTMLElement>()
const canLeft = ref(false)
const canRight = ref(false)

function updateArrows() {
	const el = trackRef.value
	if (!el) return
	const max = el.scrollWidth - el.clientWidth
	canLeft.value = el.scrollLeft > 1
	canRight.value = el.scrollLeft < max - 1
}

function scrollBy(dir: 1 | -1) {
	const el = trackRef.value
	if (!el) return
	el.scrollBy({ left: dir * el.clientWidth * 0.8, behavior: 'smooth' })
	// smooth scrolling doesn't continuously fire scroll, sync arrow visibility once after a delay
	window.setTimeout(updateArrows, 400)
}

function onWheel(e: WheelEvent) {
	const el = trackRef.value
	if (!el) return
	const max = el.scrollWidth - el.clientWidth
	if (max <= 0) return
	// Allow through when already at either end, avoid trapping the whole page
	if (e.deltaY < 0 && el.scrollLeft <= 0) return
	if (e.deltaY > 0 && el.scrollLeft >= max) return
	e.preventDefault()
	el.scrollLeft = Math.max(0, Math.min(max, el.scrollLeft + e.deltaY))
	updateArrows()
}

onMounted(() => {
	updateArrows()
	window.addEventListener('resize', updateArrows)
})
onBeforeUnmount(() => window.removeEventListener('resize', updateArrows))
</script>

<template>
	<div class="filter-bar" :class="{ 'no-border': !bordered }">
		<div class="bar-wrap" :class="{ 'has-left': canLeft, 'has-right': canRight }" @wheel="onWheel">
			<div ref="trackRef" class="bar-track" @scroll="updateArrows">
				<slot />
			</div>

			<button
				v-show="canLeft"
				class="bar-arrow left"
				type="button"
				:title="t('common.scrollLeft')"
				@click="scrollBy(-1)"
			>
				<span class="arrow-dot"><el-icon><ArrowLeft /></el-icon></span>
			</button>
			<button
				v-show="canRight"
				class="bar-arrow right"
				type="button"
				:title="t('common.scrollRight')"
				@click="scrollBy(1)"
			>
				<span class="arrow-dot"><el-icon><ArrowRight /></el-icon></span>
			</button>
		</div>
	</div>
</template>

<style scoped lang="scss">
.filter-bar {
	flex-shrink: 0;
	padding: 14px 20px;
	border-bottom: 1px solid var(--line-soft);

	&.no-border {
		border-bottom: none;
	}
}

/* Track outer layer: positioning reference for arrows and side gradient masks */
.bar-wrap {
	position: relative;
}

/* Content track for horizontal overflow */
.bar-track {
	display: flex;
	align-items: center;
	gap: 10px;
	overflow-x: auto;
	overflow-y: hidden;
	overscroll-behavior-x: contain;
	/* Leave horizontal padding equal to arrow width so the last control isn't covered by the arrow when scrolled to the end;
	   vertical 4px offset compensated with negative margin: overflow clips the 4px halo when a dropdown is focused */
	padding: 4px 26px;
	margin: -4px 0;
	/* Hide scrollbar: slide via wheel / arrows, takes no height and doesn't break layout */
	scrollbar-width: none;

	&::-webkit-scrollbar {
		display: none;
	}
}

/* ---- Unified shell for form controls inside the slot: callers don't need to repeat this styling ----
   Use .bar-track :deep(...) instead of :slotted(...) :deep(...):
   .bar-track is an element in this component's template (carries the scope id), penetrating downward is reliable;
   while the combination of :slotted and :deep does not guarantee a valid selector in Vue 3. */
.bar-track :deep(.el-select__wrapper),
.bar-track :deep(.el-input__wrapper),
.bar-track :deep(.el-textarea__inner) {
	border-radius: var(--radius-md);
	background: var(--fill-field);
	box-shadow: 0 0 0 1px var(--line-field) inset;
	transition:
		box-shadow 0.18s ease,
		background 0.18s ease;
}

.bar-track :deep(.el-select__wrapper:hover),
.bar-track :deep(.el-input__wrapper:hover),
.bar-track :deep(.el-textarea__inner:hover) {
	background: var(--bg-card);
	box-shadow: 0 0 0 1px var(--line-hover) inset;
}

.bar-track :deep(.el-select__wrapper.is-focused),
.bar-track :deep(.el-input__wrapper.is-focus),
.bar-track :deep(.el-textarea__inner:focus) {
	background: var(--bg-card);
	box-shadow:
		0 0 0 1px var(--primary-color) inset,
		var(--primary-halo);
}

/* ---- Scroll arrows: pinned to both ends of the track, with white circular background for visibility on content ---- */
.bar-arrow {
	position: absolute;
	top: 50%;
	transform: translateY(-50%);
	z-index: 2;
	display: flex;
	align-items: center;
	justify-content: center;
	width: 26px;
	height: 26px;
	padding: 0;
	border: none;
	background: transparent;
	color: var(--primary-deep);
	cursor: pointer;
	transition: color 0.16s ease;

	&.left {
		left: 0;
	}

	&.right {
		right: 0;
	}

	&:hover {
		color: var(--primary-color);
	}
}

/* White circular background: covers scrolling content so the arrow stays legible */
.arrow-dot {
	display: flex;
	align-items: center;
	justify-content: center;
	width: 26px;
	height: 26px;
	border-radius: 50%;
	background: var(--bg-card);
	border: 1px solid var(--line-field);
	box-shadow: 0 2px 8px rgba(61, 140, 255, 0.22);
	font-size: 13px;
	transition:
		border-color 0.16s ease,
		box-shadow 0.16s ease;

	.bar-arrow:hover & {
		border-color: var(--primary-border);
		box-shadow: 0 3px 10px rgba(61, 140, 255, 0.34);
	}
}

/* ---- Gradient masks on both sides: content fades toward the arrow direction ---- */
.bar-wrap::before,
.bar-wrap::after {
	content: '';
	position: absolute;
	top: 0;
	bottom: 0;
	width: 56px;
	z-index: 1;
	pointer-events: none;
	opacity: 0;
	transition: opacity 0.18s ease;
}

.bar-wrap::before {
	left: 0;
	background: linear-gradient(90deg, var(--bg-card) 30%, transparent);
}

.bar-wrap::after {
	right: 0;
	background: linear-gradient(270deg, var(--bg-card) 30%, transparent);
}

/* Toggle via class instead of :has(), stable and not dependent on inline style matching */
.bar-wrap.has-left::before,
.bar-wrap.has-right::after {
	opacity: 1;
}
</style>
