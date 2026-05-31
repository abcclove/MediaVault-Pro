<script setup lang="ts">
import api from '../../api'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const creatorId = ref('')
const platform = ref('douyin')
const result = ref<any>(null)
const loading = ref(false)
const error = ref('')

const platformOptions = computed(() => [
  { title: t('shortdramaTabs.platforms.douyin'), value: 'douyin' },
  { title: t('shortdramaTabs.platforms.kuaishou'), value: 'kuaishou' },
  { title: t('shortdramaTabs.platforms.weishi'), value: 'weishi' },
])

async function search() {
  if (!creatorId.value.trim()) return
  loading.value = true
  error.value = ''
  result.value = null
  try {
    const res = await api.get(`shortdrama/creator/${encodeURIComponent(creatorId.value.trim())}`, {
      params: { platform: platform.value },
    })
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
      <VRow dense>
        <VCol cols="12" sm="5">
          <VTextField v-model="creatorId" :label="t('shortdramaTabs.creator') + ' ID'" density="compact"
            variant="outlined" @keyup.enter="search" hide-details />
        </VCol>
        <VCol cols="12" sm="4">
          <VSelect v-model="platform" :items="platformOptions" :label="t('shortdramaTabs.platform')" density="compact"
            variant="outlined" hide-details />
        </VCol>
        <VCol cols="12" sm="3" class="d-flex align-center">
          <VBtn color="primary" :loading="loading" @click="search" block>{{ t('common.search') }}</VBtn>
        </VCol>
      </VRow>
    </VCard>

    <VAlert v-if="error" type="error" class="mb-4" closable>{{ error }}</VAlert>

    <div v-if="loading" class="text-center py-8">
      <VProgressCircular indeterminate color="primary" />
    </div>

    <VCard v-else-if="result">
      <VCardItem>
        <template #prepend>
          <VAvatar v-if="result.avatar_url" size="64">
            <VImg :src="result.avatar_url" cover />
          </VAvatar>
        </template>
        <VCardTitle>{{ result.name || creatorId }}</VCardTitle>
        <VCardSubtitle>
          <VChip v-if="result.platform" size="small" color="primary" variant="tonal" class="mr-2">
            {{ result.platform }}
          </VChip>
        </VCardSubtitle>
      </VCardItem>
      <VDivider />
      <VCardText v-if="result.works && result.works.length > 0">
        <div class="text-subtitle-2 mb-2">{{ t('common.files') }} ({{ result.works.length }})</div>
        <VRow>
          <VCol v-for="work in result.works" :key="work.id || work.title" cols="6" sm="4" md="3">
            <VCard variant="outlined">
              <VImg v-if="work.cover_url" :src="work.cover_url" :aspect-ratio="9/16" cover max-height="200" />
              <VCardText class="pa-2">
                <div class="text-caption text-truncate">{{ work.title }}</div>
              </VCardText>
            </VCard>
          </VCol>
        </VRow>
      </VCardText>
      <VCardText v-else class="text-caption">
        {{ t('common.noData') }}
      </VCardText>
    </VCard>

    <VAlert v-else-if="!loading && !error" type="info" class="mt-4">
      {{ t('common.noContent') }}
    </VAlert>
  </div>
</template>
