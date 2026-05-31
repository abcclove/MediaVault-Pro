<script setup lang="ts">
import api from '../../api'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const year = ref(new Date().getFullYear().toString())
const season = ref('spring')
const results = ref<any[]>([])
const loading = ref(false)
const error = ref('')

const seasonOptions = computed(() => [
  { title: t('animeTabs.seasons.spring'), value: 'spring' },
  { title: t('animeTabs.seasons.summer'), value: 'summer' },
  { title: t('animeTabs.seasons.autumn'), value: 'autumn' },
  { title: t('animeTabs.seasons.winter'), value: 'winter' },
])

async function load() {
  loading.value = true
  error.value = ''
  results.value = []
  try {
    const res = await api.get('anime/seasonal', {
      params: { year: year.value, season: season.value, limit: 30 },
    })
    if (res.success !== false) {
      results.value = res.data || []
    } else {
      error.value = res.message || t('common.error')
    }
  } catch (e: any) {
    error.value = e.message || t('common.error')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div>
    <VCard class="mb-4 pa-4">
      <VRow dense>
        <VCol cols="12" sm="4">
          <VTextField v-model="year" :label="t('common.year')" density="compact" variant="outlined" hide-details />
        </VCol>
        <VCol cols="12" sm="4">
          <VSelect v-model="season" :items="seasonOptions" :label="t('common.season')" density="compact" variant="outlined"
            hide-details />
        </VCol>
        <VCol cols="12" sm="4" class="d-flex align-center">
          <VBtn color="primary" :loading="loading" @click="load" block>{{ t('common.search') }}</VBtn>
        </VCol>
      </VRow>
    </VCard>

    <VAlert v-if="error" type="error" class="mb-4" closable>{{ error }}</VAlert>

    <VRow v-if="loading">
      <VCol v-for="i in 8" :key="i" cols="6" sm="4" md="3" lg="2">
        <VSheet class="skeleton-card" height="280" />
      </VCol>
    </VRow>

    <template v-else-if="results.length > 0">
      <VRow>
        <VCol v-for="item in results" :key="item.id || item.title" cols="6" sm="4" md="3" lg="2">
          <VCard hover>
            <VImg :src="item.poster_url" :aspect-ratio="2/3" cover>
              <template #placeholder>
                <div class="d-flex align-center justify-center fill-height bg-grey-lighten-3">
                  <VIcon icon="mdi-animation" size="48" color="grey-lighten-1" />
                </div>
              </template>
            </VImg>
            <VCardText class="pa-2">
              <div class="text-body-2 font-weight-medium text-truncate">{{ item.title }}</div>
              <div class="d-flex align-center justify-space-between mt-1">
                <span class="text-caption text-medium-emphasis">{{ item.year }}</span>
                <VChip v-if="item.type" size="x-small" color="primary" variant="tonal">{{ item.type }}</VChip>
              </div>
            </VCardText>
          </VCard>
        </VCol>
      </VRow>
    </template>

    <VAlert v-else-if="!loading && !error" type="info" class="mt-4">
      {{ t('common.noContent') }}
    </VAlert>
  </div>
</template>

<style scoped>
.skeleton-card {
  border-radius: 8px;
  animation: pulse 1.5s infinite;
}
@keyframes pulse {
  0%, 100% { opacity: 0.4; }
  50% { opacity: 0.8; }
}
</style>
