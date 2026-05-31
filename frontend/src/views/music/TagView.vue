<script setup lang="ts">
import api from '../../api'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const title = ref('')
const artist = ref('')
const album = ref('')
const year = ref('')
const result = ref<any>(null)
const loading = ref(false)
const error = ref('')

async function scrape() {
  if (!title.value.trim()) return
  loading.value = true
  error.value = ''
  result.value = null
  try {
    const params: any = { title: title.value.trim() }
    if (artist.value.trim()) params.artist = artist.value.trim()
    if (album.value.trim()) params.album = album.value.trim()
    if (year.value.trim()) params.year = year.value.trim()
    const res = await api.get('music/scrape', { params })
    if (res.success !== false) {
      result.value = res.data || res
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
      <div class="text-h6 mb-3">{{ t('musicTabs.tag') }}</div>
      <VRow dense>
        <VCol cols="12" sm="6" md="3">
          <VTextField v-model="title" label="Title" density="compact" variant="outlined" hide-details />
        </VCol>
        <VCol cols="12" sm="6" md="3">
          <VTextField v-model="artist" label="Artist" density="compact" variant="outlined" hide-details />
        </VCol>
        <VCol cols="12" sm="6" md="3">
          <VTextField v-model="album" label="Album" density="compact" variant="outlined" hide-details />
        </VCol>
        <VCol cols="12" sm="6" md="3">
          <VTextField v-model="year" label="Year" density="compact" variant="outlined" hide-details />
        </VCol>
      </VRow>
      <div class="mt-3">
        <VBtn color="primary" :loading="loading" @click="scrape">{{ t('common.search') }}</VBtn>
      </div>
    </VCard>

    <VAlert v-if="error" type="error" class="mb-4" closable>{{ error }}</VAlert>

    <VCard v-if="result">
      <VCardItem>
        <template #prepend>
          <VImg v-if="result.cover_url" :src="result.cover_url" width="100" height="100" cover class="rounded" />
        </template>
        <VCardTitle>{{ result.title }}</VCardTitle>
        <VCardSubtitle>{{ result.artist }} {{ result.album ? '· ' + result.album : '' }} {{ result.year }}</VCardSubtitle>
      </VCardItem>
      <VCardText>
        <VRow dense>
          <VCol v-for="(val, key) in result" :key="key" cols="12" sm="6" md="4">
            <div v-if="key !== 'cover_url' && val !== null && val !== ''" class="text-caption">
              <span class="font-weight-bold">{{ key }}:</span> {{ val }}
            </div>
          </VCol>
        </VRow>
      </VCardText>
    </VCard>
  </div>
</template>
