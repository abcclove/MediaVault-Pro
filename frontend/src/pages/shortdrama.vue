<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import SearchView from '../views/shortdrama/SearchView.vue'
import TrendingView from '../views/shortdrama/TrendingView.vue'
import CreatorView from '../views/shortdrama/CreatorView.vue'
import PlatformView from '../views/shortdrama/PlatformView.vue'

const { t } = useI18n()
const route = useRoute()
const activeTab = ref('search')

const tabs = [
  { value: 'search', title: t('shortdramaTabs.search') },
  { value: 'trending', title: t('shortdramaTabs.trending') },
  { value: 'creator', title: t('shortdramaTabs.creator') },
  { value: 'platform', title: t('shortdramaTabs.platform') },
]
</script>

<template>
  <div>
    <VTabs v-model="activeTab" color="primary" class="mb-4">
      <VTab v-for="tab in tabs" :key="tab.value" :value="tab.value">
        {{ tab.title }}
      </VTab>
    </VTabs>
    <VWindow v-model="activeTab" class="disable-tab-transition" :touch="false">
      <VWindowItem value="search">
        <SearchView />
      </VWindowItem>
      <VWindowItem value="trending">
        <TrendingView />
      </VWindowItem>
      <VWindowItem value="creator">
        <CreatorView />
      </VWindowItem>
      <VWindowItem value="platform">
        <PlatformView />
      </VWindowItem>
    </VWindow>
    <Teleport to="body" v-if="route.path === '/shortdrama'">
      <VScrollToTopBtn />
    </Teleport>
  </div>
</template>
