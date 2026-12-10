<script setup lang="ts">
import '@/vendor/sakuga-vfx/button.js'

defineOptions({ inheritAttrs: false })
withDefaults(defineProps<{ disabled?: boolean; type?: 'button' | 'submit' }>(), { type: 'button' })
</script>

<template>
  <component :is="'sakuga-button'" v-bind="$attrs" class="sakuga-action" manual-impact :type="type" :disabled="disabled || undefined">
    <slot />
  </component>
  <!-- Keep implicit form submission (Enter in an input) with a shadow-DOM button. -->
  <button v-if="type === 'submit'" type="submit" hidden tabindex="-1" :disabled="disabled" />
</template>

<style>
/* The upstream white face, ink outline and lavender shadow remain visible on pale cards.
   Only the dimensions are fitted to the existing forms, toolbars and table cells. */
.sakuga-action::part(button) {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: var(--control-h);
  width: 100%;
  padding: 4px 14px;
  font-size: 14px;
  white-space: nowrap;
}
.sakuga-action.compact::part(button) { min-height: 28px; padding: 2px 9px; font-size: 12px; }
.sakuga-action[disabled]::part(button) { opacity: 1; background: #e6e9e7; color: #536159; border-color: #7c8981; box-shadow: none; }
.sakuga-action svg { width: 15px; height: 15px; margin-right: 4px; }
.sakuga-replay {
  position: fixed;
  z-index: calc(var(--z-toast) - 1);
  pointer-events: none;
  animation: sakuga-dismiss 320ms 320ms ease-out forwards;
}
.sakuga-replay::part(button) { min-height: 0; height: 100%; }
@keyframes sakuga-dismiss { to { opacity: 0; } }
</style>
