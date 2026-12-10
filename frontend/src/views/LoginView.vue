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
    <div class="spread">
      <section class="intro">
        <header class="wordmark"><BrandMark :size="30" />LabSpace</header>
        <h1>实验室设备<br />预约与报修</h1>
        <form class="login-form" novalidate @input="error = ''" @submit.prevent="submit">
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
          <button class="btn btn--primary login-submit" :disabled="busy">
            {{ busy ? '登录中…' : '登录' }}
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
  background: radial-gradient(ellipse at 22% 16%, #f9faf5 0%, transparent 62%), #dee6e1;
}
.spread {
  width: min(100%, 1184px);
  display: grid;
  grid-template-columns: minmax(340px, .78fr) minmax(0, 1.22fr);
  padding: 8px;
  background: #fdfdf9;
  border: 1px solid #aebeb4;
  border-radius: 26px;
  box-shadow: 0 26px 62px -28px #28453860, 0 3px 9px #40554a18;
}
.intro {
  align-self: center;
  padding: clamp(28px, 3.3vw, 52px);
  color: #18352e;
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
  color: #344a42;
}
.login-form .input {
  width: 100%;
  height: 43px;
  background: #f5f7f3;
  border-color: #94a69a;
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
  color: #f5faf3;
  background-color: #214c44;
  background-image:
    linear-gradient(#d9eede0c 1px, transparent 1px),
    linear-gradient(90deg, #d9eede0c 1px, transparent 1px),
    radial-gradient(ellipse at 48% 46%, #466c5c, #204c43 70%, #183e37);
  background-size: 32px 32px, 32px 32px, auto;
}
.room-id {
  align-self: start;
  font: 500 clamp(28px, 3.2vw, 46px)/1 var(--font-mono);
  letter-spacing: -.055em;
  color: #dbebdb;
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
  filter: drop-shadow(0 14px 10px #092a2166);
}
figcaption {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px 14px;
  border-top: 1px solid #a8c6b572;
  padding-top: 18px;
}
figcaption strong { font-size: clamp(17px, 1.45vw, 22px); font-weight: 600; }
figcaption span { display: inline-flex; align-items: center; gap: 5px; color: #d3e2d8; font-size: 12px; }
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
