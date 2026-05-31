<script setup lang="ts">
import api from '../../api'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const searchQuery = ref('')
const results = ref<any[]>([])
const loading = ref(false)
const error = ref('')
const selectedArtist = ref<any>(null)
const artistLoading = ref(false)

async function search() {
  if (!searchQuery.value.trim()) return
  loading.value = true
  error.value = ''
  results.value = []
  selectedArtist.value = null
  try {
    const res = await api.get('music/search', { params: { query: searchQuery.value.trim(), size: 20 } })
    if (res.success !== false) {
      const items = res.results || []
      const artists = new Map<string, any>()
      items.forEach((item: any) => {
        if (item.artist && !artists.has(item.artist)) {
          artists.set(item.artist, { name: item.artist, cover_url: item.cover_url, id: item.artist })
        }
      })
      results.value = Array.from(artists.values())
    } else {
      error.value = res.message || t('common.error')
    }
  } catch (e: any) {
    error.value = e.message || t('common.error')
  } finally {
    loading.value = false
  }
}

async function loadArtist(artistName: string) {
  artistLoading.value = true
  selectedArtist.value = null
  try {
    const res = await api.get(`music/artist/${encodeURIComponent(artistName)}`)
    if (res.success !== false && res.data) {
      selectedArtist.value = res.data
    }
  } catch (e: any) {
    error.value = e.message || t('common.error')
  } finally {
    artistLoading.value = false
  }
}
</script>

<template>
  <div>
    <VCard class="mb-4 pa-4">
      <VRow dense>
        <VCol cols="12" sm="8">
          <VTextField v-model="searchQuery" :label="t('musicTabs.artist')" density="compact" variant="outlined"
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
        <VSheet class="skeleton-card" height="140" />
      </VCol>
    </VRow>

    <VRow v-else-if="results.length > 0">
      <VCol v-for="item in results" :key="item.id || item.name" cols="12" sm="6" md="4" lg="3">
        <VCard hover @click="loadArtist(item.name)">
          <VCardItem>
            <template #prepend>
              <VAvatar color="primary" size="56">
                <VImg v-if="item.cover_url" :src="item.cover_url" cover />
                <VIcon v-else icon="mdi-account-music" />
              </VAvatar>
            </template>
            <VCardTitle class="text-body-1">{{ item.name }}</VCardTitle>
          </VCardItem>
        </VCard>
      </VCol>
    </VRow>

    <VAlert v-else-if="!loading && !error" type="info" class="mt-4">
      {{ t('common.noContent') }}
    </VAlert>

    <VDialog :model-value="!!selectedArtist" @update:model-value="val => { if (!val) selectedArtist = null }" max-width="500" v-if="selectedArtist">
      <VCard>
        <VCardText v-if="artistLoading">
          <div class="text-center py-4">{{ t('common.loading') }}</div>
        </VCardText>
        <template v-else>
          <VCardItem>
            <VCardTitle>{{ selectedArtist.name }}</VCardTitle>
          </VCardItem>
          <VDivider />
          <VCardText v-if="selectedArtist.albums && selectedArtist.albums.length > 0">
            <div class="text-subtitle-2 mb-2">{{ t('common.files') }} ({{ selectedArtist.albums.length }})</div>
            <VList density="compact">
              <VListItem v-for="alb in selectedArtist.albums" :key="alb.id || alb.title"
                :title="alb.title" :subtitle="alb.year?.toString()">
                <template #prepend>
                  <VImg :src="alb.cover_url" width="40" height="40" cover class="rounded" />
                </template>
              </VListItem>
            </VList>
          </VCardText>
          <VCardText v-else class="text-caption">{{ t('common.noData') }}</VCardText>
          <VCardActions>
            <VSpacer />
            <VBtn variant="text" @click="selectedArtist = null">{{ t('common.close') }}</VBtn>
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
