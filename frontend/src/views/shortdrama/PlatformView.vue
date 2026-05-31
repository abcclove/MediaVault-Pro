<script setup lang="ts">
import api from '../../api'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const platforms = ref<any[]>([])
const loading = ref(false)
const error = ref('')

onMounted(() => load())

async function load() {
  loading.value = true
  error.value = ''
  try {
    const res = await api.get('shortdrama/platforms')
    if (res.success !== false) {
      platforms.value = res.data || res.platforms || res.results || []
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
    <div class="d-flex align-center mb-4">
      <h2 class="text-h6">{{ t('shortdramaTabs.platform') }}</h2>
      <VSpacer />
      <VBtn variant="text" icon="mdi-refresh" :loading="loading" @click="load" />
    </div>

    <VAlert v-if="error" type="error" class="mb-4" closable>{{ error }}</VAlert>

    <div v-if="loading" class="text-center py-8">
      <VProgressCircular indeterminate color="primary" />
    </div>

    <template v-else-if="platforms.length > 0">
      <VRow>
        <VCol v-for="p in platforms" :key="p.id || p.name" cols="12" sm="6" md="4" lg="3">
          <VCard hover variant="outlined">
            <VCardItem>
              <template #prepend>
                <VIcon icon="mdi-television-play" color="primary" size="40" />
              </template>
              <VCardTitle class="text-body-1">{{ p.name || p.id }}</VCardTitle>
              <VCardSubtitle v-if="p.description">{{ p.description }}</VCardSubtitle>
            </VCardItem>
          </VCard>
        </VCol>
      </VRow>
    </template>

    <VAlert v-else-if="!loading && !error" type="info" class="mt-4">
      {{ t('common.noContent') }}
    </VAlert>
  </div>
</template>
