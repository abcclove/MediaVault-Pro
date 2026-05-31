<script setup lang="ts">
import api from '../../api'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const rankType = ref('all')
const results = ref<any[]>([])
const loading = ref(false)
const error = ref('')

const rankOptions = computed(() => [
  { title: t('animeTabs.rankTypes.all'), value: 'all' },
  { title: t('animeTabs.rankTypes.tv'), value: 'tv' },
  { title: t('animeTabs.rankTypes.movie'), value: 'movie' },
  { title: t('animeTabs.rankTypes.ova'), value: 'ova' },
])

async function load() {
  loading.value = true
  error.value = ''
  results.value = []
  try {
    const res = await api.get('anime/ranking', { params: { rank_type: rankType.value, limit: 30 } })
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
        <VCol cols="12" sm="6">
          <VSelect v-model="rankType" :items="rankOptions" :label="t('animeTabs.ranking')" density="compact"
            variant="outlined" hide-details />
        </VCol>
        <VCol cols="12" sm="6" class="d-flex align-center">
          <VBtn color="primary" :loading="loading" @click="load" block>{{ t('common.search') }}</VBtn>
        </VCol>
      </VRow>
    </VCard>

    <VAlert v-if="error" type="error" class="mb-4" closable>{{ error }}</VAlert>

    <VRow v-if="loading">
      <VCol v-for="i in 10" :key="i" cols="12">
        <VSheet class="skeleton-card" height="80" />
      </VCol>
    </VRow>

    <VList v-else-if="results.length > 0" lines="two">
      <VListItem v-for="(item, index) in results" :key="item.id || index" class="mb-2">
        <template #prepend>
          <div class="d-flex align-center">
            <span class="text-h6 font-weight-bold mr-3 ranking-num"
              :class="index < 3 ? `rank-${index + 1}` : ''">
              {{ index + 1 }}
            </span>
            <VImg v-if="item.poster_url" :src="item.poster_url" width="48" height="72" cover class="rounded" />
            <VIcon v-else icon="mdi-animation" size="32" class="ml-2" />
          </div>
        </template>
        <VListItemTitle class="font-weight-medium">{{ item.title }}</VListItemTitle>
        <VListItemSubtitle>
          <span>{{ item.year }}</span>
          <VChip v-if="item.type" size="x-small" color="primary" variant="tonal" class="ml-2">{{ item.type }}</VChip>
          <span v-if="item.rating" class="ml-2 text-warning">
            <VIcon icon="mdi-star" size="12" /> {{ item.rating }}
          </span>
        </VListItemSubtitle>
      </VListItem>
    </VList>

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
.ranking-num {
  width: 36px;
  text-align: center;
}
.rank-1 { color: #FFD700; }
.rank-2 { color: #C0C0C0; }
.rank-3 { color: #CD7F32; }
</style>
