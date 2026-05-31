<script setup lang="ts">
import api from '../../api'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const calendar = ref<Record<string, any[]>>({})
const loading = ref(false)
const error = ref('')

const dayKeys = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']

onMounted(() => load())

async function load() {
  loading.value = true
  error.value = ''
  try {
    const res = await api.get('anime/calendar')
    if (res.success !== false && res.data) {
      calendar.value = res.data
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
      <h2 class="text-h6">{{ t('animeTabs.calendar') }}</h2>
      <VSpacer />
      <VBtn variant="text" icon="mdi-refresh" :loading="loading" @click="load" />
    </div>

    <VAlert v-if="error" type="error" class="mb-4" closable>{{ error }}</VAlert>

    <VRow v-if="loading">
      <VCol v-for="i in 7" :key="i" cols="12" sm="6" md="4" lg="3" xl>
        <VSheet class="skeleton-card" height="200" />
      </VCol>
    </VRow>

    <template v-else-if="Object.keys(calendar).length > 0">
      <VRow>
        <VCol v-for="day in dayKeys" :key="day" cols="12" sm="6" md="4" xl>
          <VCard :class="['calendar-day-card', day === dayKeys[new Date().getDay() === 0 ? 6 : new Date().getDay() - 1] ? 'today' : '']" variant="outlined">
            <VCardTitle class="text-subtitle-1 font-weight-bold py-2 px-3">
              {{ t(`common.dayNames.${day}`) }}
            </VCardTitle>
            <VDivider />
            <VCardText class="pa-2">
              <VList v-if="calendar[day] && calendar[day].length > 0" density="compact">
                <VListItem v-for="item in calendar[day]" :key="item.id || item.title" :title="item.title"
                  density="compact" class="px-2">
                  <template #prepend>
                    <VImg v-if="item.poster_url" :src="item.poster_url" width="32" height="48" cover class="rounded-sm" />
                  </template>
                  <template #append>
                    <VChip v-if="item.type" size="x-small" variant="tonal" color="primary">{{ item.type }}</VChip>
                  </template>
                </VListItem>
              </VList>
              <div v-else class="text-caption text-medium-emphasis text-center py-2">
                {{ t('common.noData') }}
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
.calendar-day-card.today {
  border-color: rgb(var(--v-theme-primary));
  border-width: 2px;
}
</style>
