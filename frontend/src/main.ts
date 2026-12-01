import { createApp } from 'vue'
import App from './App.vue'
import ElementPlus from 'element-plus'
import router from './router'
import 'element-plus/dist/index.css'
import { zhCn } from 'element-plus/es/locales.mjs'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import '@/assets/css/global.css'
import particlesScript from 'particles.js/particles.js?url'
const app = createApp(App)

app.use(router)
app.use(ElementPlus, {
    locale: zhCn
})

for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
    app.component(key, component)
}

app.mount('#app')

// particles.js 2.x 使用 arguments.callee，需要作为普通脚本而非 ES 模块加载。
declare function particlesJS(id: string, options: object): void
if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const script = document.createElement('script')
    script.src = particlesScript
    script.onload = () => particlesJS('particles-js', {
        particles: {
            number: { value: 55, density: { enable: true, value_area: 800 } },
            color: { value: '#6488a6' },
            opacity: { value: 0.45 },
            size: { value: 2, random: true },
            line_linked: { enable: true, distance: 135, color: '#6488a6', opacity: 0.26 },
            move: { enable: true, speed: 0.8 },
        },
        interactivity: {
            detect_on: 'window',
            events: { onhover: { enable: true, mode: 'grab' }, onclick: { enable: false } },
            modes: { grab: { distance: 145, line_linked: { opacity: 0.5 } } },
        },
    })
    document.head.appendChild(script)
}
