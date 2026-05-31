<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import SearchView from '../views/anime/SearchView.vue'
import SeasonalView from '../views/anime/SeasonalView.vue'
import CalendarView from '../views/anime/CalendarView.vue'
import RankingView from '../views/anime/RankingView.vue'

const { t } = useI18n()
const route = useRoute()
const activeTab = ref('search')

const tabs = [
  { value: 'search', title: t('animeTabs.search') },
  { value: 'seasonal', title: t('animeTabs.seasonal') },
  { value: 'calendar', title: t('animeTabs.calendar') },
  { value: 'ranking', title: t('animeTabs.ranking') },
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
      <VWindowItem value="seasonal">
        <SeasonalView />
      </VWindowItem>
      <VWindowItem value="calendar">
        <CalendarView />
      </VWindowItem>
      <VWindowItem value="ranking">
        <RankingView />
      </VWindowItem>
    </VWindow>
    <Teleport to="body" v-if="route.path === '/anime'">
      <VScrollToTopBtn />
    </Teleport>
  </div>
</template>
