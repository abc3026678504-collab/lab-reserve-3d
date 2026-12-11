<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import StudioModelCard from '@/components/lab/StudioModelCard.vue'
import BrandMark from '@/components/common/BrandMark.vue'
import LoginConfetti from '@/components/common/LoginConfetti.vue'
import { useToast } from '@/composables/useToast'
import { readableError } from '@/services/http'
import { login } from '@/services/authService'
const route = useRoute()
const confettiDurationMs = 1600
const router = useRouter(),
  username = ref(''),
  password = ref(''),
  busy = ref(false),
  signedIn = ref(false),
  error = ref(
    route.query.passwordChanged
      ? '密码已更新，请用新密码登录。'
      : route.query.expired
        ? '登录已过期，请重新登录。'
        : '',
  )
function fill(name: string) {
  username.value = name
  password.value = '123456'
  error.value = ''
}
async function submit() {
  if (busy.value) return
  if (!username.value.trim()) {
    error.value = '请输入用户名。'
    return
  }
  if (!password.value) {
    error.value = '请输入密码。'
    return
  }
  error.value = ''
  busy.value = true
  try {
    const user = await login(username.value.trim(), password.value)
    const destination = route.query.redirect
    const local =
      typeof destination === 'string' &&
      /^\/(?:lab|my\/(?:reservations|repairs)|admin(?:\/(?:users|devices|layout|repairs|reservations))?)(?:\?|$)/.test(
        destination,
      )
    signedIn.value = true
    useToast().show({ kind: 'success', title: '登录成功' })
    if (!document.hidden && matchMedia('(prefers-reduced-motion: no-preference)').matches) {
      await new Promise<void>((resolve) => window.setTimeout(resolve, confettiDurationMs))
    }
    if (router.currentRoute.value.path === '/login') {
      await router.replace(local ? destination : user.role === 'ADMIN' ? '/admin' : '/lab')
    }
  } catch (e) {
    error.value = readableError(e)
  } finally {
    busy.value = false
    signedIn.value = false
  }
}
</script>
<template>
  <main class="entry">
    <div class="spread">
      <span class="spread-light" aria-hidden="true">
        <span class="spread-halo"><span class="flow-rim" /></span>
        <span class="flow-rim" />
      </span>
      <LoginConfetti v-if="signedIn" :duration-ms="confettiDurationMs" />
      <section class="intro">
        <header class="wordmark"><BrandMark :size="30" />LabSpace</header>
        <h1>实验室设备<br />预约与报修</h1>
        <form v-spring-list class="login-form" novalidate @input="error = ''" @submit.prevent="submit">
          <label>
            用户名
            <input class="input" v-model="username" required autocomplete="username" />
          </label>
          <label>
            密码
            <input
              class="input"
              v-model="password"
              type="password"
              required
              autocomplete="current-password"
            />
          </label>
          <div v-if="error" class="login-alert entity-glass entity-accent tone-error" role="alert">{{ error }}</div>
          <button type="submit" class="btn btn--primary login-submit" :disabled="busy">
            {{ signedIn ? '登录成功' : busy ? '登录中…' : '登录' }}
          </button>
          <div class="quick">
            <button type="button" class="btn btn--sm" @click="fill('student')">填入学生演示账号</button>
            <button type="button" class="btn btn--sm" @click="fill('admin')">填入管理员演示账号</button>
          </div>
        </form>
      </section>
      <StudioModelCard />
    </div>
  </main>
</template>

<style scoped>
.entry {
  min-height: 100svh;
  display: grid;
  place-items: center;
  padding: clamp(24px, 5vw, 76px);
  background: radial-gradient(ellipse at 22% 16%, #fff8ed 0%, transparent 62%), #e5e6ee;
}
.spread {
  --spread-padding: 8px;
  position: relative;
  isolation: isolate;
  width: min(100%, 1184px);
  display: grid;
  grid-template-columns: minmax(340px, .78fr) minmax(0, 1.22fr);
  padding: var(--spread-padding);
  background: #fffdf8;
  border: 1px solid #b4b9cb;
  border-radius: 26px;
  box-shadow: 0 0 9px #999bd24d, 0 26px 62px -28px #30395a52, 0 3px 9px #4a4c6a18;
}
.spread-light {
  position: absolute;
  z-index: -1;
  inset: -1px;
  border-radius: inherit;
  pointer-events: none;
  --rim-width: 3px;
  --rim-period: 12s;
  --rim-gradient: conic-gradient(from -65deg, #7668cb, #aaa4f1 12%, #a1eaf5 17%,
    #46afce 23%, #7493d3 34%, #8971c9 49%, #c290bd 58%, #e79575 64%,
    #ffe4ac 69%, #e9ae73 74%, #9183db 89%, #7668cb);
}
/* Blur the already masked ring so the halo follows its colors around every corner. */
.spread-halo {
  position: absolute;
  inset: -6px;
  border-radius: inherit;
  --rim-width: 13px;
  filter: blur(8px);
  opacity: .9;
  translate: 0 3px;
}
@media (forced-colors: active) {
  .spread-light { display: none; }
}
.intro {
  align-self: center;
  padding: clamp(28px, 3.3vw, 52px);
  color: #232a47;
}
.wordmark {
  display: flex;
  align-items: center;
  gap: 9px;
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -.035em;
}
.intro h1 {
  margin: clamp(26px, 3.2vw, 48px) 0 28px;
  font-size: clamp(36px, 3.3vw, 50px);
  line-height: 1.2;
  letter-spacing: .015em;
}
.login-form, .login-form label { display: grid; }
.login-form { gap: 17px; }
.login-form label {
  gap: 7px;
  font-weight: 600;
  color: #434960;
}
.login-form .input {
  width: 100%;
  height: 43px;
  background: #f6f5fa;
  border-color: #919bb1;
  font-weight: 400;
}
.login-form .input:focus { background: white; border-color: var(--c-primary); }
.login-form .login-submit { height: 44px; font-size: 15px; }
.login-alert { padding: 9px 12px; border-radius: 7px; color: #792e25; font-size: 13px; }
.quick { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.quick .btn { min-height: 34px; padding-inline: 4px; }
@media (max-width: 760px) {
  .entry { padding: 16px; }
  .spread { max-width: 520px; grid-template-columns: minmax(0, 1fr); border-radius: 20px; }
  .intro { padding: 24px 20px 28px; }
  .intro h1 { margin: 22px 0; font-size: clamp(26px, 6.7vw, 34px); }
  .intro h1 br { display: none; }
}
@media (max-width: 345px) {
  .quick { grid-template-columns: 1fr; }
}
</style>
