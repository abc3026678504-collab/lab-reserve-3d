<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { MapPin } from '@lucide/vue'
import BrandMark from '@/components/common/BrandMark.vue'
import { captureSubmitClick, feedbackPoint, useToast } from '@/composables/useToast'
import { readableError } from '@/services/http'
import { login } from '@/services/authService'
const route = useRoute()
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
async function submit(event: SubmitEvent) {
  const origin = feedbackPoint(event)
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
    useToast().show({ kind: 'success', title: '登录成功', origin })
    // Let the first spray appear over the button while the login page is still visible.
    if (origin && !document.hidden && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
      await new Promise<void>((resolve) => window.setTimeout(resolve, 390))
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
      <section class="intro">
        <header class="wordmark"><BrandMark :size="30" />LabSpace</header>
        <h1>实验室设备<br />预约与报修</h1>
        <form class="login-form" novalidate @input="error = ''" @click.capture="captureSubmitClick" @submit.prevent="submit">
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
      <figure class="studio">
        <div class="room-id" aria-hidden="true">A201</div>
        <div class="model-stage">
          <img
            src="/a201-room.webp"
            width="1200"
            height="880"
            alt="A201 智能制造实验室的剖视模型，可见两排工作站和靠墙的加工设备"
          />
        </div>
        <figcaption>
          <strong>智能制造实验室</strong>
          <span><MapPin aria-hidden="true" />工程训练中心 · A201</span>
        </figcaption>
      </figure>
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
  width: min(100%, 1184px);
  display: grid;
  grid-template-columns: minmax(340px, .78fr) minmax(0, 1.22fr);
  padding: 8px;
  background: #fffdf8;
  border: 1px solid #b4b9cb;
  border-radius: 26px;
  box-shadow: 0 26px 62px -28px #30395a52, 0 3px 9px #4a4c6a18;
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
.studio {
  isolation: isolate;
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto;
  position: relative;
  overflow: hidden;
  margin: 0;
  padding: clamp(24px, 2.8vw, 42px);
  border-radius: 19px;
  color: #fff9ed;
  background-color: #252e61;
  background-image:
    linear-gradient(#f0efff16 1px, transparent 1px),
    linear-gradient(90deg, #f0efff16 1px, transparent 1px),
    radial-gradient(ellipse at 48% 46%, #54649b, #2e3c71 70%, #222947);
  background-size: 32px 32px, 32px 32px, auto;
}
.room-id {
  align-self: start;
  font: 500 clamp(28px, 3.2vw, 46px)/1 var(--font-mono);
  letter-spacing: -.055em;
  color: #ffd99b;
}
.model-stage { min-height: 210px; position: relative; }
.model-stage img {
  display: block;
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: contain;
  transform: translateY(4%);
  filter: drop-shadow(0 14px 10px #15162988);
}
figcaption {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px 14px;
  border-top: 1px solid #d0d2ee72;
  padding-top: 18px;
}
figcaption strong { font-size: clamp(17px, 1.45vw, 22px); font-weight: 600; }
figcaption span { display: inline-flex; align-items: center; gap: 5px; color: #eceafa; font-size: 12px; }
figcaption svg { width: 15px; height: 15px; }

@media (max-width: 760px) {
  .entry { padding: 16px; }
  .spread { max-width: 520px; grid-template-columns: minmax(0, 1fr); border-radius: 20px; }
  .intro { padding: 24px 20px 28px; }
  .intro h1 { margin: 22px 0; font-size: clamp(26px, 6.7vw, 34px); }
  .intro h1 br { display: none; }
  .studio { padding: 18px 20px; border-radius: 13px; }
  .model-stage { height: clamp(150px, 38vw, 200px); min-height: 0; }
  .room-id { font-size: 24px; }
  figcaption { padding-top: 10px; }
}
@media (max-width: 345px) {
  .quick { grid-template-columns: 1fr; }
}
</style>
