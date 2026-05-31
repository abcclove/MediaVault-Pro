<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import SearchView from '../views/music/SearchView.vue'
import AlbumView from '../views/music/AlbumView.vue'
import ArtistView from '../views/music/ArtistView.vue'
import TagView from '../views/music/TagView.vue'

const { t } = useI18n()
const route = useRoute()
const activeTab = ref('search')

const tabs = [
  { value: 'search', title: t('musicTabs.search') },
  { value: 'album', title: t('musicTabs.album') },
  { value: 'artist', title: t('musicTabs.artist') },
  { value: 'tag', title: t('musicTabs.tag') },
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
      <VWindowItem value="album">
        <AlbumView />
      </VWindowItem>
      <VWindowItem value="artist">
        <ArtistView />
      </VWindowItem>
      <VWindowItem value="tag">
        <TagView />
      </VWindowItem>
    </VWindow>
    <Teleport to="body" v-if="route.path === '/music'">
      <VScrollToTopBtn />
    </Teleport>
  </div>
</template>
