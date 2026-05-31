<script setup lang="ts">
import api from '../../api'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const query = ref('')
const artist = ref('')
const album = ref('')
const results = ref<any[]>([])
const loading = ref(false)
const error = ref('')
const page = ref(1)
const totalPages = ref(1)
const size = 20

async function search(resetPage = true) {
  if (resetPage) page.value = 1
  if (!query.value.trim() && !artist.value.trim() && !album.value.trim()) return
  loading.value = true
  error.value = ''
  results.value = []
  try {
    const params: any = { page: page.value, size }
    if (query.value.trim()) params.query = query.value.trim()
    if (artist.value.trim()) params.artist = artist.value.trim()
    if (album.value.trim()) params.album = album.value.trim()
    const res = await api.get('music/search', { params })
    if (res.success !== false) {
      results.value = res.results || []
      totalPages.value = Math.ceil((res.total || 0) / size) || 1
    } else {
      error.value = res.message || t('common.error')
    }
  } catch (e: any) {
    error.value = e.message || t('common.error')
  } finally {
    loading.value = false
  }
}

function onPageChange(p: number) {
  page.value = p
  search(false)
}
</script>

<template>
  <div>
    <VCard class="mb-4 pa-4">
      <VRow dense>
        <VCol cols="12" sm="4">
          <VTextField v-model="query" :label="t('common.search')" density="compact" variant="outlined"
            @keyup.enter="search()" hide-details />
        </VCol>
        <VCol cols="12" sm="3">
          <VTextField v-model="artist" :label="t('musicTabs.artist')" density="compact" variant="outlined"
            @keyup.enter="search()" hide-details />
        </VCol>
        <VCol cols="12" sm="3">
          <VTextField v-model="album" :label="t('musicTabs.album')" density="compact" variant="outlined"
            @keyup.enter="search()" hide-details />
        </VCol>
        <VCol cols="12" sm="2" class="d-flex align-center">
          <VBtn color="primary" :loading="loading" @click="search()" block>
            {{ t('common.search') }}
          </VBtn>
        </VCol>
      </VRow>
    </VCard>

    <VAlert v-if="error" type="error" class="mb-4" closable>{{ error }}</VAlert>

    <VRow v-if="loading">
      <VCol v-for="i in 8" :key="i" cols="6" sm="4" md="3" lg="2">
        <VSheet class="skeleton-card" height="240" />
      </VCol>
    </VRow>

    <template v-else-if="results.length > 0">
      <VRow>
        <VCol v-for="item in results" :key="item.id" cols="6" sm="4" md="3" lg="2">
          <VCard hover>
            <VImg :src="item.cover_url" :aspect-ratio="1" cover>
              <template #placeholder>
                <div class="d-flex align-center justify-center fill-height bg-grey-lighten-3">
                  <VIcon icon="mdi-music" size="48" color="grey-lighten-1" />
                </div>
              </template>
            </VImg>
            <VCardText class="pa-2">
              <div class="text-body-2 font-weight-medium text-truncate">{{ item.title }}</div>
              <div class="text-caption text-medium-emphasis text-truncate">{{ item.artist }}</div>
              <div class="text-caption text-disabled">{{ item.year }}</div>
            </VCardText>
          </VCard>
        </VCol>
      </VRow>
      <div class="d-flex justify-center mt-4" v-if="totalPages > 1">
        <VPagination v-model="page" :length="totalPages" @update:model-value="onPageChange" />
      </div>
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
