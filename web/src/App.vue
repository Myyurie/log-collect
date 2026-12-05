<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import Layout from '@/layout/index.vue'

const route = useRoute()
// Standalone pages (e.g. login) don't use the admin layout
const isBlankLayout = computed(() => route.meta.layout === 'blank')
</script>

<template>
	<Layout v-if="!isBlankLayout" />
	<router-view v-else />
</template>
