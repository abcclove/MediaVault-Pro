<script setup lang="ts">
import api from '../../api'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const searchQuery = ref('')
const results = ref<any[]>([])
const loading = ref(false)
const error = ref('')
const selectedAlbum = ref<any>(null)
const albumLoading = ref(false)

async function search() {
  if (!searchQuery.value.trim()) return
  loading.value = true
  error.value = ''
  results.value = []
  selectedAlbum.value = null
  try {
    const res = await api.get('music/search', { params: { query: searchQuery.value.trim(), size: 20 } })
    if (res.success !== false) {
      results.value = res.results || []
    } else {
      error.value = res.message || t('common.error')
    }
  } catch (e: any) {
    error.value = e.message || t('common.error')
  } finally {
    loading.value = false
  }
}

async function loadAlbumDetail(albumId: string) {
  albumLoading.value = true
  selectedAlbum.value = null
  try {
    const res = await api.get(`music/album/${albumId}`)
    if (res.success !== false && res.data) {
      selectedAlbum.value = res.data
    }
  } catch (e: any) {
    error.value = e.message || t('common.error')
  } finally {
    albumLoading.value = false
  }
}
</script>

<template>
  <div>
    <VCard class="mb-4 pa-4">
      <VRow dense>
        <VCol cols="12" sm="8">
          <VTextField v-model="searchQuery" :label="t('musicTabs.album')" density="compact" variant="outlined"
            @keyup.enter="search" hide-details />
        </VCol>
        <VCol cols="12" sm="4" class="d-flex align-center">
          <VBtn color="primary" :loading="loading" @click="search" block>{{ t('common.search') }}</VBtn>
        </VCol>
      </VRow>
    </VCard>

    <VAlert v-if="error" type="error" class="mb-4" closable>{{ error }}</VAlert>

    <VRow v-if="loading">
      <VCol v-for="i in 6" :key="i" cols="12" sm="6" md="4">
        <VSheet class="skeleton-card" height="180" />
      </VCol>
    </VRow>

    <VRow v-else-if="results.length > 0">
      <VCol v-for="item in results" :key="item.id" cols="12" sm="6" md="4" lg="3">
        <VCard hover @click="loadAlbumDetail(item.id)">
          <VRow no-gutters>
            <VCol cols="4">
              <VImg :src="item.cover_url" :aspect-ratio="1" cover>
                <template #placeholder>
                  <div class="d-flex align-center justify-center fill-height bg-grey-lighten-3">
                    <VIcon icon="mdi-album" size="32" color="grey-lighten-1" />
                  </div>
                </template>
              </VImg>
            </VCol>
            <VCol cols="8">
              <VCardText>
                <div class="text-body-2 font-weight-bold text-truncate">{{ item.title }}</div>
                <div class="text-caption text-truncate">{{ item.artist }}</div>
                <div class="text-caption text-disabled">{{ item.year }}</div>
              </VCardText>
            </VCol>
          </VRow>
        </VCard>
      </VCol>
    </VRow>

    <VAlert v-else-if="!loading && !error" type="info" class="mt-4">
      {{ t('common.noContent') }}
    </VAlert>

    <VDialog :model-value="!!selectedAlbum" @update:model-value="val => { if (!val) selectedAlbum = null }" max-width="600" v-if="selectedAlbum">
      <VCard>
        <VCardText v-if="albumLoading">
          <div class="text-center py-4">{{ t('common.loading') }}</div>
        </VCardText>
        <template v-else>
          <VCardItem>
            <template #prepend>
              <VImg :src="selectedAlbum.cover_url" width="80" height="80" cover class="rounded" />
            </template>
            <VCardTitle>{{ selectedAlbum.title }}</VCardTitle>
            <VCardSubtitle>{{ selectedAlbum.artist }} ({{ selectedAlbum.year }})</VCardSubtitle>
          </VCardItem>
          <VDivider />
          <VCardText v-if="selectedAlbum.tracklist && selectedAlbum.tracklist.length > 0">
            <div class="text-subtitle-2 mb-2">{{ t('common.files') }} ({{ selectedAlbum.tracklist.length }})</div>
            <VList density="compact">
              <VListItem v-for="(track, i) in selectedAlbum.tracklist" :key="i" :title="track.title"
                :subtitle="track.duration" />
            </VList>
          </VCardText>
          <VCardText v-else class="text-caption">
            {{ t('common.noData') }}
          </VCardText>
          <VCardActions>
            <VSpacer />
            <VBtn variant="text" @click="selectedAlbum = null">{{ t('common.close') }}</VBtn>
          </VCardActions>
        </template>
      </VCard>
    </VDialog>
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
