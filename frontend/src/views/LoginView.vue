<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { MapPin } from '@lucide/vue'
import BrandMark from '@/components/common/BrandMark.vue'
import { readableError } from '@/services/http'
import { login } from '@/services/authService'
const route = useRoute()
const router = useRouter(),
  username = ref(''),
  password = ref(''),
  busy = ref(false),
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
    await router.replace(local ? destination : user.role === 'ADMIN' ? '/admin' : '/lab')
  } catch (e) {
    error.value = readableError(e)
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <main class="entry">
    <header class="mast">
      <span class="wordmark">
        <BrandMark :size="34" />
        LabSpace
      </span>
    </header>
    <div class="spread">
      <section class="intro">
        <h1>
          实验室设备
          <br />
          预约与报修
        </h1>
        <form
          class="panel login-form"
          data-glass="card"
          novalidate
          @input="error = ''"
          @submit.prevent="submit"
        >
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
          <div v-if="error" class="field__error" role="alert">{{ error }}</div>
          <button class="btn btn--primary" :disabled="busy">{{ busy ? '登录中…' : '登录' }}</button>
          <div class="quick">
            <button type="button" class="btn btn--sm" @click="fill('student')">填入学生演示账号</button>
            <button type="button" class="btn btn--sm" @click="fill('admin')">填入管理员演示账号</button>
          </div>
        </form>
      </section>
      <div class="studio-mount">
        <figure class="studio" data-glass="card" v-glass-light>
          <div class="room-id" aria-hidden="true">A201</div>
          <img
            src="/a201-room.webp"
            width="1200"
            height="880"
            alt="A201 智能制造实验室的剖视模型，可见两排工作站和靠墙的加工设备"
          />
          <figcaption data-glass="rim" v-glass-light>
            <strong>智能制造实验室</strong>
            <span>
              <MapPin />
              工程训练中心 · A201
            </span>
          </figcaption>
        </figure>
      </div>
    </div>
  </main>
</template>
<style scoped>
.login-form {
  display: grid;
  gap: 14px;
  max-width: 400px;
  margin-top: 24px;
  padding: 20px;
}
.login-form label {
  display: grid;
  gap: 6px;
}
.quick {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.entry {
  max-width: 1480px;
  min-height: 100svh;
  margin: auto;
  padding: clamp(24px, 4vw, 60px) clamp(24px, 6vw, 96px) 24px;
  display: flex;
  flex-direction: column;
}
.mast,
footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.wordmark {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  font: 600 21px/1.2 var(--font-sans);
  letter-spacing: -0.035em;
}
.demo {
  color: var(--c-text-2);
  font-size: 13px;
}
.demo::before {
  content: '';
  display: inline-block;
  width: 7px;
  height: 7px;
  background: var(--c-primary);
  border-radius: 50%;
  margin-right: 8px;
}
.spread {
  flex: 1;
  display: grid;
  align-items: center;
  grid-template-columns: minmax(280px, 0.78fr) minmax(0, 1.25fr);
  gap: clamp(28px, 5vw, 84px);
  padding: 44px 0;
}
.intro h1 {
  font-size: clamp(42px, 4.7vw, 76px);
  letter-spacing: -0.055em;
  line-height: 1.12;
  font-weight: 600;
}
.intro p {
  margin: 22px 0 34px;
  color: var(--c-text-2);
  font-size: 16px;
}
.doors {
  max-width: 380px;
  padding: 0 18px;
  border-radius: 20px;
  background: white;
  border: 1px solid var(--c-border);
}
.doors button {
  background: transparent;
  border: 0;
  width: 100%;
  padding: 17px 0;
  display: flex;
  align-items: center;
  gap: 16px;
  text-align: left;
}
.doors button + button {
  border-top: 1px solid var(--c-border);
}
.doors button > svg:first-child {
  box-sizing: content-box;
  width: 22px;
  padding: 10px;
  border-radius: 13px;
  background: var(--c-primary-soft);
  color: var(--c-primary);
}
.doors button > svg:last-child {
  width: 18px;
  margin-left: auto;
  color: var(--c-text-3);
  transition: transform var(--dur) var(--ease);
}
.doors button:hover > svg:last-child {
  transform: translateX(3px);
  color: var(--c-primary);
}
.doors strong,
.doors small {
  display: block;
}
.doors strong {
  font-weight: 600;
  font-size: 16px;
}
.doors small {
  color: var(--c-text-2);
  margin-top: 3px;
}
.studio {
  position: relative;
  isolation: isolate;
  overflow: hidden;
  margin: 0;
  border-radius: 32px;
  aspect-ratio: 1.18;
  background-color: #dfebe6;
  background-image:
    linear-gradient(110deg, #eef4f080, transparent), radial-gradient(#57786c45 0.8px, transparent 0.9px);
  background-size:
    auto,
    18px 18px;
}
.room-id {
  position: absolute;
  left: 6%;
  top: 1%;
  color: #58766c36;
  font: 600 clamp(54px, 6vw, 98px) / 1.15 var(--font-sans);
  letter-spacing: -0.07em;
}
.studio img {
  position: absolute;
  width: 100%;
  height: 84%;
  top: 6%;
  object-fit: contain;
  filter: drop-shadow(0 15px 15px #263d312e);
}
figcaption {
  position: absolute;
  inset: auto 6% 5%;
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  color: #293e36;
}
figcaption strong {
  font-size: clamp(17px, 1.4vw, 23px);
}
figcaption span {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
}
figcaption svg {
  width: 14px;
  height: 14px;
}
footer {
  border-top: 1px solid var(--c-border);
  padding-top: 16px;
  color: var(--c-text-3);
  font-size: 12px;
  flex-wrap: wrap;
}
@media (max-width: 760px) {
  .spread {
    grid-template-columns: 1fr;
    gap: 28px;
    padding: 32px 0;
  }
  .studio {
    aspect-ratio: 1.55;
  }
  .doors {
    max-width: none;
  }
  .intro h1 br {
    display: none;
  }
  .intro h1 {
    font-size: 36px;
  }
  .intro p {
    margin: 12px 0 20px;
  }
  figcaption {
    align-items: center;
  }
}
.studio {
  background-color: #bad8ce;
  background-image:
    radial-gradient(ellipse at 86% 18%, #faf3d7cf, transparent 48%),
    radial-gradient(ellipse at 4% 94%, #438881aa, transparent 62%),
    radial-gradient(#54796d55 0.8px, transparent 0.9px);
  background-size:
    auto,
    auto,
    18px 18px;
}
.studio img {
  top: 3%;
  height: 87%;
}
figcaption {
  inset: auto 4% 4%;
  padding: 16px 20px;
  border-radius: 18px;
  align-items: center;
}
@media (max-width: 550px) {
  figcaption {
    padding: 9px 12px;
    gap: 6px;
  }
  figcaption strong {
    font-size: 15px;
  }
  figcaption span {
    font-size: 10px;
  }
}
.studio-mount {
  padding: 10px;
  border-radius: 36px;
  background:
    radial-gradient(ellipse at 85% 15%, #efe2bd, transparent 50%),
    radial-gradient(ellipse at 10% 88%, #83b4a7, transparent 65%), #c5dbd5;
}
.studio-mount .studio {
  border-radius: 28px;
}
</style>
