<template>
	<svg class="svg-icon" aria-hidden="true">
		<use :href="`#icon-${icon}`" />
	</svg>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
defineProps<{ icon: string }>()
</script>

<style scoped>
.svg-icon {
	width: 1em;
	height: 1em;
	fill: currentColor;
	overflow: hidden;
	flex-shrink: 0;
}

/* Source files often carry a hardcoded fill that overrides currentColor (e.g. white text in active state).
   Override the sprite's internal path default with fill on use */
.svg-icon use {
	fill: inherit;
}
</style>
